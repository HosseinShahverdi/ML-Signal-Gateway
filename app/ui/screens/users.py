"""Users, Roles and PC access, Access codes - real accounts in the database."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QFrame, QGridLayout, QLabel, QLineEdit, QSpinBox

from ...core import tokens as T
from ...core.i18n import ltr, num, tr
from .. import widgets as W
from .base import Screen, local_time

USER_FILTERS = [("all", "All"), ("active", "Active"), ("pending", "Pending"), ("suspended", "Suspended"),
                ("banned", "Banned"), ("pc", "PC users")]
ROLE_NAMES = ["Admin", "Member", "PC trader"]


def _one_time_code_box(parent, title: str, who: str, code: str, extra: str = "") -> None:
    W.info(parent, title, tr("One-time login code for {u} (valid 10 minutes):", u=who) + f"\n\n{code}\n\n" + extra)


class UsersScreen(Screen):
    topics = ("users",)

    def build(self):
        self.filter, self.sel, self.rows = "all", None, []
        self.bar_holder = W.hbox()
        self.root.addLayout(self.bar_holder)
        g = W.Grid([3, 2])
        self.root.addWidget(g, 1)
        self.list_card = W.Card(tr("Users"), "users", W.button(tr("Add user"), "plus", "Primary", self._add))
        self.tbl = W.table(["Name", "Username", "Role", "Plan", "Status", "Seen", "Devices", "Exchanges"], [],
                           on_select=self._select)
        self.list_card.add(self.tbl)
        g.add(0, self.list_card)
        self.detail = W.Card(tr("User detail"), "user")
        self.dbody = W.vbox()
        self.detail.add(self.dbody, "stretch")
        g.add(1, W.scroll(self.detail))
        self.search = QLineEdit(placeholderText=tr("Search users"))
        self.search.setFixedWidth(220)
        self.search.textChanged.connect(lambda _t: self.refresh("users"))

    def refresh(self, topic):
        W.clear(self.bar_holder)
        c = self.e.user_counts()
        bar = W.ChipBar([k for k, _ in USER_FILTERS], self.filter)
        for k, label in USER_FILTERS:
            bar.buttons[k].setText(f"{tr(label)} {num(c.get(k, 0))}")
        bar.changed.connect(self._set_filter)
        self.bar_holder.addWidget(bar, 1)
        self.search.setParent(None)
        self.bar_holder.addWidget(self.search)
        self.rows = self.e.users(None if self.filter == "all" else self.filter, self.search.text())
        data = [(u["display_name"], ltr("@" + u["username"]), tr(u["role"]), tr(u["plan"] or "-"), W.Badge(u["status"].upper()),
                 local_time(u["last_seen_at"]) if u["last_seen_at"] else "-", u["devices"], u["exchanges"])
                for u in self.rows]
        self.tbl.blockSignals(True)
        W.fill_table(self.tbl, data)
        self.tbl.blockSignals(False)
        if self.sel not in [u["id"] for u in self.rows]:
            self.sel = self.rows[0]["id"] if self.rows else None
        self._render()

    def _set_filter(self, f):
        self.filter = f
        self.refresh("users")

    def _select(self, r):
        if 0 <= r < len(self.rows):
            self.sel = self.rows[r]["id"]
            self._render()

    def _render(self):
        d = self.dbody
        W.clear(d)
        u = self.e.user(self.sel) if self.sel else None
        if not u:
            d.addWidget(W.empty(tr("No users match.")))
            return
        e = self.e
        av = QLabel(u["display_name"][:1].upper())
        av.setFixedSize(34, 34)
        av.setAlignment(Qt.AlignCenter)
        av.setStyleSheet(f"background:{W.pal().accent}; color:white; border-radius:17px; font-weight:700; font-size:14px;")
        d.addWidget(W.wrap(W.hbox(av, W.wrap(W.vbox(W.label(u["display_name"], bold=True),
                                                    W.label(ltr("@" + u["username"]), "Muted"), spacing=0)),
                                  "stretch", W.Badge(u["status"].upper()))))
        sub = e.subscription(u["id"])
        code = e.one("SELECT label FROM access_codes WHERE id = ?", (u["joined_via_code_id"],)) if u["joined_via_code_id"] else None
        n_keys = e.one("SELECT COUNT(*) n FROM exchange_connections WHERE account_id = ?", (u["id"],))["n"]
        prof = e.one("SELECT * FROM autotrade_profiles WHERE account_id = ?", (u["id"],))
        role = QComboBox()
        for r in e.roles():
            role.addItem(tr(r["name"]), r["name"])
        role.setCurrentIndex(max(0, role.findData(u["role"])))
        role.currentIndexChanged.connect(lambda _i: self.guard(e.set_role, u["id"], role.currentData(), ok=tr("Saved.")))
        d.addWidget(W.kv_grid([
            ("Role", role), ("Plan", f"{sub['plan']} {tr('until')} {sub['ends_at'][:10]}" if sub else tr("none")),
            ("Joined", local_time(u["created_at"], True) + (f" · {code['label']}" if code else "")),
            ("Exchange keys", str(n_keys)),
            ("Auto-trade", tr("ON, min score {s}", s=prof["min_score"]) if prof and prof["enabled"] else tr("off"))]))
        if u["status"] == "pending":
            d.addWidget(W.button(tr("Approve account"), "check", "Primary",
                                 lambda: self.guard(e.set_status, u["id"], "active", ok=tr("Approved."))))
        d.addWidget(W.hairline())
        d.addWidget(W.label(tr("Restrictions"), "Title"))
        r = e.restrictions(u["id"])
        setr = lambda k: (lambda v: e.set_restriction(u["id"], k, "1" if v is True else ("" if v is False else str(v))))
        d.addWidget(W.toggle_row(tr("Block exchange connection"), r.get("no_exchange_connect") == "1",
                                 setr("no_exchange_connect"), "globe"))
        d.addWidget(W.toggle_row(tr("Block auto-trade"), r.get("no_autotrade") == "1", setr("no_autotrade"), "zap"))
        d.addWidget(W.toggle_row(tr("Block PC client"), r.get("no_pc_client") == "1", setr("no_pc_client"), "monitor"))
        d.addWidget(W.toggle_row(tr("Read-only (no copy levels)"), r.get("read_only") == "1", setr("read_only"), "eye"))
        d.addWidget(W.toggle_row(tr("Hide arbitrage"), r.get("hide_arbitrage") == "1", setr("hide_arbitrage"), "arrow-left-right"))
        strat = QLineEdit(r.get("strategy_allow_list", ""))
        strat.setPlaceholderText(tr("all (comma-separated keys to limit)"))
        strat.editingFinished.connect(lambda: e.set_restriction(u["id"], "strategy_allow_list", strat.text().strip()))
        dev = QSpinBox(minimum=0, maximum=20, value=int(r.get("max_devices", 0) or 0))
        dev.setSpecialValueText(tr("plan default"))
        dev.valueChanged.connect(lambda v: e.set_restriction(u["id"], "max_devices", str(v) if v else ""))
        delay = QSpinBox(maximum=3600, value=int(r.get("signal_delay_s", 0) or 0), suffix=" s")
        delay.valueChanged.connect(lambda v: e.set_restriction(u["id"], "signal_delay_s", str(v)))
        cap = QDoubleSpinBox(decimals=1, maximum=10, value=float(r.get("autotrade_risk_cap_pct", 0) or 0), suffix=" %")
        cap.setSpecialValueText(tr("no cap"))
        cap.valueChanged.connect(lambda v: e.set_restriction(u["id"], "autotrade_risk_cap_pct", str(v) if v else ""))
        ends = QLineEdit(r.get("access_ends", ""))
        ends.setPlaceholderText("YYYY-MM-DD")
        ends.editingFinished.connect(lambda: e.set_restriction(u["id"], "access_ends", ends.text().strip()))
        d.addWidget(W.kv_grid([("Strategies allowed", strat), ("Max devices", dev), ("Signal delay", delay),
                               ("Auto-trade risk cap", cap), ("Access ends", ends)]))
        d.addWidget(W.muted(tr("Restrictions combine with plan features; the stricter rule wins.")))
        d.addWidget(W.hairline())
        d.addWidget(W.label(tr("Actions"), "Title"))
        grid = QGridLayout()
        grid.setSpacing(6)
        st = u["status"]
        acts = [("Rename", "pencil", "", self._rename), ("Reset password", "refresh-cw", "", self._reset),
                ("Kick (sign out)", "log-out", "", lambda: self.guard(e.kick, u["id"], ok=tr("Sessions ended."))),
                ("Unsuspend" if st == "suspended" else "Suspend", "clock", "",
                 lambda: self.guard(e.set_status, u["id"], "active" if st == "suspended" else "suspended", ok=tr("Saved."))),
                ("Grant plan", "credit-card", "", self._grant), ("Send message", "message-square", "", self._message),
                ("View activity", "eye", "", self._activity), ("Telegram link code", "send", "", self._tg_code),
                ("Revoke keys", "key-round", "", lambda: self.guard(e.revoke_keys, u["id"], ok=tr("Keys removed."))),
                ("Unban" if st == "banned" else "BAN user", "ban", "Danger", self._ban)]
        for i, (t, ic, k, fn) in enumerate(acts):
            grid.addWidget(W.button(tr(t), ic, k, fn), i // 2, i % 2)
        d.addLayout(grid)
        d.addWidget(W.button(tr("Delete account and keys"), "trash-2", "Danger", self._delete))
        d.addWidget(W.muted(tr("Every action is written to the audit log. Kick ends sessions; the member may sign in "
                               "again. Ban blocks sign-in, pauses auto-trade, can revoke keys.")))

    # -- actions ----------------------------------------------------------------------------
    def _add(self):
        d = W.Dialog(self, tr("Add user"))
        un = d.line(tr("Username"), ltr_=True)
        dn = d.line(tr("Display name"))
        role = d.combo(tr("Role"), [(tr(r["name"]), r["name"]) for r in self.e.roles()], "Member")
        pw = d.line(tr("Password (8+ characters, leave empty to send a one-time code)"), password=True)
        out = {}

        def ok():
            try:
                out["id"] = self.e.create_account(un.text(), dn.text(), role.currentData(), pw.text() or None,
                                                  must_change=not pw.text())
            except ValueError as ex:
                return tr(str(ex))
        if d.run(tr("Create"), ok):
            self.sel = out["id"]
            if not pw.text():
                _one_time_code_box(self, tr("Add user"), "@" + un.text(), self.e.issue_login_code(out["id"], "new_device"),
                                   tr("The user signs in with this code and then sets a password."))

    def _rename(self):
        u = self.e.user(self.sel)
        t = W.ask_text(self, tr("Rename"), tr("Display name"), u["display_name"])
        if t and t.strip():
            self.e.rename(self.sel, t.strip())

    def _reset(self):
        u = self.e.user(self.sel)
        if W.confirm(self, tr("Reset password"), tr("End all sessions of @{u} and create a one-time login code?", u=u["username"])):
            _one_time_code_box(self, tr("Reset password"), "@" + u["username"], self.e.reset_password(self.sel),
                               tr("Old sessions were ended. The member must set a new password."))

    def _grant(self):
        d = W.Dialog(self, tr("Grant plan"))
        plan = d.combo(tr("Plan"), [(f"{p['name_en']} ({p['period_days']} {tr('days')})", p["id"]) for p in self.e.plans()])
        days = QSpinBox(minimum=1, maximum=3650, value=30)
        d.add(W.field(tr("Days"), days))
        if d.run(tr("Grant")):
            self.guard(self.e.grant_plan, self.sel, plan.currentData(), days.value(), ok=tr("Saved."))

    def _message(self):
        d = W.Dialog(self, tr("Send message"))
        t = d.text(tr("Message (stored encrypted)"))
        if d.run(tr("Send"), lambda: None if t.toPlainText().strip() else tr("Message is empty")):
            self.guard(self.e.send_message, self.sel, t.toPlainText().strip(), ok=tr("Sent."))

    def _activity(self):
        u = self.e.user(self.sel)
        rows = self.e.audit_rows(200, f"@{u['username']}")
        logins = self.e.q("SELECT created_at, success FROM login_attempts WHERE username = ? ORDER BY id DESC LIMIT 20",
                          (u["username"],))
        d = W.Dialog(self, tr("View activity") + f" @{u['username']}", 720)
        t = W.table(["Time", "By", "Action", "Detail"], [(local_time(r["created_at"], True), r["actor"], r["action"],
                                                          r["detail"] or "") for r in rows])
        t.setMinimumHeight(260)
        t2 = W.table(["Time", "Sign-in"], [(local_time(r["created_at"], True), (tr("ok"), T.SUCCESS) if r["success"]
                                            else (tr("failed"), T.DANGER)) for r in logins])
        t2.setMinimumHeight(140)
        msgs = self.e.messages_for(self.sel)
        d.add(t, W.label(tr("Sign-ins"), "Title"), t2, W.label(tr("Messages sent"), "Title"),
              W.muted("\n".join(f"{local_time(a, True)}  {b}" for a, b in msgs[:10]) or tr("none")))
        d.run(tr("Close"))

    def _tg_code(self):
        u = self.e.user(self.sel)
        code = self.e.issue_login_code(self.sel, "new_device")
        W.info(self, tr("Telegram link code"), tr("Send this to the member. In the payment bot they type:") +
               f"\n\n/link {code}\n\n" + tr("Valid 10 minutes. Links @{u} to their Telegram.", u=u["username"]))

    def _ban(self):
        u = self.e.user(self.sel)
        if u["status"] == "banned":
            self.guard(self.e.set_status, self.sel, "active", ok=tr("Unbanned."))
            return
        reason = W.ask_text(self, tr("BAN user"), tr("Reason"))
        if reason is not None:
            self.guard(self.e.set_status, self.sel, "banned", reason, ok=tr("Banned. Sessions ended and auto-trade paused."))

    def _delete(self):
        u = self.e.user(self.sel)
        if W.confirm(self, tr("Delete account and keys"),
                     tr("Delete @{u} and their stored exchange keys? This cannot be undone.", u=u["username"])):
            if self.guard(self.e.delete_user, self.sel, ok=tr("Deleted.")):
                self.sel = None


class RolesScreen(Screen):
    """Permission matrix (editable), PC client preview, create PC access."""
    topics = ("users",)

    def build(self):
        g = W.Grid([3, 2, 2])
        self.root.addWidget(g, 1)
        self.mat = W.Card(tr("Roles and permissions"), "lock", W.button(tr("Add role"), "plus", on_click=self._add_role))
        self.grid_holder = W.vbox()
        self.mat.add(self.grid_holder, W.muted(tr("Admin always has every permission. Other roles are editable. Per-user "
                                                  "overrides sit in Users > Restrictions.")), "stretch")
        g.add(0, W.scroll(self.mat))
        prev = W.Card(tr("PC client access (restricted)"), "monitor")
        prev.add(W.muted(tr("A PC trader signs in to this program with their own account. They see only the panels "
                            "their role and overrides allow, and use their own MT5.")))
        for t, ic, allowed in (("Auto-trade", "zap", 1), ("Signals", "radio", 1), ("My account", "user", 1),
                               ("Settings", "settings", 1), ("Strategies", "layers", 0), ("Models", "box", 0)):
            prev.add(W.wrap(W.hbox(W.icon_label(ic if allowed else "lock", W.pal().text if allowed else W.pal().border),
                                   W.label(tr(t), color=None if allowed else W.pal().muted), "stretch", spacing=6)))
        prev.add(W.button(tr("Open PC client preview"), "monitor", on_click=self._open_client), "stretch")
        g.add(1, prev)
        form = W.Card(tr("Create PC access"), "plus")
        self.u = QLineEdit()
        self.u.setLayoutDirection(Qt.LeftToRight)
        self.plan = QComboBox()
        self.ends = QLineEdit()
        self.ends.setPlaceholderText("YYYY-MM-DD")
        self.panels = W.ChipBar(["signals", "strategies", "models"], multi=True, checked=["signals"])
        for k, t in (("signals", "Signals"), ("strategies", "Strategies (view)"), ("models", "Models")):
            self.panels.buttons[k].setText(tr(t))
        self.maxdev = QSpinBox(minimum=1, maximum=5, value=1)
        form.add(W.field(tr("Username"), self.u), W.field(tr("Role"), W.label(tr("PC trader"), "Value")),
                 W.field(tr("Plan"), self.plan), W.field(tr("Access ends"), self.ends),
                 W.field(tr("Extra panels allowed"), self.panels), W.field(tr("Max PC devices"), self.maxdev),
                 W.button(tr("Create and show login code"), "key-round", "Primary", self._create),
                 W.muted(tr("The PC trader signs in with the one-time code, then sets a password. Their MT5 login never "
                            "leaves their PC.")), "stretch")
        g.add(2, form)

    def refresh(self, topic):
        W.clear(self.grid_holder)
        roles, perms, cells = self.e.permission_matrix()
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(3)
        grid.addWidget(W.label(tr("Permission"), "Small"), 0, 0)
        for j, r in enumerate(roles):
            grid.addWidget(W.label(tr(r["name"]), "Small"), 0, j + 1, alignment=Qt.AlignCenter)
        row, section = 1, None
        for p in perms:
            if p["section"] != section:
                section = p["section"]
                grid.addWidget(W.label(tr(section.replace("_", " ").upper()), "Section"), row, 0)
                row += 1
            grid.addWidget(W.label(p["name_fa"] if self.e.setting("ui.lang") == "fa" else p["name_en"]), row, 0)
            for j, r in enumerate(roles):
                if r["name"] == "Admin":
                    grid.addWidget(W.icon_label("check", T.SUCCESS), row, j + 1, alignment=Qt.AlignCenter)
                else:
                    on = bool(cells.get((r["id"], p["key"])))
                    t = W.Toggle(on, lambda v, rid=r["id"], k=p["key"]: self.guard(self.e.set_role_permission, rid, k, v))
                    grid.addWidget(t, row, j + 1, alignment=Qt.AlignCenter)
            row += 1
        self.grid_holder.addLayout(grid)
        cur = self.plan.currentData()
        self.plan.clear()
        self.plan.addItem(tr("none"), None)
        for p in self.e.plans():
            self.plan.addItem(p["name_en"], p["id"])
        if cur is not None:
            self.plan.setCurrentIndex(max(0, self.plan.findData(cur)))

    def _add_role(self):
        name = W.ask_text(self, tr("Add role"), tr("Role name"))
        if name and name.strip() and self.guard(self.e.create_role, name.strip(), ok=tr("Saved.")):
            self.refresh("users")

    def _create(self):
        name = self.u.text().strip()
        try:
            code = self.e.create_pc_access(name, self.plan.currentData(), self.ends.text().strip(), self.panels.selected(),
                                           self.maxdev.value())
        except ValueError as ex:
            self.toast(tr(str(ex)), error=True)
            return
        _one_time_code_box(self, tr("Create PC access"), "@" + name, code,
                           tr("Install the program on the trader's PC; they sign in with this username and code."))
        self.u.clear()

    def _open_client(self):
        from ..shell import MainWindow
        w = MainWindow(self.e, None, preview_client=True)
        w.setAttribute(Qt.WA_DeleteOnClose)
        w.show()
        self.win._client_preview = w


class AccessCodesScreen(Screen):
    """Generate, view, copy, revoke, delete codes; typed-code join flow (no QR)."""
    topics = ("codes", "strategies", "plans")

    def build(self):
        g = W.Grid([2, 3, 2])
        self.root.addWidget(g, 1)
        gen = W.Card(tr("Generate access code"), "key-round")
        self.lbl = QLineEdit()
        self.lbl.setPlaceholderText(tr("e.g. Friends batch 4"))
        self.role = QComboBox()
        for r in ("Member", "PC trader"):
            self.role.addItem(tr(r), r)
        self.uses = QSpinBox(minimum=1, maximum=10000, value=1)
        self.days = QSpinBox(minimum=1, maximum=365, value=7, suffix=tr(" days"))
        self.approval = W.Segmented(["auto", "manual"], "auto", labels=[tr("Auto-approve"), tr("Manual")])
        self.strat_holder = W.vbox()
        self.plan = QComboBox()
        self.crypto = W.Toggle(True)
        gen.add(W.field(tr("Label"), self.lbl), W.hbox(W.field(tr("Role"), self.role), W.field(tr("Uses"), self.uses)),
                W.hbox(W.field(tr("Expires after"), self.days), W.field(tr("Approval"), self.approval)),
                W.field(tr("Unlocks strategies"), self.strat_holder), W.field(tr("Plan on join"), self.plan),
                W.hbox(W.label(tr("Allow crypto exchange panel")), "stretch", self.crypto),
                W.button(tr("Generate code"), "plus", "Primary", self._gen), "stretch")
        g.add(0, gen)
        self.list = W.Card(tr("All codes"), "list")
        self.tbl = W.table(["Code", "Label", "Role", "Uses", "Expires", "Status", ""], [], row_h=30)
        self.list.add(self.tbl)
        g.add(1, self.list)
        how = W.Card(tr("How people join and sign in"), "info")
        for n, t, body in (("1", "Admin creates a code", "Generate on this screen. Only you can view or revoke codes. "
                                                         "Codes are never emailed."),
                           ("2", "Member joins", "Opens the program (or the app), chooses Join with an access code, types "
                                                 "the code and creates a username and password."),
                           ("3", "Returning sign-in", "Username + password. New device or forgot password: a one-time "
                                                     "login code from the Users panel.")):
            f = QFrame()
            f.setObjectName("Row")
            f.setLayout(W.vbox(W.label(f"{num(n)}  {tr(t)}", bold=True), W.muted(tr(body)), spacing=2, margins=(8, 6, 8, 6)))
            how.add(f)
        how.add(W.muted(tr("No QR codes are used for sign-up or sign-in. Codes are typed or pasted, which keeps the flow "
                           "simple and works on every device.")), "stretch")
        g.add(2, how)

    def refresh(self, topic):
        sel = set(self.strat_chips.selected()) if hasattr(self, "strat_chips") else set()
        W.clear(self.strat_holder)
        keys = [s["key"] for s in self.e.strategies()]
        self.strat_chips = W.ChipBar(keys, multi=True, checked=sel)
        self.strat_holder.addWidget(self.strat_chips if keys else W.label(tr("no strategies yet"), "Small"))
        cur = self.plan.currentData()
        self.plan.clear()
        self.plan.addItem(tr("None"), None)
        for p in self.e.plans():
            self.plan.addItem(p["name_en"], p["id"])
        self.plan.setCurrentIndex(max(0, self.plan.findData(cur)))
        rows = []
        codes = self.e.codes()
        for c in codes:
            acts = W.wrap(W.hbox(
                W.button("", "copy", "Ghost", lambda _=False, c=c: self._copy(c["code"]), tr("Copy")),
                W.button(tr("Revoke"), kind="Danger", on_click=lambda _=False, c=c: self.e.revoke_code(c["id"]))
                if c["state"] in ("NEW", "ACTIVE") else None,
                W.button("", "trash-2", "Ghost", lambda _=False, c=c: self._delete(c["id"]), tr("Delete")), spacing=4))
            rows.append(((ltr(c["code"]), W.pal().text), c["label"], tr(c["role"]), f"{num(c['used_count'])}/{num(c['max_uses'])}",
                         local_time(c["expires_at"], True), W.Badge(c["state"]), acts))
        W.fill_table(self.tbl, rows)
        self.list.findChild(QLabel, "Title").setText(f"{tr('All codes')}  {num(len(rows))}")

    def _copy(self, code):
        QGuiApplication.clipboard().setText(code)
        self.toast(tr("Code copied."))

    def _delete(self, cid):
        if W.confirm(self, tr("Delete"), tr("Delete this code? Accounts made with it are kept.")):
            self.e.delete_code(cid)

    def _gen(self):
        code = self.guard(self.e.generate_code, self.lbl.text().strip(), self.role.currentData(), self.uses.value(),
                          self.days.value(), self.approval.value() == "auto", self.plan.currentData(),
                          self.strat_chips.selected(), self.crypto.isChecked())
        if code:
            QGuiApplication.clipboard().setText(code)
            W.info(self, tr("Generate access code"), tr("New code (copied to the clipboard):") + f"\n\n{code}\n\n" +
                   tr("Stored hashed for lookup and encrypted for your view."))
