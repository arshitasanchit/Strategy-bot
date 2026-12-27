import json
import os
from pathlib import Path

from strategy_bot.angel_one import (
    AngelOneClient,
    AngelOneError,
    AngelOneSession,
    ClientIdentity,
    detect_client_identity,
)
from strategy_bot.config import BotConfig


class SessionStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> AngelOneSession | None:
        if not self.path.exists():
            return None
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return AngelOneSession(**data)

    def save(self, session: AngelOneSession) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(session.to_dict(), handle)
        os.chmod(self.path, 0o600)

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)


class SessionManager:
    def __init__(
        self,
        client: AngelOneClient,
        store: SessionStore,
        config: BotConfig,
        identity_provider=None,
    ):
        self.client = client
        self.store = store
        self.config = config
        self.identity_provider = identity_provider or detect_client_identity
        self._session: AngelOneSession | None = None

    def status(self) -> dict:
        session = self._get_session()
        if session is None:
            return {"state": "not_configured", "logged_out": False}
        try:
            self.client.get_profile(session.jwt_token)
        except AngelOneError as error:
            if error.logged_out:
                self._session = None
                self.store.clear()
                return {"state": "logged_out", "logged_out": True}
            return {"state": "error", "logged_out": error.logged_out, "error": str(error)}
        return {"state": "logged_in", "logged_out": False}

    def login_by_password(self, pin: str, totp: str) -> dict:
        if not self.config.angel_one_api_key:
            raise ValueError("Angel One API key is not configured")
        if not self.config.angel_one_client_code:
            raise ValueError("Angel One client code is not configured")
        identity: ClientIdentity = self.identity_provider()
        session = self.client.login_by_password(pin, totp, identity=identity)
        self.client.get_profile(session.jwt_token)
        self._session = session
        self.store.save(session)
        return {"state": "logged_in", "logged_out": False}

    def resync(self) -> dict:
        session = self._get_session()
        if session is None:
            raise AngelOneError("AUTH_REQUIRED", "login is required before resync")
        return self.client.get_profile(session.jwt_token)

    def _get_session(self) -> AngelOneSession | None:
        if self._session is None:
            self._session = self.store.load()
        return self._session
