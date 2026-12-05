"""Screens 7-9: Users, Roles and PC access, Access codes."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QComboBox, QDateEdit, QDoubleSpinBox, QFrame, QGridLayout, QInputDialog,
                               QLabel, QLineEdit, QMessageBox, QSpinBox, QWidget)

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from .base import Screen

USER_FILTERS = ["All", "Active", "Pending", "Suspended", "Banned", "PC users"]


class UsersScreen(Screen):
    topics = ("users",)

    def build(self):
        self.filter = "All"
        self.query = ""
        self.sel = "reza_m"
        self.bar_holder = W.hbox()
        self.root.addLayout(self.bar_holder)
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        self.list_card = W.Card(tr("Users"), "users")
        self.tbl = W.table(["Name", "Username", "Role", "Plan", "Status", "Seen", "Auto", "PC"], [],
                           on_select=self._select)
        self.list_card.add(self.tbl)
        g.add(0, self.list_card)
        self.detail = W.Card(tr("User detail"), "user")
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))
        self.refresh("init")

    def _counts(self):
        u = self.store.users
        return {"All": len(u), "Active": sum(x.status == "ACTIVE" for x in u),
                "Pending": sum(x.status == "PENDING" for x in u), "Suspended": sum(x.status == "SUSPENDED" for x in u),
                "Banned": sum(x.status == "BANNED" for x in u), "PC users": sum(x.pc for x in u)}

    def _filtered(self):
        f, q = self.filter, self.query.lower()
        out = []
        for u in self.store.users:
            ok = (f == "All" or (f == "PC users" and u.pc) or u.status == f.upper())
            if ok and (not q or q in u.name.lower() or q in u.username.lower()):
                out.append(u)
        return out

    def refresh(self, topic):
        # filter bar with counts
        while self.bar_holder.count():
            it = self.bar_holder.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        c = self._counts()
        bar = W.ChipBar(USER_FILTERS, self.filter)
        for k, b in bar.buttons.items():
            b.setText(f"{tr(k)} {num(c[k])}")
        bar.changed.connect(self._set_filter)
        self.bar_holder.addWidget(bar, 1)
        search = QLineEdit(self.query, placeholderText=tr("Search users"))
        search.setFixedWidth(200)
        search.textChanged.connect(self._search)
        self.bar_holder.addWidget(search)
        self._rows = self._filtered()
        rows = []
        for u in self._rows:
            rows.append((u.name, ltr("@" + u.username), tr({"Member": "Mbr", "PC trader": "PC"}.get(u.role, u.role)),
                         tr(u.plan), W.Badge(u.status), tr(u.seen), u.auto, ("PC", W.pal().accent) if u.pc else "-"))
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, rows)
        self.tbl.blockSignals(False)
        self._render()

    def _search(self, t):
        self.query = t
        self._rows = self._filtered()
        W.fill_table(self.tbl, [(u.name, ltr("@" + u.username), tr(u.role), tr(u.plan), W.Badge(u.status), tr(u.seen),
                                 u.auto, "PC" if u.pc else "-") for u in self._rows])

    def _set_filter(self, f):
        self.filter = f
        self.refresh("users")

    def _select(self, r):
        if 0 <= r < len(self._rows):
            self.sel = self._rows[r].username
            self._render()

    def _render(self):
        d = self.dbody
        while d.count():
            it = d.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        u = self.store.user(self.sel)
        if not u:
            return
        av = QLabel(u.name[:1])
        av.setFixedSize(34, 34)
        av.setAlignment(Qt.AlignCenter)
        av.setStyleSheet(f"background:{W.pal().accent}; color:white; border-radius:17px; font-weight:700; font-size:14px;")
        d.addWidget(W.wrap(W.hbox(av, W.wrap(W.vbox(W.label(u.name, bold=True), W.label(ltr("@" + u.username), "Muted"),
                                                    spacing=0)), "stretch", W.Badge(u.status))))
        d.addWidget(W.kv_grid([("Role / plan", f"{tr(u.role)} / {tr(u.plan)}"),
                               ("Joined", tr("{d} via code {c}", d=u.joined, c=u.via_code)),
                               ("Devices", u.devices), ("Exchange", u.exchange),
                               ("Auto-trade", tr("ON, min score 60") if u.auto != "-" else tr("off"))]))
        d.addWidget(W.hairline())
        d.addWidget(W.label(tr("Restrictions"), "Title"))
        r = u.restrictions
        set_ = lambda k: (lambda v: self.store.set_restriction(u.username, k, v))
        d.addWidget(W.toggle_row(tr("Can connect exchange"), r["exchange"], set_("exchange"), "globe"))
        d.addWidget(W.toggle_row(tr("Can use auto-trade"), r["autotrade"], set_("autotrade"), "zap"))
        d.addWidget(W.toggle_row(tr("Can use PC client"), r["pc_client"], set_("pc_client"), "monitor"))
        d.addWidget(W.toggle_row(tr("Read-only (no copy levels)"), r["read_only"], set_("read_only"), "eye"))
        d.addWidget(W.toggle_row(tr("Hide arbitrage"), r["hide_arb"], set_("hide_arb"), "arrow-left-right"))
        strat = QLineEdit(r["strategies"])
        strat.editingFinished.connect(lambda: self.store.set_restriction(u.username, "strategies", strat.text()))
        dev = QSpinBox(minimum=1, maximum=10, value=r["max_devices"])
        dev.valueChanged.connect(set_("max_devices"))
        delay = QSpinBox(maximum=3600, value=r["delay"], suffix=" s")
        delay.valueChanged.connect(set_("delay"))
        cap = QDoubleSpinBox(decimals=1, maximum=10, value=r["risk_cap"], suffix=" %")
        cap.valueChanged.connect(set_("risk_cap"))
        ends = QLineEdit(r["access_ends"])
        ends.editingFinished.connect(lambda: self.store.set_restriction(u.username, "access_ends", ends.text()))
        d.addWidget(W.kv_grid([("Strategies allowed", strat), ("Max devices", dev), ("Signal delay", delay),
                               ("Auto-trade risk cap", cap), ("Access ends", ends)]))
        d.addWidget(W.muted(tr("Restrictions combine with plan features; the stricter rule wins.")))
        d.addWidget(W.hairline())
        d.addWidget(W.label(tr("Actions"), "Title"))
        grid = QGridLayout()
        grid.setSpacing(6)
        acts = [("Rename", "pencil", "", self._rename), ("Reset password", "refresh-cw", "", self._reset),
                ("Kick (sign out)", "log-out", "", lambda: self._act("kick")),
                ("Unsuspend" if u.status == "SUSPENDED" else "Suspend", "clock", "", lambda: self._act("suspend")),
                ("Send message", "message-square", "", self._message),
                ("View activity", "eye", "", lambda: self.win.go("settings")),
                ("Revoke keys", "key-round", "", lambda: self._act("revoke_keys")),
                ("Unban" if u.status == "BANNED" else "BAN user", "ban", "Danger", self._ban)]
        for i, (t, ic, k, fn) in enumerate(acts):
            grid.addWidget(W.button(tr(t), ic, k, fn), i // 2, i % 2)
        d.addLayout(grid)
        d.addWidget(W.button(tr("Delete account and keys"), "trash-2", "Danger", self._delete))
        d.addWidget(W.muted(tr("Every action is written to the audit log. Kick ends sessions; the member may sign in "
                               "again. Ban blocks sign-in, pauses auto-trade, can revoke keys.")))

    def _act(self, a, arg=""):
        self.store.user_action(self.sel, a, arg)
        self.win.toast(tr("Done. Logged to the audit log."))

    def _rename(self):
        u = self.store.user(self.sel)
        t, ok = QInputDialog.getText(self, tr("Rename"), tr("Display name"), text=u.name)
        if ok and t.strip():
            self._act("rename", t.strip())

    def _reset(self):
        code = self.store.user_action(self.sel, "reset")
        QMessageBox.information(self, tr("Reset password"),
                                tr("One-time login code for @{u} (valid 10 minutes):\n\n{c}\n\n"
                                   "Old sessions were ended. The member must set a new password.", u=self.sel, c=code))

    def _message(self):
        t, ok = QInputDialog.getText(self, tr("Send message"), tr("Message (stored encrypted)"))
        if ok and t.strip():
            self._act("message")

    def _ban(self):
        u = self.store.user(self.sel)
        if u.status == "BANNED":
            self._act("ban")
            return
        t, ok = QInputDialog.getText(self, tr("BAN user"), tr("Reason"))
        if ok:
            self._act("ban", t.strip())

    def _delete(self):
        if QMessageBox.question(self, tr("Delete account and keys"),
                                tr("Delete @{u} and their stored exchange keys? This cannot be undone.", u=self.sel)) \
                == QMessageBox.Yes:
            self.store.user_action(self.sel, "delete")
            self.sel = self.store.users[0].username


class RolesScreen(Screen):
    """Screen 8: permission matrix, PC client preview, create PC access."""

    def build(self):
        g = W.Grid([3, 2, 2])
        self.root.addWidget(g, 1)
        mat = W.Card(tr("Roles and permissions"), "lock", W.label(tr("admin sets what each role can do"), "Muted"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(3)
        grid.addWidget(W.label(tr("Permission"), "Small"), 0, 0)
        for j, r in enumerate(self.store.roles):
            grid.addWidget(W.label(tr(r), "Small"), 0, j + 1, alignment=Qt.AlignCenter)
        row = 1
        for section, perms in self.store.permissions:
            grid.addWidget(W.label(tr(section), "Section"), row, 0)
            row += 1
            for name, vals in perms:
                grid.addWidget(W.label(tr(name)), row, 0)
                for j, v in enumerate(vals):
                    if j == 3:  # custom role cells are editable
                        t = W.Toggle(bool(v), lambda on, n=name: self.store.log("admin", f"role Custom {n}={on}"))
                        grid.addWidget(t, row, j + 1, alignment=Qt.AlignCenter)
                    else:
                        grid.addWidget(W.icon_label("check" if v else "x", T.SUCCESS if v else W.pal().border),
                                       row, j + 1, alignment=Qt.AlignCenter)
                row += 1
        mat.add(grid, W.muted(tr("Custom role cells are editable toggles. Per-user overrides sit in Users > Restrictions.")),
                "stretch")
        g.add(0, W.scroll(mat))

        prev = W.Card(tr("PC client access (restricted)"), "monitor")
        prev.add(W.muted(tr("A PC trader runs the same program in client mode. They see only what you allow, "
                            "and use their own MT5.")))
        for t, ic, allowed in (("Auto-trade", "zap", 1), ("Signals", "radio", 1), ("My account", "user", 1),
                               ("Settings", "settings", 1), ("Strategies", "layers", 0), ("Models", "box", 0),
                               ("Users", "users", 0)):
            prev.add(W.wrap(W.hbox(W.icon_label(ic if allowed else "lock", W.pal().text if allowed else W.pal().border),
                                   W.label(tr(t), color=None if allowed else W.pal().muted), "stretch", spacing=6)))
        prev.add(W.label(tr("Allowed panels"), "Title"),
                 W.muted(tr("Auto-trade (MT5), Signals (read), My account, Settings")),
                 W.label(tr("Locked by admin"), "Title"), W.muted(tr("Strategies, Models, Users...")),
                 W.button(tr("Open PC client preview"), "monitor", on_click=self._open_client), "stretch")
        g.add(1, prev)

        form = W.Card(tr("Create PC access"), "plus")
        self.u = QLineEdit("omid_r2")
        self.plan = QComboBox()
        self.plan.addItems([tr(p.name_en) for p in self.store.plans])
        self.plan.setCurrentIndex(1)
        self.ends = QLineEdit("2027-01-10")
        self.panels = W.ChipBar(["Signals", "Strategies (view)", "Models"], multi=True, checked=["Signals"])
        self.maxdev = QSpinBox(minimum=1, maximum=5, value=1)
        self.minver = QLineEdit("1.0.0")
        form.add(W.field(tr("Username"), self.u), W.field(tr("Role"), W.label(tr("PC trader"), "Value")),
                 W.field(tr("Plan"), self.plan), W.field(tr("Access ends"), self.ends),
                 W.field(tr("Extra panels allowed"), self.panels), W.field(tr("Max PC devices"), self.maxdev),
                 W.field(tr("Min app version"), self.minver),
                 W.button(tr("Create and show login code"), "key-round", "Primary", self._create),
                 W.muted(tr("The PC trader signs in with username and password. Their MT5 login never leaves their PC. "
                            "Admin can revoke the PC device any time.")), "stretch")
        g.add(2, form)

    def _create(self):
        name = self.u.text().strip()
        if not name:
            return
        code = self.store.create_pc_user(name, self.store.plans[self.plan.currentIndex()].name_en, self.ends.text(),
                                         self.panels.selected())
        QMessageBox.information(self, tr("Create PC access"),
                                tr("PC access created for @{u}.\nOne-time login code (valid 10 minutes): {c}", u=name, c=code))

    def _open_client(self):
        from ..shell import MainWindow
        w = MainWindow(self.store, client_mode=True)
        w.setAttribute(Qt.WA_DeleteOnClose)
        w.show()
        self.win._client_preview = w


class AccessCodesScreen(Screen):
    """Screen 9: generate, view, copy, revoke codes; typed-code join flow (no QR)."""
    topics = ("codes",)

    def build(self):
        g = W.Grid([2, 3, 2])
        self.root.addWidget(g, 1)
        gen = W.Card(tr("Generate access code"), "key-round")
        self.lbl = QLineEdit("Friends batch 4")
        self.role = QComboBox()
        self.role.addItems([tr("Member"), tr("PC trader")])
        self.uses = QComboBox()
        self.uses.addItems([tr("Single use"), "5", "20", "100"])
        self.exp = QComboBox()
        self.exp.addItems([tr("7 days"), tr("1 day"), tr("30 days")])
        self.approval = W.Segmented(["Auto-approve", "Manual"], "Auto-approve")
        gen.add(W.field(tr("Label"), self.lbl), W.hbox(W.field(tr("Role"), self.role), W.field(tr("Uses"), self.uses)),
                W.hbox(W.field(tr("Expires"), self.exp), W.field(tr("Approval"), self.approval)),
                W.field(tr("Unlocks strategies"), W.ChipBar(["Pairs Spread", "US30 Pullback", "BTC Momentum"], multi=True,
                                                            checked=["Pairs Spread"])),
                W.field(tr("Plan on join"), W.Segmented(["None", "Basic", "Pro", "Elite"], "None")),
                W.toggle_row(tr("Allow crypto exchange panel"), True),
                W.button(tr("Generate code"), "plus", "Primary", self._gen), "stretch")
        g.add(0, gen)
        self.list = W.Card(tr("All codes"), "list")
        self.tbl = W.table(["Code", "Label", "Uses", "Expires", "Status", ""], [], row_h=30)
        self.list.add(self.tbl)
        g.add(1, self.list)
        how = W.Card(tr("How people join and sign in"), "info")
        for n, t, body in (("1", "Admin creates a code", "Generate on this screen. Only you can view or revoke codes. "
                                                         "Codes are never emailed."),
                           ("2", "Member joins in the app", "Opens the app, taps Enter access code. Types the code "
                                                            "(e.g. 7KQ-4M9-X2P). Creates username and password."),
                           ("3", "Returning sign-in", "Username + password, or biometrics. New phone / forgot password: "
                                                      "one-time login code from Users panel.")):
            f = QFrame()
            f.setObjectName("Row")
            f.setLayout(W.vbox(W.label(f"{num(n)}  {tr(t)}", bold=True), W.muted(tr(body)), spacing=2, margins=(8, 6, 8, 6)))
            how.add(f)
        big = W.label(ltr("7KQ-4M9-X2P"), "Big")
        big.setAlignment(Qt.AlignCenter)
        otc = W.label(ltr("482 - 913"), "Big")
        otc.setAlignment(Qt.AlignCenter)
        how.add(big, W.label(tr("Access code"), "Small"), otc, W.label(tr("One-time login code (valid 10 minutes)"), "Small"),
                W.muted(tr("No QR codes are used for sign-up or sign-in. Codes are typed or pasted, which keeps the flow "
                           "simple and works on every device.")), "stretch")
        g.add(2, how)
        self.refresh("init")

    def refresh(self, topic):
        rows = []
        for c in self.store.codes:
            actions = W.wrap(W.hbox(
                W.button("", "copy", "Ghost", lambda _=False, c=c: self._copy(c.code), tip=tr("Copy")),
                W.button(tr("Revoke"), kind="Danger", on_click=lambda _=False, c=c: self.store.revoke_code(c.code))
                if c.status in ("NEW", "ACTIVE") else None, spacing=4))
            rows.append(((ltr(c.code), W.pal().text), c.label, f"{num(c.used)}/{num(c.max_uses)}", tr(c.expires),
                         W.Badge(c.status), actions))
        W.fill_table(self.tbl, rows)
        self.list.findChild(QLabel, "Title").setText(f"{tr('All codes')}  {num(len(rows))}")

    def _copy(self, code):
        QGuiApplication.clipboard().setText(code)
        self.win.toast(tr("Code copied."))

    def _gen(self):
        uses = {0: 1, 1: 5, 2: 20, 3: 100}[self.uses.currentIndex()]
        days = {0: 7, 1: 1, 2: 30}[self.exp.currentIndex()]
        c = self.store.generate_code(self.lbl.text(), ["Member", "PC trader"][self.role.currentIndex()], uses, days)
        self.win.toast(tr("New code {c} (stored hashed + encrypted).", c=c.code), 4000)
