"""English + Persian (RTL) strings and locale helpers (brief section 11).

Keys are the English text. `tr()` returns the Persian text when the language is fa.
Symbols, prices, scores and code stay left-to-right inside RTL text via Unicode isolates.
"""
from __future__ import annotations

import datetime as _dt
from typing import Iterable

from .strings_fa import FA

_state = {"lang": "en", "persian_digits": False, "jalali": False, "rtl": None}

LRI, RLI, PDI = "⁦", "⁧", "⁩"
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

MISSING: set[str] = set()


def set_language(lang: str) -> None:
    _state["lang"] = "fa" if lang == "fa" else "en"


def language() -> str:
    return _state["lang"]


def is_rtl() -> bool:
    return _state["rtl"] if _state["rtl"] is not None else _state["lang"] == "fa"


def set_rtl_layout(rtl: bool | None) -> None:
    _state["rtl"] = rtl


def set_digits(persian: bool) -> None:
    _state["persian_digits"] = bool(persian)


def set_calendar(jalali: bool) -> None:
    _state["jalali"] = bool(jalali)


def uses_jalali() -> bool:
    return _state["jalali"]


def tr(text: str, **kwargs) -> str:
    if _state["lang"] == "fa":
        out = FA.get(text)
        if out is None:
            MISSING.add(text)
            out = text
    else:
        out = text
    if kwargs:
        out = out.format(**{k: ltr(v) if is_rtl() else v for k, v in kwargs.items()})
    return out


def ltr(value) -> str:
    """Keep symbols / numbers / code left-to-right inside RTL text."""
    s = num(value) if isinstance(value, (int, float)) else str(value)
    return f"{LRI}{s}{PDI}" if is_rtl() else s


def num(value) -> str:
    s = str(value)
    if _state["lang"] == "fa" and _state["persian_digits"]:
        return s.translate(_FA_DIGITS)
    return s


def tr_all(items: Iterable[str]) -> list[str]:
    return [tr(i) for i in items]


# -- Jalali calendar (display only; storage is always UTC) ----------------------
def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100)
            + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1])
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def fmt_date(d: _dt.date | str) -> str:
    if isinstance(d, str):
        try:
            d = _dt.date.fromisoformat(d)
        except ValueError:
            return num(d)
    if _state["jalali"]:
        y, m, dd = gregorian_to_jalali(d.year, d.month, d.day)
        return num(f"{y:04d}/{m:02d}/{dd:02d}")
    return num(d.isoformat())
