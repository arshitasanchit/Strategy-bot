import unittest
from decimal import Decimal

from strategy_bot.paper import PaperBroker


class PaperBrokerTests(unittest.TestCase):
    def setUp(self):
        self.broker = PaperBroker(Decimal("10000"))

    def test_buy_creates_position_and_reduces_cash(self):
        self.broker.buy("ABC", 2, Decimal("100"))

        snapshot = self.broker.snapshot()
        self.assertEqual(snapshot["cash"], Decimal("9800"))
        self.assertEqual(snapshot["equity"], Decimal("10000"))
        self.assertEqual(snapshot["positions"][0]["quantity"], 2)

    def test_mark_to_market_updates_unrealized_pnl(self):
        self.broker.buy("ABC", 2, Decimal("100"))
        self.broker.mark("ABC", Decimal("120"))

        snapshot = self.broker.snapshot()
        self.assertEqual(snapshot["unrealized_pnl"], Decimal("40"))
        self.assertEqual(snapshot["equity"], Decimal("10040"))

    def test_sell_realizes_pnl_and_closes_position(self):
        self.broker.buy("ABC", 2, Decimal("100"))
        self.broker.sell("ABC", 1, Decimal("120"))
        self.broker.sell("ABC", 1, Decimal("90"))

        snapshot = self.broker.snapshot()
        self.assertEqual(snapshot["cash"], Decimal("10010"))
        self.assertEqual(snapshot["realized_pnl"], Decimal("10"))
        self.assertEqual(snapshot["positions"], [])

    def test_insufficient_cash_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "insufficient paper cash"):
            self.broker.buy("ABC", 200, Decimal("100"))

    def test_invalid_quantity_and_price_are_rejected(self):
        with self.assertRaises(ValueError):
            self.broker.buy("ABC", 0, Decimal("100"))
        with self.assertRaises(ValueError):
            self.broker.buy("ABC", 1, Decimal("0"))


if __name__ == "__main__":
    unittest.main()
