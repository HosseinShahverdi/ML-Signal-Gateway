"""Plans, Payments (invoices, chain watcher, methods, payment bot), Exchanges (docs, keys, adapters)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QLabel, QLineEdit,
                               QPlainTextEdit, QSpinBox)

from ...core import db as dbm, tokens as T
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from ..tasks import run_async
from .base import Screen, local_time

FEATURES = [("f_mobile_signals", "Mobile app signals"), ("f_crypto_autotrade", "Crypto auto-trade"),
            ("f_pc_mt5_autotrade", "PC MT5 auto-trade"), ("f_arbitrage", "Arbitrage strategies")]


class PlansScreen(Screen):
    """Exactly three plans; every value is the admin's."""
    topics = ("plans", "strategies")

    def build(self):
        self.grid = W.Grid([1, 1, 1])
        self.root.addWidget(self.grid, 1)
        self.root.addWidget(W.muted(tr("You define every price, period, seat limit and availability. Prices are in crypto.")))

    def refresh(self, topic):
        for col in self.grid.columns:
            W.clear(col)
        for i, p in enumerate(self.e.plans()):
            self.grid.add(i, W.scroll(self._editor(p)))

    def _editor(self, p):
        e = self.e
        c = W.Card(tr("Plan {n}", n=p["id"]), "credit-card", W.Badge({"available": "AVAILABLE", "sold_out": "SOLD OUT",
                                                                     "hidden": "HIDDEN"}[p["state"]]))
        en, fa = QLineEdit(p["name_en"]), QLineEdit(p["name_fa"])
        fa.setLayoutDirection(Qt.RightToLeft)
        price = QDoubleSpinBox(decimals=2, maximum=1_000_000, value=p["price"])
        cur = QComboBox()
        cur.addItems(["USDT", "BTC", "TON"])
        cur.setCurrentText(p["currency"])
        period = QSpinBox(minimum=1, maximum=3650, value=p["period_days"], suffix=tr(" days"))
        seats = QSpinBox(maximum=1_000_000, value=p["seats"])
        avail = W.Toggle(bool(p["available"]))
        frm, until = QLineEdit(p["available_from"] or ""), QLineEdit(p["available_until"] or "")
        for w in (frm, until):
            w.setPlaceholderText("YYYY-MM-DD")
        c.add(W.hbox(W.field(tr("Name (English)"), en), W.field(tr("Name (Persian)"), fa)),
              W.hbox(W.field(tr("Price (you decide)"), price), W.field(tr("Currency"), cur)),
              W.hbox(W.field(tr("Period (days)"), period), W.field(tr("Seats (max subscribers)"), seats)),
              W.hbox(W.label(tr("Shown and purchasable")), "stretch", avail),
              W.hbox(W.field(tr("Available from"), frm), W.field(tr("Available until"), until)),
              W.kv_grid([("Sold", f"{num(p['sold'])} / {num(p['seats'])}")]))
        c.add(W.label(tr("Included features"), "Title"))
        toggles = {}
        for k, label in FEATURES:
            toggles[k] = W.Toggle(bool(p[k]))
            c.add(W.wrap(W.hbox(W.label(tr(label)), "stretch", toggles[k])))
        mx, md = QSpinBox(maximum=20, value=p["max_exchanges"]), QSpinBox(maximum=20, value=p["max_devices"])
        strats = e.strategies()
        chosen = e.plan_strategy_ids(p["id"])
        chips = W.ChipBar([str(s["id"]) for s in strats], multi=True, checked=[str(i) for i in chosen])
        for s in strats:
            chips.buttons[str(s["id"])].setText(s["name"])
        den, dfa = QLineEdit(p["desc_en"] or ""), QLineEdit(p["desc_fa"] or "")
        dfa.setLayoutDirection(Qt.RightToLeft)
        c.add(W.hbox(W.field(tr("Max exchanges"), mx), W.field(tr("Max devices"), md)),
              W.field(tr("Strategies included"), chips if strats else W.label(tr("no strategies yet"), "Small")),
              W.field(tr("Description (English)"), den), W.field(tr("Description (Persian)"), dfa))

        def data():
            return dict(name_en=en.text(), name_fa=fa.text(), price=price.value(), currency=cur.currentText(),
                        period_days=period.value(), seats=seats.value(), available=int(avail.isChecked()),
                        available_from=frm.text().strip() or None, available_until=until.text().strip() or None,
                        max_exchanges=mx.value(), max_devices=md.value(), desc_en=den.text(), desc_fa=dfa.text(),
                        **{k: int(t.isChecked()) for k, t in toggles.items()})

        def save():
            self.guard(e.save_plan, p["id"], data(), {int(x) for x in chips.selected()}, ok=tr("Plan saved."))

        c.add(W.hbox(W.button(tr("Save plan"), "download", "Primary", save),
                     W.button(tr("Preview in app"), "smartphone", on_click=lambda: self._preview(data())), "stretch"),
              "stretch")
        return c

    def _preview(self, d):
        fa = self.e.setting("ui.lang") == "fa"
        dlg = W.Dialog(self, tr("Preview in app"), 340)
        card = QFrame()
        card.setObjectName("Card")
        lay = W.vbox(margins=(14, 12, 14, 12))
        lay.addWidget(W.label(d["name_fa"] if fa else d["name_en"], "H2"))
        lay.addWidget(W.label(f"{d['price']:g} {d['currency']} / {d['period_days']} {tr('days')}", "Big"))
        lay.addWidget(W.muted(d["desc_fa"] if fa and d["desc_fa"] else d["desc_en"]))
        for k, label in FEATURES:
            lay.addWidget(W.wrap(W.hbox(W.icon_label("check" if d[k] else "x", T.SUCCESS if d[k] else W.pal().border),
                                        W.label(tr(label)), "stretch", spacing=6)))
        lay.addWidget(W.button(tr("Choose plan"), kind="Primary"))
        card.setLayout(lay)
        dlg.add(card)
        dlg.run(tr("Close"))


