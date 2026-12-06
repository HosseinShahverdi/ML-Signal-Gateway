from __future__ import annotations

import datetime as dt

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...core import tokens as T
from ...core.engine import Engine
from ...core.i18n import fmt_date, num, tr
from ...core.status import Status

STYLE_LABEL = {"scalping": "Scalping", "short_term": "Short-term", "swing": "Swing", "long_term": "Long-term",
               "arbitrage": "Arbitrage", None: "-"}
STYLE_ICON = {"scalping": "zap", "short_term": "gauge", "swing": "activity", "long_term": "calendar",
              "arbitrage": "arrow-left-right", None: "circle-dot"}
MARKET_LABEL = {"forex": "Forex", "crypto": "Crypto"}


def local_time(iso: str | None, with_date: bool = False) -> str:
    if not iso:
        return "-"
    try:
        t = dt.datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone()
    except ValueError:
        return num(iso)
    today = dt.date.today()
    if with_date or t.date() != today:
        return f"{fmt_date(t.date())} {num(t.strftime('%H:%M'))}"
    return num(t.strftime("%H:%M:%S"))


_REASONS = [
    (r"price reached entry (.+)", "Price reached entry {0}", "قیمت به ورود {0} رسید"),
    (r"price moved (.+)% away", "Expired: price moved {0}% away", "منقضی: قیمت ٪{0} دور شد"),
    (r"max life (\d+)s reached", "Expired: max life {0}s", "منقضی: عمر {0} ثانیه تمام شد"),
    (r"net edge (.+)% below (.+)%", "Expired: net edge {0}% below {1}%", "منقضی: سود خالص ٪{0} کمتر از ٪{1}"),
]


def tr_reason(text: str | None) -> str:
    """Status reasons come from the price monitor with numbers inside; translate them by pattern."""
    import re
    from ...core.i18n import is_rtl, language, ltr
    if not text:
        return ""
    for pat, en, fa in _REASONS:
        m = re.fullmatch(pat, text.strip(), re.I)
        if m:
            args = [ltr(g) for g in m.groups()]
            return (fa if language() == "fa" else en).format(*args)
    t = text[:1].upper() + text[1:]
    return tr(t)


def status_of(value: str) -> Status:
    try:
        return Status(value)
    except ValueError:
        return Status.WAITING


class Screen(QWidget):
    topics: tuple[str, ...] = ()

    def __init__(self, eng: Engine, win):
        super().__init__()
        self.e, self.win = eng, win
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(T.GAP + 2, T.GAP + 2, T.GAP + 2, T.GAP + 2)
        self.root.setSpacing(T.GAP)
        self.build()
        if self.topics:
            eng.subscribe(self._on_topic)

    def build(self) -> None:  # pragma: no cover
        pass

    def _on_topic(self, topic: str) -> None:
        if topic in self.topics and self.isVisible():
            self.refresh(topic)

    def refresh(self, topic: str) -> None:
        pass

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh("show")

    def toast(self, text: str, error: bool = False) -> None:
        self.win.toast(text, error=error)

    def guard(self, fn, *args, ok: str | None = None):
        """Run an engine action; show errors as a toast instead of crashing."""
        try:
            r = fn(*args)
        except Exception as ex:  # noqa: BLE001
            self.toast(tr(str(ex)) if str(ex) else type(ex).__name__, error=True)
            return None
        if ok:
            self.toast(ok)
        return r if r is not None else True
