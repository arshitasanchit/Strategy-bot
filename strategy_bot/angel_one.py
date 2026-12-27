import ipaddress
import json
import os
import socket
import urllib.error
import urllib.request
import uuid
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


@dataclass(frozen=True)
class ClientIdentity:
    local_ip: str
    public_ip: str
    mac_address: str

    def to_headers(self) -> dict:
        return {
            "X-ClientLocalIP": self.local_ip,
            "X-ClientPublicIP": self.public_ip,
            "X-MACAddress": self.mac_address,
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


def detect_client_identity(timeout: float = 5) -> ClientIdentity:
    return ClientIdentity(
        local_ip=os.getenv("ANGEL_ONE_CLIENT_LOCAL_IP") or _detect_local_ip(),
        public_ip=os.getenv("ANGEL_ONE_CLIENT_PUBLIC_IP") or _detect_public_ip(timeout),
        mac_address=os.getenv("ANGEL_ONE_CLIENT_MAC_ADDRESS") or _detect_mac_address(),
    )


def _detect_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
            connection.connect(("apiconnect.angelone.in", 443))
            return _ipv4(connection.getsockname()[0])
    except OSError:
        return "127.0.0.1"


def _detect_public_ip(timeout: float) -> str:
    request = urllib.request.Request("https://api.ipify.org", headers={"Accept": "text/plain"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return _ipv4(response.read().decode("utf-8").strip())
    except (OSError, ValueError, urllib.error.URLError) as error:
        raise AngelOneError(
            "CLIENT_IDENTITY_ERROR",
            "could not detect public IPv4; set ANGEL_ONE_CLIENT_PUBLIC_IP",
        ) from error


def _detect_mac_address() -> str:
    node = uuid.getnode()
    return ":".join(f"{(node >> shift) & 0xFF:02x}" for shift in range(40, -1, -8))


def _ipv4(value: str) -> str:
    address = ipaddress.ip_address(value)
    if address.version != 4:
        raise ValueError("IPv4 address required")
    return str(address)


class AngelOneClient:
    def __init__(
        self,
        api_key: str,
        client_code: str = "",
        refresh_token: str = "",
        base_url: str = "https://apiconnect.angelone.in",
        transport=None,
        timeout: float = 10,
        identity: ClientIdentity | None = None,
    ):
        self.api_key = api_key
        self.client_code = client_code
        self.refresh_token = refresh_token
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.identity = identity
        self._transport = transport or self._http_transport

    def login_by_password(
        self,
        pin: str,
        totp: str,
        identity: ClientIdentity | None = None,
        state: str = "strategy-bot",
    ) -> AngelOneSession:
        if not self.client_code:
            raise AngelOneError("AUTH_REQUIRED", "client code is required")
        if not pin or not totp:
            raise AngelOneError("AUTH_REQUIRED", "PIN and TOTP are required")
        identity = identity or self.identity or detect_client_identity()
        self.identity = identity
        data = self._request(
            "/rest/auth/angelbroking/user/v1/loginByPassword",
            {
                "clientcode": self.client_code,
                "password": pin,
                "totp": totp,
                "state": state,
            },
            identity=identity,
        )
        return self._session_from_data(data)

    def authenticate(self) -> AngelOneSession:
        if not self.refresh_token:
            raise AngelOneError("AUTH_REQUIRED", "refresh token is required")
        data = self._request(
            "/rest/auth/angelbroking/jwt/v1/generateTokens",
            {"refreshToken": self.refresh_token},
        )
        session = self._session_from_data(data, fallback_refresh=self.refresh_token)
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

    def _request(
        self,
        path: str,
        payload: dict | None,
        token: str = "",
        method: str = "POST",
        identity: ClientIdentity | None = None,
    ) -> dict:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-UserType": "USER",
            "X-SourceID": "WEB",
            "X-PrivateKey": self.api_key,
        }
        identity = identity or self.identity
        if identity is not None:
            headers.update(identity.to_headers())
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

    def _session_from_data(self, data: dict, fallback_refresh: str = "") -> AngelOneSession:
        try:
            return AngelOneSession(
                jwt_token=data["jwtToken"],
                refresh_token=data.get("refreshToken", fallback_refresh),
                feed_token=data.get("feedToken", ""),
            )
        except KeyError as error:
            raise AngelOneError("AUTH_RESPONSE", "token response is incomplete") from error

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
