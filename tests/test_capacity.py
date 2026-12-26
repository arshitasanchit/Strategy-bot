import unittest

from strategy_bot.capacity import CapacityController, QueueFullError


class CapacityControllerTests(unittest.TestCase):
    def test_finite_capacity_and_queue(self):
        capacity = CapacityController(max_concurrent=2, max_queue=2)
        self.assertEqual(capacity.submit("a"), "running")
        self.assertEqual(capacity.submit("b"), "running")
        self.assertEqual(capacity.submit("c"), "queued")
        self.assertEqual(capacity.submit("d"), "queued")
        with self.assertRaises(QueueFullError):
            capacity.submit("e")

        self.assertEqual(capacity.finish("a"), "c")
        self.assertEqual(capacity.finish("b"), "d")
        snapshot = capacity.snapshot()
        self.assertEqual(snapshot["active_count"], 2)
        self.assertEqual(snapshot["queued_count"], 0)

    def test_high_load_reduces_effective_limit(self):
        capacity = CapacityController(max_concurrent=4, max_queue=5)
        capacity.record_load(cpu_percent=95, memory_percent=80)
        self.assertEqual(capacity.effective_limit, 1)

    def test_duplicate_candidate_is_rejected(self):
        capacity = CapacityController(max_concurrent=1, max_queue=1)
        capacity.submit("a")
        with self.assertRaises(ValueError):
            capacity.submit("a")


if __name__ == "__main__":
    unittest.main()
