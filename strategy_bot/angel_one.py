import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field


@dataclass(frozen=True)
class AngelOneSession:
    jwt_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    feed_token: str = field(repr=False)

    def to_dict(self) -> dict:
        return {
            "jwt_token": self.jwt_token,
            "refresh_token": self.refresh_token,
            "feed_token": self.feed_token,
        }


class AngelOneError(RuntimeError):
    LOGOUT_CODES = {"AG8001", "AG8002", "AG8003", "AB1010", "AB1011", "AB8050", "AB8051"}

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}" if code else message)
        self.code = code
        self.message = message

    @property
    def logged_out(self) -> bool:
        return self.code in self.LOGOUT_CODES


class RealOrdersDisabledError(PermissionError):
    pass


class AngelOneClient:
    def __init__(
        self,
        api_key: str,
        client_code: str = "",
        refresh_token: str = "",
        base_url: str = "https://apiconnect.angelone.in",
        transport=None,
        timeout: float = 10,
    ):
        self.api_key = api_key
        self.client_code = client_code
        self.refresh_token = refresh_token
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._transport = transport or self._http_transport

    def authenticate(self) -> AngelOneSession:
        if not self.refresh_token:
            raise AngelOneError("AUTH_REQUIRED", "refresh token is required")
        data = self._request(
            "/rest/auth/angelbroking/jwt/v1/generateTokens",
            {"refreshToken": self.refresh_token},
        )
        try:
            session = AngelOneSession(
                jwt_token=data["jwtToken"],
                refresh_token=data.get("refreshToken", self.refresh_token),
                feed_token=data.get("feedToken", ""),
            )
        except KeyError as error:
            raise AngelOneError("AUTH_RESPONSE", "token response is incomplete") from error
        self.refresh_token = session.refresh_token
        return session

    def get_profile(self, jwt_token: str) -> dict:
        return self._request(
            "/rest/secure/angelbroking/user/v1/getProfile",
            None,
            token=jwt_token,
            method="GET",
        )

    def place_order(self, order: dict, jwt_token: str, live_mode: bool, approved: bool) -> dict:
        if not live_mode or not approved:
            raise RealOrdersDisabledError("real orders require explicit live mode and approval")
        return self._request(
            "/rest/secure/angelbroking/order/v1/placeOrder",
            order,
            token=jwt_token,
        )

    def _request(self, path: str, payload: dict | None, token: str = "", method: str = "POST") -> dict:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-UserType": "USER",
            "X-SourceID": "WEB",
            "X-PrivateKey": self.api_key,
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        response = self._transport(self.base_url + path, payload, headers, method, self.timeout)
        if not isinstance(response, dict):
            raise AngelOneError("INVALID_RESPONSE", "broker response is not an object")
        if not response.get("status", False):
            code = str(response.get("errorcode", ""))
            message = str(response.get("message", "request failed"))
            raise AngelOneError(code, message)
        return response.get("data", {})

    def _http_transport(self, url: str, payload: dict | None, headers: dict, method: str, timeout: float) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            try:
                return json.loads(body)
            except json.JSONDecodeError:
                return {
                    "status": False,
                    "errorcode": f"HTTP_{error.code}",
                    "message": f"HTTP {error.code}",
                }
        except urllib.error.URLError as error:
            raise AngelOneError("NETWORK_ERROR", str(error.reason)) from error