class PaymentsScreen(Screen):
    """Revenue, invoices (create / mark paid / cancel / review), chain watcher, methods, Telegram payment bot."""
    topics = ("payments", "settings")

    def build(self):
        e = self.e
        self.kp = W.hbox()
        self.root.addLayout(self.kp)
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        inv = W.Card(tr("Invoices"), "wallet", W.hbox(W.button(tr("Check payments now"), "refresh-cw", on_click=self._check),
                                                    W.button(tr("New invoice"), "plus", "Primary", self._new)))
        self.tbl = W.table(["Ref", "Member", "Plan", "Amount", "Network", "Status", "Created"], [], on_select=self._select)
        self.watch = W.label("", "Small")
        inv.add(self.tbl, self.watch)
        g.add(0, inv)
        right = W.vbox()
        self.detail = W.Card(tr("Invoice"), "file-text")
        self.dbody = W.vbox()
        self.detail.add(self.dbody)
        right.addWidget(self.detail)
        pm = W.Card(tr("Payment methods"), "credit-card")
        self.methods = []
        for m in e.payment_methods():
            on = W.Toggle(bool(m["enabled"]))
            addr = QLineEdit(m["address"] or "")
            addr.setPlaceholderText(tr("receiving address"))
            addr.setLayoutDirection(Qt.LeftToRight)
            conf = QSpinBox(minimum=1, maximum=200, value=m["min_confirmations"])
            conf.setPrefix(tr("conf") + " ")
            self.methods.append((m["id"], on, addr, conf))
            pm.add(W.hbox(W.label(f"{m['asset']} - {m['network']}", bold=True), "stretch", on), W.hbox(addr, conf))
        self.bsc = QLineEdit()
        self.bsc.setEchoMode(QLineEdit.Password)
        self.bsc.setPlaceholderText(tr("unchanged") if e.secret("bscscan.key") else tr("BscScan API key (for BEP20)"))
        pm.add(self.bsc, W.hbox(W.button(tr("Save methods"), "download", "Primary", self._save_methods), "stretch"),
               W.muted(tr("Each invoice gets a unique amount (e.g. 49.0003 USDT) so payments to your address are matched "
                          "automatically. TRC20 uses TronGrid, BEP20 uses BscScan.")))
        right.addWidget(pm)
        bot = W.Card(tr("Telegram payment bot"), "bot")
        self.ptoken = QLineEdit()
        self.ptoken.setEchoMode(QLineEdit.Password)
        self.ptoken.setPlaceholderText(tr("unchanged") if e.secret("telegram.paybot_token") else tr("Payment bot token"))
        self.ptoken.setLayoutDirection(Qt.LeftToRight)
        self.bot_state = W.label("", "Small", wrap_=True)
        bot.add(W.hbox(W.label(tr("Enabled")), "stretch", W.Toggle(e.flag("telegram.paybot_enabled"),
                                                                  lambda v: e.set_setting("telegram.paybot_enabled", v))),
                self.ptoken, W.label("/plans /link /status /pay /renew", "Mono"),
                W.hbox(W.button(tr("Save"), "download", on_click=self._save_bot),
                       W.button(tr("Test connection"), "play", on_click=self._test_bot), "stretch"), self.bot_state,
                W.muted(tr("The bot is another client of the same payment engine. Chats are not end-to-end encrypted: "
                           "invoice info only.")))
        right.addWidget(bot)
        right.addStretch(1)
        g.add(1, W.scroll(W.wrap(right)))
        self.sel, self.rows = None, []

    def refresh(self, topic):
        e = self.e
        e.expire_invoices()
        W.clear(self.kp)
        active = e.one("SELECT COUNT(DISTINCT account_id) n FROM v_active_subscription")["n"]
        members = e.one("SELECT COUNT(*) n FROM accounts a JOIN roles r ON r.id = a.role_id WHERE r.name <> 'Admin' "
                        "AND a.status = 'active'")["n"]
        pending = e.one("SELECT COUNT(*) n FROM invoices WHERE status IN ('awaiting','confirming','review','underpaid')")["n"]
        expiring = len(e.q(dbm.named_queries()["Q16"][1], {"days": 7}))
        for k, v, sub in (("Revenue (30 d)", f"{e.revenue_30d():,.2f} USDT", tr("paid invoices")),
                          ("Active subscriptions", str(active), tr("of {n} members", n=members)),
                          ("Pending invoices", str(pending), tr("awaiting payment or review")),
                          ("Expiring in 7 days", str(expiring), tr("renewal reminders"))):
            f = QFrame()
            f.setObjectName("Card")
            f.setLayout(W.vbox(W.label(tr(k), "Small"), W.label(ltr(v), "Big"), W.label(sub, "Small"),
                               spacing=0, margins=(10, 8, 10, 8)))
            self.kp.addWidget(f)
        self.rows = e.invoices()
        W.fill_table(self.tbl, [(i["ref"], ltr("@" + i["username"]), tr(i["plan"]), f"{i['amount']:.4f} {i['asset']}",
                                 i["network"], W.Badge(i["status"].upper()), local_time(i["created_at"], True))
                                for i in self.rows])
        svc = e.services.get("payments")
        self.watch.setText(tr("Chain watcher: {s}", s=svc.last_result if svc else "-"))
        self.bot_state.setText(tr("Payment bot is ON") if e.flag("telegram.paybot_enabled") else tr("Payment bot is OFF"))
        if self.sel not in [r["ref"] for r in self.rows]:
            self.sel = self.rows[0]["ref"] if self.rows else None
        self._render()

    def _select(self, r):
        if 0 <= r < len(self.rows):
            self.sel = self.rows[r]["ref"]
            self._render()

    def _render(self):
        d = self.dbody
        W.clear(d)
        i = next((r for r in self.rows if r["ref"] == self.sel), None)
        if not i:
            d.addWidget(W.empty(tr("No invoices yet.")))
            return
        d.addWidget(W.wrap(W.hbox(W.label(i["ref"], "Value"), "stretch", W.Badge(i["status"].upper()))))
        d.addWidget(W.kv_grid([("Member", "@" + i["username"]), ("Plan", i["plan"]), ("Amount", f"{i['amount']:.4f} {i['asset']}"),
                               ("Network", i["network"]), ("Confirmations", f"{i['confirmations']} / {i['min_confirmations']}"),
                               ("Pay-to address", i["pay_address"]), ("Tx hash", i["tx_hash"] or "-"),
                               ("Expires", local_time(i["expires_at"], True)), ("Client", i["client"])]))
        if i["status"] not in ("paid", "cancelled"):
            d.addWidget(W.wrap(W.hbox(W.button(tr("Mark paid (manual)"), "check", "Primary", lambda: self._paid(i["ref"])),
                                      W.button(tr("Cancel invoice"), "x", "Danger",
                                               lambda: self.guard(self.e.invoice_action, i["ref"], "cancel")), "stretch")))
        d.addWidget(W.muted(tr("Underpaid / late payments go to manual review.")))

    def _paid(self, ref):
        tx = W.ask_text(self, tr("Mark paid (manual)"), tr("Transaction hash (optional)"))
        if tx is not None:
            self.guard(self.e.invoice_action, ref, "paid", tx.strip() or None, ok=tr("Paid. The subscription started."))

    def _new(self):
        users = [u for u in self.e.users() if u["role"] != "Admin"]
        if not users:
            self.toast(tr("No members yet."), error=True)
            return
        d = W.Dialog(self, tr("New invoice"))
        u = d.combo(tr("Member"), [(f"@{x['username']}", x["id"]) for x in users])
        p = d.combo(tr("Plan"), [(f"{x['name_en']} - {x['price']:g} {x['currency']}", x["id"]) for x in self.e.plans()])
        m = d.combo(tr("Network"), [(f"{x['asset']} {x['network']}", x["id"]) for x in self.e.payment_methods() if x["enabled"]])
        out = {}

        def ok():
            try:
                out["inv"] = self.e.create_invoice(u.currentData(), p.currentData(), m.currentData())
            except (ValueError, TypeError) as ex:
                return tr(str(ex))
        if d.run(tr("Create"), ok):
            i = out["inv"]
            W.info(self, i["ref"], tr("Send exactly {a} to:", a=f"{i['amount']:.4f}") + f"\n{i['pay_address']}\n\n" +
                   tr("The chain watcher marks it paid automatically."))

    def _check(self):
        hub = self.win.svc
        if hub:
            self.watch.setText(tr("Checking..."))
            hub.check_payments()

    def _save_methods(self):
        for mid, on, addr, conf in self.methods:
            self.guard(self.e.save_payment_method, mid, on.isChecked(), addr.text(), conf.value())
        if self.bsc.text().strip():
            self.e.set_secret("bscscan.key", self.bsc.text().strip())
            self.bsc.clear()
        self.toast(tr("Saved."))

    def _save_bot(self):
        if self.ptoken.text().strip():
            self.e.set_secret("telegram.paybot_token", self.ptoken.text().strip())
            self.ptoken.clear()
            self.ptoken.setPlaceholderText(tr("unchanged"))
        self.toast(tr("Saved."))

    def _test_bot(self):
        from ...services.telegram import call
        tok = self.ptoken.text().strip() or self.e.secret("telegram.paybot_token")
        run_async(lambda: call(tok, "getMe"),
                  lambda r, err: self.bot_state.setText(str(err) if err else tr("Bot @{u} OK.", u=r["username"])))


