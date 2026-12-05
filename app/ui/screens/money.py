"""Screens 10, 11, 13: Plans, Payments, Exchanges."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QLabel, QLineEdit,
                               QPlainTextEdit, QSpinBox)

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from .base import Screen


class PlansScreen(Screen):
    """Screen 10: exactly three plans; every value is the admin's."""

    def build(self):
        g = W.Grid([1, 1, 1])
        self.root.addWidget(g, 1)
        for i, p in enumerate(self.store.plans):
            g.add(i, W.scroll(self._editor(p)))
        self.root.addWidget(W.muted(tr("Example values only. You define every price, period, seat limit and availability. "
                                       "Prices are in crypto (USDT shown).")))

    def _editor(self, p):
        state = "SOLD OUT" if p.sold >= p.seats else ("AVAILABLE" if p.shown else "HIDDEN")
        c = W.Card(tr("Plan {n}", n=p.id), "credit-card", W.Badge(state))
        en, fa = QLineEdit(p.name_en), QLineEdit(p.name_fa)
        fa.setLayoutDirection(Qt.RightToLeft)
        price = QDoubleSpinBox(decimals=2, maximum=100000, value=p.price)
        cur = QComboBox()
        cur.addItems(["USDT (crypto)", "BTC", "TON"])
        period = QSpinBox(maximum=3650, value=p.period, suffix=tr(" days"))
        seats = QSpinBox(maximum=100000, value=p.seats)
        avail = W.Toggle(p.shown)
        frm, until = QLineEdit(p.available_from), QLineEdit(p.available_until)
        c.add(W.hbox(W.field(tr("Name (English)"), en), W.field(tr("Name (Persian)"), fa)),
              W.hbox(W.field(tr("Price (you decide)"), price), W.field(tr("Currency"), cur)),
              W.hbox(W.field(tr("Period (days)"), period), W.field(tr("Seats (max subscribers)"), seats)),
              W.hbox(W.label(tr("Shown and purchasable")), "stretch", avail),
              W.hbox(W.field(tr("Available from"), frm), W.field(tr("Available until"), until)),
              W.kv_grid([("Sold", f"{num(p.sold)} / {num(p.seats)}")]))
        c.add(W.label(tr("Included features"), "Title"))
        toggles = {}
        for k, v in p.features.items():
            t = W.Toggle(v)
            toggles[k] = t
            c.add(W.wrap(W.hbox(W.label(tr(k)), "stretch", t)))
        mx, md = QSpinBox(maximum=20, value=p.max_exchanges), QSpinBox(maximum=20, value=p.max_devices)
        strat = QLineEdit(p.strategies)
        desc = QLineEdit(p.desc)
        c.add(W.hbox(W.field(tr("Max exchanges"), mx), W.field(tr("Max devices"), md)),
              W.field(tr("Strategies included"), strat), W.field(tr("Description (EN / FA)"), desc))

        def save():
            p.name_en, p.name_fa, p.price, p.period, p.seats = en.text(), fa.text(), price.value(), period.value(), seats.value()
            p.shown, p.available_from, p.available_until = avail.isChecked(), frm.text(), until.text()
            p.features = {k: t.isChecked() for k, t in toggles.items()}
            p.max_exchanges, p.max_devices, p.strategies, p.desc = mx.value(), md.value(), strat.text(), desc.text()
            self.store.save_plan(p)
            self.win.toast(tr("Plan saved. Open apps update within seconds."))
        c.add(W.hbox(W.button(tr("Save plan"), "download", "Primary", save), W.button(tr("Preview in app"), "smartphone"),
                     "stretch"), "stretch")
        return c


