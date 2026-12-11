"""Always-online engine: all data comes from the central PHP API. No local database.

Only non-critical UI preferences and a read-only signals cache live on this PC.
"""
from __future__ import annotations
import json, os
from pathlib import Path

from .api import ApiClient, ApiError
from . import offline_cache
from .engine import Session


class _Monitor:
    def subscribe(self, fn): pass
    def tick_time(self): pass


class RemoteEngine:
    DEFAULTS = {"update.repo": "HosseinShahverdi/ML-Signal-Gateway", "update.url": "",
                "update.auto_check": "1", "server.port": "8765", "server.public_url": "",
                "ui.lang": "en", "mode": "paper"}

    def __init__(self, api_url: str):
        self.dir = Path(os.environ.get("PSB_DATA_DIR", Path.home() / ".psb"))
        self.dir.mkdir(parents=True, exist_ok=True)
        self.api = ApiClient(api_url)
        self.session = None
        self.remote = None
        self.services = {}
        self.monitor = _Monitor()
        self.offline = False
        self.must_change = False
        self._prefs = {}
        self._remote_settings = {}
        self._load_prefs()

    # -- prefs (non-critical, local) --
    def _prefs_path(self):
        d = Path(os.environ.get("PSB_DATA_DIR", Path.home() / ".psb")); d.mkdir(parents=True, exist_ok=True)
        return d / "ui_prefs.json"
    def _load_prefs(self):
        try: self._prefs = json.loads(self._prefs_path().read_text(encoding="utf-8"))
        except Exception: self._prefs = {}
    def setting(self, k, d=None):
        if k in self._prefs: return self._prefs[k]
        if k in self._remote_settings: return self._remote_settings[k]
        if d is None: d = self.DEFAULTS.get(k)
        return d
    def audit(self, action, target="", detail=""):
        pass
    def flag(self, k, d=False):
        v = self.setting(k, "1" if d else "0")
        return str(v) in ("1", "true", "True")
    def secret(self, k, d=""): return self._prefs.get("secret:" + k, d)
    def set_secret(self, k, v):
        self._prefs["secret:" + k] = v
        try: self._prefs_path().write_text(json.dumps(self._prefs), encoding="utf-8")
        except Exception: pass
    def set_setting(self, k, v, log=False):
        self._prefs[k] = v
        try: self._prefs_path().write_text(json.dumps(self._prefs), encoding="utf-8")
        except Exception: pass
    def subscribe(self, *a): pass
    def unsubscribe_all(self): pass
    def live(self, msg): pass
    def open_symbols(self):
        return sorted({s.get("symbol") for s in offline_cache.load() if s.get("symbol")})

    # -- session --
    def apply_login(self, r):
        a = r["account"]
        role = "Admin" if a.get("role_id") == 1 else ("PC trader" if a.get("role_id") == 3 else "Member")
        self.session = Session(a["id"], a["username"], a.get("display_name", a["username"]), role, set(r.get("permissions", [])))
        self.must_change = bool(r.get("must_change_password"))
        try:
            self._remote_settings = {x["key"]: x["value"] for x in self.api.settings()}
        except ApiError:
            self._remote_settings = {}
    def must_change_password(self): return self.must_change
    def change_password(self, new, old=None):
        self.api.password(new, old); self.must_change = False
    def logout(self):
        try: self.api.logout()
        except ApiError: pass
        self.session = None

    # -- data reads (central) --
    def signals(self, limit=200):
        try:
            rows = self.api.signals(limit); self.offline = False; offline_cache.save(rows); return rows
        except ApiError:
            self.offline = True; return offline_cache.load()
    def signal(self, sid):
        try: return self.api.signal(sid)
        except ApiError:
            self.offline = True
            return next((s for s in offline_cache.load() if s.get("id") == sid), {})
    def strategies(self):
        try: return self.api.strategies()
        except ApiError: self.offline = True; return []
    def users(self):
        try: return self.api.users()
        except ApiError: self.offline = True; return []
    def plans(self):
        try: return self.api.plans()
        except ApiError: self.offline = True; return []
    def settings_rows(self):
        try: return self.api.settings()
        except ApiError: self.offline = True; return []
    def set_signal_status(self, sid, st, reason=None, result_r=None):
        return self.api.signal_status(sid, st, reason, result_r)
    def mark_invoice_paid(self, iid, tx=None): return self.api.invoice_paid(iid, tx)

    # -- not yet migrated to the central API (Stage 3b): empty, no crash --
    def __getattr__(self, name):
        def _stub(*a, **k): return []
        return _stub
