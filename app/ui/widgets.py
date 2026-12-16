"""Compact, reusable widgets built on the design tokens."""
from __future__ import annotations

from typing import Callable, Iterable, Sequence

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLayout, QPushButton, QScrollArea,
                               QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..core import icons, tokens as T
from ..core.i18n import is_rtl, ltr, num, tr
from ..core.scoring import band_for, score_color
from ..core.status import STATUS_COLOR, STATUS_ICON, Status

_PAL = {"p": T.DARK}


def set_palette(p: T.Palette) -> None:
    _PAL["p"] = p


def pal() -> T.Palette:
    return _PAL["p"]


# -- layout helpers --------------------------------------------------------------
def hbox(*items, spacing: int = T.GAP, margins=(0, 0, 0, 0)) -> QHBoxLayout:
    lay = QHBoxLayout()
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    for it in items:
        _add(lay, it)
    return lay


def vbox(*items, spacing: int = T.GAP, margins=(0, 0, 0, 0)) -> QVBoxLayout:
    lay = QVBoxLayout()
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    for it in items:
        _add(lay, it)
    return lay


def _add(lay, it) -> None:
    if it is None:
        return
    if it == "stretch":
        lay.addStretch(1)
    elif isinstance(it, int):
        lay.addSpacing(it)
    elif isinstance(it, QLayout):
        lay.addLayout(it)
    else:
        lay.addWidget(it)


def wrap(layout: QLayout) -> QWidget:
    w = QWidget()
    w.setLayout(layout)
    return w


def label(text: str, obj: str = "", wrap_: bool = False, color: str | None = None,
          bold: bool = False, size: float | None = None) -> QLabel:
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    lb.setWordWrap(wrap_)
    css = []
    if color:
        css.append(f"color:{color};")
    if bold:
        css.append("font-weight:700;")
    if size:
        css.append(f"font-size:{size}px;")
    if css:
        lb.setStyleSheet("".join(css))
    return lb


def muted(text: str, wrap_: bool = True) -> QLabel:
    return label(text, "Muted", wrap_)


def hairline() -> QFrame:
    f = QFrame()
    f.setObjectName("Hairline")
    f.setFixedHeight(1)
    return f


def icon_label(name: str, color: str | None = None, size: int = T.ICON) -> QLabel:
    lb = QLabel()
    lb.setPixmap(icons.pixmap(name, color or pal().muted, size))
    lb.setFixedSize(size + 2, size + 2)
    lb.setAlignment(Qt.AlignCenter)
    return lb


def button(text: str, icon_name: str | None = None, kind: str = "", on_click: Callable | None = None,
           tip: str = "") -> QPushButton:
    b = QPushButton(text)
    if kind:
        b.setObjectName(kind)
    if icon_name:
        color = {"Primary": pal().accent_text, "Danger": T.DANGER, "DangerSolid": "#FFFFFF"}.get(kind, pal().text)
        b.setIcon(icons.icon(icon_name, color))
        b.setIconSize(QSize(T.ICON, T.ICON))
    if on_click:
        b.clicked.connect(on_click)
    if tip:
        b.setToolTip(tip)
    b.setCursor(Qt.PointingHandCursor)
    return b


def checkbox(text: str, checked: bool = False, on_change: Callable[[bool], None] | None = None) -> QCheckBox:
    cb = QCheckBox(text)
    cb.setChecked(checked)
    if on_change:
        cb.toggled.connect(on_change)
    return cb


# -- card ------------------------------------------------------------------------
class Card(QFrame):
    def __init__(self, title: str = "", icon_name: str | None = None, right: QWidget | QLayout | None = None,
                 subtitle: str = "", pad: int = T.CARD_PAD):
        super().__init__()
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(pad, pad, pad, pad)
        self.body.setSpacing(T.GAP)
        if title:
            head = QHBoxLayout()
            head.setSpacing(6)
            if icon_name:
                head.addWidget(icon_label(icon_name, pal().text))
            head.addWidget(label(title, "Title"))
            if subtitle:
                head.addWidget(label(subtitle, "Muted"))
            head.addStretch(1)
            if right is not None:
                _add(head, right)
            self.body.addLayout(head)

    def add(self, *items) -> "Card":
        for it in items:
            _add(self.body, it)
        return self


def scroll(widget: QWidget) -> QScrollArea:
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setFrameShape(QFrame.NoFrame)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setWidget(widget)
    return sa