class PaymentsScreen(Screen):
    """Screen 11: revenue, invoices, invoice detail, payment methods, Telegram bot."""
    topics = ("payments",)

    def build(self):
        kp = W.hbox()
        for k, v, sub in (("Revenue (30 d)", "1,840 USDT", "+12%"), ("Active subscriptions", "38", tr("of 43 members")),
                          ("Pending invoices", "3", tr("awaiting payment")),
                          ("Expiring in 7 days", "5", tr("renewal reminders sent"))):
            f = QFrame()
            f.setObjectName("Card")
            f.setLayout(W.vbox(W.label(tr(k), "Small"), W.label(ltr(v), "Big"), W.label(sub, "Small"),
                               spacing=0, margins=(10, 8, 10, 8)))
            kp.addWidget(f)
        self.root.addLayout(kp)
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        inv = W.Card(tr("Invoices"), "wallet", W.label(tr("crypto only"), "Muted"))
        self.tbl = W.table(["Ref", "Member", "Plan", "Amount", "Network", "Status", "Time"], [], on_select=self._select)
        inv.add(self.tbl)
        g.add(0, inv)
        right = W.vbox()
        self.detail = W.Card(tr("Invoice"), "file-text")
        self.dbody = W.vbox()
        self.detail.add(self.dbody)
        right.addWidget(self.detail)
        pm = W.Card(tr("Payment methods"), "credit-card")
        for k, v in self.store.payment_methods.items():
            pm.add(W.toggle_row(k, v, lambda on, k=k: self._pm(k, on)))
        right.addWidget(pm)
        bot = W.Card(tr("Telegram payment bot"), "bot", W.Badge("ACTIVE", T.SUCCESS))
        bot.add(W.label(ltr("@YourSignalPayBot"), "Value"), W.label(ltr("/plans /pay /status /renew /link"), "Mono"),
                W.muted(tr("The bot is another client of the same payment engine. Chats are not end-to-end encrypted: "
                           "invoice info only.")),
                W.hbox(W.button(tr("Bot settings"), "settings"), W.button(tr("Send test"), "send"), "stretch"))
        right.addWidget(bot)
        right.addStretch(1)
        g.add(1, W.scroll(W.wrap(right)))
        self.sel = 0
        self.refresh("init")

    def _pm(self, k, on):
        self.store.payment_methods[k] = on
        self.store.log("admin", f"payment method {k} {'on' if on else 'off'}")

    def refresh(self, topic):
        rows = [(i.ref, ltr(i.member), tr(i.plan), f"{i.amount:.2f} USDT", i.network, W.Badge(i.status), tr(i.time))
                for i in self.store.invoices]
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, rows)
        self.tbl.blockSignals(False)
        self._select(self.sel)

    def _select(self, r):
        self.sel = max(0, r)
        i = self.store.invoices[self.sel]
        d = self.dbody
        while d.count():
            it = d.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        d.addWidget(W.wrap(W.hbox(W.label(i.ref, "Value"), "stretch", W.Badge(i.status))))
        d.addWidget(W.kv_grid([("Member", i.member), ("Plan", tr("{p}, 30 days", p=tr(i.plan))),
                               ("Amount", f"{i.amount:.2f} USDT"),
                               ("Network", "TRON (TRC20)" if i.network == "TRC20" else "BNB Chain (BEP20)"),
                               ("Confirmations", i.confirmations), ("Pay-to address", tr("{a} (unique per invoice)", a=i.address)),
                               ("Tx hash", i.tx)]))
        if i.status not in ("PAID", "CANCELLED"):
            d.addWidget(W.wrap(W.hbox(W.button(tr("Mark paid (manual)"), "check", "Primary",
                                               lambda: self.store.invoice_action(i.ref, "paid")),
                                      W.button(tr("Cancel invoice"), "x", "Danger",
                                               lambda: self.store.invoice_action(i.ref, "cancel")), "stretch")))
        d.addWidget(W.muted(tr("Underpaid / late payments go to manual review.")))


