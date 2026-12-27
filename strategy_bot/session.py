import json
import os
from pathlib import Path
from urllib.parse import urlencode

from strategy_bot.angel_one import AngelOneClient, AngelOneError, AngelOneSession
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
    def __init__(self, client: AngelOneClient, store: SessionStore, config: BotConfig):
        self.client = client
        self.store = store
        self.config = config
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

    def login_url(self) -> str:
        if not self.config.angel_one_api_key:
            raise ValueError("Angel One API key is not configured")
        query = urlencode(
            {
                "api_key": self.config.angel_one_api_key,
                "redirect_url": self.config.angel_one_redirect_url,
                "state": "strategy-bot",
            }
        )
        return f"{self.config.angel_one_login_url}?{query}"

    def complete_login(self, auth_token: str, feed_token: str) -> dict:
        if not auth_token:
            raise ValueError("auth token is required")
        session = AngelOneSession(
            jwt_token=auth_token,
            refresh_token=self.client.refresh_token,
            feed_token=feed_token,
        )
        self.client.get_profile(auth_token)
        self._session = session
        self.store.save(session)
        return self.status()

    def resync(self) -> dict:
        session = self._get_session()
        if session is None:
            raise AngelOneError("AUTH_REQUIRED", "login is required before resync")
        return self.client.get_profile(session.jwt_token)

    def _get_session(self) -> AngelOneSession | None:
        if self._session is None:
            self._session = self.store.load()
        return self._session
