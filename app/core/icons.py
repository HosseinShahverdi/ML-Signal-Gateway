"""Lucide line icons (ISC license), recolored and drawn at 1.5 px stroke."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICON_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"

# Brief names -> current Lucide file names
ALIASES = {
    "check-circle": "circle-check",
    "x-circle": "circle-x",
    "bar-chart-3": "chart-column",
}

# Icons that must be mirrored in RTL (direction-bearing)
MIRRORED = {"chevron-right": "chevron-left", "chevron-left": "chevron-right",
            "log-out": "log-out", "send": "send"}


@lru_cache(maxsize=1024)
def _svg(name: str, color: str, stroke: float) -> bytes:
    name = ALIASES.get(name, name)
    path = ICON_DIR / f"{name}.svg"
    if not path.exists():
        path = ICON_DIR / "info.svg"
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = text.replace('stroke="currentColor"', f'stroke="{color}"')
    text = re.sub(r'stroke-width="[\d.]+"', f'stroke-width="{stroke * 24 / 14:.2f}"', text)
    return text.encode()


@lru_cache(maxsize=1024)
def pixmap(name: str, color: str, size: int = 14, stroke: float = 1.5, dpr: float = 2.0) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(_svg(name, color, stroke)))
    px = QPixmap(int(size * dpr), int(size * dpr))
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p, QRectF(0, 0, size * dpr, size * dpr))
    p.end()
    px.setDevicePixelRatio(dpr)
    return px


def icon(name: str, color: str, size: int = 14) -> QIcon:
    ic = QIcon()
    ic.addPixmap(pixmap(name, color, size))
    return ic


def qsize(size: int = 14) -> QSize:
    return QSize(size, size)
