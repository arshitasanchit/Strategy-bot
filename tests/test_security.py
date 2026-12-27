import unittest

from strategy_bot.angel_one import AngelOneSession
from strategy_bot.config import BotConfig


class SecurityTests(unittest.TestCase):
    def test_config_repr_hides_broker_secrets(self):
        config = BotConfig(angel_one_api_key="secret-key", angel_one_refresh_token="secret-token")
        self.assertNotIn("secret-key", repr(config))
        self.assertNotIn("secret-token", repr(config))

    def test_session_repr_hides_tokens(self):
        session = AngelOneSession("jwt-secret", "refresh-secret", "feed-secret")
        self.assertNotIn("jwt-secret", repr(session))
        self.assertNotIn("refresh-secret", repr(session))
        self.assertNotIn("feed-secret", repr(session))


if __name__ == "__main__":
    unittest.main()
