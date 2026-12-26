import os
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class BotConfig:
    max_concurrent_runs: int = 2
    max_queue_size: int = 20
    starting_cash: Decimal = Decimal("100000")
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8765
    angel_one_api_key: str = field(default="", repr=False)
    angel_one_client_code: str = field(default="", repr=False)
    angel_one_refresh_token: str = field(default="", repr=False)
    angel_one_redirect_url: str = "http://127.0.0.1:8765/auth/callback"
    angel_one_login_url: str = "https://smartapi.angelone.in/publisher-login"
    live_orders_enabled: bool = False

    def __post_init__(self):
        object.__setattr__(self, "starting_cash", Decimal(self.starting_cash))
        if self.max_concurrent_runs < 1:
            raise ValueError("max concurrent runs must be positive")
        if self.max_queue_size < 0:
            raise ValueError("max queue size cannot be negative")
        if self.starting_cash <= 0:
            raise ValueError("starting cash must be positive")
        if not 0 <= self.dashboard_port <= 65535:
            raise ValueError("invalid dashboard port")
        if self.dashboard_host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("dashboard host must be loopback")

    @classmethod
    def from_env(cls) -> "BotConfig":
        return cls(
            max_concurrent_runs=int(os.getenv("STRATEGY_BOT_MAX_CONCURRENT", "2")),
            max_queue_size=int(os.getenv("STRATEGY_BOT_MAX_QUEUE", "20")),
            starting_cash=Decimal(os.getenv("STRATEGY_BOT_STARTING_CASH", "100000")),
            dashboard_host=os.getenv("STRATEGY_BOT_DASHBOARD_HOST", "127.0.0.1"),
            dashboard_port=int(os.getenv("STRATEGY_BOT_DASHBOARD_PORT", "8765")),
            angel_one_api_key=os.getenv("ANGEL_ONE_API_KEY", ""),
            angel_one_client_code=os.getenv("ANGEL_ONE_CLIENT_CODE", ""),
            angel_one_refresh_token=os.getenv("ANGEL_ONE_REFRESH_TOKEN", ""),
            angel_one_redirect_url=os.getenv(
                "ANGEL_ONE_REDIRECT_URL",
                "http://127.0.0.1:8765/auth/callback",
            ),
            angel_one_login_url=os.getenv(
                "ANGEL_ONE_LOGIN_URL",
                "https://smartapi.angelone.in/publisher-login",
            ),
            live_orders_enabled=os.getenv("STRATEGY_BOT_LIVE_ORDERS", "0") == "1",
        )
