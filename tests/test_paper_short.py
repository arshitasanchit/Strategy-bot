import unittest
from decimal import Decimal

from strategy_bot.paper import PaperBroker


class PaperShortTests(unittest.TestCase):
    def test_short_loss_is_marked_and_realized(self):
        broker = PaperBroker(Decimal("10000"))
        broker.sell_short("ABC", 1, Decimal("100"))
        self.assertEqual(broker.cash, Decimal("10100"))
        self.assertEqual(broker.snapshot()["equity"], Decimal("10000"))

        broker.mark("ABC", Decimal("120"))
        self.assertEqual(broker.snapshot()["unrealized_pnl"], Decimal("-20"))
        self.assertEqual(broker.snapshot()["equity"], Decimal("9980"))

        broker.buy_to_cover("ABC", 1, Decimal("120"))
        self.assertEqual(broker.realized_pnl, Decimal("-20"))
        self.assertEqual(broker.cash, Decimal("9980"))
        self.assertEqual(broker.snapshot()["positions"], [])

    def test_short_profit(self):
        broker = PaperBroker(Decimal("10000"))
        broker.sell_short("ABC", 1, Decimal("100"))
        broker.buy_to_cover("ABC", 1, Decimal("90"))
        self.assertEqual(broker.realized_pnl, Decimal("10"))
        self.assertEqual(broker.cash, Decimal("10010"))

    def test_long_and_short_cannot_be_mixed(self):
        broker = PaperBroker(Decimal("10000"))
        broker.buy("ABC", 1, Decimal("100"))
        with self.assertRaises(ValueError):
            broker.sell_short("ABC", 1, Decimal("100"))


if __name__ == "__main__":
    unittest.main()