# -- chips, badges ---------------------------------------------------------------
class ScoreChip(QWidget):
    """Score chip (22 x 12 units in lists) filled with the score color."""

    def __init__(self, score: int, w: int = 26, h: int = 16):
        super().__init__()
        self.score = score
        self.setFixedSize(w, h)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            c = QColor(score_color(self.score))
            p.setBrush(c)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 4, 4)
            p.setPen(QColor("#FFFFFF") if self.score < 70 or self.score > 85 else QColor("#10131F"))
            f = QFont(self.font())
            f.setPixelSize(10)
            f.setBold(True)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignCenter, num(self.score))
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

class ScoreRing(QWidget):
    """Score ring (44 px in detail) with arc proportional to the score."""

    def __init__(self, score: int, size: int = T.RING_DETAIL, stroke: float = 4):
        super().__init__()
        self.score, self.stroke = score, stroke
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            r = QRectF(self.stroke, self.stroke, self.width() - 2 * self.stroke, self.height() - 2 * self.stroke)
            p.setPen(QPen(QColor(pal().border), self.stroke))
            p.drawEllipse(r)
            pen = QPen(QColor(score_color(self.score)), self.stroke)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawArc(r, 90 * 16, int(-360 * 16 * self.score / 100))
            f = QFont(self.font())
            f.setPixelSize(int(self.height() * 0.34))
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor(pal().text))
            p.drawText(self.rect(), Qt.AlignCenter, num(self.score))
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

class Badge(QLabel):
    COLORS = {
        "ACTIVE": T.SUCCESS, "PAID": T.SUCCESS, "PUBLISHED": T.SUCCESS, "Ready": T.SUCCESS,
        "AVAILABLE": T.SUCCESS, "NEW": T.INFO, "CONFIRMING": T.INFO, "SHADOW": T.INFO,
        "In dev": T.WARNING, "PENDING": T.WARNING, "AWAITING": T.WARNING, "DRAFT": T.WARNING,
        "REVIEW": T.WARNING, "UNDERPAID": T.WARNING, "SUSPENDED": T.WARNING, "NOTICE": T.WARNING,
        "BANNED": T.DANGER, "REVOKED": T.DANGER, "ALERT": T.DANGER, "SOLD OUT": T.DANGER,
        "EXPIRED": T.GREY, "USED": T.GREY, "ARCHIVED": T.GREY, "HIDDEN": T.GREY, "CANCELLED": T.GREY,
        "NEWS": T.INFO,
    }

    def __init__(self, text: str, color: str | None = None):
        super().__init__(tr(text))
        c = color or self.COLORS.get(text, pal().muted)
        self.setStyleSheet(f"color:{c}; border:1px solid {c}; border-radius:4px; padding:0 5px;"
                           f"font-size:9.5px; font-weight:700; background:transparent;")
        self.setFixedHeight(16)
        f = QFont(self.font())
        f.setPixelSize(10)
        f.setBold(True)
        from PySide6.QtGui import QFontMetrics
        self.setMinimumWidth(QFontMetrics(f).horizontalAdvance(self.text()) + 16)
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)


STATUS_TEXT = {Status.WAITING: "Waiting", Status.IN_TRADE: "In trade", Status.TP_HIT: "TP hit",
               Status.SL_HIT: "SL hit", Status.EXPIRED: "Expired", Status.CANCELLED: "Cancelled"}


class StatusChip(QWidget):
    def __init__(self, status: Status, show_text: bool = True):
        super().__init__()
        lay = hbox(spacing=4)
        c = STATUS_COLOR[status]
        lay.addWidget(icon_label(STATUS_ICON[status], c, 12))
        if show_text:
            lb = label(tr(STATUS_TEXT[status]), color=c, size=11)
            f = QFont(lb.font())
            f.setPixelSize(11)
            from PySide6.QtGui import QFontMetrics
            lay.addWidget(lb)
            self.setMinimumWidth(max(70, QFontMetrics(f).horizontalAdvance(lb.text()) + 26))
        lay.addStretch(1)
        self.setLayout(lay)


class Toggle(QCheckBox):
    """Small switch."""

    def __init__(self, checked: bool = False, on_change: Callable[[bool], None] | None = None):
        super().__init__()
        self.setChecked(checked)
        self.setFixedSize(28, 16)
        self.setCursor(Qt.PointingHandCursor)
        if on_change:
            self.toggled.connect(on_change)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            on = self.isChecked()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(pal().accent if on else pal().border))
            p.drawRoundedRect(QRectF(0, 0, 28, 16), 8, 8)
            p.setBrush(QColor("#FFFFFF"))
            rtl = self.layoutDirection() == Qt.RightToLeft
            x = (14 if on else 2) if not rtl else (2 if on else 14)
            p.drawEllipse(QRectF(x, 2, 12, 12))
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

    def hitButton(self, pos):
        return self.rect().contains(pos)


