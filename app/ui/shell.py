"""Main window: sidebar (right in Persian), top bar with live service status, stacked screens.

Admins get the full console. Every other role gets the restricted PC client: only the panels its
permissions allow; the rest are shown locked. Language and theme changes rebuild the UI in place.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QInputDialog, QLabel, QMainWindow,
                               QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from ..core import i18n, icons, theme, tokens as T
from ..core.engine import VERSION, Engine
from ..core.i18n import tr
from . import widgets as W
from .splash import LogoFlyIn

ASSETS = Path(__file__).resolve().parent.parent / "assets"

ADMIN_NAV = [
    ("workspace", "Workspace", "layout-dashboard"),
    ("data", "Data", "database"),
    ("train", "Train", "cpu"),
    ("models", "Models", "box"),
    ("strategies", "Strategies", "layers"),
    ("signals", "Signals", "radio"),
    ("publish", "Publish", "send"),
    ("users", "Users", "users"),
    ("roles", "Roles", "lock"),
    ("codes", "Access codes", "key-round"),
    ("plans", "Plans", "credit-card"),
    ("payments", "Payments", "wallet"),
    ("exchanges", "Exchanges", "globe"),
    ("app_control", "App control", "sliders-horizontal"),
    ("legal", "Legal", "file-text"),
    ("trades", "Trades", "bar-chart-3"),
    ("risk", "Risk", "shield"),
    ("settings", "Settings", "settings"),
]

# (key, label, icon, permission needed)
CLIENT_NAV = [
    ("client_autotrade", "Auto-trade", "zap", "autotrade.mt5_pc"),
    ("client_signals", "Signals", "radio", "pc.panel.signals"),
    ("client_strategies", "Strategies", "layers", "pc.panel.strategies"),
    ("client_models", "Models", "box", "pc.panel.models"),
    ("client_account", "My account", "user", None),
    ("client_settings", "Settings", "settings", None),
]
TITLES = dict([(k, t) for k, t, _ in ADMIN_NAV] + [(k, t) for k, t, _, _ in CLIENT_NAV] +
              [("strategy_wizard", "Strategy editor")])


def apply_appearance(app: QApplication, eng: Engine) -> None:
    i18n.set_language(eng.setting("ui.lang", "en"))
    i18n.set_digits(eng.flag("ui.persian_digits"))
    i18n.set_calendar(eng.flag("ui.jalali"))
    th = eng.setting("ui.theme", "dark")
    if th == "system":
        try:
            th = "dark" if app.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
        except Exception:
            th = "dark"
    pal = T.palette(th)
    W.set_palette(pal)
    direction = eng.setting("ui.direction", "Auto")
    rtl = direction == "RTL" or (direction == "Auto" and eng.setting("ui.lang") == "fa")
    i18n.set_rtl_layout(rtl)
    app.setLayoutDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
    f = QFont()
    f.setFamilies(T.PERSIAN_FONTS if eng.setting("ui.lang") == "fa" else T.LATIN_FONTS)
    f.setPixelSize(T.FONT_BODY + (1 if eng.setting("ui.density") == "Normal" else 0))
    app.setFont(f)
    app.setStyleSheet(theme.stylesheet(pal, rtl, eng.setting("ui.density") == "Normal"))


class MainWindow(QMainWindow):
    signed_out = Signal()

    def __init__(self, eng: Engine, services=None, preview_client: bool = False):
        super().__init__()
        self.eng, self.svc = eng, services
        self.client_mode = preview_client or not (eng.session and eng.session.is_admin) or eng.remote is not None
        self.preview = preview_client
        self.setWindowTitle("PSB" + (" - " + tr("PC client") if self.client_mode else ""))
        self.setWindowIcon(QIcon(str(ASSETS / "logo.ico")))
        self.resize(1440, 900)
        self.setMinimumSize(1180, 720)
        self.current = "client_autotrade" if self.client_mode else "workspace"
        if self.client_mode and not self._allowed("client_autotrade"):
            self.current = "client_signals" if self._allowed("client_signals") else "client_account"
        self._screens: dict[str, QWidget] = {}
        self.ctx: dict = {}            # cross-screen context (selected dataset, strategy being edited...)
        self.build()
        if services:
            services.status.connect(lambda *_: self._refresh_pills())

    # -- permissions -----------------------------------------------------------------
    def _allowed(self, key: str) -> bool:
        perm = next((p for k, _, _, p in CLIENT_NAV if k == key), None)
        s = self.eng.session
        if perm is None or self.preview:
            return True if perm is None else perm in ("autotrade.mt5_pc", "pc.panel.signals")
        return bool(s and s.can(perm))

    # -- build ---------------------------------------------------------------------------
    def build(self) -> None:
        self.eng.unsubscribe_all()
        self._screens.clear()
        root = QWidget()
        root.setObjectName("Root")
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self._sidebar())
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(self._topbar())
        self.banner = QLabel()
        self.banner.setObjectName("Muted")
        self.banner.setStyleSheet(f"background:{W.pal().selected}; padding:4px 12px;")
        self.banner.setVisible(False)
        if self.client_mode:
            self.banner.setText(tr("Restricted client: you can use the panels your admin allowed. "
                                   "Your MT5 login stays on this PC."))
            self.banner.setVisible(True)
        if getattr(self.eng, "offline", False):
            self.banner.setText(tr("Offline: not connected to the server. Showing cached signals."))
            self.banner.setVisible(True)
        if getattr(self, "_off_timer", None) is not None:
            self._off_timer.stop()
        if getattr(self, "_off_timer", None) is not None:
            self._off_timer.stop()
        self._off_timer = QTimer(self)
        self._off_timer.timeout.connect(self._refresh_offline)
        self._off_timer.start(3000)
        right.addWidget(self.banner)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        lay.addLayout(right, 1)
        self.setCentralWidget(root)
        self.eng.subscribe(self._on_change)
        try:
            self.go(self.current)
        except Exception as e:
            import logging
            logging.getLogger("psb").exception("initial screen failed")
            lab = QLabel(tr("Startup error: {e}", e=e))
            lab.setWordWrap(True)
            self.stack.addWidget(lab)
            self.stack.setCurrentWidget(lab)

    def _refresh_offline(self) -> None:
        off = getattr(self.eng, "offline", False)
        if off and not self.client_mode:
            self.banner.setText(tr("Offline: not connected to the server. Showing cached signals."))
            self.banner.setVisible(True)
        elif not off and not self.client_mode:
            self.banner.setVisible(False)

    def _sidebar(self) -> QFrame:
        sb = QFrame()
        sb.setObjectName("Sidebar")
        sb.setFixedWidth(T.SIDEBAR_W)
        v = QVBoxLayout(sb)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(1)
        brand = QHBoxLayout()
        brand.setSpacing(8)
        self.brand_logo = QLabel()
        self.brand_logo.setFixedSize(26, 26)
        self.brand_logo.setAlignment(Qt.AlignCenter)
        self.brand_logo.setStyleSheet("background:#FFFFFF; border-radius:5px;")
        px = QPixmap(str(ASSETS / "logo_mark.png")).scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        px.setDevicePixelRatio(2.0)
        self.brand_logo.setPixmap(px)
        brand.addWidget(self.brand_logo)
        name = QLabel("PSB")
        name.setObjectName("Brand")
        name.setStyleSheet("font-size:15px; font-weight:800; letter-spacing:1px;")
        brand.addWidget(name, 1)
        v.addLayout(brand)
        v.addSpacing(8)
        self.nav_buttons: dict[str, QPushButton] = {}
        items = ([(k, t, i, True) for k, t, i in ADMIN_NAV] if not self.client_mode else
                 [(k, t, i, self._allowed(k)) for k, t, i, _ in CLIENT_NAV])
        self._icons = {k: i for k, _, i, _ in items}
        for key, text, ic, allowed in items:
            b = QPushButton(" " + tr(text))
            b.setObjectName("NavItem")
            b.setCheckable(allowed)
            b.setIcon(icons.icon(ic if allowed else "lock", W.pal().muted if allowed else W.pal().border))
            b.setIconSize(QSize(T.ICON, T.ICON))
            b.setCursor(Qt.PointingHandCursor if allowed else Qt.ForbiddenCursor)
            if not allowed:
                b.setEnabled(False)
                b.setToolTip(tr("Locked by admin"))
            b.clicked.connect(lambda _=False, k=key: self.go(k))
            self.nav_buttons[key] = b
            v.addWidget(b)
        v.addStretch(1)
        if not self.client_mode:
            self.mode_btn = QPushButton()
            self.mode_btn.setCursor(Qt.PointingHandCursor)
            self.mode_btn.clicked.connect(self._cycle_mode)
            v.addWidget(self.mode_btn)
            v.addSpacing(4)
            self.kill_btn = W.button(tr("KILL SWITCH"), "power", "DangerSolid", self._toggle_kill)
            v.addWidget(self.kill_btn)
            self._refresh_mode()
        v.addSpacing(4)
        v.addWidget(W.label(f"v{VERSION}", "Small"))
        return sb

    def _topbar(self) -> QFrame:
        tb = QFrame()
        tb.setObjectName("TopBar")
        tb.setFixedHeight(T.TOPBAR_H)
        h = QHBoxLayout(tb)
        h.setContentsMargins(12, 0, 12, 0)
        h.setSpacing(6)
        self.title = QLabel()
        self.title.setObjectName("Title")
        h.addWidget(self.title)
        h.addStretch(1)
        self.pills = QHBoxLayout()
        self.pills.setSpacing(10)
        h.addLayout(self.pills)
        h.addSpacing(6)
        lang = W.Segmented(["en", "fa"], self.eng.setting("ui.lang", "en"), labels=["EN", "فا"])
        lang.changed.connect(self.set_language)
        h.addWidget(lang)
        th = W.button("", "sun" if W.pal().name == "dark" else "moon", "Ghost", self.toggle_theme, tr("Theme"))
        th.setFixedWidth(28)
        h.addWidget(th)
        s = self.eng.session
        name = s.display_name if s else "Preview"
        av = QLabel(name[:1].upper())
        av.setFixedSize(22, 22)
        av.setAlignment(Qt.AlignCenter)
        av.setStyleSheet(f"background:{W.pal().accent}; color:white; border-radius:11px; font-weight:700;")
        h.addWidget(av)
        h.addWidget(W.label(name))
        if not self.preview:
            out = W.button("", "log-out", "Ghost", self.sign_out, tr("Sign out"))
            out.setFixedWidth(28)
            h.addWidget(out)
        self._refresh_pills()
        return tb

    def _refresh_pills(self) -> None:
        if not hasattr(self, "pills"):
            return
        while self.pills.count():
            it = self.pills.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        st = self.svc.state if self.svc else {}
        def ok(name, good):
            v = st.get(name, "")
            return T.SUCCESS if any(g in v for g in good) else (T.WARNING if v in ("", "off", "not configured", "idle")
                                                                 else T.DANGER)
        items = []
        if not self.client_mode:
            items.append(("Webhook", "link", ok("server", ["listening"]), st.get("server", "")))
        items += [("MT5", "monitor", ok("mt5", ["balance", "demo", "real"]), st.get("mt5", "")),
                  ("Prices", "activity", T.WARNING if "DEMO" in st.get("feed", "") else ok("feed", ["live", "no open"]),
                   st.get("feed", ""))]
        if not self.client_mode:
            items += [("Telegram", "send", ok("telegram", ["on"]), st.get("telegram", "")),
                      ("Payments", "wallet", ok("payments", ["checked", "no open"]), st.get("payments", ""))]
        for text, ic, color, tip in items:
            w = QWidget()
            w.setLayout(W.hbox(W.icon_label(ic, color, 12), W.label(tr(text), "Small"), spacing=3))
            w.setToolTip(tip or tr("not configured"))
            self.pills.addWidget(w)

    # -- navigation --------------------------------------------------------------------
    def go(self, key: str, **ctx) -> None:
        from .screens import build_screen
        self.ctx.update(ctx)
        self.current = key
        for k, b in self.nav_buttons.items():
            sel = k == key or (key == "strategy_wizard" and k == "strategies")
            b.setChecked(sel)
            if b.isEnabled():
                b.setIcon(icons.icon(self._icons[k], W.pal().text if sel else W.pal().muted))
        if key not in self._screens:
            try:
                w = build_screen(key, self.eng, self)
            except Exception as e:  # never leave the window invisible because one panel failed
                import logging
                logging.getLogger("psb").exception("screen build failed: %s", key)
                w = QLabel(tr("This panel could not be loaded: {e}", e=e))
                w.setWordWrap(True)
            self._screens[key] = w
            self.stack.addWidget(w)
        elif ctx:
            try:
                self._screens[key].refresh("context")
            except Exception:
                import logging
                logging.getLogger("psb").exception("screen refresh failed: %s", key)
        self.stack.setCurrentWidget(self._screens[key])
        self.title.setText(tr(TITLES.get(key, key)))

    def screen(self, key: str):
        return self._screens.get(key)

    def _on_change(self, topic: str) -> None:
        if topic in ("mode", "settings") and not self.client_mode:
            self._refresh_mode()

    # -- mode / kill -----------------------------------------------------------------------
    def _refresh_mode(self) -> None:
        if not hasattr(self, "mode_btn"):
            return
        m = str(self.eng.mode).upper()
        color = {"PAPER": W.pal().muted, "DEMO": T.INFO, "LIVE": T.SUCCESS, "HALTED": T.DANGER}.get(
            m, W.pal().muted)
        self.mode_btn.setText(tr("MODE: {m}", m=tr(m)))
        self.mode_btn.setStyleSheet(f"color:{color}; border-color:{color}; font-weight:700;")
        self.mode_btn.setToolTip(tr("PAPER > DEMO > LIVE. Resume from HALTED always returns to PAPER."))
        self.kill_btn.setText(tr("RESUME") if self.eng.flag("kill_switch") else tr("KILL SWITCH"))

    def _cycle_mode(self) -> None:
        nxt = {"PAPER": "DEMO", "DEMO": "LIVE", "LIVE": "PAPER", "HALTED": "PAPER"}.get(
            str(self.eng.mode).upper(), "DEMO")
        if nxt == "LIVE":
            text, ok = QInputDialog.getText(self, tr("Switch to LIVE"), tr("Real account orders. Type LIVE to confirm:"))
            if not ok or text.strip() != "LIVE":
                return
        elif nxt == "DEMO" and not W.confirm(self, tr("Switch to DEMO"), tr("Place orders on the demo account?")):
            return
        self.eng.set_mode(nxt)

    def _toggle_kill(self) -> None:
        if self.eng.flag("kill_switch"):
            self.eng.set_kill(False)
        else:
            self.eng.set_kill(True)
            self.toast(tr("Kill switch ON: new orders halted on admin MT5 and PC clients."))

    # -- appearance -----------------------------------------------------------------------
    def set_language(self, lang: str) -> None:
        if lang != self.eng.setting("ui.lang"):
            self.eng.set_setting("ui.lang", lang, log=False)
            self.reapply()

    def toggle_theme(self) -> None:
        self.eng.set_setting("ui.theme", "light" if W.pal().name == "dark" else "dark", log=False)
        self.reapply()

    def reapply(self) -> None:
        apply_appearance(QApplication.instance(), self.eng)
        old = self.centralWidget()
        self.build()
        if old:
            old.deleteLater()

    # -- misc ----------------------------------------------------------------------------
    def sign_out(self) -> None:
        if W.confirm(self, tr("Sign out"), tr("Sign out of PSB?")):
            self.eng.logout()
            self.signed_out.emit()

    def toast(self, text: str, ms: int = 3200, error: bool = False) -> None:
        lb = QLabel(text, self)
        c = T.DANGER if error else W.pal().accent
        lb.setStyleSheet(f"background:{W.pal().panel}; border:1px solid {c}; border-radius:6px; padding:7px 14px;")
        lb.setWordWrap(True)
        lb.setMaximumWidth(700)
        lb.adjustSize()
        lb.move((self.width() - lb.width()) // 2, self.height() - lb.height() - 24)
        lb.show()
        lb.raise_()
        QTimer.singleShot(ms, lb.deleteLater)

    def show_update_banner(self, version: str) -> None:
        self.banner.setText("  " + tr("Update {v} is available: Settings > Updates", v=version))
        self.banner.setVisible(True)

    def play_logo_fly_in(self) -> None:
        tl = self.brand_logo.mapTo(self, self.brand_logo.rect().topLeft())
        target = QRectF(tl.x(), tl.y(), self.brand_logo.width(), self.brand_logo.height()).adjusted(4, 4, -4, -4)
        px = self.brand_logo.pixmap()
        self.brand_logo.setPixmap(QPixmap())
        LogoFlyIn(self, target, on_done=lambda: self.brand_logo.setPixmap(px)).start()

    def closeEvent(self, e):
        if self.svc and not self.preview:
            if getattr(self.svc, "client", None) is not None:
                self.svc.client.stop()
            self.svc.stop()
        super().closeEvent(e)
