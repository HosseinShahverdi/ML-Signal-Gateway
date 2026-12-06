"""MetaTrader 5 connector (Windows). Uses the official `MetaTrader5` Python package and a
locally installed, logged-in MT5 terminal. The MT5 password is stored encrypted and never leaves this PC."""
from __future__ import annotations

from typing import Optional


class MT5:
    def __init__(self, engine):
        self.eng = engine
        self._mt5 = None
        self.last_error = ""

    @staticmethod
    def available() -> bool:
        try:
            import MetaTrader5  # noqa: F401
            return True
        except ImportError:
            return False

    def connect(self) -> tuple[bool, str]:
        try:
            import MetaTrader5 as mt5  # type: ignore
        except ImportError:
            return False, "MetaTrader5 package not installed (pip install MetaTrader5) - Windows only"
        kw = {}
        path = self.eng.setting("mt5.path")
        login, server, pwd = self.eng.setting("mt5.login"), self.eng.setting("mt5.server"), self.eng.secret("mt5.password")
        if path:
            kw["path"] = path
        if login and pwd and server:
            kw.update(login=int(login), password=pwd, server=server)
        if not mt5.initialize(**kw):
            self.last_error = str(mt5.last_error())
            return False, f"MT5 initialize failed: {self.last_error}"
        self._mt5 = mt5
        info = mt5.account_info()
        if info is None:
            return False, "MT5 started but no account is logged in"
        kind = "demo" if info.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO else "real"
        return True, f"{info.company} / {info.server} / {str(info.login)[:4]}*** ({kind}) balance {info.balance:.2f}"

    def connected(self) -> bool:
        return self._mt5 is not None and self._mt5.terminal_info() is not None

    def account(self) -> Optional[dict]:
        if not self.connected():
            return None
        i = self._mt5.account_info()
        return None if i is None else {"broker": i.company, "server": i.server, "login": f"{str(i.login)[:4]}***",
                                       "type": "demo" if i.trade_mode == self._mt5.ACCOUNT_TRADE_MODE_DEMO else "real",
                                       "balance": i.balance, "currency": i.currency}

    def tick(self, symbol: str) -> Optional[tuple[float, float]]:
        if not self.connected():
            return None
        self._mt5.symbol_select(symbol, True)
        t = self._mt5.symbol_info_tick(symbol)
        return (t.bid, t.ask) if t else None

    def send_order(self, symbol: str, side: str, volume: float, sl: float, tp: float) -> tuple[bool, str | None, str | None]:
        mt5 = self._mt5
        if not self.connected():
            return False, None, "MT5 not connected"
        mt5.symbol_select(symbol, True)
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            return False, None, f"no price for {symbol}"
        req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": symbol, "volume": volume,
               "type": mt5.ORDER_TYPE_BUY if side == "buy" else mt5.ORDER_TYPE_SELL,
               "price": tick.ask if side == "buy" else tick.bid, "sl": sl, "tp": tp, "deviation": 20,
               "magic": 20260, "comment": "PSB gateway", "type_time": mt5.ORDER_TIME_GTC,
               "type_filling": mt5.ORDER_FILLING_IOC}
        r = mt5.order_send(req)
        if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
            return False, None, f"retcode {getattr(r, 'retcode', '?')} {getattr(r, 'comment', mt5.last_error())}"
        return True, str(r.order), None

    def shutdown(self) -> None:
        if self._mt5:
            self._mt5.shutdown()
            self._mt5 = None