def toggle_row(text: str, checked: bool, on_change: Callable[[bool], None] | None = None,
               icon_name: str | None = None) -> QWidget:
    w = QWidget()
    lay = hbox(spacing=6)
    if icon_name:
        lay.addWidget(icon_label(icon_name))
    lay.addWidget(label(text))
    lay.addStretch(1)
    lay.addWidget(Toggle(checked, on_change))
    w.setLayout(lay)
    w.setFixedHeight(T.ROW_H - 4)
    return w


class Segmented(QWidget):
    changed = Signal(str)

    def __init__(self, options: Sequence[str], current: str | None = None, labels: Sequence[str] | None = None):
        super().__init__()
        lay = hbox(spacing=0)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, QPushButton] = {}
        labels = labels or [tr(o) for o in options]
        for i, (o, lb) in enumerate(zip(options, labels)):
            b = QPushButton(lb)
            b.setObjectName("Seg")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            first, last = i == 0, i == len(options) - 1
            rad = T.RADIUS
            start, end = ("right", "left") if is_rtl() else ("left", "right")
            b.setStyleSheet(
                f"QPushButton#Seg{{border-top-{start}-radius:{rad if first else 0}px;"
                f"border-bottom-{start}-radius:{rad if first else 0}px;"
                f"border-top-{end}-radius:{rad if last else 0}px;"
                f"border-bottom-{end}-radius:{rad if last else 0}px;}}")
            b.setChecked(o == (current or options[0]))
            b.clicked.connect(lambda _=False, o=o: self.changed.emit(o))
            self.group.addButton(b)
            self.buttons[o] = b
            lay.addWidget(b)
        lay.addStretch(1)
        self.setLayout(lay)

    def value(self) -> str:
        for k, b in self.buttons.items():
            if b.isChecked():
                return k
        return ""


class ChipBar(QWidget):
    changed = Signal(str)

    def __init__(self, options: Sequence[str], current: str | None = None, multi: bool = False,
                 checked: Iterable[str] = ()):
        super().__init__()
        lay = hbox(spacing=4)
        self.group = QButtonGroup(self)
        self.group.setExclusive(not multi)
        self.buttons: dict[str, QPushButton] = {}
        checked = set(checked)
        for o in options:
            b = QPushButton(tr(o))
            b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setChecked(o == current or o in checked)
            b.clicked.connect(lambda _=False, o=o: self.changed.emit(o))
            self.group.addButton(b)
            self.buttons[o] = b
            lay.addWidget(b)
        lay.addStretch(1)
        self.setLayout(lay)

    def selected(self) -> list[str]:
        return [k for k, b in self.buttons.items() if b.isChecked()]


# -- tables --------------------------------------------------------------------------
def table(headers: Sequence[str], rows: Sequence[Sequence], row_h: int = T.ROW_H,
          widths: dict[int, int] | None = None, stretch: int | None = None,
          on_select: Callable[[int], None] | None = None) -> QTableWidget:
    t = QTableWidget(len(rows), len(headers))
    t.setHorizontalHeaderLabels([tr(h) for h in headers])
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(row_h)
    t.setShowGrid(False)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setFocusPolicy(Qt.NoFocus)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    hh = t.horizontalHeader()
    hh.setHighlightSections(False)
    hh.setDefaultAlignment(Qt.AlignVCenter | (Qt.AlignRight if is_rtl() else Qt.AlignLeft))
    hh.setSectionResizeMode(QHeaderView.ResizeToContents)
    if stretch is not None:
        hh.setSectionResizeMode(stretch, QHeaderView.Stretch)
    else:
        hh.setStretchLastSection(True)
    fill_table(t, rows)
    if widths:
        for c, w in widths.items():
            hh.setSectionResizeMode(c, QHeaderView.Fixed)
            t.setColumnWidth(c, w)
    if on_select:
        t.currentCellChanged.connect(lambda r, *_: r >= 0 and on_select(r))
    return t


