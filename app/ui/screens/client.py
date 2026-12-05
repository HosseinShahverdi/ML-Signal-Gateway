"""Screen 16: restricted PC client (PC trader). Only allowed panels; own MT5; own risk settings."""
from __future__ import annotations

from PySide6.QtWidgets import QDoubleSpinBox, QFrame, QSlider, QSpinBox
from PySide6.QtCore import Qt

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.status import Status
from .. import widgets as W
from .base import Screen
from .content import SettingsScreen


class ClientAutoTradeScreen(Screen):
    topics = ("signals",)

    def build(self):
        self.min_score = 60
        g = W.Grid([2, 3])
        self.root.addWidget(g, 1)
        mt5 = W.Card(tr("MT5 terminal"), "monitor", W.Badge("ACTIVE", T.SUCCESS))
        mt5.add(W.kv_grid([("Broker", "Example Broker Ltd"), ("Server", "ExampleBroker-Demo"), ("Account type", tr("Demo")),
                           ("Account", "1234***"), ("Balance (local only)", "10,482.20")]),
                W.hbox(W.button(tr("Reconnect"), "refresh-cw"), W.button(tr("Symbols map"), "arrow-left-right"), "stretch"))
        at = W.Card(tr("Auto-trade"), "zap")
        self.on = W.Toggle(True)
        risk = QDoubleSpinBox(decimals=1, maximum=2.0, value=1.0, suffix=" %")  # capped by admin
        trades = QSpinBox(maximum=10, value=3)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(1, 100)
        self.slider.setValue(60)
        self.slider_lbl = W.label("", "Value")
        self.slider.valueChanged.connect(self._min)
        at.add(W.hbox(W.label(tr("Trade signals on my MT5")), "stretch", self.on),
               W.hbox(W.field(tr("Risk per trade"), risk), W.field(tr("Max open trades"), trades)),
               W.field(tr("Only trade signals with score of"), W.hbox(self.slider, self.slider_lbl)),
               W.hbox(W.button(tr("Pause auto-trade"), "pause"), W.button(tr("Save"), "download", "Primary",
                      lambda: self.win.toast(tr("Saved on this PC."))), "stretch"))
        al = W.Card(tr("Allowed strategies"), "layers", W.label(tr("by plan and admin"), "Muted"))
        for name, mk, ok in (("Pairs Spread v2", "Forex", True), ("US30 Pullback", "Forex", True),
                             ("Gold Half-Trend", "Forex", True), ("BTC Momentum", "Crypto", False)):
            al.add(W.wrap(W.hbox(W.icon_label("circle-check" if ok else "lock", T.SUCCESS if ok else W.pal().border),
                                 W.label(ltr(name), color=None if ok else W.pal().muted),
                                 W.label(tr(mk) if ok else tr("Crypto - not in your plan"), "Small"), "stretch", spacing=6)))
        g.add(0, mt5, at, al, "stretch")
        self.feed = W.Card(tr("Signals and my executions"), "radio", W.label(tr("live"), "Muted"))
        self.tbl = W.table(["Time", "Symbol", "Side", "Type", "Score", "Status", "My MT5", "Lot", "Result"], [])
        self.feed.add(self.tbl, W.muted(tr("Orders use your own MT5 terminal and risk settings. The admin cannot see your "
                                           "MT5 password or place orders on your account.")))
        g.add(1, self.feed)
        self._min(60)

    def _min(self, v):
        self.min_score = v
        self.slider_lbl.setText(f"{num(v)}+")
        self.refresh("signals")

    def refresh(self, topic):
        if not hasattr(self, "tbl"):
            return
        rows = []
        for s in self.store.signals:
            if s.market != "Forex":
                continue
            if s.status == Status.EXPIRED and s.score >= self.min_score:
                mine, lot, res = tr("Skipped (expired)"), "-", "-"
            elif s.score < self.min_score:
                mine, lot, res = tr("Skipped (score < {m})", m=self.min_score), "-", "-"
            else:
                mine, lot = (tr("Executed"), "0.10")
                res = s.note if s.note.endswith("R") else "-"
            c = T.SUCCESS if res.startswith("+") else T.DANGER if res.startswith("-1") else None
            rows.append((s.time[:5], ltr(s.symbol), tr(s.side), tr(s.style), W.ScoreChip(s.score), W.StatusChip(s.status),
                         mine, lot, (ltr(res), c)))
        W.fill_table(self.tbl, rows)


class ClientSignalsScreen(Screen):
    topics = ("signals",)

    def build(self):
        c = W.Card(tr("Signals"), "radio", W.label(tr("read only"), "Muted"))
        self.tbl = W.table(["Time", "Symbol", "Side", "Type", "Score", "Status", "Note"], [])
        c.add(self.tbl)
        self.root.addWidget(c, 1)
        self.refresh("init")

    def refresh(self, topic):
        W.fill_table(self.tbl, [(s.time, ltr(s.symbol), tr(s.side), tr(s.style), W.ScoreChip(s.score),
                                 W.StatusChip(s.status), ltr(s.note)) for s in self.store.signals])


class ClientAccountScreen(Screen):
    def build(self):
        g = W.Grid([1, 1])
        self.root.addWidget(g, 1)
        a = W.Card(tr("My account"), "user")
        a.add(W.kv_grid([("Username", "@omid_r"), ("Role", tr("PC trader")), ("Plan", tr("Pro until 2027-01-10")),
                         ("PC devices", "1 / 1"), ("Client version", "1.0.0")]),
              W.button(tr("Change password"), "key-round"), W.button(tr("Sign out"), "log-out"), "stretch")
        s = W.Card(tr("Subscription"), "credit-card", W.Badge("ACTIVE"))
        s.add(W.kv_grid([("Plan", "Pro"), ("Ends", tr("2027-01-10 (23 days left)")),
                         ("Included", tr("Signals, crypto auto-trade, PC MT5 auto-trade"))]),
              W.hbox(W.button(tr("Renew"), "refresh-cw", "Primary"), W.button(tr("Change plan")), "stretch"), "stretch")
        g.add(0, a)
        g.add(1, s)


class ClientSettingsScreen(SettingsScreen):
    """PC traders get appearance only (no server security, limits or audit)."""

    def build(self):
        st = self.store.settings
        ap = W.Card(tr("Appearance and language"), "sun")
        theme = W.Segmented(["system", "light", "dark"], st["theme"], labels=[tr("System"), tr("Light"), tr("Dark")])
        theme.changed.connect(lambda v: self._set("theme", v))
        lang = W.Segmented(["en", "fa"], st["lang"], labels=[tr("English"), tr("Persian")])
        lang.changed.connect(lambda v: self._set("lang", v))
        ap.add(W.kv_grid([("Theme", theme), ("Language", lang)], key_w=100), "stretch")
        self.root.addWidget(ap, 1)

    def refresh(self, topic):
        pass
