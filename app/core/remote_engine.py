"""Always-online engine: adapter over the central PHP API. No local database.

Every method a screen calls mirrors app/core/engine.py signatures and return shapes.
Rows are normalized (PDO string numbers -> int/float) and wrapped in Row.
"""
from __future__ import annotations
import csv, json, logging
from urllib.parse import quote

from .api import ApiClient, ApiError
from . import offline_cache
from .bootstrap import data_dir
from .engine import Session

LOG = logging.getLogger("psb")


class Row(dict):
    """Tolerant row: missing keys read as None instead of raising."""
    def __missing__(self, k):
        return None


_INT = {"id","strategy_id","model_id","dataset_id","account_id","role_id","plan_id","method_id","document_id",
        "device_id","exchange_id","exchange_connection_id","code_id","invoice_id","announcement_id","from_account",
        "to_account","seats","sold","period_days","min_confirmations","enabled","available","visible","pinned",
        "score","model_score","min_score","baseline_score","devices","exchanges","members","accepted","version",
        "require_reaccept","show_at_signup","max_exchanges","max_devices","used_count","max_uses","reads",
        "f_mobile_signals","f_crypto_autotrade","f_pc_mt5_autotrade","f_arbitrage","is_system","is_baseline",
        "has_pc","success","n","all","pc","active","pending","suspended","banned","expiry_max_age_min",
        "arb_max_life_s","max_open_trades","paused","confirmations","leg_no","low","high","rows","count","attempts"}
_FLOAT = {"price","amount","entry","sl","tp","last_price","result_r","risk_pct","expiry_max_pct","expiry_max_atr",
          "arb_min_net_edge_pct","auc","f1","lift_pct","label_rate","win_rate","volume","wr80","wr_all","wr_low","v"}


def _norm(row):
    if row is None:
        return Row()
    if not isinstance(row, dict):
        return row
    out = Row()
    for k, v in row.items():
        if v is None:
            out[k] = None
        elif k in _INT:
            try: out[k] = int(v)
            except (TypeError, ValueError): out[k] = v
        elif k in _FLOAT:
            try: out[k] = float(v)
            except (TypeError, ValueError): out[k] = v
        else:
            out[k] = v
    return out


class _Monitor:
    def subscribe(self, fn): pass
    def tick_time(self): pass