def fill_table(t: QTableWidget, rows: Sequence[Sequence]) -> None:
    t.setRowCount(len(rows))
    widget_w: dict[int, int] = {}
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            if isinstance(val, QWidget):
                holder = QWidget()
                lay = hbox(margins=(6, 0, 6, 0))
                lay.addWidget(val)
                lay.addStretch(1)
                holder.setLayout(lay)
                t.setCellWidget(r, c, holder)
                t.setItem(r, c, QTableWidgetItem(""))
                val.ensurePolished()
                holder.ensurePolished()
                widget_w[c] = max(widget_w.get(c, 0), max(val.sizeHint().width(), val.minimumWidth(),
                                                             val.minimumSizeHint().width()) + 16)
            else:
                text, color = (val if isinstance(val, tuple) else (val, None))
                it = QTableWidgetItem(num(text) if isinstance(text, (int, float)) else str(text))
                if color:
                    it.setForeground(QBrush(QColor(color)))
                it.setTextAlignment(Qt.AlignVCenter | (Qt.AlignRight if is_rtl() else Qt.AlignLeft))
                t.setItem(r, c, it)
    hh = t.horizontalHeader()
    for c, w in widget_w.items():
        mode = hh.sectionResizeMode(c)
        if mode in (QHeaderView.ResizeToContents, QHeaderView.Interactive) and not (
                hh.stretchLastSection() and c == t.columnCount() - 1):
            hh.setSectionResizeMode(c, QHeaderView.Interactive)
            t.setColumnWidth(c, max(w + 6, hh.sectionSizeHint(c)))


# -- form helpers ----------------------------------------------------------------------
def field(caption: str, widget: QWidget | QLayout) -> QWidget:
    w = QWidget()
    lay = vbox(spacing=2)
    lay.addWidget(label(caption, "Small"))
    _add(lay, widget)
    w.setLayout(lay)
    return w


def kv_grid(pairs: Sequence[tuple[str, object]], key_w: int = 120) -> QWidget:
    w = QWidget()
    g = QGridLayout()
    g.setContentsMargins(0, 0, 0, 0)
    g.setHorizontalSpacing(10)
    g.setVerticalSpacing(5)
    for i, (k, v) in enumerate(pairs):
        kl = label(tr(k) if k.isascii() else k, "Muted")
        kl.setMinimumWidth(key_w)
        g.addWidget(kl, i, 0)
        if isinstance(v, QWidget):
            g.addWidget(v, i, 1)
        else:
            g.addWidget(label(ltr(v) if isinstance(v, (int, float)) else str(v), "Value"), i, 1)
    g.setColumnStretch(1, 1)
    w.setLayout(g)
    return w


class BandBars(QWidget):
    """Horizontal bars: win rate per score band."""

    def __init__(self, stats: Sequence[tuple[str, int, int]], show_n: bool = False):
        super().__init__()
        self.stats, self.show_n = stats, show_n
        self.setMinimumHeight(len(stats) * 18)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            f = QFont(self.font())
            f.setPixelSize(10)
            p.setFont(f)
            rtl = is_rtl()
            label_w, val_w = 46, 70 if self.show_n else 34
            bar_w = self.width() - label_w - val_w - 8
            for i, (band, pct, n) in enumerate(self.stats):
                y = i * 18 + 3
                mid = int(band.split("-")[0])
                color = QColor(score_color(mid + 9))
                bx = (val_w + 4) if rtl else label_w
                p.setPen(QColor(pal().muted))
                lab_rect = QRectF(self.width() - label_w if rtl else 0, y, label_w, 12)
                p.drawText(lab_rect, Qt.AlignVCenter | (Qt.AlignRight if rtl else Qt.AlignLeft), num(band))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(pal().row))
                p.drawRoundedRect(QRectF(bx, y + 2, bar_w, 8), 3, 3)
                p.setBrush(color)
                w = bar_w * pct / 100
                p.drawRoundedRect(QRectF(bx + (bar_w - w if rtl else 0), y + 2, w, 8), 3, 3)
                p.setPen(QColor(pal().text))
                txt = f"{num(pct)}%" + (f"  n={num(n)}" if self.show_n else "")
                p.drawText(QRectF(0 if rtl else self.width() - val_w, y, val_w, 12),
                           Qt.AlignVCenter | (Qt.AlignLeft if rtl else Qt.AlignRight), txt)
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

