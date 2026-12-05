"""Screens 5-6: Signals feed + detail drawer, Publish; Trades."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QPlainTextEdit

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.scoring import BANDS, band_for, score_color
from ...core.status import STATUS_COLOR, STATUS_ICON, Status
from .. import widgets as W
from .base import Screen

FILTERS = ["All", "Forex", "Crypto", "Arbitrage", "In trade", "Waiting"]


def _matches(s, f: str) -> bool:
    return (f == "All" or (f in ("Forex", "Crypto") and s.market == f) or (f == "Arbitrage" and s.style == "Arbitrage")
            or (f == "In trade" and s.status == Status.IN_TRADE) or (f == "Waiting" and s.status == Status.WAITING))


class SignalsScreen(Screen):
    topics = ("signals", "prices")

    def build(self):
        self.filter = "All"
        self.sel = self.store.signals[0].id
        bar = W.ChipBar(FILTERS, "All")
        bar.changed.connect(self._set_filter)
        self.root.addLayout(W.hbox(bar, W.label(tr("Min score: any"), "Muted"), W.label(tr("Today"), "Muted"), "stretch"))
        g = W.Grid([5, 2])
        self.root.addWidget(g, 1)
        feed = W.Card(tr("Live signal feed"), "radio", W.label(tr("every signal is published"), "Muted"))
        self.tbl = W.table(["Time", "Symbol", "Side", "Type", "Score", "Status", "Execution", "Note"], [],
                           row_h=30, on_select=self._select)
        feed.add(self.tbl)
        g.add(0, feed)
        self.detail = W.Card()
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))
        self.refresh("init")

    def _set_filter(self, f):
        self.filter = f
        self.refresh("signals")

    def _visible(self):
        sigs = [s for s in self.store.signals if _matches(s, self.filter)]
        return sorted(sigs, key=lambda s: not s.pinned)

    def refresh(self, topic):
        self._rows = self._visible()
        rows = []
        for s in self._rows:
            side_c = T.SUCCESS if s.side == "BUY" else T.DANGER if s.side == "SELL" else T.INFO
            rows.append(((("📌 " if s.pinned else "") + s.time), ltr(s.symbol), (tr(s.side), side_c),
                         W.wrap(W.hbox(W.icon_label({"Scalping": "zap", "Short-term": "gauge", "Swing": "activity",
                                                     "Long-term": "calendar", "Arbitrage": "arrow-left-right"}[s.style]),
                                       W.label(tr(s.style)), spacing=4)),
                         W.ScoreChip(s.score), W.StatusChip(s.status), tr(s.execution), ltr(s.note)))
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, rows)
        self.tbl.blockSignals(False)
        self._render_detail()

    def _select(self, r):
        if 0 <= r < len(self._rows):
            self.sel = self._rows[r].id
            self._render_detail()

    def _render_detail(self):
        s = self.store.find_signal(self.sel)
        while self.dbody.count():
            it = self.dbody.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not s:
            return
        d = self.dbody
        d.addWidget(W.wrap(W.hbox(W.label(tr("Signal detail"), "Title"),
                                  W.label(f"{ltr(s.symbol)} {tr(s.side)} {ltr(s.tf)}", "Muted"), "stretch")))
        d.addWidget(W.wrap(W.hbox(W.ScoreRing(s.score), W.wrap(W.vbox(
            W.label(f"{num(s.score)} {W.band_text(s.score)}", color=score_color(s.score), bold=True, size=14),
            W.label(W.risk_text(s.score), "Muted"), spacing=0)), "stretch", W.StatusChip(s.status))))
        if s.score < 20:
            d.addWidget(W.label(tr("Very high risk: second tap needed to copy levels."), color=T.DANGER, wrap_=True))
        elif s.score < 40:
            d.addWidget(W.label(tr("High risk: the model sees low odds."), color=T.WARNING, wrap_=True))
        d.addWidget(W.label(tr("Score breakdown"), "Title"))
        pairs = [("Model score", s.model_score)] + [(k, f"{v:+d}" if v else "0") for k, v in s.flags.items()]
        pairs.append(("Final score", s.score))
        d.addWidget(W.kv_grid(pairs))
        d.addWidget(W.hairline())
        d.addWidget(W.label(tr("Price and expiry"), "Title"))
        d.addWidget(W.PriceLadder(s.sl, s.entry, s.tp, s.now))
        lo, hi = s.entry * (1 - 0.0015), s.entry * (1 + 0.0015)
        away = abs(s.now - s.entry) / s.entry * 100
        d.addWidget(W.muted(tr("Valid while price stays within 0.15% of entry ({lo} - {hi}). Now {a}% away.",
                               lo=f"{lo:.1f}", hi=f"{hi:.1f}", a=f"{away:.2f}")))
        d.addWidget(W.label(tr("Status timeline"), "Title"))
        for t, text in s.timeline:
            d.addWidget(W.wrap(W.hbox(W.label(num(t), "Small"), W.label(tr(text)), "stretch", spacing=8)))
        if s.status.is_open:
            d.addWidget(W.wrap(W.hbox(W.label(tr("pending"), "Small"), W.label(tr("Waiting for TP or SL")
                                      if s.status == Status.IN_TRADE else tr("Waiting for entry"), "Muted"),
                                      "stretch", spacing=8)))
        d.addWidget(W.label(tr("Delivery"), "Title"))
        d.addWidget(W.kv_grid([("Telegram", tr("sent")), ("Mobile app", tr("{n} users", n=s.delivered_app)),
                               ("Admin MT5", tr(s.execution.lower())), ("User auto-trade", tr("6 users"))]))
        d.addWidget(W.label(tr("Strategy"), "Title"))
        d.addWidget(W.label(f"{ltr(s.strategy)} / {tr(s.style)} / {tr(s.market)}"))
        d.addWidget(W.wrap(W.hbox(
            W.button(tr("Unpin") if s.pinned else tr("Pin to feed"), "pin", on_click=lambda: self.store.toggle_pin(s.id)),
            W.button(tr("Invalidate"), "ban", "Danger", lambda: self.store.invalidate(s.id)) if s.status.is_open else None,
            "stretch")))


class PublishScreen(Screen):
    """Screen 6: channels, compact template, bands, delivery log."""

    def build(self):
        g = W.Grid([1, 2, 2])
        self.root.addWidget(g, 1)
        ch = W.Card(tr("Channels"), "send")
        for name, ic, sub, on in (("Telegram", "send", "chat -100123... - last 14:02", True),
                                  ("Mobile app", "smartphone", tr("41 online - 43 members"), True),
                                  ("Email / Discord", "message-square", tr("planned for later"), False)):
            f = QFrame()
            f.setObjectName("Row")
            f.setLayout(W.hbox(W.icon_label(ic, W.pal().accent), W.wrap(W.vbox(W.label(tr(name), bold=True),
                               W.label(sub, "Small"), spacing=0)), "stretch", W.Toggle(on), margins=(8, 6, 8, 6)))
            ch.add(f)
        ch.add("stretch")
        g.add(0, ch)

        tpl = W.Card(tr("Message template"), "file-text")
        self.tpl = QPlainTextEdit("{symbol} {side} {score}/100 {band}\n{type} - {tf} - {strategy}\n"
                                  "Entry {entry} SL {sl} TP {tp}\nValid within {expiry_pct}% of entry")
        self.tpl.setObjectName("Mono")
        self.tpl.setLayoutDirection(Qt.LeftToRight)
        self.tpl.setFixedHeight(80)
        self.tpl.textChanged.connect(self._preview)
        self.prev = W.label("", "Mono")
        self.prev.setStyleSheet(f"background:{W.pal().row}; border-radius:6px; padding:8px;")
        self.prev.setLayoutDirection(Qt.LeftToRight)
        tpl.add(self.tpl, W.label(tr("Preview (compact)"), "Title"), self.prev,
                W.field(tr("Languages"), W.ChipBar(["English", "Persian"], multi=True, checked=["English", "Persian"])),
                W.hbox(W.button(tr("Send test"), "send", on_click=lambda: self.win.toast(tr("Test sent to Telegram."))),
                       W.button(tr("Save template"), "download", "Primary",
                                lambda: self.store.log("admin", "save message template")), "stretch"),
                W.muted(tr("The same compact text goes to Telegram and the app. The app also shows live status "
                           "(waiting, in trade, TP, SL).")))
        self._preview()
        g.add(1, tpl)

        right = W.vbox()
        bands = W.Card(tr("Score bands and colors"), "gauge", W.label("1 - 100", "Muted"))
        bands.add(W.ScoreScale())
        for b in BANDS:
            row = W.hbox(W.ScoreChip((b.low + b.high) // 2), W.label(f"{num(b.low)} - {num(b.high)}"),
                         W.label(W.band_text(b.low), color=b.color, bold=True),
                         W.label(W.risk_text(b.low), "Muted"), "stretch")
            bands.add(row)
        bands.add(W.muted(tr("Edges and colors are fixed so users learn them once.")))
        right.addWidget(bands)
        log = W.Card(tr("Delivery log"), "terminal")
        rows = [(s.time, f"{ltr(s.symbol)} {tr(s.side)}", W.ScoreChip(s.score), (tr("Telegram OK"), T.SUCCESS),
                 tr("App {n}", n=s.delivered_app.replace(" ", ""))) for s in self.store.signals[:7]]
        log.add(W.table(["Time", "Signal", "Score", "Telegram", "App"], rows, row_h=24),
                W.muted(tr("Offline members receive the push later and see the signal in the feed.")))
        right.addWidget(log, 1)
        g.add(2, right)

    def _preview(self):
        s = self.store.signals[0]
        try:
            txt = self.tpl.toPlainText().format(symbol=s.symbol, side=s.side, score=s.score,
                                                band=band_for(s.score).key.replace("_", " ").upper(),
                                                type=s.style, tf=s.tf, strategy=s.strategy, entry=s.entry,
                                                sl=s.sl, tp=s.tp, expiry_pct=0.15)
        except (KeyError, IndexError, ValueError):
            txt = tr("Unknown placeholder in template")
        self.prev.setText(txt)


class TradesScreen(Screen):
    def build(self):
        card = W.Card(tr("Trades and orders"), "bar-chart-3",
                      W.label(tr("admin MT5 (paper) and member executions"), "Muted"))
        rows = []
        for s in self.store.signals:
            if s.execution != "Executed":
                continue
            res = s.note if s.note.endswith("R") else "-"
            c = T.SUCCESS if res.startswith("+") else T.DANGER if res.startswith("-1") else None
            rows.append((s.time, ltr(s.symbol), tr(s.side), tr("Admin MT5") if s.market == "Forex" else tr("Members' exchanges"),
                         "0.10" if s.market == "Forex" else tr(s.note), W.StatusChip(s.status), (ltr(res), c),
                         tr("paper fill") if self.store.mode == "PAPER" else tr("filled")))
        card.add(W.table(["Time", "Symbol", "Side", "Venue", "Lot", "Status", "Result", "Fill"], rows))
        card.add(W.muted(tr("No duplicate orders per signal and account; results verified; reconciled on restart.")))
        self.root.addWidget(card, 1)
