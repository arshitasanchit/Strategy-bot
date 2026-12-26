from collections import deque
from dataclasses import dataclass
from threading import RLock


class QueueFullError(RuntimeError):
    pass


@dataclass(frozen=True)
class LoadSample:
    cpu_percent: float
    memory_percent: float


class CapacityController:
    def __init__(self, max_concurrent: int, max_queue: int):
        if isinstance(max_concurrent, bool) or not isinstance(max_concurrent, int) or max_concurrent < 1:
            raise ValueError("max concurrent must be a positive integer")
        if isinstance(max_queue, bool) or not isinstance(max_queue, int) or max_queue < 0:
            raise ValueError("max queue must be a non-negative integer")
        self.max_concurrent = max_concurrent
        self.max_queue = max_queue
        self._active: set[str] = set()
        self._queue: deque[str] = deque()
        self._load_samples: deque[LoadSample] = deque(maxlen=20)
        self._lock = RLock()

    @property
    def effective_limit(self) -> int:
        with self._lock:
            if not self._load_samples:
                return self.max_concurrent
            average_cpu = sum(sample.cpu_percent for sample in self._load_samples) / len(self._load_samples)
            average_memory = sum(sample.memory_percent for sample in self._load_samples) / len(self._load_samples)
            load = max(average_cpu, average_memory) / 100
            if load >= 0.9:
                return 1
            if load >= 0.75:
                return max(1, self.max_concurrent // 2)
            return self.max_concurrent

    def submit(self, candidate_id: str) -> str:
        with self._lock:
            if not candidate_id:
                raise ValueError("candidate id is required")
            if candidate_id in self._active or candidate_id in self._queue:
                raise ValueError("candidate is already submitted")
            if len(self._active) < self.effective_limit:
                self._active.add(candidate_id)
                return "running"
            if len(self._queue) < self.max_queue:
                self._queue.append(candidate_id)
                return "queued"
            raise QueueFullError("candidate queue is full")

    def finish(self, candidate_id: str) -> str | None:
        with self._lock:
            if candidate_id not in self._active:
                raise ValueError("candidate is not active")
            self._active.remove(candidate_id)
            if self._queue and len(self._active) < self.effective_limit:
                next_candidate = self._queue.popleft()
                self._active.add(next_candidate)
                return next_candidate
            return None

    def record_load(self, cpu_percent: float, memory_percent: float) -> None:
        if cpu_percent < 0 or not 0 <= memory_percent <= 100:
            raise ValueError("invalid load measurement")
        with self._lock:
            self._load_samples.append(LoadSample(cpu_percent, memory_percent))

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "active": sorted(self._active),
                "queued": list(self._queue),
                "active_count": len(self._active),
                "queued_count": len(self._queue),
                "effective_limit": self.effective_limit,
                "max_concurrent": self.max_concurrent,
                "max_queue": self.max_queue,
                "load_samples": [
                    {"cpu_percent": sample.cpu_percent, "memory_percent": sample.memory_percent}
                    for sample in self._load_samples
                ],
            }
