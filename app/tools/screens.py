"""Render every screen (and the intro frames) to PNG for visual QA and docs."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication


def _settle(ms: int = 80) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def capture_all(app: QApplication, store, out: Path, client: bool = False) -> int:
    from ..ui.shell import ADMIN_NAV, CLIENT_NAV, CLIENT_LOCKED, MainWindow
    from ..ui.splash import SplashIntro

    out.mkdir(parents=True, exist_ok=True)
    tag = f"{store.settings['lang']}_{store.settings['theme']}"
    win = MainWindow(store, client_mode=client)
    win._feed.stop()
    win.resize(1440, 900)
    win.show()
    _settle(200)
    keys = [k for k, _, _ in (CLIENT_NAV if client else ADMIN_NAV) if k not in CLIENT_LOCKED]
    if not client:
        keys.insert(5, "strategy_wizard")
    for i, k in enumerate(keys, 1):
        win.go(k)
        _settle()
        win.grab().save(str(out / f"{'client' if client else 'admin'}_{i:02d}_{k}_{tag}.png"))
    if not client:
        s = SplashIntro()
        s.show()
        for p in (0.2, 0.5, 1.0):
            s._on_intro(p)
            _settle(30)
            s.grab().save(str(out / f"intro_{int(p * 100):03d}.png"))
        s.close()
    from ..core import i18n
    if i18n.MISSING:
        (out / f"missing_{tag}.txt").write_text("\n".join(sorted(i18n.MISSING)), encoding="utf-8")
    print(f"saved {len(keys)} screens to {out}; missing translations: {len(i18n.MISSING)}")
    return 0
