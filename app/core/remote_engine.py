"""Always-online engine: all data comes from the central PHP API. No local database.

Only non-critical UI preferences and a read-only signals cache live on this PC.
"""
from __future__ import annotations
import json, os
from pathlib import Path

from .api import ApiClient, ApiError
from . import offline_cache
from .engine import Session
from .bootstrap import data_dir


class Row(dict):
    """Tolerant empty row so legacy screens can dereference columns without KeyError."""
    def __missing__(self, k):
        return None



class _Monitor:
    def subscribe(self, fn): pass
    def tick_time(self): pass


class RemoteEngine:
    DEFAULTS = {"update.repo": "HosseinShahverdi/ML-Signal-Gateway", "update.url": "",
                "update.auto_check": "1", "server.port": "8765", "server.public_url": "",
                "ui.lang": "en", "mode": "paper"}

    def __init__(self, api_url: str):
        self.dir = data_dir()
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
    _SIG_DEFAULTS = {"execution": "sent_only", "note": None, "band_color": "#8A8A8A",
                     "style": "", "market": "", "strategy": "", "timeframe": None,
                     "model_score": 0, "is_baseline": 1, "flags": [], "features": {},
                     "status_reason": None, "result_r": None, "closed_at": None, "pinned": 0}

    def _augment(self, r):
        for k, v in self._SIG_DEFAULTS.items():
            r.setdefault(k, v)
        return r

    def signals(self, filter=None, min_score=1, limit=200):
        if isinstance(filter, int):
            limit, filter = filter, None
        try:
            rows = self.api.signals(limit); self.offline = False; offline_cache.save(rows)
        except ApiError:
            self.offline = True; rows = offline_cache.load()
        rows = [self._augment(dict(r)) for r in rows]
        f = (filter or "All")
        if f == "Forex": rows = [r for r in rows if r.get("market") == "forex"]
        elif f == "Crypto": rows = [r for r in rows if r.get("market") == "crypto"]
        elif f == "Arbitrage": rows = [r for r in rows if r.get("side") == "arb" or r.get("style") == "arbitrage"]
        elif f == "In trade": rows = [r for r in rows if r.get("status") == "in_trade"]
        elif f == "Waiting": rows = [r for r in rows if r.get("status") == "waiting_entry"]
        rows = [r for r in rows if (r.get("score") or 0) >= (min_score or 1)]
        return rows

    def signal(self, sid):
        try:
            return self._augment(dict(self.api.signal(sid)))
        except ApiError:
            self.offline = True
            return self._augment(dict(next((s for s in offline_cache.load() if s.get("id") == sid), {})))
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


    # ---- Stage 3b: admin console backed by the central API ----
    def _act(self, action, payload=None, method=None):
        return self.api._call(action, payload, method)

    def roles(self, *a, **k): return self._act("roles_list")
    def permission_matrix(self, *a, **k): return self._act("permission_matrix")
    def user(self, uid, *a, **k): return self._act("user_get&id=%s" % uid)
    def user_counts(self, *a, **k): return self._act("user_counts")
    def create_account(self, username, display_name=None, role="Member", password=None, *a, **k):
        rid = {"Admin": 1, "Member": 2, "PC trader": 3}.get(role, role if isinstance(role, int) else 2)
        return self._act("users_create", {"username": username, "display_name": display_name or username,
                                          "role_id": rid, "password": password or ""})
    def rename(self, uid, display_name, *a, **k): return self._act("users_rename", {"id": uid, "display_name": display_name})
    def reset_password(self, uid, password, *a, **k): return self._act("users_reset_password", {"id": uid, "password": password})
    def issue_login_code(self, uid, *a, **k): return self._act("users_issue_login_code", {"id": uid})
    def create_pc_access(self, *a, **k): return self._act("users_create_pc_access", {})
    def codes(self, *a, **k): return self._act("codes_list")
    def delete_code(self, cid, *a, **k): return self._act("codes_delete", {"id": cid})
    def revoke_code(self, cid, *a, **k): return self._act("codes_revoke", {"id": cid})
    def audit_rows(self, *a, **k): return self._act("audit_list")
    def messages_for(self, uid, *a, **k): return self._act("messages_list&id=%s" % uid)
    def payment_methods(self, *a, **k): return self._act("payment_methods_list")
    def exchanges(self, *a, **k): return self._act("exchanges_list")
    def create_invoice(self, *a, **k):
        pay = dict(k)
        if a: pay.setdefault("account_id", a[0])
        return self._act("invoices_create", pay)
    def strategy(self, sid, *a, **k): return self._act("strategies_get&id=%s" % sid)
    def set_strategy_visible(self, sid, visible, *a, **k): return self._act("strategies_set_visible", {"id": sid, "visible": int(visible)})
    def delete_strategy(self, sid, *a, **k): return self._act("strategies_delete", {"id": sid})
    def timeline(self, sid, *a, **k): return self._act("signals_timeline&id=%s" % sid)
    def deliveries(self, *a, **k): return self._act("signals_deliveries")
    def orders(self, *a, **k): return self._act("orders_list")
    def pin(self, sid, pinned=1, *a, **k): return self._act("signals_pin", {"id": sid, "pinned": int(pinned)})
    def invalidate(self, sid, reason=None, *a, **k): return self._act("signals_invalidate", {"id": sid, "reason": reason})
    def announcements(self, *a, **k): return self._act("announcements_list")
    def delete_announcement(self, aid, *a, **k): return self._act("announcements_delete", {"id": aid})
    def set_announcement_pin(self, aid, pinned, *a, **k): return self._act("announcements_pin", {"id": aid, "pinned": int(pinned)})
    def legal_docs(self, *a, **k): return self._act("legal_list")
    def legal_doc(self, lid, *a, **k): return self._act("legal_get&id=%s" % lid)
    def new_legal_doc(self, doc_key, *a, **k): return self._act("legal_create", {"doc_key": doc_key})
    def save_legal_draft(self, lid, *a, **k): return self._act("legal_save_draft", dict(k, id=lid))
    def publish_legal(self, lid, *a, **k): return self._act("legal_publish", {"id": lid})
    def datasets(self, *a, **k): return self._act("datasets_list")
    def models(self, *a, **k): return self._act("models_list")
    def model(self, mid, *a, **k): return self._act("model_get&id=%s" % mid)
    def delete_dataset(self, did, *a, **k): return self._act("datasets_delete", {"id": did})
    def delete_model(self, mid, *a, **k): return self._act("models_delete", {"id": mid})
    def set_model_status(self, mid, status, *a, **k): return self._act("models_set_status", {"id": mid, "status": status})
    def set_kill(self, v, *a, **k): return self.set_setting("kill_switch", "1" if v else "0")
    def set_mode(self, m, *a, **k): return self.set_setting("mode", m)
    # raw-SQL helpers used by a few legacy screens: safe empty results online (no local DB)
    def one(self, *a, **k): return Row()
    def q(self, *a, **k): return []
    @property
    def mode(self): return str(self.setting("mode", "paper")).upper()

    # -- not yet migrated to the central API (Stage 3b): empty, no crash --
    def __getattr__(self, name):
        def _stub(*a, **k): return []
        return _stub
