import unittest
from decimal import Decimal

from strategy_bot.risk import RiskLimits
from strategy_bot.runner import PaperRun, TradingRunner


def paper_run(candidate_id, exit_price, capital="1000"):
    return PaperRun(
        candidate_id=candidate_id,
        symbol=candidate_id,
        side="long",
        quantity=1,
        entry_price=Decimal("100"),
        exit_price=Decimal(exit_price),
        capital_required=Decimal(capital),
    )


class RiskLimitTests(unittest.TestCase):
    def test_position_capital_limit_records_failed_run(self):
        limits = RiskLimits(max_position_capital=Decimal("100"))
        with TradingRunner(max_concurrent_runs=1, max_queue_size=0, risk_limits=limits) as runner:
            results = runner.run_batch([paper_run("expensive", "110", capital="200")])
            self.assertTrue(results[0].data_quality.startswith("error:"))
            self.assertEqual(runner.broker.realized_pnl, Decimal("0"))

    def test_daily_loss_limit_stops_following_runs(self):
        limits = RiskLimits(max_daily_loss=Decimal("5"))
        runs = [paper_run("first", "90"), paper_run("second", "90")]
        with TradingRunner(max_concurrent_runs=1, max_queue_size=1, risk_limits=limits) as runner:
            results = runner.run_batch(runs)
            by_id = {result.candidate_id: result for result in results}
            self.assertEqual(by_id["first"].net_pnl_after_costs, Decimal("-10"))
            self.assertIn("daily loss limit", by_id["second"].data_quality)
            self.assertEqual(runner.broker.realized_pnl, Decimal("-10"))
            self.assertEqual(runner.risk_snapshot()["trade_count"], 1)


if __name__ == "__main__":
    unittest.main()