class ExchangesScreen(Screen):
    """Enable exchanges, upload API docs, key guide, test a key, adapter status."""
    topics = ("exchanges",)

    def build(self):
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        lst = W.Card(tr("Supported exchanges"), "globe", W.button(tr("Add exchange"), "plus", on_click=self._add))
        self.tbl = W.table(["Exchange", "Markets", "API docs", "Adapter", "Members", "On"], [], on_select=self._select)
        lst.add(self.tbl)
        how = W.Card(tr("How it works"), "info")
        for i, t in enumerate(["You pick which exchanges to offer and enable them here.",
                               "You upload each exchange's API documentation (PDF, OpenAPI, or links).",
                               "Adapters are built and tested from the docs; Binance and Bybit are ready.",
                               "Members see only enabled exchanges and a short key-creation guide.",
                               "A member connects with API key and secret (trade only, withdrawals off)."], 1):
            how.add(W.wrap(W.hbox(W.label(num(i), bold=True), W.label(tr(t)), "stretch", spacing=8)))
        g.add(0, lst, how)
        self.detail = W.Card()
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))
        self.sel, self.rows = None, []

    def refresh(self, topic):
        self.rows = self.e.exchanges()
        data = []
        for x in self.rows:
            docs = json.loads(x["docs"] or "[]")
            col = {"ready": T.SUCCESS, "in_dev": T.WARNING}.get(x["adapter_status"], W.pal().muted)
            data.append((x["name"], x["markets"], (tr("{n} files", n=len(docs)) if docs else tr("missing"),
                                                   None if docs else W.pal().muted),
                         (tr({"ready": "Ready", "in_dev": "In dev", "none": "-"}[x["adapter_status"]]), col), x["members"],
                         W.Toggle(bool(x["enabled"]), lambda v, i=x["id"]: self._enable(i, v))))
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, data)
        self.tbl.blockSignals(False)
        if self.sel not in [x["id"] for x in self.rows]:
            self.sel = self.rows[0]["id"] if self.rows else None
        self._render()

    def _enable(self, eid, on):
        if self.guard(self.e.save_exchange, eid, enabled=int(on)) is None:
            self.refresh("exchanges")

    def _select(self, r):
        if 0 <= r < len(self.rows):
            self.sel = self.rows[r]["id"]
            self._render()

    def _render(self):
        d = self.dbody
        W.clear(d)
        x = next((r for r in self.rows if r["id"] == self.sel), None)
        if not x:
            return
        e = self.e
        d.addWidget(W.wrap(W.hbox(W.label(x["name"], "Title"), W.Badge("ACTIVE" if x["enabled"] else "HIDDEN"), "stretch")))
        d.addWidget(W.label(tr("API documentation"), "Title"))
        drop = W.button(tr("Upload PDF / JSON / MD"), "upload", on_click=lambda: self._upload(x["id"]))
        drop.setStyleSheet(f"border:1px dashed {W.pal().border}; min-height:36px; max-height:36px;")
        d.addWidget(drop)
        for i, doc in enumerate(json.loads(x["docs"] or "[]")):
            d.addWidget(W.wrap(W.hbox(W.icon_label("file-text"), W.label(f"{doc['file']}  {doc['size'] // 1024} KB", "Small"),
                                      "stretch", W.button("", "eye", "Ghost", lambda _=False, p=doc["path"]: _open(p), tr("Open")),
                                      W.button("", "trash-2", "Ghost", lambda _=False, i=i: e.remove_exchange_doc(x["id"], i),
                                               tr("Delete")), spacing=4)))
        link = QLineEdit(x["docs_link"] or "")
        link.setPlaceholderText(f"https://developers.{x['name'].lower()}.com/...")
        link.setLayoutDirection(Qt.LeftToRight)
        d.addWidget(W.field(tr("Docs link (optional)"), link))
        adapter = QComboBox()
        for k, t in (("none", "Not started"), ("in_dev", "In development"), ("ready", "Ready")):
            adapter.addItem(tr(t), k)
        adapter.setCurrentIndex(max(0, adapter.findData(x["adapter_status"])))
        pp = QCheckBox(tr("Passphrase required"))
        pp.setChecked(bool(x["passphrase_required"]))
        ip = QLineEdit(e.setting("exchange.server_ip"))
        ip.setPlaceholderText(tr("your server's public IP"))
        ip.setLayoutDirection(Qt.LeftToRight)
        d.addWidget(W.kv_grid([("Adapter status", adapter), ("Server IP to allow", ip), ("", pp)]))
        d.addWidget(W.label(tr("Permissions the member's key must have"), "Title"))
        for t, ok in (("Read", True), ("Spot and futures trading", True), ("Withdrawals must be OFF", False)):
            d.addWidget(W.wrap(W.hbox(W.icon_label("circle-check" if ok else "ban", T.SUCCESS if ok else T.DANGER),
                                      W.label(tr(t)), "stretch", spacing=6)))
        d.addWidget(W.label(tr("Key guide shown to members"), "Title"))
        gen = QPlainTextEdit(x["guide_en"] or tr("1. Open API Management on the exchange.\n2. Create a key; enable Reading "
                                                  "and Trading.\n3. Leave Withdrawals OFF; add the server IP.\n4. Paste the "
                                                  "key and secret in the app."))
        gfa = QPlainTextEdit(x["guide_fa"] or "")
        gfa.setLayoutDirection(Qt.RightToLeft)
        for w in (gen, gfa):
            w.setFixedHeight(80)
        d.addWidget(W.field(tr("English"), gen))
        d.addWidget(W.field(tr("Persian"), gfa))

        def save():
            if self.guard(e.save_exchange, x["id"], docs_link=link.text().strip(), adapter_status=adapter.currentData(),
                          passphrase_required=int(pp.isChecked()), guide_en=gen.toPlainText(), guide_fa=gfa.toPlainText()):
                e.set_setting("exchange.server_ip", ip.text().strip(), log=False)
                self.toast(tr("Saved."))
        d.addWidget(W.wrap(W.hbox(W.button(tr("Test a key"), "play", on_click=lambda: self._test_key(x)),
                                  W.button(tr("Save exchange"), "download", "Primary", save), "stretch")))
        d.addWidget(W.muted(tr("Testing a key checks its permissions on the exchange (read / trade / withdrawals). Keys "
                               "that can withdraw are refused. Use testnet keys to test safely.")))

    def _upload(self, eid):
        fns, _ = QFileDialog.getOpenFileNames(self, tr("API documentation"), "", "Docs (*.pdf *.json *.yaml *.yml *.md *.txt)")
        for fn in fns:
            self.guard(self.e.add_exchange_doc, eid, Path(fn))
        if fns:
            self.toast(tr("Uploaded."))

    def _add(self):
        d = W.Dialog(self, tr("Add exchange"))
        n = d.line(tr("Name"))
        m = d.line(tr("Markets"), "spot")
        if d.run(tr("Create"), lambda: None if n.text().strip() else tr("Name is required")):
            self.guard(self.e.add_exchange, n.text(), m.text())

    def _test_key(self, x):
        from ...services.exchanges import check_key
        d = W.Dialog(self, tr("Test a key") + f" - {x['name']}")
        k = d.line(tr("API key"), ltr_=True)
        s = d.line(tr("API secret"), password=True, ltr_=True)
        tn = QCheckBox(tr("Testnet key"))
        tn.setChecked(True)
        d.add(tn)
        if not d.run(tr("Test")):
            return
        name, key, sec, test = x["name"], k.text().strip(), s.text().strip(), tn.isChecked()
        self.toast(tr("Testing..."))
        run_async(lambda: check_key(name, key, sec, test),
                  lambda r, err: W.info(self, tr("Test a key"), str(err) if err else tr("Key OK: {p}", p=json.dumps(r)),
                                        error=bool(err)))


def _open(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open" if sys.platform.startswith("linux") else "open", path])
