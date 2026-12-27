from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class RiskLimits:
    max_position_capital: Decimal = Decimal("10000")
    max_daily_loss: Decimal = Decimal("5000")
    max_trades_per_day: int = 50

    def __post_init__(self):
        object.__setattr__(self, "max_position_capital", Decimal(self.max_position_capital))
        object.__setattr__(self, "max_daily_loss", Decimal(self.max_daily_loss))
        if self.max_position_capital <= 0:
            raise ValueError("max position capital must be positive")
        if self.max_daily_loss <= 0:
            raise ValueError("max daily loss must be positive")
        if self.max_trades_per_day < 1:
            raise ValueError("max trades per day must be positive")

    def validate_run(self, run) -> None:
        if run.capital_required > self.max_position_capital:
            raise ValueError("position capital exceeds risk limit")