class RemoteEngine:
    key_protection = "server"
    DEFAULTS = {"update.repo": "HosseinShahverdi/ML-Signal-Gateway", "update.url": "",
                "update.auto_check": "1", "server.port": "8765", "server.public_url": "",
                "ui.lang": "en", "mode": "paper"}
    _NOT_MIGRATED = {"backup", "rotate_keys", "revoke_keys", "publish_announcement", "add_exchange",
                     "add_exchange_doc", "remove_exchange_doc", "save_exchange", "save_payment_method",
                     "save_plan", "expire_invoices", "invoice_action", "create_role", "delete_user",
                     "set_role", "set_status", "set_role_permission", "set_restriction", "grant_plan",
                     "kick", "send_message", "add_dataset", "register_model", "export_model_bundle",
                     "export_model_onnx", "export_strategy", "import_strategy", "save_strategy"}

    def __init__(self, api_url: str):
        self.dir = data_dir()
        self.api = ApiClient(api_url)
        self.session = None
        self.remote = None
        self.services = {}
        self.monitor = _Monitor()
        self.offline = False
        self.must_change = False
        self.live_log = []
        self._prefs = {}
        self._remote_settings = {}
        self._warned = set()
        self._load_prefs()

    def _prefs_path(self):
        return data_dir() / "ui_prefs.json"
    def _load_prefs(self):
        try: self._prefs = json.loads(self._prefs_path().read_text(encoding="utf-8"))
        except Exception: self._prefs = {}
    def _save_prefs(self):
        try: self._prefs_path().write_text(json.dumps(self._prefs), encoding="utf-8")
        except Exception: pass
    def setting(self, k, d=None):
        if k in self._prefs: return self._prefs[k]
        if k in self._remote_settings: return self._remote_settings[k]
        if d is None: d = self.DEFAULTS.get(k)
        return d
    def flag(self, k, d=False):
        return str(self.setting(k, "1" if d else "0")) in ("1", "true", "True")
    def secret(self, k, d=""): return self._prefs.get("secret:" + k, d)
    def set_secret(self, k, v):
        self._prefs["secret:" + k] = v; self._save_prefs()
    def set_setting(self, k, v, log=False):
        self._prefs[k] = v; self._save_prefs()
    def subscribe(self, *a): pass
    def unsubscribe_all(self): pass
    def live(self, msg): self.live_log.insert(0, str(msg))
    def open_symbols(self):
        return sorted({s.get("symbol") for s in offline_cache.load() if s.get("symbol")})
    def last_rotation(self): return ""
    def last_backup(self): return "-"
    def audit(self, action, target="", detail=""): pass

    def apply_login(self, r):
        a = r["account"]
        role = "Admin" if a.get("role_id") == 1 else ("PC trader" if a.get("role_id") == 3 else "Member")
        self.session = Session(a["id"], a["username"], a.get("display_name", a["username"]), role, set(r.get("permissions", [])))
        self.must_change = bool(r.get("must_change_password"))
        try: self._remote_settings = {x["key"]: x["value"] for x in self.api.settings()}
        except ApiError: self._remote_settings = {}
    def must_change_password(self): return self.must_change
    def change_password(self, new, old=None):
        self.api.password(new, old); self.must_change = False
    def logout(self):
        try: self.api.logout()
        except ApiError: pass
        self.session = None

    def _act(self, action, payload=None, method=None):
        return self.api._call(action, payload, method)
    def _rows(self, action):
        return [_norm(r) for r in self._act(action)]
    def _row(self, action):
        r = self._act(action)
        return _norm(r) if r else None

    def strategies(self, active_only=False):
        return self._rows("strategies" + ("&active_only=1" if active_only else ""))
    def strategy(self, key_or_id):
        return self._row("strategies_get&id=" + quote(str(key_or_id)))
    def users(self, status=None, search=""):
        url = "users"
        if status: url += "&status=" + quote(str(status))
        if search: url += "&search=" + quote(str(search))
        return self._rows(url)
    def user_counts(self):
        return {k: int(v) for k, v in self._act("user_counts").items()}
    def permission_matrix(self):
        d = self._act("permission_matrix")
        roles = [_norm(r) for r in d["roles"]]
        perms = [_norm(r) for r in d["perms"]]
        cells = {(int(a), str(b)): int(c) for a, b, c in d["cells"]}
        return roles, perms, cells
    def legal_docs(self): return self._rows("legal_list")
    def legal_doc(self, did): return self._row("legal_get&id=%s" % did)
    def plans(self): return self._rows("plans")
    def exchanges(self): return self._rows("exchanges_list")
    def payment_methods(self): return self._rows("payment_methods_list")
    def invoices(self): return self._rows("invoices_list")
    def announcements(self): return self._rows("announcements_list")
    def roles(self): return self._rows("roles_list")
    def codes(self):
        out = []
        for r in self._rows("codes_list"):
            if r["revoked_at"]: st = "REVOKED"
            elif r["used_count"] >= r["max_uses"]: st = "USED"
            elif r["expires_at"] and r["expires_at"] < _now(): st = "EXPIRED"
            elif r["used_count"] == 0: st = "NEW"
            else: st = "ACTIVE"
            out.append(Row({**r, "code": "", "state": st}))
        return out
    def audit_rows(self, limit=200, target=None):
        url = "audit_list&limit=%d" % limit
        if target: url += "&target=" + quote(str(target))
        return self._rows(url)
    def messages_for(self, aid):
        return [(r["created_at"], "") for r in self._rows("messages_list&id=%s" % aid)]
    def user(self, account_id): return self._row("user_get&id=%s" % account_id)
    def subscription(self, aid): return self._row("user_subscription&id=%s" % aid)
    def restrictions(self, aid):
        # PHP encodes an empty assoc array as [] -> always hand the screens a dict
        r = self._act("user_restrictions&id=%s" % aid)
        return r if isinstance(r, dict) else {}
    def plan_strategy_ids(self, pid): return [int(x) for x in self._act("plan_strategies&id=%s" % pid)]
    def revenue_30d(self): return float(self._act("revenue_30d")["v"])
    def member_count(self): return int(self._act("member_count")["n"])
    def models(self, search=""): return self._rows("models_list&search=" + quote(str(search)))
    def model(self, mid): return self._row("model_get&id=%s" % mid)
    def datasets(self): return self._rows("datasets_list")
    def orders(self, limit=500): return self._rows("orders_list&limit=%d" % limit)
    def deliveries(self, sid):
        return {r["channel"]: r["status"] for r in self._rows("signals_deliveries") if r["signal_id"] == sid}
    def timeline(self, sid): return self._rows("signals_timeline&id=" + quote(str(sid)))
    def kpis(self):
        d = self._act("stats_kpis")
        return {k: (float(v) if v is not None else None) for k, v in d.items()}
    def equity(self, days=60):
        rows = self._rows("stats_equity&days=%d" % days)
        cum, out = 0.0, []
        for r in rows:
            cum += float(r["result_r"] or 0); out.append(cum)
        return out
    def band_stats(self):
        return [(f"{int(r['low'])}-{int(r['high'])}", int(round(float(r["win_rate"] or 0))), int(r["n"] or 0))
                for r in self._rows("stats_bands")]

    _SIG_DEFAULTS = {"execution": "sent_only", "note": None, "band_color": "#8A8A8A", "style": "", "market": "",
                     "strategy": "", "timeframe": None, "model_score": 0, "is_baseline": 1, "flags": [],
                     "features": {}, "status_reason": None, "result_r": None, "closed_at": None, "pinned": 0,
                     "expiry_max_pct": 0.15, "updated_at": None}
    def _augment(self, r):
        for k, v in self._SIG_DEFAULTS.items(): r.setdefault(k, v)
        return r
    def signals(self, filter=None, min_score=1, limit=200, since=None):
        if isinstance(filter, int): limit, filter = filter, None
        url = "signals&limit=%d" % limit
        if since: url += "&since=" + quote(str(since))
        try:
            rows = self._act(url); self.offline = False
            if since is None:
                offline_cache.save(rows)
        except ApiError:
            self.offline = True; rows = offline_cache.load()
        rows = [self._augment(_norm(dict(r))) for r in rows]
        f = (filter or "All")
        if f == "Forex": rows = [r for r in rows if r.get("market") == "forex"]
        elif f == "Crypto": rows = [r for r in rows if r.get("market") == "crypto"]
        elif f == "Arbitrage": rows = [r for r in rows if r.get("side") == "arb" or r.get("style") == "arbitrage"]
        elif f == "In trade": rows = [r for r in rows if r.get("status") == "in_trade"]
        elif f == "Waiting": rows = [r for r in rows if r.get("status") == "waiting_entry"]
        return [r for r in rows if (r.get("score") or 0) >= (min_score or 1)]
    def signal(self, sid):
        try: return self._augment(_norm(dict(self._act("signal&id=" + quote(str(sid))))))
        except ApiError:
            self.offline = True
            return self._augment(_norm(dict(next((s for s in offline_cache.load() if s.get("id") == sid), {}))))

    def set_signal_status(self, sid, st, reason=None, result_r=None):
        return self._act("signal_status", {"id": sid, "status": st, "reason": reason, "result_r": result_r})
    def pin(self, sid, pinned=1): return self._act("signals_pin", {"id": sid, "pinned": int(pinned)})
    def invalidate(self, sid, reason=None): return self._act("signals_invalidate", {"id": sid, "reason": reason})
    def mark_invoice_paid(self, iid, tx=None): return self._act("invoice_paid", {"id": iid, "tx_hash": tx})
    def create_invoice(self, *a, **k):
        pay = dict(k)
        if a: pay.setdefault("account_id", a[0])
        return self._act("invoices_create", pay)
    def set_model_status(self, mid, status): return self._act("models_set_status", {"id": mid, "status": status})
    def delete_dataset(self, did): return self._act("datasets_delete", {"id": did})
    def delete_model(self, mid): return self._act("models_delete", {"id": mid})
    def set_strategy_visible(self, sid, visible): return self._act("strategies_set_visible", {"id": sid, "visible": int(visible)})
    def set_strategy_status(self, sid, status): return self._act("strategies_set_status", {"id": sid, "status": status})
    def delete_strategy(self, sid): return self._act("strategies_delete", {"id": sid})
    def new_legal_doc(self, doc_key, *a, **k): return self._act("legal_create", {"doc_key": doc_key})
    def save_legal_draft(self, lid, *a, **k): return self._act("legal_save_draft", dict(k, id=lid))
    def publish_legal(self, lid): return self._act("legal_publish", {"id": lid})
    def delete_announcement(self, aid): return self._act("announcements_delete", {"id": aid})
    def set_announcement_pin(self, aid, pinned): return self._act("announcements_pin", {"id": aid, "pinned": int(pinned)})
    def create_account(self, username, display_name=None, role="Member", password=None, *a, **k):
        rid = {"Admin": 1, "Member": 2, "PC trader": 3}.get(role, role if isinstance(role, int) else 2)
        return self._act("users_create", {"username": username, "display_name": display_name or username,
                                          "role_id": rid, "password": password or ""})
    def rename(self, uid, display_name): return self._act("users_rename", {"id": uid, "display_name": display_name})
    def reset_password(self, uid, password): return self._act("users_reset_password", {"id": uid, "password": password})
    def issue_login_code(self, uid): return self._act("users_issue_login_code", {"id": uid})
    def create_pc_access(self, *a, **k): return self._act("users_create_pc_access", {})
    def generate_code(self, label="", role="Member", max_uses=1, days=7, *a, **k):
        rid = {"Member": 2, "PC trader": 3}.get(role, 2)
        return self._act("codes_generate", {"label": label, "role_id": rid, "max_uses": max_uses, "days": days})
    def revoke_code(self, cid): return self._act("codes_revoke", {"id": cid})
    def delete_code(self, cid): return self._act("codes_delete", {"id": cid})
    def set_kill(self, v): return self.set_setting("kill_switch", "1" if v else "0")
    def set_mode(self, m): return self.set_setting("mode", m)
    def export_signals_csv(self, path):
        rows = self.signals(limit=100000)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if rows: w.writerow(rows[0].keys())
            w.writerows([tuple(r.values()) for r in rows])
        return True

    def one(self, sql, args=()):
        a = list(args)
        if "COUNT(*) n FROM accounts" in sql and "Admin" in sql: return Row(n=self.member_count())
        if "COUNT(DISTINCT account_id)" in sql: return Row(n=int(self._act("active_sub_count")["n"]))
        if "COUNT(*) n FROM invoices" in sql: return Row(n=int(self._act("pending_invoice_count")["n"]))
        if "FROM datasets WHERE id" in sql: return self._row("dataset_get&id=%s" % a[0])
        if "FROM models WHERE strategy_id" in sql: return self._row("strategy_has_active_model&id=%s" % a[0])
        if "SELECT label FROM access_codes" in sql: return self._row("code_label&id=%s" % a[0])
        if "COUNT(*) n FROM exchange_connections" in sql: return Row(n=int(self._act("user_key_count&id=%s" % a[0])["n"]))
        if "FROM autotrade_profiles" in sql: return self._row("user_autotrade&id=%s" % a[0])
        LOG.warning("not migrated one(): %s", sql[:60]); return Row()
    def q(self, sql, args=()):
        a = list(args) if isinstance(args, (list, tuple)) else []
        if "FROM orders WHERE signal_id" in sql: return self._rows("signal_orders&id=%s" % a[0])
        if "FROM signal_deliveries" in sql: return self._rows("deliveries_export")
        if "FROM login_attempts" in sql: return self._rows("login_attempts&username=" + quote(str(a[0])))
        if "ends_at" in sql and isinstance(args, dict): return self._rows("expiring_subs&days=%s" % args.get("days", 7))
        LOG.warning("not migrated q(): %s", sql[:60]); return []

    @property
    def mode(self): return str(self.setting("mode", "paper")).upper()

    def __getattr__(self, name):
        if name in RemoteEngine._NOT_MIGRATED:
            if name not in self._warned:
                self._warned.add(name); LOG.warning("not migrated: %s", name)
            def _stub(*a, **k): return []
            return _stub
        raise AttributeError(name)


def _now():
    import datetime as dt
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")