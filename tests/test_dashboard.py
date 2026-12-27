import json
import unittest
import urllib.error
import urllib.parse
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

    def login_by_password(self, pin, totp):
        self.completed = (pin, totp)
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

    def test_login_form_uses_direct_password_flow(self):
        with urllib.request.urlopen(self.dashboard.url + "/login-resync") as response:
            body = response.read().decode("utf-8")
        self.assertIn('name="pin"', body)
        self.assertIn('name="totp"', body)
        self.assertNotIn("publisher-login", body)

    def test_login_form_completes_login_and_resync_redirect(self):
        data = urllib.parse.urlencode({"pin": "pin", "totp": "totp"}).encode("utf-8")
        request = urllib.request.Request(self.dashboard.url + "/login-resync", data=data)
        with self.assertRaises(urllib.error.HTTPError) as context:
            self.opener.open(request)
        self.assertEqual(context.exception.code, 302)
        self.assertEqual(context.exception.headers["Location"], "/?resynced=1")
        self.assertEqual(self.manager.completed, ("pin", "totp"))

    def test_non_loopback_bind_is_rejected(self):
        with self.assertRaises(ValueError):
            Dashboard(self.manager, host="0.0.0.0", port=0)


if __name__ == "__main__":
    unittest.main()
