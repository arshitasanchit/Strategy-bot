import unittest

from strategy_bot.angel_one import (
    AngelOneClient,
    AngelOneError,
    ClientIdentity,
    RealOrdersDisabledError,
)


class FakeTransport:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests = []

    def __call__(self, url, payload, headers, method, timeout):
        self.requests.append(
            {"url": url, "payload": payload, "headers": headers, "method": method}
        )
        return next(self.responses)


class AngelOneClientTests(unittest.TestCase):
    def test_authenticate_uses_refresh_token(self):
        transport = FakeTransport(
            [
                {
                    "status": True,
                    "data": {
                        "jwtToken": "jwt",
                        "refreshToken": "refresh-2",
                        "feedToken": "feed",
                    },
                }
            ]
        )
        client = AngelOneClient("key", "client", "refresh", transport=transport)
        session = client.authenticate()

        self.assertEqual(session.jwt_token, "jwt")
        self.assertEqual(session.refresh_token, "refresh-2")
        self.assertEqual(client.refresh_token, "refresh-2")
        self.assertEqual(transport.requests[0]["payload"], {"refreshToken": "refresh"})
        self.assertEqual(transport.requests[0]["headers"]["X-PrivateKey"], "key")

    def test_login_by_password_uses_direct_login_request(self):
        transport = FakeTransport(
            [
                {
                    "status": True,
                    "data": {
                        "jwtToken": "jwt",
                        "refreshToken": "refresh",
                        "feedToken": "feed",
                    },
                }
            ]
        )
        identity = ClientIdentity(
            local_ip="192.168.1.20",
            public_ip="203.0.113.10",
            mac_address="00:11:22:33:44:55",
        )
        client = AngelOneClient("key", "client", transport=transport)
        session = client.login_by_password("pin", "totp", identity=identity)

        self.assertEqual(session.jwt_token, "jwt")
        request = transport.requests[0]
        self.assertTrue(request["url"].endswith("/loginByPassword"))
        self.assertEqual(
            request["payload"],
            {
                "clientcode": "client",
                "password": "pin",
                "totp": "totp",
                "state": "strategy-bot",
            },
        )
        self.assertEqual(request["headers"]["X-PrivateKey"], "key")
        self.assertEqual(request["headers"]["X-ClientLocalIP"], "192.168.1.20")
        self.assertEqual(request["headers"]["X-ClientPublicIP"], "203.0.113.10")
        self.assertEqual(request["headers"]["X-MACAddress"], "00:11:22:33:44:55")

    def test_logout_error_is_identified(self):
        transport = FakeTransport(
            [{"status": False, "errorcode": "AG8002", "message": "Token Expired"}]
        )
        client = AngelOneClient("key", transport=transport)
        with self.assertRaises(AngelOneError) as context:
            client.get_profile("jwt")
        self.assertTrue(context.exception.logged_out)

    def test_real_orders_are_disabled_without_approval(self):
        client = AngelOneClient("key", transport=FakeTransport([]))
        with self.assertRaises(RealOrdersDisabledError):
            client.place_order({}, "jwt", live_mode=False, approved=True)
        with self.assertRaises(RealOrdersDisabledError):
            client.place_order({}, "jwt", live_mode=True, approved=False)

    def test_approved_order_uses_order_endpoint(self):
        transport = FakeTransport([{"status": True, "data": {"orderid": "1"}}])
        client = AngelOneClient("key", transport=transport)
        result = client.place_order({"symbol": "ABC"}, "jwt", live_mode=True, approved=True)
        self.assertEqual(result, {"orderid": "1"})
        self.assertTrue(transport.requests[0]["url"].endswith("/placeOrder"))


if __name__ == "__main__":
    unittest.main()
