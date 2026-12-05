"""Price-driven signal status machine (brief section 4, Figure E).

Status is computed only from market prices, centrally, and is the same for everyone.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable


class Status(str, Enum):
    WAITING = "waiting_entry"
    IN_TRADE = "in_trade"
    TP_HIT = "tp_hit"
    SL_HIT = "sl_hit"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

    @property
    def is_open(self) -> bool:
        return self in (Status.WAITING, Status.IN_TRADE)


STATUS_ICON = {
    Status.WAITING: "clock",
    Status.IN_TRADE: "play",
    Status.TP_HIT: "circle-check",
    Status.SL_HIT: "circle-x",
    Status.EXPIRED: "hourglass",
    Status.CANCELLED: "ban",
}

STATUS_COLOR = {
    Status.WAITING: "#8D93AD",
    Status.IN_TRADE: "#5B7CFA",
    Status.TP_HIT: "#2FB344",
    Status.SL_HIT: "#E5484D",
    Status.EXPIRED: "#8D93AD",
    Status.CANCELLED: "#F5A524",
}


class EntryType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


@dataclass
class ExpiryRule:
    max_distance_pct: float | None = 0.15     # percent of entry
    max_distance_atr: float | None = None     # ATR multiples
    max_age_s: int = 120 * 60                 # safety fallback
    # arbitrage
    min_net_edge_pct: float | None = None
    max_life_s: int | None = None

    def max_distance(self, entry: float, atr: float | None) -> float:
        limits = []
        if self.max_distance_pct is not None:
            limits.append(entry * self.max_distance_pct / 100.0)
        if self.max_distance_atr is not None and atr:
            limits.append(self.max_distance_atr * atr)
        return min(limits) if limits else float("inf")


@dataclass
class TrackedSignal:
    id: str
    symbol: str
    side: str                 # buy / sell
    entry: float
    sl: float
    tp: float
    entry_type: EntryType = EntryType.LIMIT
    rule: ExpiryRule = field(default_factory=ExpiryRule)
    atr: float | None = None
    published_at: float = field(default_factory=time.time)
    status: Status = Status.WAITING
    reason: str = ""
    is_arbitrage: bool = False

    @property
    def is_buy(self) -> bool:
        return self.side.lower() == "buy"


StatusListener = Callable[[TrackedSignal, Status, Status, str], None]


def _pct(a: float, b: float) -> float:
    return abs(a - b) / b * 100.0 if b else 0.0


class PriceMonitor:
    """Moves open signals through the status machine on every price tick."""

    def __init__(self, clock: Callable[[], float] = time.time):
        self._signals: dict[str, TrackedSignal] = {}
        self._listeners: list[StatusListener] = []
        self._clock = clock

    # -- registration -----------------------------------------------------
    def subscribe(self, fn: StatusListener) -> None:
        self._listeners.append(fn)

    def register(self, sig: TrackedSignal, live_price: float | None = None) -> TrackedSignal:
        """Market entries: compare live price with entry at publish time."""
        self._signals[sig.id] = sig
        if sig.entry_type == EntryType.MARKET and live_price is not None:
            dist = abs(live_price - sig.entry)
            if dist <= sig.rule.max_distance(sig.entry, sig.atr):
                self._set(sig, Status.IN_TRADE, "market entry within tolerance")
            else:
                self._set(sig, Status.EXPIRED,
                          f"price moved {_pct(live_price, sig.entry):.2f}% away")
        return sig

    def cancel(self, sig_id: str, reason: str = "invalidated by admin") -> None:
        sig = self._signals.get(sig_id)
        if sig and sig.status.is_open:
            self._set(sig, Status.CANCELLED, reason)

    def open_signals(self, symbol: str | None = None) -> list[TrackedSignal]:
        return [s for s in self._signals.values()
                if s.status.is_open and (symbol is None or s.symbol == symbol)]

    def get(self, sig_id: str) -> TrackedSignal | None:
        return self._signals.get(sig_id)

    # -- ticks --------------------------------------------------------------
    def on_price(self, symbol: str, bid: float, ask: float | None = None) -> None:
        ask = bid if ask is None else ask
        now = self._clock()
        for s in self.open_signals(symbol):
            # buys enter/exit at ask/bid conservatively; use mid-agnostic touches
            px_entry = ask if s.is_buy else bid
            px_exit = bid if s.is_buy else ask
            if s.status == Status.WAITING:
                self._check_waiting(s, px_entry, now)
            elif s.status == Status.IN_TRADE:
                self._check_in_trade(s, px_exit)

    def on_candle(self, symbol: str, high: float, low: float) -> None:
        """Candle-only data: if SL and TP both fall in one candle, assume SL first."""
        for s in self.open_signals(symbol):
            if s.status == Status.WAITING:
                if low <= s.entry <= high:
                    self._set(s, Status.IN_TRADE, "price reached entry")
                else:
                    continue
            sl_hit = (low <= s.sl) if s.is_buy else (high >= s.sl)
            tp_hit = (high >= s.tp) if s.is_buy else (low <= s.tp)
            if sl_hit:
                self._set(s, Status.SL_HIT, "stop loss touched")
            elif tp_hit:
                self._set(s, Status.TP_HIT, "take profit touched")

    def on_arbitrage_edge(self, sig_id: str, net_edge_pct: float) -> None:
        s = self._signals.get(sig_id)
        if not s or not s.status.is_open:
            return
        rule = s.rule
        if rule.min_net_edge_pct is not None and net_edge_pct < rule.min_net_edge_pct:
            self._set(s, Status.EXPIRED, f"net edge {net_edge_pct:.2f}% below {rule.min_net_edge_pct}%")
        elif rule.max_life_s is not None and self._clock() - s.published_at > rule.max_life_s:
            self._set(s, Status.EXPIRED, f"max life {rule.max_life_s}s reached")

    def tick_time(self) -> None:
        """Age-based expiry without price events."""
        now = self._clock()
        for s in list(self.open_signals()):
            if s.status == Status.WAITING and now - s.published_at > s.rule.max_age_s:
                self._set(s, Status.EXPIRED, "max age reached")
            elif s.is_arbitrage and s.rule.max_life_s and now - s.published_at > s.rule.max_life_s:
                self._set(s, Status.EXPIRED, f"max life {s.rule.max_life_s}s reached")

    # -- internals ----------------------------------------------------------
    def _touched_entry(self, s: TrackedSignal, px: float) -> bool:
        if s.entry_type == EntryType.STOP:
            return px >= s.entry if s.is_buy else px <= s.entry
        # limit: buy below / sell above
        return px <= s.entry if s.is_buy else px >= s.entry

    def _check_waiting(self, s: TrackedSignal, px: float, now: float) -> None:
        tp_first = px >= s.tp if s.is_buy else px <= s.tp
        sl_first = px <= s.sl if s.is_buy else px >= s.sl
        if tp_first:
            self._set(s, Status.EXPIRED, "take profit touched before entry (move missed)")
            return
        if sl_first:
            self._set(s, Status.EXPIRED, "stop loss touched before entry (setup invalid)")
            return
        if self._touched_entry(s, px):
            self._set(s, Status.IN_TRADE, f"price reached entry {s.entry}")
            return
        if abs(px - s.entry) > s.rule.max_distance(s.entry, s.atr):
            self._set(s, Status.EXPIRED, f"price moved {_pct(px, s.entry):.2f}% away")
            return
        if now - s.published_at > s.rule.max_age_s:
            self._set(s, Status.EXPIRED, "max age reached")

    def _check_in_trade(self, s: TrackedSignal, px: float) -> None:
        if (px <= s.sl) if s.is_buy else (px >= s.sl):
            self._set(s, Status.SL_HIT, "stop loss touched")
        elif (px >= s.tp) if s.is_buy else (px <= s.tp):
            self._set(s, Status.TP_HIT, "take profit touched")

    def _set(self, s: TrackedSignal, new: Status, reason: str) -> None:
        old = s.status
        if old == new:
            return
        s.status, s.reason = new, reason
        for fn in self._listeners:
            fn(s, old, new, reason)


def r_multiple(s: TrackedSignal) -> float | None:
    """Result in R for closed signals."""
    risk = abs(s.entry - s.sl)
    if not risk:
        return None
    if s.status == Status.TP_HIT:
        return round(abs(s.tp - s.entry) / risk, 2)
    if s.status == Status.SL_HIT:
        return -1.0
    return None
