"""Startup bootstrap: per-user data dir, logging, single-instance, prerequisite checks."""
from __future__ import annotations
import logging, os, sys, ctypes
from pathlib import Path

LOG = logging.getLogger("psb")


def data_dir() -> Path:
    if os.environ.get("PSB_DATA_DIR"):
        d = Path(os.environ["PSB_DATA_DIR"])
    elif sys.platform == "win32":
        d = Path(os.environ.get("APPDATA", Path.home())) / "PSB"
    else:
        d = Path.home() / ".psb"
    d.mkdir(parents=True, exist_ok=True)
    return d


def setup_logging() -> Path:
    p = data_dir() / "startup.log"
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.FileHandler(p, encoding="utf-8"), logging.StreamHandler(sys.stderr)])
    return p


def single_instance(name: str = "PSB_ML_Signal_Gateway"):
    if sys.platform == "win32":
        k = ctypes.windll.kernel32
        h = k.CreateMutexW(None, False, name)
        if k.GetLastError() == 183:
            return None
        return h
    import fcntl
    f = open(data_dir() / "instance.lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return f


def check_prereqs() -> list:
    notes = []
    if sys.platform == "win32":
        here = Path(sys.executable).parent
        for dll in ("vcruntime140.dll", "msvcp140.dll", "vcruntime140_1.dll"):
            if not (here / dll).exists() and not (Path(sys.prefix) / dll).exists() and not (Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / dll).exists():
                notes.append("Missing %s (VC++ runtime). It is bundled next to PSB.exe by the installer." % dll)
        if sys.getwindowsversion().major < 10:
            notes.append("Windows 10 or newer is required.")
    return notes


_LAST_DIALOG = {"msg": None, "at": 0.0}


def install_excepthook(show_dialog):
    import time as _time
    def hook(t, v, tb):
        LOG.exception("Unhandled exception", exc_info=(t, v, tb))
        msg = "%s: %s" % (t.__name__, v)
        now = _time.monotonic()
        if _LAST_DIALOG["msg"] == msg and now - _LAST_DIALOG["at"] < 10.0:
            return
        _LAST_DIALOG["msg"] = msg
        _LAST_DIALOG["at"] = now
        try:
            show_dialog(msg)
        except Exception:
            pass
    sys.excepthook = hook