class ExchangesScreen(Screen):
    """Screen 13: enable exchanges, upload API docs, permission rules, server IP, key guide, adapter status."""

    def build(self):
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        lst = W.Card(tr("Supported exchanges"), "globe", W.label(tr("members choose from enabled ones"), "Muted"))
        self.tbl = W.table(["Exchange", "Markets", "API docs", "Adapter", "Members", "On"], [], on_select=self._select)
        lst.add(self.tbl)
        how = W.Card(tr("How it works"), "info")
        for i, t in enumerate(["You pick which exchanges to offer and enable them here.",
                               "You upload each exchange's API documentation (PDF, OpenAPI, or links).",
                               "The program uses the docs to build and test that exchange's adapter.",
                               "Members see only enabled exchanges and a short key-creation guide.",
                               "A member connects with API key and secret (trade only, withdrawals off)."], 1):
            how.add(W.wrap(W.hbox(W.label(num(i), bold=True), W.label(tr(t)), "stretch", spacing=8)))
        g.add(0, lst, how)
        self.detail = W.Card()
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))
        self._fill()
        self._select(0)

    def _fill(self):
        rows = []
        for e in self.store.exchanges:
            col = T.SUCCESS if e.adapter == "Ready" else T.WARNING if e.adapter == "In dev" else W.pal().muted
            docs_c = W.pal().muted if e.docs == "missing" else None
            rows.append((e.name, tr(e.markets), (tr(e.docs), docs_c), (tr(e.adapter), col), e.members,
                         W.Toggle(e.enabled, lambda on, e=e: self._enable(e, on))))
        rows.append((tr("Other (custom)"), "-", tr("upload to add"), "-", 0, ""))
        W.fill_table(self.tbl, rows)

    def _enable(self, e, on):
        if on and e.adapter != "Ready":
            self.win.toast(tr("Only exchanges whose adapter status is Ready can be connected by members."))
        e.enabled = on
        self.store.log("admin", f"exchange {e.name} {'enabled' if on else 'disabled'}")

    def _select(self, r):
        if r >= len(self.store.exchanges):
            return
        e = self.store.exchanges[r]
        d = self.dbody
        while d.count():
            it = d.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        d.addWidget(W.wrap(W.hbox(W.label(e.name, "Title"), W.Badge("ACTIVE" if e.enabled else "HIDDEN"), "stretch")))
        d.addWidget(W.label(tr("API documentation"), "Title"))
        drop = W.button(tr("Drop PDF / JSON / MD here"), "upload", on_click=lambda: self._upload(e))
        drop.setStyleSheet(f"border:1px dashed {W.pal().border}; min-height:40px; max-height:40px;")
        d.addWidget(drop)
        if e.docs != "missing":
            low = e.name.lower()
            d.addWidget(W.label(f"{low}-spot-api.pdf  412 KB  v3", "Small"))
            d.addWidget(W.label(f"{low}-futures-openapi.json  1.2 MB", "Small"))
        link = QLineEdit(f"https://developers.{e.name.lower()}.com/...")
        link.setLayoutDirection(Qt.LeftToRight)
        d.addWidget(W.field(tr("Docs link (optional)"), link))
        d.addWidget(W.label(tr("Permissions the member's key must have"), "Title"))
        for t, ok in (("Read", True), ("Spot and futures trading", True), ("Withdrawals must be OFF", False)):
            d.addWidget(W.wrap(W.hbox(W.icon_label("circle-check" if ok else "ban", T.SUCCESS if ok else T.DANGER),
                                      W.label(tr(t)), "stretch", spacing=6)))
        d.addWidget(W.kv_grid([("Server IP to allow", "203.0.113.25"), ("Passphrase required", tr("No"))]))
        d.addWidget(W.label(tr("Key guide shown to members"), "Title"))
        d.addWidget(W.ChipBar(["English", "Persian"], "English"))
        guide = QPlainTextEdit(tr("1. Open API Management on the exchange.\n2. Create a key; enable Reading and Trading.\n"
                                  "3. Leave Withdrawals OFF; add the server IP.\n4. Paste the key and secret in the app."))
        guide.setFixedHeight(80)
        d.addWidget(guide)
        d.addWidget(W.wrap(W.hbox(W.button(tr("Test with demo key"), "play"),
                                  W.button(tr("Save exchange"), "download", "Primary",
                                           lambda: self.store.log("admin", f"save exchange {e.name}")), "stretch")))
        st = {"Ready": tr("Ready - order, balance, permission check tested"), "In dev": tr("In development"),
              "-": tr("Not started: upload API docs first")}[e.adapter]
        d.addWidget(W.label(tr("Adapter status"), "Title"))
        d.addWidget(W.label(st, color=T.SUCCESS if e.adapter == "Ready" else T.WARNING))
        d.addWidget(W.muted(tr("Docs updates: upload a new version and re-run tests.")))

    def _upload(self, e):
        fn, _ = QFileDialog.getOpenFileName(self, tr("API documentation"), "", "Docs (*.pdf *.json *.yaml *.yml *.md)")
        if fn:
            e.docs = "uploaded"
            if e.adapter == "-":
                e.adapter = "In dev"
            self.store.log("admin", f"upload API docs for {e.name}: {fn.split('/')[-1]}")
            self._fill()
