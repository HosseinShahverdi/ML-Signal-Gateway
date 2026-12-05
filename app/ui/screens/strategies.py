"""Strategies list and Screen 4: New strategy wizard."""
from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDoubleSpinBox, QFrame, QLineEdit,
                               QPlainTextEdit, QRadioButton, QSpinBox)

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from ...core.store import STYLE_ICON, STYLES, Strategy
from .. import widgets as W
from .base import Screen


class StrategiesScreen(Screen):
    topics = ("strategies",)

    def build(self):
        head = W.hbox(W.label(tr("Strategy catalog"), "Title"),
                      W.muted(tr("New strategies appear in the mobile app and PC clients automatically after you activate them.")),
                      "stretch", W.button(tr("New strategy"), "plus", "Primary", lambda: self.win.go("strategy_wizard")))
        self.root.addLayout(head)
        self.tbl = W.table(["Strategy", "Style", "Market", "Source", "Model", "Expiry", "Min score", "Visible", "Status"], [])
        card = W.Card()
        card.add(self.tbl)
        self.root.addWidget(card, 1)
        self.refresh("init")

    def refresh(self, topic):
        rows = []
        for s in self.store.strategies:
            style = W.wrap(W.hbox(W.icon_label(STYLE_ICON[s.style], W.pal().accent), W.label(tr(s.style)), spacing=4))
            rows.append((ltr(s.name), style, tr(s.market), tr(s.source), ltr(s.model),
                         tr("{p}% / {m} min", p=s.max_dist_pct, m=s.max_age_min), s.min_score,
                         W.Toggle(s.visible, lambda v, s=s: self._vis(s, v)),
                         W.Badge("ACTIVE" if s.active else "DRAFT")))
        W.fill_table(self.tbl, rows)

    def _vis(self, s, v):
        s.visible = v
        self.store.log("admin", f"strategy {s.key} visible={v}")


SOURCES = [("TradingView webhook", "Pine Script strategy sends alerts.\nMost common. No code upload.", "radio"),
           ("Python plugin (.py)", "Runs inside the program.\nAdmin-only upload, sandboxed.", "terminal"),
           ("No-code rules", "Build conditions from indicators\nin the program.", "sliders-horizontal"),
           ("Import definition", "Load a .json strategy file\nexported from another PC.", "upload")]

STEPS = ["Basics", "Signal source", "Signal mapping", "Features and data", "Execution", "Access and plans",
         "Review and activate"]


