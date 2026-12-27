import html
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from strategy_bot.angel_one import AngelOneError
from strategy_bot.session import SessionManager


class Dashboard:
    LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

    def __init__(
        self,
        session_manager: SessionManager,
        status_provider=None,
        host: str = "127.0.0.1",
        port: int = 8765,
    ):
        if host not in self.LOOPBACK_HOSTS:
            raise ValueError("dashboard must bind to loopback")
        self.session_manager = session_manager
        self.status_provider = status_provider or (lambda: [])
        self.server = ThreadingHTTPServer((host, port), self._make_handler())
        self.server.daemon_threads = True
        self._thread: threading.Thread | None = None

    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self._thread.start()
        return self

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    @property
    def url(self) -> str:
        host, port = self.server.server_address[:2]
        if host == "::1":
            return f"http://[::1]:{port}"
        return f"http://{host}:{port}"

    def status(self) -> dict:
        return {
            "session": self.session_manager.status(),
            "candidates": self.status_provider(),
        }

    def render(self) -> str:
        status = html.escape(json.dumps(self.status(), indent=2, default=str))
        return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Strategy-bot</title></head>
<body>
<h1>Strategy-bot</h1>
<form id="login" method="post" action="/login-resync">
<label>Angel One PIN <input type="password" name="pin" required autocomplete="off"></label>
<label>TOTP <input type="password" name="totp" required autocomplete="off"></label>
<button type="submit" style="display:inline-block;padding:10px 16px;background:#1769aa;color:white">Login &amp; Resync</button>
</form>
<pre>{status}</pre>
</body>
</html>"""

    def _make_handler(self):
        dashboard = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                parsed = urlparse(self.path)
                if parsed.path in {"/", "/login-resync"}:
                    dashboard._send_html(self, dashboard.render())
                elif parsed.path == "/status":
                    dashboard._send_json(self, dashboard.status())
                else:
                    dashboard._send_json(self, {"error": "not found"}, status=404)

            def do_POST(self):
                parsed = urlparse(self.path)
                if parsed.path != "/login-resync":
                    dashboard._send_json(self, {"error": "not found"}, status=404)
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    dashboard._send_json(self, {"error": "invalid request"}, status=400)
                    return
                if length <= 0 or length > 4096:
                    dashboard._send_json(self, {"error": "invalid request"}, status=400)
                    return
                form = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
                pin = form.get("pin", [""])[0]
                totp = form.get("totp", [""])[0]
                try:
                    dashboard.session_manager.login_by_password(pin, totp)
                except AngelOneError as error:
                    dashboard._send_json(
                        self,
                        {"error": str(error), "logged_out": error.logged_out},
                        status=401,
                    )
                except ValueError as error:
                    dashboard._send_json(self, {"error": str(error)}, status=400)
                else:
                    dashboard._redirect(self, "/?resynced=1")

            def log_message(self, format, *args):
                return

        return Handler

    @staticmethod
    def _send_json(handler: BaseHTTPRequestHandler, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    @staticmethod
    def _send_html(handler: BaseHTTPRequestHandler, body: str) -> None:
        encoded = body.encode("utf-8")
        handler.send_response(200)
        handler.send_header("Content-Type", "text/html; charset=utf-8")
        handler.send_header("Content-Length", str(len(encoded)))
        handler.end_headers()
        handler.wfile.write(encoded)

    @staticmethod
    def _redirect(handler: BaseHTTPRequestHandler, location: str) -> None:
        handler.send_response(302)
        handler.send_header("Location", location)
        handler.send_header("Content-Length", "0")
        handler.end_headers()
