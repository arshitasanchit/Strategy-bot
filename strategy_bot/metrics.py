from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal


@dataclass
class CandidateMetrics:
    candidate_id: str
    symbol: str
    net_pnl_after_costs: Decimal
    max_drawdown: Decimal
    capital_required: Decimal
    liquidity_score: Decimal
    data_quality: str
    measured_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        for name in (
            "net_pnl_after_costs",
            "max_drawdown",
            "capital_required",
            "liquidity_score",
        ):
            object.__setattr__(self, name, Decimal(getattr(self, name)))
        if self.capital_required <= 0:
            raise ValueError("capital required must be positive")
        if self.max_drawdown < 0:
            raise ValueError("max drawdown cannot be negative")
        if self.liquidity_score < 0:
            raise ValueError("liquidity score cannot be negative")
        if not self.data_quality:
            raise ValueError("data quality is required")

    def pnl_per_capital(self) -> Decimal:
        return self.net_pnl_after_costs / self.capital_required

    def to_dict(self) -> dict:
        return {
            "candidate_id": self.candidate_id,
            "symbol": self.symbol,
            "net_pnl_after_costs": str(self.net_pnl_after_costs),
            "max_drawdown": str(self.max_drawdown),
            "capital_required": str(self.capital_required),
            "liquidity_score": str(self.liquidity_score),
            "pnl_per_capital": str(self.pnl_per_capital()),
            "data_quality": self.data_quality,
            "measured_at": self.measured_at.isoformat(),
        }


def rank_candidates(candidates: list[CandidateMetrics]) -> list[CandidateMetrics]:
    return sorted(
        candidates,
        key=lambda candidate: (
            -candidate.pnl_per_capital(),
            candidate.max_drawdown,
            candidate.capital_required,
            -candidate.liquidity_score,
            candidate.candidate_id,
        ),
    )