class EquityChart(QWidget):
    """Tiny equity line chart. Time axis always runs left to right (also in RTL)."""

    def __init__(self, series: Sequence[Sequence[float]], colors: Sequence[str]):
        super().__init__()
        self.series, self.colors = series, colors
        self.setMinimumHeight(90)
        self.setLayoutDirection(Qt.LeftToRight)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            allv = [v for s in self.series for v in s]
            if len([1 for s in self.series if len(s) > 1]) == 0:
                p.setPen(QColor(pal().muted))
                p.drawText(self.rect(), Qt.AlignCenter, tr("No closed signals yet"))
                return
            lo, hi = min(allv), max(allv)
            w, h = self.width() - 4, self.height() - 6
            p.setPen(QPen(QColor(pal().border), 1, Qt.DashLine))
            for k in range(1, 4):
                y = 3 + h * k / 4
                p.drawLine(2, int(y), int(w), int(y))
            for s, c in zip(self.series, self.colors):
                if len(s) < 2:
                    continue
                pen = QPen(QColor(c), 1.6)
                p.setPen(pen)
                n = len(s)
                pts = [(2 + w * i / (n - 1), 3 + h - (v - lo) / ((hi - lo) or 1) * h) for i, v in enumerate(s)]
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    p.drawLine(int(x0), int(y0), int(x1), int(y1))
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

