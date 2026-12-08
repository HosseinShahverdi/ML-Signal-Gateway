"""Local HTTP server: TradingView webhook + prediction API + health.

POST /webhook      TradingView alert JSON (secret in body, or X-Signature HMAC-SHA256 header)
POST /predict      {"strategy": key, "features": {...}}  ->  {"score", "band", "model"}
GET  /health       {"ok": true, "version": ...}

Requests are handed to the GUI thread (where the Engine lives) and the HTTP thread waits for the answer.
For TradingView to reach it, expose the port publicly (router port-forward, a VPS reverse proxy or a tunnel
such as Cloudflare Tunnel / ngrok) and put that public URL in Settings > Connections.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from ..core.engine import VERSION

MAX_BODY = 64 * 1024


class _Handler(BaseHTTPRequestHandler):
    server_version = "PSB-Gateway/" + VERSION

    def log_message(self, fmt, *args):  # quiet
        pass

    def _send(self, code: int, obj: dict) -> None:
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _token(self) -> str | None:
        h = self.headers.get("Authorization", "")
        return h[7:] if h.startswith("Bearer ") else None

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path in ("/health", ""):
            self._send(200, {"ok": True, "version": VERSION, "service": "PSB ML Signal Gateway"})
        elif path.startswith("/api/"):
            res = self.server.api("GET", path, b"", self._token())  # type: ignore[attr-defined]
            self._send(int(res.get("code", 200)), res)
        else:
            self._send(404, {"error": "not found"})

    def do_PUT(self):
        n = min(int(self.headers.get("Content-Length") or 0), MAX_BODY)
        res = self.server.api("PUT", self.path.split("?")[0].rstrip("/"), self.rfile.read(n), self._token())  # type: ignore
        self._send(int(res.get("code", 200)), res)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            self._send(413, {"error": "body too large"})
            return
        body = self.rfile.read(n)
        path = self.path.split("?")[0].rstrip("/")
        if path.startswith("/api/"):
            res = self.server.api("POST", path, body, self._token())  # type: ignore[attr-defined]
            self._send(int(res.get("code", 200)), res)
            return
        if path not in ("/webhook", "/hook", "/predict"):
            self._send(404, {"error": "not found"})
            return
        res = self.server.call(path, body, self.headers.get("X-Signature"))  # type: ignore[attr-defined]
        self._send(int(res.get("code", 200)), res)


class GatewayServer:
    def __init__(self, port: int, dispatch: Callable[[Callable[[], dict]], dict], engine):
        self.port, self.dispatch, self.engine = port, dispatch, engine
        self.httpd: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.error = ""

    @property
    def running(self) -> bool:
        return self.httpd is not None

    def start(self) -> bool:
        try:
            self.httpd = ThreadingHTTPServer(("0.0.0.0", self.port), _Handler)
        except OSError as e:
            self.error = f"Port {self.port} unavailable: {e.strerror or e}"
            self.httpd = None
            return False
        self.httpd.call = self._call  # type: ignore[attr-defined]
        self.httpd.api = self._api  # type: ignore[attr-defined]
        self.thread = threading.Thread(target=self.httpd.serve_forever, name="gateway-http", daemon=True)
        self.thread.start()
        self.error = ""
        return True

    def stop(self) -> None:
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None

    def _call(self, path: str, body: bytes, sig: str | None) -> dict:
        eng = self.engine
        if path == "/predict":
            def job():
                try:
                    d = json.loads(body)
                    return {"code": 200, **eng.predict(str(d.get("strategy", "")), dict(d.get("features") or {}))}
                except Exception as e:
                    return {"code": 400, "error": str(e)}
        else:
            def job():
                return eng.handle_webhook(body, sig)
        return self.dispatch(job)


    def _api(self, method: str, path: str, body: bytes, token: str | None) -> dict:
        eng = self.engine

        def job():
            from ..core.engine import AuthError
            try:
                d = json.loads(body) if body else {}
                if path == "/api/login" and method == "POST":
                    return {"code": 200, **eng.api_login(str(d.get("username", "")), str(d.get("password", "")))}
                aid = eng.api_account(token)
                if aid is None:
                    return {"code": 401, "error": "sign in again"}
                if path == "/api/me":
                    return {"code": 200, **eng.api_me(aid)}
                if path == "/api/signals":
                    return {"code": 200, "signals": eng.api_signals(aid)}
                if path == "/api/orders" and method == "GET":
                    return {"code": 200, "orders": eng.api_orders(aid)}
                if path == "/api/orders" and method == "POST":
                    eng.api_report_order(aid, d)
                    return {"code": 200}
                if path == "/api/autotrade" and method == "PUT":
                    eng.api_save_autotrade(aid, d)
                    return {"code": 200}
                if path == "/api/password" and method == "PUT":
                    saved = eng.session
                    eng.session = eng._session_for(eng.one("SELECT * FROM accounts WHERE id = ?", (aid,)))
                    try:
                        eng.change_password(str(d.get("new", "")), d.get("old"))
                    finally:
                        eng.session = saved
                    return {"code": 200}
                if path == "/api/logout":
                    eng.x("UPDATE sessions SET revoked_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE token_hash = ?",
                          (__import__("hashlib").sha256(token.encode()).hexdigest(),))
                    return {"code": 200}
                return {"code": 404, "error": "not found"}
            except PermissionError as e:
                return {"code": 403, "error": str(e)}
            except AuthError as e:
                return {"code": 401, "error": str(e)}
            except (ValueError, KeyError, TypeError) as e:
                return {"code": 400, "error": str(e)}
        return self.dispatch(job)


class Dispatcher:
    """Runs callables on the GUI thread; worker threads block until the result is ready."""

    def __init__(self):
        from PySide6.QtCore import QObject, Signal

        class _Bridge(QObject):
            run = Signal(object)

        self._bridge = _Bridge()
        self._bridge.run.connect(self._run)

    @staticmethod
    def _run(item):
        fn, box, done = item
        try:
            box.append(fn())
        except Exception as e:  # noqa: BLE001
            box.append({"code": 500, "error": str(e)})
        done.set()

    def __call__(self, fn: Callable[[], dict], timeout: float = 15) -> dict:
        box: list = []
        done = threading.Event()
        self._bridge.run.emit((fn, box, done))
        if not done.wait(timeout):
            return {"code": 503, "error": "busy"}
        return box[0]


def post_local(port: int, path: str, payload: dict, timeout: float = 10) -> dict:
    """Used by 'Test alert' and the signal simulator: a real HTTP request to our own server.
    Never call it on the GUI thread (the server waits for the GUI thread): use ui.tasks.run_async."""
    from .net import NetError, post
    try:
        return post(f"http://127.0.0.1:{port}{path}", payload, timeout=timeout)
    except NetError as e:
        msg = str(e)
        try:
            return json.loads(msg.split(": ", 1)[1])
        except Exception:
            return {"code": 0, "error": msg}

