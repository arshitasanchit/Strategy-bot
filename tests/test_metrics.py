import unittest
from datetime import datetime, timezone
from decimal import Decimal

from strategy_bot.metrics import CandidateMetrics, rank_candidates


def candidate(candidate_id, pnl, capital="1000", drawdown="0", liquidity="1"):
    return CandidateMetrics(
        candidate_id=candidate_id,
        symbol=candidate_id,
        net_pnl_after_costs=Decimal(pnl),
        max_drawdown=Decimal(drawdown),
        capital_required=Decimal(capital),
        liquidity_score=Decimal(liquidity),
        data_quality="synthetic",
        measured_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )


class CandidateMetricsTests(unittest.TestCase):
    def test_ranking_uses_pnl_per_capital_then_risk(self):
        low = candidate("low", "10")
        high = candidate("high", "30")
        risky = candidate("risky", "30", drawdown="5")

        ranked = rank_candidates([low, risky, high])
        self.assertEqual([item.candidate_id for item in ranked], ["high", "risky", "low"])

    def test_to_dict_serializes_decimals(self):
        item = candidate("a", "10")
        payload = item.to_dict()
        self.assertEqual(payload["net_pnl_after_costs"], "10")
        self.assertEqual(payload["capital_required"], "1000")
        self.assertIn("measured_at", payload)


if __name__ == "__main__":
    unittest.main()
