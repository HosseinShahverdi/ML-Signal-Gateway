"""Design tokens (brief section 11): compact, minimalist, hairline borders.

Score and status colors are identical in both themes.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    name: str
    background: str
    sidebar: str
    panel: str
    row: str
    border: str
    selected: str
    text: str
    muted: str
    accent: str
    accent_text: str
    hover: str


DARK = Palette(
    name="dark",
    background="#0F1222",
    sidebar="#13172B",
    panel="#171B30",
    row="#1C2139",
    border="#2A3052",
    selected="#222A50",
    text="#E6E8F2",
    muted="#8D93AD",
    accent="#5B7CFA",
    accent_text="#FFFFFF",
    hover="#1F2542",
)

LIGHT = Palette(
    name="light",
    background="#F5F6FA",
    sidebar="#FFFFFF",
    panel="#FFFFFF",
    row="#F1F3F8",
    border="#E1E4EE",
    selected="#E7ECFF",
    text="#171A2C",
    muted="#6B7190",
    accent="#4C6EF5",
    accent_text="#FFFFFF",
    hover="#EEF1F8",
)

# Status colors (same in both themes)
SUCCESS = "#2FB344"
DANGER = "#E5484D"
WARNING = "#F5A524"
INFO = "#5B7CFA"
GREY = "#8D93AD"

# Score scale stops (score -> color), smooth red-to-green
SCORE_STOPS = [
    (1, "#E03131"),
    (25, "#F76707"),
    (50, "#F59F00"),
    (75, "#82C91E"),
    (100, "#2FB344"),
]

# Sizes (PC program at 1440 px wide)
FONT_BODY = 12
FONT_SMALL = 10.5
FONT_TITLE = 13
ROW_H = 28
SIGNAL_ROW_H = 38
CARD_PAD = 10
GAP = 8
RADIUS = 6
ICON = 14
ICON_STROKE = 1.5
BUTTON_H = 28
CHIP_H = 20
SIDEBAR_W = 167
TOPBAR_H = 36
RING_DETAIL = 44

LATIN_FONTS = ["Segoe UI", "Inter", "Vazirmatn"]
PERSIAN_FONTS = ["Vazirmatn", "Segoe UI", "Inter"]


def palette(name: str) -> Palette:
    return LIGHT if name == "light" else DARK
