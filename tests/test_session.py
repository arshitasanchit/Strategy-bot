import stat
import tempfile
import unittest
from pathlib import Path

from strategy_bot.angel_one import AngelOneError, AngelOneSession, ClientIdentity
from strategy_bot.config import BotConfig
from strategy_bot.session import SessionManager, SessionStore


class FakeClient:
    def __init__(self):
        self.refresh_token = "refresh"
        self.logged_out = True
        self.login_args = None

    def get_profile(self, jwt_token):
        if self.logged_out:
            raise AngelOneError("AG8002", "Token Expired")
        return {"profile": "ok"}

    def login_by_password(self, pin, totp, identity=None):
        self.login_args = (pin, totp, identity)
        return AngelOneSession("new-jwt", "new-refresh", "new-feed")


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

    def test_logout_clears_session_and_direct_login_restores_it(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SessionStore(Path(directory) / "session.json")
            client = FakeClient()
            config = BotConfig(
                angel_one_api_key="key",
                angel_one_client_code="client",
            )
            identity = ClientIdentity("192.168.1.20", "203.0.113.10", "00:11:22:33:44:55")
            manager = SessionManager(
                client,
                store,
                config,
                identity_provider=lambda: identity,
            )
            store.save(AngelOneSession("old", "refresh", "feed"))

            self.assertEqual(manager.status()["state"], "logged_out")
            self.assertIsNone(store.load())

            client.logged_out = False
            result = manager.login_by_password("pin", "totp")
            self.assertEqual(result["state"], "logged_in")
            self.assertEqual(store.load().jwt_token, "new-jwt")
            self.assertEqual(client.login_args, ("pin", "totp", identity))

    def test_direct_login_does_not_save_when_resync_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SessionStore(Path(directory) / "session.json")
            client = FakeClient()
            config = BotConfig(
                angel_one_api_key="key",
                angel_one_client_code="client",
            )
            identity = ClientIdentity("192.168.1.20", "203.0.113.10", "00:11:22:33:44:55")
            manager = SessionManager(
                client,
                store,
                config,
                identity_provider=lambda: identity,
            )

            with self.assertRaises(AngelOneError):
                manager.login_by_password("pin", "totp")
            self.assertIsNone(store.load())

    def test_login_requires_api_key_and_client_code(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SessionStore(Path(directory) / "session.json")
            manager = SessionManager(FakeClient(), store, BotConfig())
            with self.assertRaises(ValueError):
                manager.login_by_password("pin", "totp")

            manager = SessionManager(
                FakeClient(),
                store,
                BotConfig(angel_one_api_key="key"),
            )
            with self.assertRaises(ValueError):
                manager.login_by_password("pin", "totp")


if __name__ == "__main__":
    unittest.main()
