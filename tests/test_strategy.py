import unittest
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal

from strategy_bot.models import OptionContract
from strategy_bot.strategy import StrategyConfig, max_pain_strike, nearest_atm_strike, select_candidates


def contract(symbol, strike, option_type, **overrides):
    values = {
        "exchange": "NSE",
        "underlying_symbol": "NIFTY",
        "symbol": symbol,
        "instrument_token": symbol,
        "expiry_date": date(2026, 12, 20),
        "strike": Decimal(strike),
        "option_type": option_type,
        "lot_size": 50,
        "tick_size": Decimal("0.05"),
        "oi": 100,
        "volume": 100,
        "bid": Decimal("90"),
        "ask": Decimal("92"),
        "last_price": Decimal("91"),
        "underlying_price": Decimal("100"),
        "margin_required": Decimal("5000"),
        "timestamp": datetime(2026, 12, 10, 15, 0),
        "monthly_expiry": True,
    }
    values.update(overrides)
    return OptionContract(**values)


class StrategyTests(unittest.TestCase):
    def test_atm_tie_chooses_lower_strike(self):
        chain = [
            contract("100-CE", "100", "CE"),
            contract("105-CE", "105", "CE"),
        ]
        self.assertEqual(nearest_atm_strike(chain, Decimal("102.5")), Decimal("100"))

    def test_max_pain_tie_chooses_lower_strike(self):
        chain = [
            contract("90-CE", "90", "CE", oi=0),
            contract("90-PE", "90", "PE", oi=0),
            contract("100-CE", "100", "CE", oi=0),
            contract("100-PE", "100", "PE", oi=0),
            contract("110-CE", "110", "CE", oi=0),
            contract("110-PE", "110", "PE", oi=0),
        ]
        self.assertEqual(max_pain_strike(chain, Decimal("100")), Decimal("90"))

    def test_selects_first_liquid_ce_above_max_pain_threshold(self):
        chain = [
            contract("100-CE", "100", "CE"),
            contract("100-PE", "100", "PE"),
            contract("105-CE", "105", "CE"),
            contract("105-PE", "105", "PE", oi=0),
            contract("110-CE", "110", "CE"),
            contract("110-PE", "110", "PE", oi=0),
            contract("WEEKLY-105-CE", "105", "CE", monthly_expiry=False),
        ]
        config = StrategyConfig(min_oi=10, min_volume=10)
        selected = select_candidates(chain, date(2026, 12, 10), config)
        self.assertEqual([item.symbol for item in selected], ["105-CE"])

    def test_illiquid_contract_is_skipped(self):
        chain = [
            contract("100-CE", "100", "CE"),
            contract("100-PE", "100", "PE"),
            contract("105-CE", "105", "CE", oi=0, volume=0),
            contract("105-PE", "105", "PE", oi=0),
            contract("110-CE", "110", "CE"),
            contract("110-PE", "110", "PE", oi=0),
        ]
        selected = select_candidates(chain, date(2026, 12, 10), StrategyConfig(min_oi=10))
        self.assertEqual([item.symbol for item in selected], ["110-CE"])


if __name__ == "__main__":
    unittest.main()
