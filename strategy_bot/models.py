from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class OptionContract:
    exchange: str
    underlying_symbol: str
    symbol: str
    instrument_token: str
    expiry_date: date
    strike: Decimal
    option_type: str
    lot_size: int
    tick_size: Decimal
    oi: int
    volume: int
    bid: Decimal
    ask: Decimal
    last_price: Decimal
    underlying_price: Decimal
    margin_required: Decimal
    timestamp: datetime
    monthly_expiry: bool
