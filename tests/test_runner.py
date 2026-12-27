import unittest
from decimal import Decimal

from strategy_bot.capacity import QueueFullError
from strategy_bot.runner import PaperRun, TradingRunner


def paper_run(candidate_id, side, entry, exit_price, capital="1000", costs="0"):
    return PaperRun(
        candidate_id=candidate_id,
        symbol=candidate_id,
        side=side,
        quantity=1,
        entry_price=Decimal(entry),
        exit_price=Decimal(exit_price),
        costs=Decimal(costs),
        capital_required=Decimal(capital),
    )


class TradingRunnerTests(unittest.TestCase):
    def test_batch_returns_ranked_metrics_and_finishes_queue(self):
        runs = [
            paper_run("a", "long", "100", "110", capital="1000"),
            paper_run("b", "short", "100", "90", capital="2000"),
            paper_run("c", "long", "100", "95", capital="500", costs="5"),
        ]
        with TradingRunner(max_concurrent_runs=2, max_queue_size=3, starting_cash=Decimal("10000")) as runner:
            results = runner.run_batch(runs)
            self.assertEqual([item.candidate_id for item in results], ["a", "b", "c"])
            self.assertEqual(runner.capacity_snapshot()["active_count"], 0)
            self.assertEqual(runner.capacity_snapshot()["queued_count"], 0)
            self.assertEqual(runner.broker.realized_pnl, Decimal("15"))

    def test_batch_exceeding_finite_capacity_is_rejected(self):
        runs = [paper_run(str(index), "long", "100", "101") for index in range(3)]
        with TradingRunner(max_concurrent_runs=1, max_queue_size=1) as runner:
            with self.assertRaises(QueueFullError):
                runner.run_batch(runs)


if __name__ == "__main__":
    unittest.main()
