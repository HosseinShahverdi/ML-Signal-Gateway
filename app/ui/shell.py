"""Main window: left sidebar (right in Persian), top bar, stacked screens.

Admin console and restricted PC client are the same program in two modes.
Language and theme changes rebuild the UI in place (no restart).
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from ..core import i18n, icons, theme, tokens as T
from ..core.i18n import is_rtl, tr
from ..core.store import Store
from . import widgets as W
from .splash import LogoFlyIn

ASSETS = Path(__file__).resolve().parent.parent / "assets"
VERSION = "v0.1"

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

CLIENT_NAV = [
    ("client_autotrade", "Auto-trade", "zap"),
    ("client_signals", "Signals", "radio"),
    ("client_account", "My account", "user"),
    ("client_settings", "Settings", "settings"),
    ("locked_strategies", "Strategies", "layers"),
    ("locked_models", "Models", "box"),
    ("locked_users", "Users", "users"),
]
CLIENT_LOCKED = {"locked_strategies", "locked_models", "locked_users"}


def apply_appearance(app: QApplication, store: Store) -> None:
    st = store.settings
    i18n.set_language(st["lang"])
    i18n.set_digits(st["persian_digits"])
    i18n.set_calendar(st["jalali"])
    pal = T.palette(st["theme"] if st["theme"] != "system" else _system_theme(app))
    W.set_palette(pal)
    direction = st.get("direction", "Auto")
    rtl = (direction == "RTL") or (direction == "Auto" and st["lang"] == "fa")
    app.setLayoutDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
    f = QFont()
    f.setFamilies(T.PERSIAN_FONTS if st["lang"] == "fa" else T.LATIN_FONTS)
    f.setPixelSize(T.FONT_BODY)
    app.setFont(f)
    app.setStyleSheet(theme.stylesheet(pal, rtl))


def _system_theme(app: QApplication) -> str:
    try:
        return "dark" if app.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
    except Exception:
        return "dark"


class MainWindow(QMainWindow):
    def __init__(self, store: Store, client_mode: bool = False):
        super().__init__()
        self.store = store
        self.client_mode = client_mode
        self.setWindowTitle("ML Signal Gateway" + (" - PC client" if client_mode else ""))
        self.setWindowIcon(QIcon(str(ASSETS / "logo.png")))
        self.resize(1440, 900)
        self.setMinimumSize(1180, 720)
        self.current = "client_autotrade" if client_mode else "workspace"
        self._screens: dict[str, QWidget] = {}
        self.build()
        # demo price feed drives the real status machine (PAPER mode)
        self._feed = QTimer(self)
        self._feed.timeout.connect(self.store.tick)
        self._feed.start(1500)

    # -- build ---------------------------------------------------------------------
    def build(self) -> None:
        self.store._listeners.clear()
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
        if self.client_mode:
            banner = QLabel("  " + tr("Restricted client: you can use the panels your admin allowed. "
                                      "Your MT5 login stays on this PC."))
            banner.setObjectName("Muted")
            banner.setStyleSheet(f"background:{W.pal().selected}; padding:4px 12px;")
            right.addWidget(banner)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        lay.addLayout(right, 1)
        self.setCentralWidget(root)
        self.store.subscribe(self._on_store)
        self.go(self.current)

    def _sidebar(self) -> QFrame:
        sb = QFrame()
        sb.setObjectName("Sidebar")
        sb.setFixedWidth(T.SIDEBAR_W)
        v = QVBoxLayout(sb)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(1)
        brand = QHBoxLayout()
        brand.setSpacing(6)
        self.brand_logo = QLabel()
        self.brand_logo.setFixedSize(24, 24)
        self.brand_logo.setAlignment(Qt.AlignCenter)
        self.brand_logo.setStyleSheet("background:#FFFFFF; border-radius:5px;")
        px = QPixmap(str(ASSETS / "logo_mark.png")).scaled(36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        px.setDevicePixelRatio(2.0)
        self.brand_logo.setPixmap(px)
        brand.addWidget(self.brand_logo)
        name = QLabel("ML Signal Gateway")
        name.setObjectName("Brand")
        name.setStyleSheet("font-size:11.5px; font-weight:700;")
        brand.addWidget(name, 1)
        v.addLayout(brand)
        v.addSpacing(8)
        self.nav_buttons: dict[str, QPushButton] = {}
        for key, text, ic in (CLIENT_NAV if self.client_mode else ADMIN_NAV):
            locked = key in CLIENT_LOCKED
            b = QPushButton(" " + tr(text))
            b.setObjectName("NavItem")
            b.setCheckable(not locked)
            b.setIcon(icons.icon("lock" if locked else ic, W.pal().border if locked else W.pal().muted))
            b.setIconSize(QSize(T.ICON, T.ICON))
            b.setCursor(Qt.PointingHandCursor)
            if locked:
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
        v.addWidget(W.label(VERSION, "Small"))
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
        pills = ([("MT5 connected", "monitor"), ("Hub connected", "wifi"), ("Plan: Pro until 2027-01-10", "credit-card")]
                 if self.client_mode else
                 [("Webhook", "link"), ("MT5", "monitor"), ("Telegram", "send"), ("Payments", "wallet"),
                  ("Model pairs_xgb_v3", "box")])
        for text, ic in pills:
            w = QWidget()
            l = W.hbox(W.icon_label(ic, T.SUCCESS, 12), W.label(tr(text), "Small"), spacing=3)
            w.setLayout(l)
            w.setToolTip(tr("Connected"))
            h.addWidget(w)
            h.addSpacing(6)
        # language EN | فا
        lang = W.Segmented(["en", "fa"], self.store.settings["lang"], labels=["EN", "فا"])
        lang.changed.connect(self.set_language)
        h.addWidget(lang)
        th = QPushButton()
        th.setObjectName("Ghost")
        th.setIcon(icons.icon("sun" if W.pal().name == "dark" else "moon", W.pal().text))
        th.setToolTip(tr("Theme"))
        th.clicked.connect(self.toggle_theme)
        th.setFixedWidth(28)
        h.addWidget(th)
        bell = QPushButton()
        bell.setObjectName("Ghost")
        bell.setIcon(icons.icon("bell", W.pal().text))
        bell.setFixedWidth(28)
        bell.setToolTip(tr("Notifications"))
        bell.clicked.connect(lambda: self.go("app_control") if not self.client_mode else None)
        h.addWidget(bell)
        av = QLabel("O" if self.client_mode else "A")
        av.setFixedSize(22, 22)
        av.setAlignment(Qt.AlignCenter)
        av.setStyleSheet(f"background:{W.pal().accent}; color:white; border-radius:11px; font-weight:700;")
        h.addWidget(av)
        h.addWidget(W.label("Omid" if self.client_mode else tr("Admin")))
        return tb

    # -- navigation -------------------------------------------------------------------
    def go(self, key: str) -> None:
        from .screens import build_screen  # lazy: screens import widgets
        self.current = key
        for k, b in self.nav_buttons.items():
            b.setChecked(k == key or (key == "strategy_wizard" and k == "strategies"))
            ic = dict((n, i) for n, _, i in (CLIENT_NAV if self.client_mode else ADMIN_NAV)).get(k)
            if ic and k not in CLIENT_LOCKED:
                b.setIcon(icons.icon(ic, W.pal().text if b.isChecked() else W.pal().muted))
        if key not in self._screens:
            w = build_screen(key, self.store, self)
            self._screens[key] = w
            self.stack.addWidget(w)
        self.stack.setCurrentWidget(self._screens[key])
        title = dict((k, t) for k, t, _ in ADMIN_NAV + CLIENT_NAV).get(key, "New strategy")
        self.title.setText(tr(title))

    def _on_store(self, topic: str) -> None:
        if topic == "mode" and not self.client_mode:
            self._refresh_mode()

    # -- mode / kill ---------------------------------------------------------------------
    def _refresh_mode(self) -> None:
        m = self.store.mode
        color = {"PAPER": W.pal().muted, "DEMO": T.INFO, "LIVE": T.SUCCESS, "HALTED": T.DANGER}[m]
        self.mode_btn.setText(tr("MODE: {m}", m=tr(m)))
        self.mode_btn.setStyleSheet(f"color:{color}; border-color:{color}; font-weight:700;")
        self.mode_btn.setToolTip(tr("PAPER > DEMO > LIVE. Resume from HALTED always returns to PAPER."))
        self.kill_btn.setText(tr("RESUME") if self.store.kill_switch else tr("KILL SWITCH"))

    def _cycle_mode(self) -> None:
        order = {"PAPER": "DEMO", "DEMO": "LIVE", "LIVE": "PAPER", "HALTED": "PAPER"}
        nxt = order[self.store.mode]
        if nxt == "LIVE":
            from PySide6.QtWidgets import QInputDialog
            text, ok = QInputDialog.getText(self, tr("Switch to LIVE"),
                                            tr("Real account orders. Type LIVE to confirm:"))
            if not ok or text.strip() != "LIVE":
                return
        elif nxt == "DEMO":
            if QMessageBox.question(self, tr("Switch to DEMO"), tr("Place orders on the demo account?")) \
                    != QMessageBox.Yes:
                return
        self.store.set_mode(nxt)

    def _toggle_kill(self) -> None:
        if self.store.kill_switch:
            self.store.set_kill(False)
            self.store.set_mode("PAPER")
        else:
            self.store.set_kill(True)
            self.toast(tr("Kill switch ON: new orders halted on admin MT5 and PC clients."))

    # -- appearance ------------------------------------------------------------------------
    def set_language(self, lang: str) -> None:
        if lang == self.store.settings["lang"]:
            return
        self.store.settings["lang"] = lang
        self.reapply()

    def toggle_theme(self) -> None:
        self.store.settings["theme"] = "light" if W.pal().name == "dark" else "dark"
        self.reapply()

    def reapply(self) -> None:
        apply_appearance(QApplication.instance(), self.store)
        cur = self.current
        old = self.centralWidget()
        self.build()
        self.go(cur)
        if old:
            old.deleteLater()

    # -- misc -------------------------------------------------------------------------------
    def toast(self, text: str, ms: int = 2600) -> None:
        lb = QLabel(text, self)
        lb.setStyleSheet(f"background:{W.pal().panel}; border:1px solid {W.pal().accent}; border-radius:6px;"
                         f"padding:6px 12px;")
        lb.adjustSize()
        lb.move((self.width() - lb.width()) // 2, self.height() - lb.height() - 24)
        lb.show()
        lb.raise_()
        QTimer.singleShot(ms, lb.deleteLater)

    def play_logo_fly_in(self) -> None:
        tl = self.brand_logo.mapTo(self, self.brand_logo.rect().topLeft())
        target = QRectF(tl.x(), tl.y(), self.brand_logo.width(), self.brand_logo.height()).adjusted(4, 4, -4, -4)
        px = self.brand_logo.pixmap()
        self.brand_logo.setPixmap(QPixmap())  # keep layout; logo "lands" here at the end
        fly = LogoFlyIn(self, target, on_done=lambda: self.brand_logo.setPixmap(px))
        fly.start()
