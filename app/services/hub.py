"""Starts and wires all background services for a signed-in admin."""
from __future__ import annotations

import threading

from PySide6.QtCore import QObject, QTimer, Signal

from ..core.engine import VERSION, Engine
from .exchanges import ExchangeService
from .feed import PriceFeed
from .mt5 import MT5
from .payments import PaymentWatcher
from .server import Dispatcher, GatewayServer
from .telegram import Telegram
from .updater import Updater


class Services(QObject):
    status = Signal(str, str)     # name, text

    def __init__(self, eng: Engine, admin: bool = True):
        super().__init__()
        self.eng = eng
        self.dispatch = Dispatcher()
        eng.services["dispatch"] = self.dispatch
        self.mt5 = MT5(eng)
        self.telegram = Telegram(eng)
        self.exchanges = ExchangeService(eng)
        self.payments = PaymentWatcher(eng)
        self.updater = Updater(eng, VERSION)
        self.feed = PriceFeed(eng, self.mt5)
        self.server = GatewayServer(int(eng.setting("server.port", "8765")), self.dispatch, eng)
        eng.services.update(mt5=self.mt5, telegram=self.telegram, exchanges=self.exchanges, feed=self.feed,
                            payments=self.payments, updater=self.updater, server=self.server)
        self.state: dict[str, str] = {}
        self.feed.status.connect(lambda s: self._set("feed", s))
        self.admin = admin
        self.client = None          # ClientData for PC traders
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._pay_timer = QTimer(self)
        self._pay_timer.timeout.connect(self.check_payments)

    def _set(self, name: str, text: str) -> None:
        self.state[name] = text
        self.status.emit(name, text)

    def start(self) -> None:
        if self.admin and self.eng.flag("server.enabled"):
            self.restart_server()
        if self.eng.setting("mt5.login") or self.eng.setting("mt5.path"):
            ok, msg = self.mt5.connect()
            self._set("mt5", msg)
        else:
            self._set("mt5", "not configured")
        if self.admin:
            self.feed.start()
        if self.client:
            self.client.start()
        self._timer.start(1000)
        if self.admin:
            self.telegram.start_paybot()
            self._pay_timer.start(60_000)
        if not self.admin:
            return
        self._set("telegram", "on" if self.eng.flag("telegram.enabled") and self.eng.secret("telegram.token") else "off")

    def stop(self) -> None:
        if self.client:
            self.client.stop()
        self.feed.stop()
        self.server.stop()
        self.telegram.stop_paybot()
        self._timer.stop()
        self._pay_timer.stop()

    def restart_server(self) -> None:
        self.server.stop()
        self.server.port = int(self.eng.setting("server.port", "8765"))
        ok = self.server.start()
        self._set("server", f"listening on :{self.server.port}" if ok else self.server.error)

    def _tick(self) -> None:
        self.feed.set_symbols(self.eng.open_symbols())
        self.eng.monitor.tick_time()

    def check_payments(self, done=None) -> None:
        """Fetch on a worker thread, match on the GUI thread."""
        def work():
            data = self.payments.fetch_all()
            res = self.dispatch(lambda: {"code": 200, "msg": self.payments.check(data)})
            self._set("payments", res.get("msg", ""))
            if done:
                done(res.get("msg", ""))
        threading.Thread(target=work, daemon=True).start()