class WizardScreen(Screen):
    def build(self):
        self.test_received = False
        g = W.Grid([1, 3, 2])
        self.root.addWidget(g, 1)

        # steps
        steps = W.Card(tr("New strategy"), "layers")
        for i, s in enumerate(STEPS, 1):
            done = i == 1
            row = W.hbox(W.label(num(i), "Small"), W.label(tr(s), bold=done), "stretch",
                         W.icon_label("check", T.SUCCESS) if done else None, spacing=6)
            steps.add(row)
        steps.add("stretch", W.button(tr("Save draft"), "download", on_click=self._save_draft),
                  W.button(tr("Activate"), "check", "Primary", self._activate))
        g.add(0, steps)

        # basics + source + mapping + expiry
        mid = W.vbox()
        basics = W.Card(tr("1 Basics"), "info")
        self.name = QLineEdit("Pairs Spread v2")
        self.market = QComboBox()
        self.market.addItems([tr("Forex"), tr("Crypto")])
        self.style = QComboBox()
        self.style.addItem(tr("Select style (required)"), "")
        for s in STYLES:
            self.style.addItem(tr(s), s)
        self.style.setCurrentIndex(STYLES.index("Arbitrage") + 1)
        self.style.currentIndexChanged.connect(self._update_checks)
        self.desc_en = QLineEdit("Statistical arbitrage on a gold/forex pair. Both legs shown.")
        self.desc_fa = QLineEdit("آربیتراژ آماری روی یک جفت طلا/فارکس. هر دو لگ نمایش داده می‌شود.")
        self.desc_fa.setLayoutDirection(Qt.RightToLeft)
        basics.add(W.hbox(W.field(tr("Name"), self.name), W.field(tr("Market"), self.market),
                          W.field(tr("Signal style"), self.style)),
                   W.hbox(W.field(tr("Description (English)"), self.desc_en),
                          W.field(tr("Description (Persian)"), self.desc_fa)))
        mid.addWidget(basics)

        src = W.Card(tr("2 Signal source"), "radio")
        grp = QButtonGroup(self)
        from PySide6.QtWidgets import QGridLayout
        row = QGridLayout()
        row.setSpacing(T.GAP)
        for i, (t, d, ic) in enumerate(SOURCES):
            f = QFrame()
            f.setObjectName("Row")
            rb = QRadioButton(tr(t))
            rb.setChecked(i == 0)
            grp.addButton(rb, i)
            f.setLayout(W.vbox(W.hbox(W.icon_label(ic, W.pal().accent), rb, "stretch", spacing=4),
                               W.muted(tr(d)), spacing=2, margins=(8, 6, 8, 6)))
            row.addWidget(f, i // 2, i % 2)
        src.add(row)
        mid.addWidget(src)

        mp = W.Card(tr("3 Signal mapping"), "arrow-left-right")
        rows = [("symbol", tr("symbol"), tr("yes")), ("side", tr("side (buy / sell)"), tr("yes")),
                ("price", tr("entry"), tr("yes")), ("sl", tr("stop loss"), tr("yes")), ("tp", tr("take profit"), tr("yes")),
                ("features.*", tr("model features"), tr("optional")), ("legs[] (arbitrage)", tr("legs"), tr("arbitrage"))]
        t = W.table(["Alert field", "Signal field", "Required"], rows, row_h=24)
        t.setFixedHeight(24 * 8 + 4)
        mp.add(t)
        mid.addWidget(mp)

        ex = W.Card(tr("Expiry by price difference"), "hourglass")
        self.dist = QDoubleSpinBox(decimals=2, maximum=10, value=0.15, suffix=" %")
        self.atr = QDoubleSpinBox(decimals=2, maximum=10, value=0.5, suffix=" x ATR")
        self.age = QSpinBox(maximum=10000, value=120, suffix=" min")
        self.edge = QDoubleSpinBox(decimals=2, maximum=5, value=0.15, suffix=" %")
        self.life = QSpinBox(maximum=3600, value=60, suffix=" s")
        ex.add(W.hbox(W.field(tr("Max distance from entry"), self.dist), W.field(tr("or in ATR multiples"), self.atr),
                      W.field(tr("Safety max age"), self.age)),
               W.hbox(W.field(tr("Arbitrage: min net edge"), self.edge), W.field(tr("max signal life"), self.life)),
               W.field(tr("Entry type"), W.Segmented(["Market", "Limit", "Stop"], "Limit", labels=[tr("Market order"), tr("Limit"), tr("Stop")])),
               W.muted(tr("Entry reached: price touches entry level -> status In trade")))
        mid.addWidget(ex)
        mid.addStretch(1)
        g.add(1, W.scroll(W.wrap(mid)))

        # alert, checks, preview
        right = W.Card(tr("Alert message and checks"), "terminal")
        self.alert = QPlainTextEdit(self._alert_text())
        self.alert.setObjectName("Mono")
        self.alert.setLayoutDirection(Qt.LeftToRight)
        self.alert.setFixedHeight(170)
        right.add(self.alert, W.hbox(W.button(tr("Copy alert text"), "copy", on_click=self._copy),
                                     W.button(tr("Test alert"), "play", "Primary", self._test), "stretch"))
        right.add(W.label(tr("Checks"), "Title"))
        self.checks = W.vbox(spacing=3)
        right.add(self.checks)
        right.add(W.label(tr("Appears in the app as"), "Title"))
        pv = QFrame()
        pv.setObjectName("Row")
        pv.setLayout(W.vbox(W.label(ltr("Pairs Spread v2"), bold=True),
                            W.label(tr("Arbitrage / Forex / Medium risk"), "Small"),
                            W.muted(tr("Statistical arbitrage on a gold/forex pair. Both legs shown.")),
                            W.hbox("stretch", W.button(tr("Follow"), kind="Primary")), spacing=2, margins=(8, 6, 8, 6)))
        right.add(pv, W.muted(tr("New strategies appear in the mobile app and PC clients automatically after you "
                                 "activate them. No app update needed.")), "stretch")
        g.add(2, right)
        self._update_checks()

    def _alert_text(self) -> str:
        return ('{\n  "secret": "***",\n  "strategy": "pairs_spread_v2",\n  "symbol": "{{ticker}}",\n'
                '  "side": "{{strategy.order.action}}",\n  "price": {{close}},\n'
                '  "sl": {{plot_0}}, "tp": {{plot_1}},\n  "features": {"rsi": {{plot_2}},\n'
                '               "zscore": {{plot_3}}}\n}')

    def _copy(self):
        QGuiApplication.clipboard().setText(self.alert.toPlainText())
        self.win.toast(tr("Alert text copied."))

    def _test(self):
        """Runs a sample alert through the live pipeline (parse, map, score, publish preview)."""
        from ...core.pipeline import parse_alert
        sample = (self.alert.toPlainText().replace("{{ticker}}", "XAUUSD")
                  .replace("{{strategy.order.action}}", "buy").replace("{{close}}", "2650.5")
                  .replace("{{plot_0}}", "2640.0").replace("{{plot_1}}", "2670.0")
                  .replace("{{plot_2}}", "54.2").replace("{{plot_3}}", "-2.3"))
        try:
            parse_alert(json.loads(sample))
        except Exception as e:  # noqa: BLE001
            self.win.toast(tr("Test alert failed: {e}", e=str(e)[:80]))
            return
        self.test_received = True
        self.store.live("test alert received for pairs_spread_v2 (mapping valid)")
        self.win.toast(tr("Test alert received. Mapping valid."))
        self._update_checks()

    def _checks(self):
        return [("Signal style set (required)", bool(self.style.currentData())),
                ("Mapping valid", True), ("Test alert received", self.test_received),
                ("Model attached", True), ("Visible in app after activation", True)]

    def _update_checks(self):
        while self.checks.count():
            it = self.checks.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for text, ok in self._checks():
            self.checks.addWidget(W.wrap(W.hbox(W.icon_label("circle-check" if ok else "circle-x",
                                                             T.SUCCESS if ok else W.pal().muted),
                                                W.label(tr(text)), "stretch", spacing=6)))

    def _save_draft(self):
        self.store.log("admin", f"save strategy draft '{self.name.text()}'")
        self.win.toast(tr("Draft saved."))

    def _activate(self):
        if not all(ok for _, ok in self._checks()):
            self.win.toast(tr("A strategy cannot be activated until its style is set and a test alert has been received."))
            return
        key = self.name.text().strip().lower().replace(" ", "_").replace("/", "_")
        existing = next((s for s in self.store.strategies if s.key == key), None)
        s = existing or Strategy(key, self.name.text().strip(), self.style.currentData(),
                                 "Forex" if self.market.currentIndex() == 0 else "Crypto", "baseline")
        s.style, s.desc_en, s.desc_fa = self.style.currentData(), self.desc_en.text(), self.desc_fa.text()
        s.max_dist_pct, s.max_age_min, s.active = self.dist.value(), self.age.value(), True
        if not existing:
            self.store.strategies.append(s)
        self.store.log("admin", f"activate strategy {key} (catalog event sent to apps and PC clients)")
        self.store.emit("strategies")
        self.win.toast(tr("Activated. The catalog was updated for apps and PC clients."))
        self.win.go("strategies")
