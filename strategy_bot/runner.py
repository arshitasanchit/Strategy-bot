from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from decimal import Decimal
from threading import Lock

from strategy_bot.capacity import CapacityController, QueueFullError
from strategy_bot.metrics import CandidateMetrics, rank_candidates
from strategy_bot.paper import PaperBroker
from strategy_bot.risk import RiskLimits


@dataclass(frozen=True)
class PaperRun:
    candidate_id: str
    symbol: str
    side: str
    quantity: int
    entry_price: Decimal
    exit_price: Decimal
    costs: Decimal = Decimal("0")
    capital_required: Decimal = Decimal("1")
    liquidity_score: Decimal = Decimal("1")
    data_quality: str = "synthetic"

    def __post_init__(self):
        for name in ("entry_price", "exit_price", "costs", "capital_required", "liquidity_score"):
            object.__setattr__(self, name, Decimal(getattr(self, name)))
        if self.side not in {"long", "short"}:
            raise ValueError("side must be long or short")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if self.entry_price <= 0 or self.exit_price <= 0:
            raise ValueError("prices must be positive")
        if self.costs < 0:
            raise ValueError("costs cannot be negative")
        if self.capital_required <= 0:
            raise ValueError("capital required must be positive")
        if self.liquidity_score < 0:
            raise ValueError("liquidity score cannot be negative")


class TradingRunner:
    def __init__(
        self,
        max_concurrent_runs: int = 2,
        max_queue_size: int = 20,
        starting_cash: Decimal = Decimal("100000"),
        risk_limits: RiskLimits | None = None,
    ):
        self.capacity = CapacityController(max_concurrent_runs, max_queue_size)
        self.broker = PaperBroker(starting_cash)
        self.risk_limits = risk_limits or RiskLimits()
        self._executor = ThreadPoolExecutor(max_workers=max_concurrent_runs)
        self._lock = Lock()
        self._closed = False
        self._daily_pnl = Decimal("0")
        self._trade_count = 0

    def run_batch(self, runs: list[PaperRun]) -> list[CandidateMetrics]:
        if self._closed:
            raise RuntimeError("runner is closed")
        run_by_id = {}
        for run in runs:
            if run.candidate_id in run_by_id:
                raise ValueError("duplicate candidate id")
            run_by_id[run.candidate_id] = run
        if len(runs) > self.capacity.max_concurrent + self.capacity.max_queue:
            raise QueueFullError("batch exceeds finite capacity and queue")

        futures: dict[Future, str] = {}
        queued: dict[str, PaperRun] = {}
        for run in runs:
            status = self.capacity.submit(run.candidate_id)
            if status == "running":
                future = self._executor.submit(self._execute_run, run)
                futures[future] = run.candidate_id
            else:
                queued[run.candidate_id] = run

        results = []
        while futures:
            done, _ = wait(list(futures), return_when=FIRST_COMPLETED)
            for future in done:
                candidate_id = futures.pop(future)
                run = run_by_id[candidate_id]
                try:
                    results.append(future.result())
                except Exception as error:
                    results.append(
                        CandidateMetrics(
                            candidate_id=run.candidate_id,
                            symbol=run.symbol,
                            net_pnl_after_costs=Decimal("0"),
                            max_drawdown=Decimal("0"),
                            capital_required=run.capital_required,
                            liquidity_score=run.liquidity_score,
                            data_quality=f"error: {error}",
                        )
                    )
                next_candidate = self.capacity.finish(candidate_id)
                if next_candidate is not None:
                    next_run = queued.pop(next_candidate)
                    next_future = self._executor.submit(self._execute_run, next_run)
                    futures[next_future] = next_candidate
        if queued:
            raise RuntimeError("queued runs did not complete")
        return rank_candidates(results)

    def portfolio_snapshot(self) -> dict:
        with self._lock:
            return self.broker.snapshot()

    def capacity_snapshot(self) -> dict:
        return self.capacity.snapshot()

    def risk_snapshot(self) -> dict:
        with self._lock:
            return {
                "daily_pnl": self._daily_pnl,
                "trade_count": self._trade_count,
                "max_position_capital": self.risk_limits.max_position_capital,
                "max_daily_loss": self.risk_limits.max_daily_loss,
                "max_trades_per_day": self.risk_limits.max_trades_per_day,
            }

    def close(self) -> None:
        if not self._closed:
            self._executor.shutdown(wait=True)
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _execute_run(self, run: PaperRun) -> CandidateMetrics:
        with self._lock:
            self.risk_limits.validate_run(run)
            if self._trade_count >= self.risk_limits.max_trades_per_day:
                raise ValueError("daily trade limit reached")
            if self._daily_pnl <= -self.risk_limits.max_daily_loss:
                raise ValueError("daily loss limit reached")
            if run.side == "long":
                self.broker.buy(run.symbol, run.quantity, run.entry_price)
                self.broker.mark(run.symbol, run.exit_price)
                self.broker.sell(run.symbol, run.quantity, run.exit_price)
                gross_pnl = (run.exit_price - run.entry_price) * run.quantity
            else:
                self.broker.sell_short(run.symbol, run.quantity, run.entry_price)
                self.broker.mark(run.symbol, run.exit_price)
                self.broker.buy_to_cover(run.symbol, run.quantity, run.exit_price)
                gross_pnl = (run.entry_price - run.exit_price) * run.quantity
            net_pnl = gross_pnl - run.costs
            self._daily_pnl += net_pnl
            self._trade_count += 1
            return CandidateMetrics(
                candidate_id=run.candidate_id,
                symbol=run.symbol,
                net_pnl_after_costs=net_pnl,
                max_drawdown=abs(min(net_pnl, Decimal("0"))),
                capital_required=run.capital_required,
                liquidity_score=run.liquidity_score,
                data_quality=run.data_quality,
            )
