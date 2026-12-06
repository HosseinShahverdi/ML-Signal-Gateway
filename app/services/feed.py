"""Live price feed for the status machine.

Sources (Settings > Connections > Price feed):
  auto    crypto symbols from Binance public prices (no key needed), Forex from MT5 when connected
  binance only Binance
  mt5     only MT5
  demo    random walk around the entry (testing only, shown as DEMO FEED in the top bar)
"""
from __future__ import annotations

import json
import random
import threading
import time
import urllib.parse

from PySide6.QtCore import QObject, Signal

from .net import NetError, get

BINANCE = "https://api.binance.com/api/v3/ticker/bookTicker"


def to_binance(symbol: str) -> str | None:
    s = symbol.upper().replace("/", "").replace("-", "").replace(".P", "")
    if s.endswith(("USDT", "USDC", "BTC", "ETH", "BUSD", "FDUSD")) and len(s) > 4:
        return s
    return None


class PriceFeed(QObject):
    price = Signal(str, float, float)     # symbol, bid, ask
    status = Signal(str)

    def __init__(self, engine, mt5=None):
        super().__init__()
        self.eng, self.mt5 = engine, mt5
        self._symbols: list[str] = []
        self._last: dict[str, float] = {}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.source_state = "idle"
        self.price.connect(self._deliver)

    def last_price(self, symbol: str) -> float | None:
        return self._last.get(symbol)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="price-feed", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def set_symbols(self, symbols: list[str]) -> None:
        self._symbols = list(symbols)

    def _deliver(self, symbol: str, bid: float, ask: float) -> None:  # GUI thread
        self.eng.on_price(symbol, bid, ask)

    def _loop(self) -> None:
        while not self._stop.is_set():
            source = self.eng.setting("feed.source", "auto")
            interval = max(1.0, float(self.eng.setting("feed.interval_s", "2") or 2))
            syms = list(self._symbols)
            states = []
            if syms:
                if source == "demo":
                    self._demo(syms)
                    states.append("DEMO FEED")
                else:
                    crypto = [s for s in syms if to_binance(s)]
                    fx = [s for s in syms if not to_binance(s)]
                    if crypto and source in ("auto", "binance"):
                        states.append(self._binance(crypto))
                    if fx and source in ("auto", "mt5"):
                        states.append(self._mt5(fx))
            st = ", ".join(s for s in states if s) or ("no open signals" if not syms else "no source for symbols")
            if st != self.source_state:
                self.source_state = st
                self.status.emit(st)
            self._stop.wait(interval)

    def _binance(self, syms: list[str]) -> str:
        mapping = {to_binance(s): s for s in syms}
        try:
            q = urllib.parse.quote(json.dumps(sorted(mapping)).replace(" ", ""))
            data = get(f"{BINANCE}?symbols={q}", timeout=6)
        except NetError as e:
            return f"Binance error: {str(e)[:60]}"
        for d in data if isinstance(data, list) else []:
            s = mapping.get(d.get("symbol"))
            if s:
                bid, ask = float(d["bidPrice"]), float(d["askPrice"])
                self._last[s] = bid
                self.price.emit(s, bid, ask)
        return "Binance live"

    def _mt5(self, syms: list[str]) -> str:
        if not self.mt5 or not self.mt5.connected():
            return "MT5 not connected"
        for s in syms:
            t = self.mt5.tick(s)
            if t:
                self._last[s] = t[0]
                self.price.emit(s, t[0], t[1])
        return "MT5 live"

    def _demo(self, syms: list[str]) -> None:
        for s in syms:
            sig = next((x for x in self.eng.monitor.open_signals(s)), None)
            if not sig:
                continue
            cur = self._last.get(s, sig.entry * (1 + random.uniform(-0.0005, 0.0005)))
            step = abs(sig.tp - sig.entry) * random.uniform(-0.08, 0.09) * (1 if sig.is_buy else -1)
            cur = round(cur + step, 6)
            self._last[s] = cur
            self.price.emit(s, cur, cur)
        time.sleep(0)
