from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal

from strategy_bot.models import OptionContract


class DataQualityError(ValueError):
    pass


@dataclass(frozen=True)
class StrategyConfig:
    min_days_to_expiry: int = 3
    max_days_to_expiry: int = 15
    min_oi: int = 0
    min_volume: int = 0
    max_spread_percent: Decimal = Decimal("5")
    max_capital_required: Decimal = Decimal("100000")
    entry_time: time | None = None

    def __post_init__(self):
        if self.min_days_to_expiry > self.max_days_to_expiry:
            raise ValueError("invalid expiry window")
        object.__setattr__(self, "max_spread_percent", Decimal(self.max_spread_percent))
        object.__setattr__(self, "max_capital_required", Decimal(self.max_capital_required))


def nearest_atm_strike(chain: list[OptionContract], underlying_price: Decimal) -> Decimal:
    if not chain:
        raise DataQualityError("option chain is empty")
    underlying_price = Decimal(underlying_price)
    strikes = sorted({contract.strike for contract in chain})
    return min(strikes, key=lambda strike: (abs(strike - underlying_price), strike))


def max_pain_strike(chain: list[OptionContract], atm_strike: Decimal) -> Decimal:
    if not chain:
        raise DataQualityError("option chain is empty")
    for contract in chain:
        if contract.oi < 0 or contract.timestamp is None:
            raise DataQualityError("incomplete OI or timestamp data")
    strikes = sorted({contract.strike for contract in chain})
    if atm_strike not in strikes:
        raise DataQualityError("ATM strike is not in the option chain")
    atm_index = strikes.index(atm_strike)
    window = strikes[max(0, atm_index - 12): atm_index + 13]
    best_strike = None
    best_pain = None
    for candidate in window:
        pain = Decimal("0")
        for contract in chain:
            if contract.option_type == "CE":
                pain += contract.oi * max(candidate - contract.strike, Decimal("0"))
            elif contract.option_type == "PE":
                pain += contract.oi * max(contract.strike - candidate, Decimal("0"))
        if best_pain is None or pain < best_pain or (pain == best_pain and candidate < best_strike):
            best_pain = pain
            best_strike = candidate
    return best_strike


def select_candidates(
    chain: list[OptionContract],
    entry_date: date,
    config: StrategyConfig = StrategyConfig(),
) -> list[OptionContract]:
    grouped: dict[str, list[OptionContract]] = {}
    for contract in chain:
        if not contract.monthly_expiry:
            continue
        if contract.timestamp is None or contract.oi < 0:
            continue
        days_to_expiry = (contract.expiry_date - entry_date).days
        if not config.min_days_to_expiry <= days_to_expiry <= config.max_days_to_expiry:
            continue
        if config.entry_time is not None:
            if contract.timestamp.strftime("%H:%M") != config.entry_time.strftime("%H:%M"):
                continue
        grouped.setdefault(contract.underlying_symbol, []).append(contract)

    selected = []
    for contracts in grouped.values():
        try:
            latest = max(contracts, key=lambda contract: contract.timestamp)
            atm_strike = nearest_atm_strike(contracts, latest.underlying_price)
            max_pain = max_pain_strike(contracts, atm_strike)
        except DataQualityError:
            continue
        threshold = max_pain * Decimal("1.05")
        eligible = []
        for contract in contracts:
            if contract.option_type != "CE" or contract.strike < threshold:
                continue
            if contract.oi < config.min_oi or contract.volume < config.min_volume:
                continue
            if min(contract.bid, contract.ask, contract.last_price) <= 0 or contract.ask < contract.bid:
                continue
            midpoint = (contract.bid + contract.ask) / 2
            if midpoint <= 0:
                continue
            spread_percent = (contract.ask - contract.bid) / midpoint * 100
            if spread_percent > config.max_spread_percent:
                continue
            if contract.margin_required > config.max_capital_required:
                continue
            eligible.append(contract)
        if eligible:
            selected.append(min(eligible, key=lambda contract: (contract.strike, contract.symbol)))
    return selected
