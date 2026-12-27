import stat
import tempfile
import unittest
from pathlib import Path

from strategy_bot.angel_one import AngelOneError, AngelOneSession
from strategy_bot.config import BotConfig
from strategy_bot.session import SessionManager, SessionStore


class FakeClient:
    def __init__(self):
        self.refresh_token = "refresh"
        self.logged_out = True

    def get_profile(self, jwt_token):
        if self.logged_out:
            raise AngelOneError("AG8002", "Token Expired")
        return {"profile": "ok"}


class SessionTests(unittest.TestCase):
    def test_store_round_trip_and_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            store = SessionStore(path)
            session = AngelOneSession("jwt", "refresh", "feed")
            store.save(session)

            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(store.load(), session)
            store.clear()
            self.assertIsNone(store.load())

    def test_logout_clears_session_and_login_restores_it(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SessionStore(Path(directory) / "session.json")
            client = FakeClient()
            config = BotConfig(
                angel_one_api_key="key",
                angel_one_redirect_url="http://127.0.0.1:8765/auth/callback",
            )
            manager = SessionManager(client, store, config)
            store.save(AngelOneSession("old", "refresh", "feed"))

            self.assertEqual(manager.status()["state"], "logged_out")
            self.assertIsNone(store.load())

            client.logged_out = False
            result = manager.complete_login("new", "feed")
            self.assertEqual(result["state"], "logged_in")
            self.assertEqual(store.load().jwt_token, "new")
            self.assertIn("api_key=key", manager.login_url())

    def test_login_url_requires_api_key(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = SessionManager(FakeClient(), SessionStore(Path(directory) / "session.json"), BotConfig())
            with self.assertRaises(ValueError):
                manager.login_url()


if __name__ == "__main__":
    unittest.main()
