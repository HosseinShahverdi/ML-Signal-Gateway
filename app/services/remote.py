"""PC client side: talks to the admin's PSB server (/api/*), keeps a cache, and auto-trades on the
trader's own MT5. The MT5 login and password never leave this PC; only order results are reported."""
from __future__ import annotations

import json
import threading

from PySide6.QtCore import QObject, Signal

from .net import NetError, request


class ApiClientAdapter:
    """RemoteClient-compatible adapter over app/core/api.py for the always-online RemoteEngine."""
    def __init__(self, eng):
        self.eng = eng
        self.api = eng.api

    def me(self): return self.api._call("client_me")
    def signals(self): return self.eng.signals()
    def orders(self): return self.api._call("client_orders")
    def report_order(self, data): return self.api._call("client_report_order", data)
    def save_autotrade(self, data): return self.api._call("client_save_autotrade", data)
    def change_password(self, new, old=None): return self.eng.change_password(new, old)
    def logout(self): return self.eng.logout()


class RemoteClient:
    def __init__(self, base_url: str, token: str | None = None):
        self.base = base_url.rstrip("/")
        if not self.base.startswith("http"):
            self.base = "http://" + self.base
        self.token = token

    def _call(self, method: str, path: str, data: dict | None = None) -> dict:
        h = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            r = request(method, f"{self.base}{path}", data, headers=h, timeout=8)
        except NetError as e:
            msg = str(e)
            if msg.startswith("HTTP"):
                try:
                    body = json.loads(msg.split(": ", 1)[1])
                    raise NetError(body.get("error") or msg) from e
                except (ValueError, IndexError):
                    pass
            raise
        if isinstance(r, dict) and r.get("code", 200) >= 400:
            raise NetError(r.get("error", "error"))
        return r

    def login(self, username: str, password: str) -> dict:
        r = self._call("POST", "/api/login", {"username": username, "password": password})
        self.token = r["token"]
        return r

    def me(self) -> dict:
        return self._call("GET", "/api/me")

    def signals(self) -> list[dict]:
        return self._call("GET", "/api/signals")["signals"]

    def orders(self) -> list[dict]:
        return self._call("GET", "/api/orders")["orders"]

    def save_autotrade(self, data: dict) -> None:
        self._call("PUT", "/api/autotrade", data)

    def report_order(self, data: dict) -> None:
        self._call("POST", "/api/orders", data)

    def change_password(self, new: str, old: str | None) -> None:
        self._call("PUT", "/api/password", {"new": new, "old": old})

    def logout(self) -> None:
        try:
            self._call("POST", "/api/logout")
        except NetError:
            pass


class LocalClient:
    """Same interface for a non-admin who signs in on the admin PC itself (engine calls run on the GUI thread)."""

    def __init__(self, eng):
        self.eng = eng
        self.aid = eng.session.account_id

    def _run(self, fn):
        disp = self.eng.services.get("dispatch")
        if disp is None:
            return fn()
        r = disp(lambda: {"code": 200, "v": fn()})
        if "v" not in r:
            raise NetError(r.get("error", "busy"))
        return r["v"]

    def me(self):
        return self._run(lambda: self.eng.api_me(self.aid))

    def signals(self):
        return self._run(lambda: self.eng.api_signals(self.aid))

    def orders(self):
        return self._run(lambda: self.eng.api_orders(self.aid))

    def save_autotrade(self, data):
        self._run(lambda: self.eng.api_save_autotrade(self.aid, data))

    def report_order(self, data):
        self._run(lambda: self.eng.api_report_order(self.aid, data))

    def change_password(self, new, old):
        self._run(lambda: self.eng.change_password(new, old))

    def logout(self):
        pass


class ClientData(QObject):
    """Polls the server every few seconds; executes eligible signals on the local MT5."""
    updated = Signal()
    error = Signal(str)

    def __init__(self, eng, api, mt5=None):
        super().__init__()
        self.eng, self.api, self.mt5 = eng, api, mt5
        self.me: dict = {}
        self.signals: list[dict] = []
        self.orders: list[dict] = []
        self.last_error = ""
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._done = set(json.loads(eng.setting("client.executed", "[]") or "[]"))
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="client-poll")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def refresh_now(self) -> None:
        threading.Thread(target=self._once, daemon=True).start()

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._once()
            self._stop.wait(3)

    def _once(self) -> None:
        try:
            me, sigs, orders = self.api.me(), self.api.signals(), self.api.orders()
            with self._lock:
                self.me, self.signals, self.orders = me, sigs, orders
            self.last_error = ""
            self._auto_trade()
        except Exception as e:  # noqa: BLE001
            self.last_error = str(e)
            self.error.emit(self.last_error)
        self.updated.emit()

    # -- local MT5 execution --------------------------------------------------------------
    def _auto_trade(self) -> None:
        prof = self.me.get("autotrade") or {}
        if not prof.get("enabled") or prof.get("paused") or self.me.get("restrictions", {}).get("no_autotrade") == "1":
            return
        if "autotrade.mt5_pc" not in self.me.get("permissions", []) or self.me.get("mode") == "HALTED":
            return
        allowed = {s["id"] for s in self.me.get("strategies", []) if s["allowed"]}
        open_n = sum(1 for o in self.orders if o["status"] in ("accepted", "filled"))
        for s in self.signals:
            if s["id"] in self._done or s.get("locked") or s["strategy_id"] not in allowed:
                continue
            if s["market"] != "forex" or s["status"] not in ("waiting_entry", "in_trade") or s["entry"] is None:
                continue
            if s["score"] < int(prof.get("min_score", 60)) or open_n >= int(prof.get("max_open_trades", 3)):
                continue
            self._done.add(s["id"])
            side = "sell" if s["side"] == "sell" else "buy"
            lot = float(self.eng.setting("client.lot", "0.01") or 0.01)
            report = {"signal_id": s["id"], "symbol": s["symbol"], "side": side, "volume": lot, "price": s["entry"]}
            if self.me.get("mode") == "PAPER":
                report.update(status="filled", mode="paper")
            elif self.mt5 and self.mt5.connected():
                ok, ref, err = self.mt5.send_order(s["symbol"], side, lot, s["sl"], s["tp"])
                acc = self.mt5.account() or {}
                report.update(status="accepted" if ok else "rejected", ref=ref, error=err, mode=acc.get("type", "demo"),
                              broker=acc.get("broker"), server=acc.get("server"), login=acc.get("login"),
                              account_type=acc.get("type"))
            else:
                report.update(status="rejected", error="MT5 not connected on this PC", mode="demo")
            open_n += report["status"] != "rejected"
            try:
                self.api.report_order(report)
            except Exception:  # noqa: BLE001
                pass
        # persist executed ids (keep the latest 500)
        disp = self.eng.services.get("dispatch")
        ids = json.dumps(list(self._done)[-500:])
        job = lambda: (self.eng.set_setting("client.executed", ids, log=False), {"code": 200})[1]
        disp(job) if disp else job()
