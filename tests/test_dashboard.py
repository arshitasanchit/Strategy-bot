import json
import unittest
import urllib.error
import urllib.request

from strategy_bot.dashboard import Dashboard


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class FakeSessionManager:
    def __init__(self):
        self.completed = None

    def status(self):
        return {"state": "logged_out", "logged_out": True}

    def login_url(self):
        return "https://smartapi.angelone.in/publisher-login?api_key=test"

    def complete_login(self, auth_token, feed_token):
        self.completed = (auth_token, feed_token)
        return {"state": "logged_in", "logged_out": False}


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.manager = FakeSessionManager()
        self.dashboard = Dashboard(
            self.manager,
            status_provider=lambda: [{"candidate_id": "A"}],
            host="127.0.0.1",
            port=0,
        ).start()
        self.addCleanup(self.dashboard.stop)
        self.opener = urllib.request.build_opener(NoRedirect)

    def test_status_returns_session_and_candidates(self):
        with urllib.request.urlopen(self.dashboard.url + "/status") as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["session"]["state"], "logged_out")
        self.assertEqual(payload["candidates"], [{"candidate_id": "A"}])

    def test_login_button_redirects_to_angel_one(self):
        with self.assertRaises(urllib.error.HTTPError) as context:
            self.opener.open(self.dashboard.url + "/login-resync")
        self.assertEqual(context.exception.code, 302)
        self.assertIn("publisher-login", context.exception.headers["Location"])

    def test_callback_completes_login_and_resync_redirect(self):
        with self.assertRaises(urllib.error.HTTPError) as context:
            self.opener.open(self.dashboard.url + "/auth/callback?auth_token=new&feed_token=feed")
        self.assertEqual(context.exception.code, 302)
        self.assertEqual(context.exception.headers["Location"], "/?resynced=1")
        self.assertEqual(self.manager.completed, ("new", "feed"))

    def test_non_loopback_bind_is_rejected(self):
        with self.assertRaises(ValueError):
            Dashboard(self.manager, host="0.0.0.0", port=0)


if __name__ == "__main__":
    unittest.main()