class ScoreScale(QWidget):
    """Red-to-green gradient bar with band edges (the only gradient in the design)."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(30)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            g = QLinearGradient(0, 0, self.width(), 0)
            for s, c in T.SCORE_STOPS:
                g.setColorAt((s - 1) / 99, QColor(c))
            p.setBrush(g)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(0, 0, self.width(), 10), 5, 5)
            f = QFont(self.font())
            f.setPixelSize(9)
            p.setFont(f)
            p.setPen(QColor(pal().muted))
            for v in (1, 20, 40, 60, 80, 100):
                x = (v - 1) / 99 * (self.width() - 14)
                p.drawText(QRectF(x, 13, 24, 12), Qt.AlignLeft, str(v))
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

class PriceLadder(QWidget):
    """SL - Entry - TP ladder with live price and the expiry band."""

    def __init__(self, sl: float, entry: float, tp: float, now: float, band_pct: float = 0.15):
        super().__init__()
        self.sl, self.entry, self.tp, self.now, self.band_pct = sl, entry, tp, now, band_pct
        self.setFixedHeight(44)
        self.setLayoutDirection(Qt.LeftToRight)

    def paintEvent(self, _):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            lo, hi = min(self.sl, self.tp), max(self.sl, self.tp)
            span = (hi - lo) or 1
            w = self.width() - 20
            x = lambda v: 10 + (v - lo) / span * w
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(pal().row))
            p.drawRoundedRect(QRectF(10, 16, w, 6), 3, 3)
            d = self.entry * self.band_pct / 100
            band = QColor(T.INFO)
            band.setAlpha(60)
            p.setBrush(band)
            p.drawRect(QRectF(x(self.entry - d), 14, max(2, x(self.entry + d) - x(self.entry - d)), 10))
            f = QFont(self.font())
            f.setPixelSize(9)
            p.setFont(f)
            W_ = self.width()
            box = lambda cx: QRectF(max(0, min(W_ - 80, cx - 40)), 0, 80, 12)
            for v, c, lab in ((self.sl, T.DANGER, "SL"), (self.entry, pal().text, tr("Entry")), (self.tp, T.SUCCESS, "TP")):
                p.setBrush(QColor(c))
                p.drawEllipse(QRectF(x(v) - 4, 15, 8, 8))
                p.setPen(QColor(c))
                r = box(x(v))
                align = Qt.AlignLeft if r.left() == 0 else Qt.AlignRight if r.right() >= W_ else Qt.AlignCenter
                p.drawText(r, align | Qt.AlignVCenter, f"{lab} {v:g}")
                p.setPen(Qt.NoPen)
            p.setPen(QPen(QColor(T.WARNING), 2))
            nx = max(10, min(10 + w, x(self.now)))
            p.drawLine(int(nx), 10, int(nx), 28)
            r = box(nx).translated(0, 29)
            p.drawText(r, Qt.AlignCenter, f"{tr('Now')} {self.now:g}")
        except Exception:
            import logging
            logging.getLogger("psb").exception("paint failed: %s", type(self).__name__)
        finally:
            p.end()

def band_text(score: int) -> str:
    return tr({"strong": "STRONG", "good": "GOOD", "caution": "CAUTION", "risky": "RISKY",
               "very_risky": "VERY RISKY"}[band_for(score).key])


def risk_text(score: int) -> str:
    return tr({"risk_low": "Low risk", "risk_mod_low": "Moderate-low risk", "risk_medium": "Medium risk",
               "risk_high": "High risk", "risk_very_high": "Very high risk"}[band_for(score).meaning_key])


class Grid(QWidget):
    def __init__(self, cols: Sequence[int]):
        """cols: stretch factors per column."""
        super().__init__()
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(T.GAP)
        self.columns: list[QVBoxLayout] = []
        for s in cols:
            col = QVBoxLayout()
            col.setSpacing(T.GAP)
            self.lay.addLayout(col, s)
            self.columns.append(col)

    def add(self, col: int, *items) -> "Grid":
        for it in items:
            _add(self.columns[col], it)
        return self


# -- dialogs -----------------------------------------------------------------------------
def confirm(parent, title: str, text: str) -> bool:
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Question, title, text, QMessageBox.Yes | QMessageBox.No, parent)
    box.button(QMessageBox.Yes).setText(tr("Yes"))
    box.button(QMessageBox.No).setText(tr("No"))
    return box.exec() == QMessageBox.Yes


def info(parent, title: str, text: str, error: bool = False) -> None:
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Critical if error else QMessageBox.Information, title, text, QMessageBox.Ok, parent)
    box.setTextInteractionFlags(Qt.TextSelectableByMouse)
    box.exec()


def ask_text(parent, title: str, caption: str, text: str = "", password: bool = False) -> str | None:
    from PySide6.QtWidgets import QInputDialog, QLineEdit
    v, ok = QInputDialog.getText(parent, title, caption, QLineEdit.Password if password else QLineEdit.Normal, text)
    return v if ok else None


def clear(layout) -> None:
    while layout.count():
        it = layout.takeAt(0)
        if it.widget():
            it.widget().deleteLater()
        elif it.layout():
            clear(it.layout())


def empty(text: str) -> QLabel:
    lb = label(text, "Muted", wrap_=True)
    lb.setAlignment(Qt.AlignCenter)
    lb.setMinimumHeight(60)
    return lb


class Dialog:
    """Small form dialog builder: d = Dialog(parent, title); e = d.line("Name"); if d.run(): ..."""

    def __init__(self, parent, title: str, width: int = 420):
        from PySide6.QtWidgets import QDialog
        self.d = QDialog(parent)
        self.d.setWindowTitle(title)
        self.d.setMinimumWidth(width)
        self.lay = QVBoxLayout(self.d)
        self.lay.setContentsMargins(18, 16, 18, 16)
        self.lay.setSpacing(8)
        self.err = label("", color=T.DANGER, wrap_=True)
        self.err.hide()

    def add(self, *items) -> None:
        for it in items:
            _add(self.lay, it)

    def line(self, caption: str, text: str = "", password: bool = False, ltr_: bool = False):
        from PySide6.QtWidgets import QLineEdit
        e = QLineEdit(text)
        if password:
            e.setEchoMode(QLineEdit.Password)
        if ltr_:
            e.setLayoutDirection(Qt.LeftToRight)
        self.lay.addWidget(field(caption, e))
        return e

    def combo(self, caption: str, items: Sequence[tuple[str, object]], current=None):
        from PySide6.QtWidgets import QComboBox
        c = QComboBox()
        for t, v in items:
            c.addItem(t, v)
            if v == current:
                c.setCurrentIndex(c.count() - 1)
        self.lay.addWidget(field(caption, c))
        return c

    def text(self, caption: str, text: str = "", height: int = 120):
        from PySide6.QtWidgets import QPlainTextEdit
        e = QPlainTextEdit(text)
        e.setFixedHeight(height)
        self.lay.addWidget(field(caption, e))
        return e

    def fail(self, msg: str) -> None:
        self.err.setText(msg)
        self.err.show()

    def run(self, ok_text: str = "", validate: Callable[[], str | None] | None = None) -> bool:
        from PySide6.QtWidgets import QDialog
        self.lay.addWidget(self.err)
        def ok():
            msg = validate() if validate else None
            if msg:
                self.fail(msg)
            else:
                self.d.accept()
        self.lay.addLayout(hbox("stretch", button(tr("Cancel"), kind="Ghost", on_click=self.d.reject),
                                button(ok_text or tr("Save"), "check", "Primary", ok)))
        return self.d.exec() == QDialog.Accepted


def online_disabled(btn, eng):
    """Disable file-upload / local-only actions when running against the central API."""
    from ..core.remote_engine import RemoteEngine
    if isinstance(eng, RemoteEngine):
        btn.setEnabled(False)
        btn.setToolTip(tr("Not available yet in online mode"))
    return btn
