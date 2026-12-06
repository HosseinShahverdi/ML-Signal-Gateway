"""Run blocking work (network calls, training) off the GUI thread; deliver the result on it."""
from __future__ import annotations

import threading
from typing import Any, Callable

from PySide6.QtCore import QObject, Signal


class _Relay(QObject):
    done = Signal(object, object, object)   # callback, result, error


_relay: _Relay | None = None


def _get_relay() -> _Relay:
    global _relay
    if _relay is None:
        _relay = _Relay()
        _relay.done.connect(lambda cb, res, err: cb(res, err))
    return _relay


def run_async(fn: Callable[[], Any], on_done: Callable[[Any, Exception | None], None]) -> None:
    relay = _get_relay()

    def work():
        try:
            relay.done.emit(on_done, fn(), None)
        except Exception as e:  # noqa: BLE001
            relay.done.emit(on_done, None, e)
    threading.Thread(target=work, daemon=True).start()
