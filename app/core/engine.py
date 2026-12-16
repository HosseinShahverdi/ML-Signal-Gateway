"""Engine: the program's real back end.

Everything the console shows or changes goes through here and is stored in the encrypted
SQLite database (db/install.sql). Secrets (*_enc columns and secret settings) are AES-256-GCM
encrypted with a data key wrapped by the Windows DPAPI master key.

Threading: all Engine methods run on the GUI thread. The HTTP server and the price feed hand
their work to the GUI thread through `Engine.dispatch` (see services/server.py).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import threading
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from . import db as dbm
from . import security
from .pipeline import Alert, Gateway, StrategyDef
from .scoring import ScoreBreakdown, band_for, should_execute
from .status import EntryType, ExpiryRule, PriceMonitor, Status, TrackedSignal, r_multiple

VERSION = "0.3.10"
UTC = dt.timezone.utc

DEFAULT_SETTINGS = {
    "mode": "paper", "kill_switch": "0", "member_autotrade_paused": "0",
    "ui.theme": "dark", "ui.lang": "en", "ui.direction": "Auto", "ui.persian_digits": "0", "ui.jalali": "0",
    "ui.density": "Compact",
    "server.port": "8765", "server.public_url": "", "server.enabled": "1",
    "feed.source": "auto", "feed.interval_s": "2", "feed.demo": "0",
    "telegram.enabled": "0", "telegram.chat_id": "", "telegram.bot_username": "",
    "telegram.template": "{symbol} {side} {score}/100 {band}\n{type} - {tf} - {strategy}\n"
                         "Entry {entry} SL {sl} TP {tp}\nValid within {expiry_pct}% of entry",
    "telegram.lang_en": "1", "telegram.lang_fa": "1", "telegram.paybot_enabled": "0",
    "channel.app": "1", "channel.email": "0",
    "payments.tron_address": "", "payments.bep20_address": "", "payments.invoice_minutes": "30",
    "update.repo": "HosseinShahverdi/ml-signal-gateway", "update.auto_check": "1",
    "mt5.path": "", "mt5.login": "", "mt5.server": "",
    "fcm.project_id": "",
}
SECRET_KEYS = {"webhook.secret", "telegram.token", "telegram.paybot_token", "update.token", "mt5.password",
               "bscscan.key", "fcm.server_key"}


def now() -> str:
    return dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_data_dir() -> Path:
    env = os.environ.get("PSB_DATA_DIR")
    if env:
        return Path(env)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home())) / "PSB" / "MLSignalGateway"
    return Path.home() / ".local" / "share" / "psb-ml-signal-gateway"


class AuthError(Exception):
    pass


@dataclass
class Session:
    account_id: int
    username: str
    display_name: str
    role: str
    permissions: set[str]

    @property
    def is_admin(self) -> bool:
        return self.role == "Admin"

    def can(self, perm: str) -> bool:
        return self.is_admin or perm in self.permissions


class Engine:
    def __init__(self, data_dir: Path | None = None, on_change: Callable[[str], None] | None = None):
        self.dir = Path(data_dir or default_data_dir())
        for sub in ("datasets", "models", "docs", "backups", "updates", "exports"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._listeners: list[Callable[[str], None]] = [on_change] if on_change else []
        self.live_log: list[str] = []
        self.session: Session | None = None
        self.remote = None              # RemoteClient when a PC trader signs in to an admin's server
        self.services: dict[str, Any] = {}
        self._model_cache: dict[str, Any] = {}
        self._open_db()
        self.monitor = PriceMonitor()
        self.monitor.subscribe(self._on_status)
        self._load_open_signals()
        self.gateway = Gateway(self.secret("webhook.secret"), {}, self.monitor, publish=self._publish,
                               execute=self._execute, models=_ModelCache(self), risk_flags=self._risk_flags,
                               limits_ok=self._limits_ok, audit=lambda m: self.live(m))
        self.gateway.kill_switch = self.setting("kill_switch") == "1"

    # ================================================================ storage
    def _open_db(self) -> None:
        self.db_path = self.dir / "gateway.db"
        fresh = not self.db_path.exists()
        key, self.key_protection = security.load_or_create_master_key(self.dir / "master.key")
        self.master = key
        self.con = sqlite3.connect(str(self.db_path), check_same_thread=False, isolation_level=None)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON")
        if fresh:
            self.con.executescript(dbm.INSTALL_SQL.read_text(encoding="utf-8"))
        self._migrate()
        row = self.con.execute("SELECT wrapped_key FROM encryption_keys WHERE active = 1 AND purpose = 'fields' "
                               "ORDER BY id DESC LIMIT 1").fetchone()
        if row is None:
            dk = security.FieldCipher.generate_key()
            self.con.execute("INSERT INTO encryption_keys (purpose, wrapped_key) VALUES ('fields', ?)",
                             (security.wrap_key(key, dk),))
        else:
            dk = security.unwrap_key(key, row["wrapped_key"])
        self.cipher = security.FieldCipher(dk)
        for k, v in DEFAULT_SETTINGS.items():
            self.con.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
        if not self.secret("webhook.secret"):
            self.set_secret("webhook.secret", security.new_access_code().replace("-", "") + os.urandom(6).hex())

    def _migrate(self) -> None:
        cols = {r["name"] for r in self.con.execute("PRAGMA table_info(accounts)")}
        if "must_change_password" not in cols:  # pragma: no cover - v5 databases
            self.con.execute("ALTER TABLE accounts ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 0")

    def q(self, sql: str, args: tuple | dict = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self.con.execute(sql, args).fetchall()

    def one(self, sql: str, args: tuple | dict = ()) -> sqlite3.Row | None:
        with self._lock:
            return self.con.execute(sql, args).fetchone()

    def x(self, sql: str, args: tuple | dict = ()) -> sqlite3.Cursor:
        with self._lock:
            return self.con.execute(sql, args)

    def enc(self, value: str, aad: str) -> str:
        return self.cipher.encrypt(value, aad)

    def dec(self, token: str | None, aad: str) -> str:
        if not token:
            return ""
        try:
            return self.cipher.decrypt(token, aad).decode()
        except Exception:
            return ""

    # ================================================================ events
    def subscribe(self, fn: Callable[[str], None]) -> None:
        self._listeners.append(fn)

    def unsubscribe_all(self) -> None:
        self._listeners = self._listeners[:1]

    def emit(self, topic: str) -> None:
        for fn in list(self._listeners):
            try:
                fn(topic)
            except RuntimeError:
                pass

    def live(self, line: str) -> None:
        self.live_log.insert(0, f"{dt.datetime.now().strftime('%H:%M:%S')} {line}")
        del self.live_log[300:]
        self.emit("log")

    def audit(self, action: str, target: str = "", detail: str = "") -> None:
        actor = self.session.username if self.session else "system"
        self.x("INSERT INTO audit_log (actor, action, target, detail) VALUES (?, ?, ?, ?)", (actor, action, target, detail))
        self.emit("audit")

    def audit_rows(self, limit: int = 200, target: str | None = None) -> list[sqlite3.Row]:
        if target:
            return self.q("SELECT * FROM audit_log WHERE target = ? OR detail LIKE ? ORDER BY id DESC LIMIT ?",
                          (target, f"%{target}%", limit))
        return self.q("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))

    # ================================================================ settings
    def setting(self, key: str, default: str = "") -> str:
        r = self.one("SELECT value FROM settings WHERE key = ?", (key,))
        return r["value"] if r else default

    def set_setting(self, key: str, value: Any, log: bool = True) -> None:
        v = "1" if value is True else "0" if value is False else str(value)
        self.x("INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET "
               "value = excluded.value, updated_at = excluded.updated_at", (key, v, now()))
        if log:
            self.audit("setting", key, v if key not in SECRET_KEYS else "***")
        self.emit("settings")

    def flag(self, key: str) -> bool:
        return self.setting(key) == "1"

    def secret(self, key: str) -> str:
        return self.dec(self.setting(key), f"settings.{key}")

    def set_secret(self, key: str, value: str) -> None:
        self.set_setting(key, self.enc(value, f"settings.{key}") if value else "", log=False)
        if self.session:
            self.audit("secret updated", key)
        if key == "webhook.secret" and hasattr(self, "gateway"):
            self.gateway.secret = value

    # ================================================================ accounts / auth
    def has_admin(self) -> bool:
        return self.one("SELECT 1 FROM accounts a JOIN roles r ON r.id = a.role_id WHERE r.name = 'Admin' "
                        "AND a.status = 'active'") is not None

    def bootstrap_default_admin(self) -> tuple[str, str]:
        """First run on the server PC: seed the default admin (admin sign-up is disabled).

        Override with PSB_ADMIN_USER / PSB_ADMIN_PASSWORD before the first start, or define admins
        directly in the database (tools/make_admin.py). The default password must be changed at the
        first sign-in; then create your own admin in Users and delete the default account.
        """
        if self.has_admin():
            raise ValueError("An active admin already exists")
        user = (os.environ.get("PSB_ADMIN_USER") or "admin").strip().lstrip("@")
        password = os.environ.get("PSB_ADMIN_PASSWORD") or "PSB-Admin-2026"
        if len(password) < 8:
            raise ValueError("PSB_ADMIN_PASSWORD must be at least 8 characters")
        row = self.one("SELECT id FROM accounts WHERE username = ?", (user,))
        if row:
            self.x("UPDATE accounts SET role_id = ?, status = 'active', password_hash = ?, "
                   "must_change_password = 1, failed_logins = 0, locked_until = NULL WHERE id = ?",
                   (self.role_id("Admin"), security.hash_password(password), row["id"]))
        else:
            self.create_account(user, "Administrator", "Admin", password, must_change=True)
        self.audit("bootstrap default admin", f"@{user}")
        return user, password

    def _admin_count(self, exclude_id: int | None = None) -> int:
        sql = ("SELECT COUNT(*) n FROM accounts a JOIN roles r ON r.id = a.role_id "
               "WHERE r.name = 'Admin' AND a.status = 'active'")
        args: tuple = ()
        if exclude_id is not None:
            sql += " AND a.id != ?"
            args = (exclude_id,)
        return self.one(sql, args)["n"]

    def _is_admin_account(self, aid: int) -> bool:
        r = self.one("SELECT r.name n FROM accounts a JOIN roles r ON r.id = a.role_id WHERE a.id = ?", (aid,))
        return bool(r and r["n"] == "Admin")

    def role_id(self, name: str) -> int:
        r = self.one("SELECT id FROM roles WHERE name = ?", (name,))
        if not r:
            raise ValueError(f"unknown role {name}")
        return r["id"]

    def create_account(self, username: str, display: str, role: str, password: str | None,
                       status: str = "active", must_change: bool = False, code_id: int | None = None) -> int:
        username = username.strip().lstrip("@")
        if not username or not username.replace("_", "").replace(".", "").isalnum():
            raise ValueError("Username: letters, digits, _ and . only")
        if role == "Admin" and self.session is not None and not self.session.is_admin:
            raise ValueError("Only an admin can create admin accounts")
        if password is not None and len(password) < 8:
            raise ValueError("Password must be at least 8 characters")
        if self.one("SELECT 1 FROM accounts WHERE username = ?", (username,)):
            raise ValueError("Username already exists")
        cur = self.x("INSERT INTO accounts (username, display_name, password_hash, role_id, status, "
                     "must_change_password, joined_via_code_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (username, display or username, security.hash_password(password) if password else None,
                      self.role_id(role), status, int(must_change), code_id))
        aid = cur.lastrowid
        self.x("INSERT OR IGNORE INTO account_settings (account_id) VALUES (?)", (aid,))
        self.x("INSERT OR IGNORE INTO autotrade_profiles (account_id) VALUES (?)", (aid,))
        self.audit("create account", f"@{username}", role)
        self.emit("users")
        return aid

    def _session_for(self, row: sqlite3.Row) -> Session:
        perms = {r["key"] for r in self.q(dbm.named_queries()["Q09"][1], {"account_id": row["id"]}) if r["allowed"]}
        role = self.one("SELECT name FROM roles WHERE id = ?", (row["role_id"],))["name"]
        return Session(row["id"], row["username"], row["display_name"], role, perms)

    def login(self, username: str, password: str) -> Session:
        username = username.strip().lstrip("@")
        row = self.one("SELECT * FROM accounts WHERE username = ?", (username,))
        ok = False
        if row and row["locked_until"] and row["locked_until"] > now():
            raise AuthError("Too many attempts. Try again in a few minutes.")
        if row and row["password_hash"]:
            ok = security.verify_password(row["password_hash"], password)
        if row and not ok:  # one-time login code (reset / new device / PC access)
            ok = self._consume_login_code(row["id"], password)
            if ok:
                self.x("UPDATE accounts SET must_change_password = 1 WHERE id = ?", (row["id"],))
        self.x("INSERT INTO login_attempts (username, success) VALUES (?, ?)", (username, int(ok)))
        if not row or not ok:
            if row:
                fails = row["failed_logins"] + 1
                lock = (dt.datetime.now(UTC) + dt.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ") if fails >= 5 else None
                self.x("UPDATE accounts SET failed_logins = ?, locked_until = ? WHERE id = ?",
                       (0 if lock else fails, lock, row["id"]))
            raise AuthError("Wrong username or password")
        if row["status"] == "banned":
            raise AuthError("This account is banned" + (f": {row['status_reason']}" if row["status_reason"] else ""))
        if row["status"] == "suspended":
            raise AuthError("This account is suspended")
        if row["status"] == "pending":
            raise AuthError("Your account is waiting for admin approval")
        if row["status"] == "deleted":
            raise AuthError("Wrong username or password")
        self.x("UPDATE accounts SET failed_logins = 0, locked_until = NULL, last_seen_at = ? WHERE id = ?",
               (now(), row["id"]))
        row = self.one("SELECT * FROM accounts WHERE id = ?", (row["id"],))
        self.session = self._session_for(row)
        token = os.urandom(24).hex()
        self.x("INSERT INTO sessions (id, account_id, token_hash, expires_at) VALUES (?, ?, ?, ?)",
               (os.urandom(8).hex(), row["id"], hashlib.sha256(token.encode()).hexdigest(),
                (dt.datetime.now(UTC) + dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")))
        self.audit("sign in", f"@{row['username']}")
        return self.session

    # ---------------------------------------------------------------- remote API (PC clients)
    def api_login(self, username: str, password: str, device: str = "pc_client") -> dict:
        """Remote sign-in for PC traders; returns a bearer token (only its hash is stored)."""
        row = self.one("SELECT r.name role FROM accounts a JOIN roles r ON r.id = a.role_id WHERE a.username = ?",
                       (username.strip().lstrip("@"),))
        if row and row["role"] == "Admin":
            raise AuthError("Admin accounts sign in on the server PC only")
        saved = self.session
        try:
            s = self.login(username, password)
        finally:
            self.session = saved
        r = self.one("SELECT * FROM accounts WHERE id = ?", (s.account_id,))
        if self.restrictions(s.account_id).get("no_pc_client") == "1":
            raise AuthError("PC client access is blocked for this account")
        if not self.flag("switch.pc_client_signin") and self.setting("switch.pc_client_signin"):
            raise AuthError("PC client sign-in is turned off by the admin")
        token = os.urandom(32).hex()
        self.x("INSERT INTO sessions (id, account_id, token_hash, expires_at) VALUES (?, ?, ?, ?)",
               (os.urandom(8).hex(), s.account_id, hashlib.sha256(token.encode()).hexdigest(),
                (dt.datetime.now(UTC) + dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")))
        return {"token": token, "must_change_password": bool(r["must_change_password"]), **self.api_me(s.account_id)}

    def api_account(self, token: str | None) -> int | None:
        if not token:
            return None
        r = self.one("SELECT s.account_id FROM sessions s JOIN accounts a ON a.id = s.account_id WHERE s.token_hash = ? "
                     "AND s.revoked_at IS NULL AND s.expires_at > ? AND a.status = 'active'",
                     (hashlib.sha256(token.encode()).hexdigest(), now()))
        return r["account_id"] if r else None

    def api_me(self, aid: int) -> dict:
        row = self.one("SELECT * FROM accounts WHERE id = ?", (aid,))
        sess = self._session_for(row)
        sub = self.subscription(aid)
        prof = self.one("SELECT * FROM autotrade_profiles WHERE account_id = ?", (aid,))
        return {"account": {"id": aid, "username": row["username"], "display_name": row["display_name"], "role": sess.role},
                "permissions": sorted(sess.permissions), "restrictions": self.restrictions(aid),
                "plan": dict(sub) if sub else None, "mode": self.mode, "server_version": "",
                "autotrade": dict(prof) if prof else {}, "strategies": self.api_strategies(aid)}

    def _allowed_strategy_ids(self, aid: int) -> set[int] | None:
        """None = all. Plan strategies intersected with the per-user allow list."""
        sub = self.subscription(aid)
        ids = self.plan_strategy_ids(sub["plan_id"]) if sub else set()
        allow = self.restrictions(aid).get("strategy_allow_list", "")
        if allow:
            keys = {k.strip() for k in allow.split(",") if k.strip()}
            ids = {r["id"] for r in self.strategies() if r["key"] in keys} & (ids or {r["id"] for r in self.strategies()})
        return ids if (sub or allow) else set()

    def api_strategies(self, aid: int) -> list[dict]:
        ids = self._allowed_strategy_ids(aid)
        out = []
        for s in self.strategies(active_only=True):
            if not s["visible"]:
                continue
            out.append({"id": s["id"], "key": s["key"], "name": s["name"], "style": s["style"], "market": s["market"],
                        "timeframe": s["timeframe"], "desc_en": s["desc_en"], "desc_fa": s["desc_fa"],
                        "model": s["model"], "allowed": s["id"] in ids})
        return out

    def api_signals(self, aid: int, limit: int = 200) -> list[dict]:
        sess = self._session_for(self.one("SELECT * FROM accounts WHERE id = ?", (aid,)))
        if not (sess.can("signals.view") or sess.can("pc.panel.signals")):
            raise PermissionError("You do not have permission to view signals")
        r = self.restrictions(aid)
        delay = int(r.get("signal_delay_s") or 0)
        cutoff = (dt.datetime.now(UTC) - dt.timedelta(seconds=delay)).strftime("%Y-%m-%dT%H:%M:%SZ")
        hide_arb = r.get("hide_arbitrage") == "1" or (self.setting("switch.arbitrage_visible") == "0")
        ids = self._allowed_strategy_ids(aid)
        out = []
        for s in self.q("SELECT f.*, s.strategy_id, s.model_score, s.flags, s.last_price FROM v_signal_feed f "
                        "JOIN signals s ON s.id = f.id JOIN strategies st ON st.id = s.strategy_id "
                        "WHERE st.visible = 1 AND f.published_at <= ? ORDER BY f.published_at DESC LIMIT ?", (cutoff, limit)):
            if hide_arb and s["style"] == "arbitrage":
                continue
            d = dict(s)
            d["locked"] = s["strategy_id"] not in ids
            if r.get("read_only") == "1" or d["locked"]:
                d.update(entry=None, sl=None, tp=None)
            out.append(d)
        return out

    def api_save_autotrade(self, aid: int, data: dict) -> None:
        sess = self._session_for(self.one("SELECT * FROM accounts WHERE id = ?", (aid,)))
        if not (sess.can("autotrade.mt5_pc") or sess.can("autotrade.exchange")):
            raise PermissionError("Auto-trade is not allowed for this account")
        cap = float(self.restrictions(aid).get("autotrade_risk_cap_pct") or 10)
        risk = min(float(data.get("risk_pct", 1.0)), cap, float(self.setting("limit.max_risk_per_trade_pct", "10") or 10))
        self.x("UPDATE autotrade_profiles SET enabled = ?, risk_pct = ?, max_open_trades = ?, min_score = ?, paused = ?, "
               "updated_at = ? WHERE account_id = ?", (int(bool(data.get("enabled"))), risk, int(data.get("max_open_trades", 3)),
                                                      int(data.get("min_score", 60)), int(bool(data.get("paused"))), now(), aid))
        self.audit("autotrade settings", self._uname(aid))

    def api_report_order(self, aid: int, d: dict) -> None:
        sess = self._session_for(self.one("SELECT * FROM accounts WHERE id = ?", (aid,)))
        if not (sess.can("autotrade.mt5_pc") or sess.can("autotrade.exchange")):
            raise PermissionError("Auto-trade is not allowed for this account")
        try:
            self.x("INSERT INTO orders (signal_id, account_id, venue, mode, symbol, side, volume, price, status, broker_ref, error) "
                   "VALUES (?, ?, 'mt5_pc_client', ?, ?, ?, ?, ?, ?, ?, ?)",
                   (d["signal_id"], aid, d.get("mode", "demo"), d["symbol"], d["side"], float(d.get("volume", 0)),
                    d.get("price"), d.get("status", "accepted"), d.get("ref"), d.get("error")))
        except sqlite3.IntegrityError:
            pass
        self.x("INSERT INTO mt5_clients (account_id, broker, server, login_masked, account_type, last_heartbeat) "
               "SELECT ?, ?, ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM mt5_clients WHERE account_id = ?)",
               (aid, d.get("broker"), d.get("server"), d.get("login"), d.get("account_type"), now(), aid))
        self.emit("orders")

    def api_orders(self, aid: int) -> list[dict]:
        return [dict(r) for r in self.q("SELECT * FROM orders WHERE account_id = ? ORDER BY id DESC LIMIT 300", (aid,))]

    def must_change_password(self) -> bool:
        if not self.session:
            return False
        r = self.one("SELECT must_change_password FROM accounts WHERE id = ?", (self.session.account_id,))
        return bool(r and r[0])

    def change_password(self, new: str, old: str | None = None) -> None:
        if len(new) < 8:
            raise ValueError("Password must be at least 8 characters")
        row = self.one("SELECT * FROM accounts WHERE id = ?", (self.session.account_id,))
        if old is not None and row["password_hash"] and not security.verify_password(row["password_hash"], old):
            raise ValueError("Current password is wrong")
        self.x("UPDATE accounts SET password_hash = ?, must_change_password = 0 WHERE id = ?",
               (security.hash_password(new), row["id"]))
        self.audit("change password", f"@{row['username']}")

    def logout(self) -> None:
        if self.remote is not None:
            self.remote.logout()
            self.remote, self.session = None, None
            return
        if self.session:
            self.x("UPDATE sessions SET revoked_at = ? WHERE account_id = ? AND revoked_at IS NULL",
                   (now(), self.session.account_id))
            self.audit("sign out", f"@{self.session.username}")
        self.session = None

    def _consume_login_code(self, account_id: int, code: str) -> bool:
        h = security.code_lookup_hash(code)
        r = self.one("SELECT id FROM login_codes WHERE account_id = ? AND code_hash = ? AND used_at IS NULL "
                     "AND expires_at > ?", (account_id, h, now()))
        if r:
            self.x("UPDATE login_codes SET used_at = ? WHERE id = ?", (now(), r["id"]))
            return True
        return False

    def issue_login_code(self, account_id: int, purpose: str) -> str:
        code = security.new_login_code()
        self.x("INSERT INTO login_codes (account_id, code_hash, purpose, expires_at) VALUES (?, ?, ?, ?)",
               (account_id, security.code_lookup_hash(code), purpose,
                (dt.datetime.now(UTC) + dt.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")))
        return code

    def join_with_code(self, code: str, username: str, display: str, password: str) -> str:
        """Sign-up with an access code (typed, no QR). Returns 'active' or 'pending'."""
        h = security.code_lookup_hash(code)
        row = self.one(dbm.named_queries()["Q05"][1], {"code_hash": h})
        if not row:
            raise ValueError("This code is not valid, used up, revoked or expired")
        role = self.one("SELECT name FROM roles WHERE id = ?", (row["role_id"],))["name"]
        if role == "Admin":
            raise ValueError("Access codes cannot create admin accounts")
        status = "active" if row["auto_approve"] else "pending"
        aid = self.create_account(username, display, role, password, status=status, code_id=row["id"])
        self.x("INSERT INTO access_code_uses (code_id, account_id) VALUES (?, ?)", (row["id"], aid))
        if row["plan_id"]:
            self.grant_plan(aid, row["plan_id"], source="access_code")
        if row["strategy_keys"]:
            for k in row["strategy_keys"].split(","):
                s = self.one("SELECT id FROM strategies WHERE key = ?", (k.strip(),))
                if s:
                    self.x("INSERT OR IGNORE INTO autotrade_strategies (account_id, strategy_id) VALUES (?, ?)", (aid, s["id"]))
        if not row["crypto_panel"]:
            self.set_restriction(aid, "no_exchange_connect", "1")
        self.emit("codes")
        return status

    # ---------------------------------------------------------------- users (admin)
    def users(self, status: str | None = None, search: str = "") -> list[sqlite3.Row]:
        sql = "SELECT * FROM v_user_overview WHERE 1=1"
        args: list = []
        if status == "pc":
            sql += " AND (has_pc = 1 OR role = 'PC trader')"
        elif status:
            sql += " AND status = ?"
            args.append(status)
        if search:
            sql += " AND (username LIKE ? OR display_name LIKE ?)"
            args += [f"%{search}%", f"%{search}%"]
        return self.q(sql + " ORDER BY username", tuple(args))

    def user(self, account_id: int) -> sqlite3.Row | None:
        return self.one("SELECT a.*, r.name AS role FROM accounts a JOIN roles r ON r.id = a.role_id WHERE a.id = ?",
                        (account_id,))

    def user_counts(self) -> dict[str, int]:
        rows = self.users()
        c = {"all": len(rows), "pc": sum(1 for r in rows if r["has_pc"] or r["role"] == "PC trader")}
        for s in ("active", "pending", "suspended", "banned"):
            c[s] = sum(1 for r in rows if r["status"] == s)
        return c

    def _uname(self, aid: int) -> str:
        r = self.one("SELECT username FROM accounts WHERE id = ?", (aid,))
        return f"@{r['username']}" if r else str(aid)

    def rename(self, aid: int, name: str) -> None:
        self.x("UPDATE accounts SET display_name = ? WHERE id = ?", (name, aid))
        self.audit("rename", self._uname(aid), name)
        self.emit("users")

    def set_role(self, aid: int, role: str) -> None:
        if role != "Admin" and self._is_admin_account(aid) and self._admin_count(exclude_id=aid) == 0:
            raise ValueError("Keep at least one active admin: create another admin first")
        self.x("UPDATE accounts SET role_id = ? WHERE id = ?", (self.role_id(role), aid))
        self.audit("change role", self._uname(aid), role)
        self.emit("users")

    def set_status(self, aid: int, status: str, reason: str = "") -> None:
        if self.session and aid == self.session.account_id and status != "active":
            raise ValueError("You cannot block your own account")
        if status != "active" and self._is_admin_account(aid) and self._admin_count(exclude_id=aid) == 0:
            raise ValueError("Keep at least one active admin: create another admin first")
        self.x("UPDATE accounts SET status = ?, status_reason = ? WHERE id = ?", (status, reason or None, aid))
        if status == "banned":
            self.x("UPDATE exchange_connections SET status = 'revoked' WHERE account_id = ?", (aid,))
        self.audit(f"status {status}", self._uname(aid), reason)
        self.emit("users")

    def reset_password(self, aid: int) -> str:
        code = self.issue_login_code(aid, "reset_password")
        self.x("UPDATE accounts SET must_change_password = 1 WHERE id = ?", (aid,))
        self.kick(aid, log=False)
        self.audit("reset password", self._uname(aid))
        return code

    def kick(self, aid: int, log: bool = True) -> None:
        self.x("UPDATE sessions SET revoked_at = ? WHERE account_id = ? AND revoked_at IS NULL", (now(), aid))
        if log:
            self.audit("kick (sessions ended)", self._uname(aid))

    def revoke_keys(self, aid: int) -> int:
        n = self.x("DELETE FROM exchange_connections WHERE account_id = ?", (aid,)).rowcount
        self.audit("revoke exchange keys", self._uname(aid), f"{n} removed")
        self.emit("users")
        return n

    def delete_user(self, aid: int) -> None:
        if self.session and aid == self.session.account_id:
            raise ValueError("You cannot delete your own account")
        if self._is_admin_account(aid) and self._admin_count(exclude_id=aid) == 0:
            raise ValueError("Keep at least one active admin: create another admin first")
        name = self._uname(aid)
        self.x("DELETE FROM accounts WHERE id = ?", (aid,))
        self.audit("delete account and keys", name)
        self.emit("users")

    def send_message(self, aid: int, text: str) -> None:
        self.x("INSERT INTO messages (from_account, to_account, body_enc) VALUES (?, ?, ?)",
               (self.session.account_id if self.session else None, aid, self.enc(text, "messages.body_enc")))
        self.audit("message", self._uname(aid))

    def messages_for(self, aid: int) -> list[tuple[str, str]]:
        return [(r["created_at"], self.dec(r["body_enc"], "messages.body_enc"))
                for r in self.q("SELECT * FROM messages WHERE to_account = ? ORDER BY id DESC", (aid,))]

    def restrictions(self, aid: int) -> dict[str, str]:
        return {r["kind"]: r["value"] for r in self.q("SELECT kind, value FROM account_restrictions WHERE account_id = ?", (aid,))}

    def set_restriction(self, aid: int, kind: str, value: str | None) -> None:
        if value in (None, "", "0") and kind not in ("signal_delay_s",):
            self.x("DELETE FROM account_restrictions WHERE account_id = ? AND kind = ?", (aid, kind))
        else:
            self.x("INSERT INTO account_restrictions (account_id, kind, value) VALUES (?, ?, ?) "
                   "ON CONFLICT(account_id, kind) DO UPDATE SET value = excluded.value", (aid, kind, str(value)))
        self.audit("restriction", self._uname(aid), f"{kind}={value}")

    def grant_plan(self, aid: int, plan_id: int, days: int | None = None, source: str = "admin_grant") -> None:
        p = self.one("SELECT period_days FROM plans WHERE id = ?", (plan_id,))
        d = days or p["period_days"]
        start = dt.datetime.now(UTC)
        self.x("UPDATE subscriptions SET status = 'cancelled' WHERE account_id = ? AND status = 'active'", (aid,))
        self.x("INSERT INTO subscriptions (account_id, plan_id, status, starts_at, ends_at, source) VALUES (?, ?, 'active', ?, ?, ?)",
               (aid, plan_id, start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                (start + dt.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ"), source))
        self.audit("grant plan", self._uname(aid), f"plan {plan_id} {d} days")
        self.emit("users")

    def subscription(self, aid: int) -> sqlite3.Row | None:
        return self.one("SELECT * FROM v_active_subscription WHERE account_id = ? ORDER BY ends_at DESC LIMIT 1", (aid,))

    def create_pc_access(self, username: str, plan_id: int | None, ends: str, panels: list[str], max_devices: int) -> str:
        aid = self.create_account(username, username, "PC trader", None, must_change=True)
        if plan_id:
            self.grant_plan(aid, plan_id)
        if ends:
            self.set_restriction(aid, "access_ends", ends)
        self.set_restriction(aid, "max_devices", str(max_devices))
        for p in ("signals", "strategies", "models"):
            self.x("INSERT INTO account_permission_overrides (account_id, permission_key, allowed) VALUES (?, ?, ?) "
                   "ON CONFLICT (account_id, permission_key) DO UPDATE SET allowed = excluded.allowed", (aid, f"pc.panel.{p}", int(p in panels)))
        return self.issue_login_code(aid, "pc_access")

    # ---------------------------------------------------------------- roles
    def roles(self) -> list[sqlite3.Row]:
        return self.q("SELECT * FROM roles ORDER BY id")

    def permission_matrix(self) -> tuple[list[sqlite3.Row], list[sqlite3.Row], dict[tuple[int, str], int]]:
        perms = self.q("SELECT * FROM permissions ORDER BY rowid")
        roles = self.roles()
        cells = {(r["role_id"], r["permission_key"]): r["allowed"] for r in self.q("SELECT * FROM role_permissions")}
        return roles, perms, cells

    def set_role_permission(self, role_id: int, key: str, allowed: bool) -> None:
        r = self.one("SELECT name FROM roles WHERE id = ?", (role_id,))
        if r["name"] == "Admin":
            raise ValueError("Admin always has every permission")
        if allowed:
            self.x("INSERT OR REPLACE INTO role_permissions (role_id, permission_key, allowed) VALUES (?, ?, 1)", (role_id, key))
        else:
            self.x("DELETE FROM role_permissions WHERE role_id = ? AND permission_key = ?", (role_id, key))
        self.audit("role permission", r["name"], f"{key}={int(allowed)}")

    def create_role(self, name: str) -> int:
        cur = self.x("INSERT INTO roles (name) VALUES (?)", (name.strip(),))
        self.audit("create role", name)
        return cur.lastrowid

    # ---------------------------------------------------------------- access codes
    def generate_code(self, label: str, role: str, uses: int, days: int, auto_approve: bool = True,
                      plan_id: int | None = None, strategies: list[str] | None = None, crypto_panel: bool = True) -> str:
        if role == "Admin":
            raise ValueError("Access codes cannot create admin accounts")
        code = security.new_access_code()
        exp = (dt.datetime.now(UTC) + dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.x("INSERT INTO access_codes (code_hash, code_enc, label, role_id, max_uses, expires_at, auto_approve, "
               "plan_id, strategy_keys, crypto_panel) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (security.code_lookup_hash(code), self.enc(code, "access_codes.code_enc"), label or "Untitled",
                self.role_id(role), uses, exp, int(auto_approve), plan_id, ",".join(strategies or []), int(crypto_panel)))
        self.audit("create code", label, f"{uses} uses, {days} days")
        self.emit("codes")
        return code

    def codes(self) -> list[dict]:
        out = []
        for r in self.q("SELECT c.*, r.name AS role FROM access_codes c JOIN roles r ON r.id = c.role_id ORDER BY c.id DESC"):
            if r["revoked_at"]:
                st = "REVOKED"
            elif r["used_count"] >= r["max_uses"]:
                st = "USED"
            elif r["expires_at"] < now():
                st = "EXPIRED"
            elif r["used_count"] == 0:
                st = "NEW"
            else:
                st = "ACTIVE"
            out.append({**dict(r), "code": self.dec(r["code_enc"], "access_codes.code_enc"), "state": st})
        return out

    def revoke_code(self, code_id: int) -> None:
        self.x("UPDATE access_codes SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL", (now(), code_id))
        self.audit("revoke code", str(code_id))
        self.emit("codes")

    def delete_code(self, code_id: int) -> None:
        self.x("DELETE FROM access_codes WHERE id = ?", (code_id,))
        self.audit("delete code", str(code_id))
        self.emit("codes")

    # ================================================================ strategies
    def strategies(self, active_only: bool = False) -> list[sqlite3.Row]:
        sql = ("SELECT s.*, (SELECT name FROM models m WHERE m.strategy_id = s.id AND m.status = 'active') AS model "
               "FROM strategies s")
        return self.q(sql + (" WHERE status = 'active'" if active_only else "") + " ORDER BY s.id")

    def strategy(self, key_or_id) -> sqlite3.Row | None:
        col = "id" if isinstance(key_or_id, int) else "key"
        return self.one(f"SELECT * FROM strategies WHERE {col} = ?", (key_or_id,))

    STRATEGY_FIELDS = ("key", "name", "market", "style", "source_type", "entry_type", "expiry_max_pct",
                       "expiry_max_atr", "expiry_max_age_min", "arb_min_net_edge_pct", "arb_max_life_s", "timeframe",
                       "risk_level", "execution_venue", "min_score", "desc_en", "desc_fa", "visible", "baseline_score")

    def save_strategy(self, data: dict, strategy_id: int | None = None) -> int:
        data = {k: v for k, v in data.items() if k in self.STRATEGY_FIELDS}
        if not data.get("key") or not data.get("name"):
            raise ValueError("Name is required")
        if strategy_id is None:
            if self.strategy(data["key"]):
                raise ValueError(f"A strategy with key '{data['key']}' already exists")
            cols = ",".join(data)
            cur = self.x(f"INSERT INTO strategies ({cols}) VALUES ({','.join('?' * len(data))})", tuple(data.values()))
            strategy_id = cur.lastrowid
            self.audit("create strategy", data["key"])
        else:
            sets = ",".join(f"{k} = ?" for k in data)
            self.x(f"UPDATE strategies SET {sets}, updated_at = ? WHERE id = ?", (*data.values(), now(), strategy_id))
            self.audit("edit strategy", data["key"])
        self._snapshot_strategy(strategy_id)
        self.emit("strategies")
        return strategy_id

    def _snapshot_strategy(self, sid: int) -> None:
        row = dict(self.strategy(sid))
        v = (self.one("SELECT MAX(version) v FROM strategy_versions WHERE strategy_id = ?", (sid,))["v"] or 0) + 1
        self.x("INSERT INTO strategy_versions (strategy_id, version, definition) VALUES (?, ?, ?)",
               (sid, v, json.dumps(row, default=str)))

    def export_strategy(self, sid: int, path: Path) -> Path:
        row = dict(self.strategy(sid))
        for k in ("id", "created_at", "updated_at", "test_alert_at", "status"):
            row.pop(k, None)
        path.write_text(json.dumps({"format": "psb-strategy/1", "strategy": row}, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def import_strategy(self, path: Path) -> int:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        s = data.get("strategy", data)
        base, k, n = s["key"], s["key"], 1
        while self.strategy(k):
            n += 1
            k = f"{base}_{n}"
        s["key"] = k
        return self.save_strategy(s)

    def set_strategy_visible(self, sid: int, visible: bool) -> None:
        self.x("UPDATE strategies SET visible = ? WHERE id = ?", (int(visible), sid))
        self.audit("strategy visible", str(sid), str(visible))
        self.emit("strategies")

    def set_strategy_status(self, sid: int, status: str) -> None:
        try:
            self.x("UPDATE strategies SET status = ? WHERE id = ?", (status, sid))
        except sqlite3.DatabaseError as e:
            raise ValueError(str(e)) from e
        self.audit(f"strategy {status}", self.strategy(sid)["key"])
        self.emit("strategies")

    def delete_strategy(self, sid: int) -> None:
        key = self.strategy(sid)["key"]
        if self.one("SELECT 1 FROM signals WHERE strategy_id = ?", (sid,)):
            self.x("UPDATE strategies SET status = 'disabled', visible = 0 WHERE id = ?", (sid,))
            self.audit("disable strategy (has signals)", key)
        else:
            self.x("DELETE FROM strategies WHERE id = ?", (sid,))
            self.audit("delete strategy", key)
        self.emit("strategies")

    def _strategy_def(self, key: str) -> StrategyDef | None:
        s = self.strategy(key)
        if not s:
            return None
        rule = ExpiryRule(max_distance_pct=s["expiry_max_pct"], max_distance_atr=s["expiry_max_atr"],
                          max_age_s=int(s["expiry_max_age_min"] or 120) * 60,
                          min_net_edge_pct=s["arb_min_net_edge_pct"], max_life_s=s["arb_max_life_s"])
        return StrategyDef(key, s["status"] == "active", s["market"], EntryType(s["entry_type"]), rule,
                           int(s["min_score"]), s["execution_venue"] != "signals_only", int(s["baseline_score"] or 50))

    # ================================================================ webhook entry
    def handle_webhook(self, body: bytes, signature: str | None = None, test: bool = False) -> dict:
        """Called (on the GUI thread) for every POST /webhook."""
        try:
            payload = json.loads(body)
        except Exception:
            return {"code": 400, "reason": "invalid json"}
        key = str(payload.get("strategy", ""))
        sdef = self._strategy_def(key)
        if sdef is None:
            self.live(f"webhook 400 unknown strategy '{key}'")
            return {"code": 400, "reason": f"unknown strategy '{key}'"}
        if test or payload.get("test"):
            # a test alert proves the mapping and the secret; it is recorded but not published
            from .pipeline import parse_alert, valid_signature
            if not valid_signature(self.secret("webhook.secret"), body, signature, payload.get("secret")):
                return {"code": 401, "reason": "unauthorized"}
            try:
                parse_alert(payload)
            except (ValueError, TypeError) as e:
                return {"code": 400, "reason": str(e)}
            self.x("UPDATE strategies SET test_alert_at = ? WHERE key = ?", (now(), key))
            self.live(f"test alert received for {key}: mapping valid")
            self.audit("test alert received", key)
            self.emit("strategies")
            return {"code": 200, "reason": "test alert received"}
        sdef.active = sdef.active  # inactive strategies are rejected by the gateway
        self.gateway.catalog = {key: sdef}
        self.gateway.kill_switch = self.flag("kill_switch")
        price = self._live_price(payload.get("symbol", ""))
        res = self.gateway.handle_webhook(body, signature, live_price=price)
        return {"code": res.code, "id": res.signal_id, "reason": res.reason,
                "score": res.score.final if res.score else None, "executed": res.executed}

    def _risk_flags(self, alert: Alert) -> dict[str, int]:
        flags = {}
        sp = alert.features.get("spread")
        try:
            lim = float(self.setting("limit.spread_flag_pts", "35"))
            if sp is not None and float(sp) > lim:
                flags["Spread flag (high)"] = -5
        except ValueError:
            pass
        if alert.features.get("news"):
            flags["News window"] = -5
        return flags

    def _limits_ok(self) -> bool:
        open_n = self.one("SELECT COUNT(*) n FROM orders WHERE account_id IS NULL AND status IN ('accepted','filled')")["n"]
        return open_n < int(self.setting("limit.max_open_trades", "5"))

    def _publish(self, alert: Alert, bd: ScoreBreakdown) -> None:
        s = self.strategy(alert.strategy)
        m = self.one("SELECT id FROM models WHERE strategy_id = ? AND status = 'active'", (s["id"],))
        self.x("INSERT INTO signals (id, strategy_id, model_id, symbol, side, timeframe, entry, sl, tp, model_score, score, "
               "band, is_baseline, flags, features, last_price) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (alert.id, s["id"], m["id"] if m else None, alert.symbol, alert.side, s["timeframe"], alert.price,
                alert.sl, alert.tp, bd.model_score, bd.final, band_for(bd.final).key, int(bd.baseline),
                json.dumps(bd.flags), json.dumps(alert.features), alert.price))
        for i, leg in enumerate(alert.legs):
            try:
                self.x("INSERT INTO signal_legs VALUES (?, ?, ?, ?, ?, ?)", (alert.id, i + 1, leg.get("venue", ""),
                       leg.get("symbol", ""), leg.get("side", "buy"), float(leg.get("price", 0))))
            except Exception:
                pass
        if self.flag("channel.app"):
            self.x("INSERT INTO signal_deliveries (signal_id, channel, status) VALUES (?, 'app', 'queued')", (alert.id,))
        tg = self.services.get("telegram")
        if self.flag("telegram.enabled") and tg:
            tg.send_signal(alert.id)
        self.live(f"{alert.symbol} {alert.side.upper()} score {bd.final} published -> waiting")
        self.emit("signals")

    def _execute(self, alert: Alert, bd: ScoreBreakdown) -> None:
        s = self.strategy(alert.strategy)
        mode = self.setting("mode", "paper")
        side = "buy" if alert.side != "sell" else "sell"
        if s["execution_venue"] == "mt5_admin":
            mt5 = self.services.get("mt5")
            status, ref, err = "filled", None, None
            if mode in ("demo", "live"):
                if mt5 is None or not mt5.connected():
                    status, err = "rejected", "MT5 not connected"
                else:
                    ok, ref, err = mt5.send_order(alert.symbol, side, float(self.setting("mt5.volume", "0.10")), alert.sl, alert.tp)
                    status = "accepted" if ok else "rejected"
            try:
                self.x("INSERT INTO orders (signal_id, venue, mode, symbol, side, volume, price, status, broker_ref, error) "
                       "VALUES (?, 'mt5_admin', ?, ?, ?, ?, ?, ?, ?, ?)",
                       (alert.id, mode, alert.symbol, side, float(self.setting("mt5.volume", "0.10")), alert.price,
                        status, ref, err))
            except sqlite3.IntegrityError:
                return
            self.x("UPDATE signals SET execution = ? WHERE id = ?", ("executed" if status != "rejected" else "failed", alert.id))
            self.live(f"{alert.symbol} {'paper fill' if mode == 'paper' else status} on MT5" + (f": {err}" if err else ""))
        elif s["execution_venue"] == "member_exchanges" and not self.flag("member_autotrade_paused"):
            ex = self.services.get("exchanges")
            n = 0
            for acc in self.q(dbm.named_queries()["Q18"][1], {"strategy_id": s["id"], "score": bd.final}):
                for conn in self.q("SELECT * FROM exchange_connections WHERE account_id = ? AND status = 'ok'", (acc["id"],)):
                    status, ref, err = "filled", None, None
                    if mode != "paper" and ex is not None:
                        ok, ref, err = ex.place_for_connection(conn, alert, testnet=(mode == "demo"))
                        status = "accepted" if ok else "rejected"
                    try:
                        self.x("INSERT INTO orders (signal_id, account_id, venue, exchange_connection_id, mode, symbol, side, "
                               "volume, price, status, broker_ref, error) VALUES (?, ?, 'exchange', ?, ?, ?, ?, 0, ?, ?, ?, ?)",
                               (alert.id, acc["id"], conn["id"], mode, alert.symbol, side, alert.price, status, ref, err))
                        n += 1
                    except sqlite3.IntegrityError:
                        pass
            self.x("UPDATE signals SET execution = ?, note = ? WHERE id = ?", ("executed" if n else "sent_only",
                                                                              f"{n} users" if n else None, alert.id))
        self.emit("orders")

    # ================================================================ signals / status
    def _load_open_signals(self) -> None:
        for r in self.q("SELECT * FROM v_open_signals"):
            rule = ExpiryRule(max_distance_pct=r["expiry_max_pct"], max_distance_atr=r["expiry_max_atr"],
                              max_age_s=int(r["expiry_max_age_min"] or 120) * 60,
                              min_net_edge_pct=r["arb_min_net_edge_pct"], max_life_s=r["arb_max_life_s"])
            pub = dt.datetime.strptime(r["published_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp()
            self.monitor.register(TrackedSignal(r["id"], r["symbol"], "sell" if r["side"] == "sell" else "buy",
                                                r["entry"], r["sl"], r["tp"], EntryType(r["entry_type"]), rule,
                                                published_at=pub, status=Status(r["status"]),
                                                is_arbitrage=r["side"] == "arb"))

    def _on_status(self, ts: TrackedSignal, old: Status, new: Status, reason: str) -> None:
        r = r_multiple(ts)
        closed = not new.is_open
        note = f"{r:+.1f}R" if r is not None else (reason if new == Status.EXPIRED else None)
        self.x("UPDATE signals SET status = ?, status_reason = ?, result_r = ?, note = COALESCE(?, note), "
               "closed_at = CASE WHEN ? THEN ? ELSE closed_at END WHERE id = ?",
               (new.value, reason, r, note, int(closed), now(), ts.id))
        if closed:
            self.x("UPDATE orders SET status = 'closed', result_r = ?, updated_at = ? WHERE signal_id = ? AND "
                   "status IN ('filled','accepted')", (r, now(), ts.id))
        self.live(f"{ts.symbol} {ts.side.upper()} {new.value.replace('_', ' ')}: {reason}")
        tg = self.services.get("telegram")
        if self.flag("telegram.enabled") and tg and new in (Status.TP_HIT, Status.SL_HIT):
            tg.send_text(f"{ts.symbol} {ts.side.upper()}: {new.value.replace('_', ' ').upper()} {note or ''}")
        self.emit("signals")

    def on_price(self, symbol: str, bid: float, ask: float | None = None) -> None:
        self.x("UPDATE signals SET last_price = ? WHERE symbol = ? AND status IN ('waiting_entry','in_trade')", (bid, symbol))
        self.monitor.on_price(symbol, bid, ask)
        self.monitor.tick_time()

    def _live_price(self, symbol: str) -> float | None:
        feed = self.services.get("feed")
        return feed.last_price(symbol) if feed else None

    def open_symbols(self) -> list[str]:
        return sorted({s.symbol for s in self.monitor.open_signals()})

    def signals(self, flt: str = "All", limit: int = 500, min_score: int = 1) -> list[sqlite3.Row]:
        sql = "SELECT * FROM v_signal_feed f JOIN (SELECT id AS sid, execution, note, last_price, model_score, flags, " \
              "is_baseline FROM signals) x ON x.sid = f.id WHERE score >= ?"
        args: list = [min_score]
        cond = {"Forex": "market = 'forex'", "Crypto": "market = 'crypto'", "Arbitrage": "style = 'arbitrage'",
                "In trade": "status = 'in_trade'", "Waiting": "status = 'waiting_entry'"}.get(flt)
        if cond:
            sql += " AND " + cond
        return self.q(sql + " ORDER BY pinned DESC, published_at DESC LIMIT ?", (*args, limit))

    def signal(self, sid: str) -> sqlite3.Row | None:
        return self.one("SELECT s.*, st.name AS strategy, st.style, st.market, st.expiry_max_pct FROM signals s "
                        "JOIN strategies st ON st.id = s.strategy_id WHERE s.id = ?", (sid,))

    def timeline(self, sid: str) -> list[sqlite3.Row]:
        return self.q(dbm.named_queries()["Q04"][1], {"id": sid})

    def deliveries(self, sid: str) -> dict[str, str]:
        return {r["channel"]: r["status"] for r in self.q("SELECT channel, status FROM signal_deliveries WHERE signal_id = ?", (sid,))}

    def pin(self, sid: str) -> None:
        self.x("UPDATE signals SET pinned = 1 - pinned WHERE id = ?", (sid,))
        self.audit("pin / unpin signal", sid)
        self.emit("signals")

    def invalidate(self, sid: str, reason: str = "invalidated by admin") -> None:
        if self.monitor.get(sid):
            self.monitor.cancel(sid, reason)
        else:
            self.x("UPDATE signals SET status = 'cancelled', status_reason = ? WHERE id = ? AND status IN "
                   "('waiting_entry','in_trade')", (reason, sid))
        self.audit("invalidate signal", sid, reason)
        self.emit("signals")

    def export_signals_csv(self, path: Path) -> Path:
        rows = self.q("SELECT * FROM v_signal_feed ORDER BY published_at")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if rows:
                w.writerow(rows[0].keys())
            w.writerows([tuple(r) for r in rows])
        self.audit("export signals", str(path.name), f"{len(rows)} rows")
        return path

    def orders(self, limit: int = 500) -> list[sqlite3.Row]:
        return self.q("SELECT o.*, a.username FROM orders o LEFT JOIN accounts a ON a.id = o.account_id "
                      "ORDER BY o.id DESC LIMIT ?", (limit,))

    # ---------------------------------------------------------------- stats
    def kpis(self) -> dict[str, Any]:
        today = dt.datetime.now(UTC).strftime("%Y-%m-%d")
        r = self.one("SELECT COUNT(*) n, AVG(score) avg, SUM(status IN ('waiting_entry','in_trade')) open "
                     "FROM signals WHERE published_at >= ?", (today,))
        def wr(lo, hi):
            x = self.one("SELECT COUNT(*) n, SUM(status = 'tp_hit') w FROM signals WHERE status IN ('tp_hit','sl_hit') "
                         "AND score BETWEEN ? AND ?", (lo, hi))
            return round(100 * x["w"] / x["n"]) if x["n"] else None
        allr = self.one("SELECT COUNT(*) n, SUM(status = 'tp_hit') w FROM signals WHERE status IN ('tp_hit','sl_hit')")
        return {"signals": r["n"], "avg": round(r["avg"]) if r["avg"] else None, "open": r["open"] or 0,
                "wr80": wr(80, 100), "wr_low": wr(1, 39), "wr_all": round(100 * allr["w"] / allr["n"]) if allr["n"] else None}

    def band_stats(self) -> list[tuple[str, int, int]]:
        return [(f"{r['low']}-{r['high']}", int(r["win_rate"] or 0), r["closed"]) for r in self.q("SELECT * FROM v_band_performance")]

    def equity(self, min_score: int = 1) -> list[float]:
        eq, out = 0.0, [0.0]
        for r in self.q("SELECT result_r FROM signals WHERE result_r IS NOT NULL AND score >= ? ORDER BY closed_at", (min_score,)):
            eq += r["result_r"]
            out.append(round(eq, 2))
        return out

    # ================================================================ data / training / models
    def datasets(self) -> list[sqlite3.Row]:
        return self.q("SELECT * FROM datasets ORDER BY id DESC")

    def add_dataset(self, src: Path, roles: dict[str, str], rows: int, label_rate: float | None) -> int:
        src = Path(src)
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        dup = self.one("SELECT id FROM datasets WHERE sha256 = ?", (digest,))
        if dup:
            self.x("UPDATE datasets SET column_roles = ? WHERE id = ?", (json.dumps(roles), dup["id"]))
            self.emit("datasets")
            return dup["id"]
        dest = self.dir / "datasets" / f"{digest[:10]}_{src.name}"
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        cur = self.x("INSERT INTO datasets (file_name, file_path, sha256, rows, label_rate, column_roles) VALUES (?, ?, ?, ?, ?, ?)",
                     (src.name, str(dest), digest, rows, label_rate, json.dumps(roles)))
        self.audit("upload dataset", src.name, f"{rows} rows")
        self.emit("datasets")
        return cur.lastrowid

    def set_dataset_roles(self, did: int, roles: dict[str, str]) -> None:
        self.x("UPDATE datasets SET column_roles = ? WHERE id = ?", (json.dumps(roles), did))
        self.emit("datasets")

    def delete_dataset(self, did: int) -> None:
        r = self.one("SELECT * FROM datasets WHERE id = ?", (did,))
        if not r:
            return
        self.x("DELETE FROM datasets WHERE id = ?", (did,))
        try:
            Path(r["file_path"]).unlink(missing_ok=True)
        except OSError:
            pass
        self.audit("delete dataset", r["file_name"])
        self.emit("datasets")

    def register_model(self, model, report, dataset_id: int, strategy_id: int, params: dict) -> int:
        from .ml import ScoreModel  # noqa: F401
        base = f"{self.strategy(strategy_id)['key']}_{report.module.lower().replace(' ', '').replace('.', '')[:8]}"
        n = self.one("SELECT COUNT(*) n FROM models WHERE name LIKE ?", (base + "_v%",))["n"] + 1
        name = f"{base}_v{n}"
        path = self.dir / "models" / f"{name}.joblib"
        model.save(path)
        rep = {k: v for k, v in report.__dict__.items()}
        cur = self.x("INSERT INTO models (name, strategy_id, module, status, auc, f1, lift_pct, features, band_stats, report, "
                     "dataset_id, artifact_path, artifact_sha256) VALUES (?, ?, ?, 'shadow', ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (name, strategy_id, report.module, None if report.auc != report.auc else report.auc, report.f1,
                      self._lift(report), json.dumps(report.features), json.dumps(report.band_stats),
                      json.dumps(rep, default=str), dataset_id, str(path), hashlib.sha256(path.read_bytes()).hexdigest()))
        mid = cur.lastrowid
        self.x("INSERT INTO training_runs (dataset_id, model_id, module, params, status, report, finished_at) "
               "VALUES (?, ?, ?, ?, 'done', ?, ?)", (dataset_id, mid, report.module, json.dumps(params),
                                                    json.dumps(rep, default=str), now()))
        self.audit("train model", name, f"AUC {report.auc:.2f}")
        self.emit("models")
        return mid

    @staticmethod
    def _lift(report) -> float | None:
        top = [b for b in report.band_stats if b[2] >= 5]
        if not top:
            return None
        return round(top[0][1] - report.base_rate * 100, 1)

    def models(self, search: str = "") -> list[sqlite3.Row]:
        return self.q("SELECT m.*, s.name AS strategy, s.key AS strategy_key FROM models m JOIN strategies s ON s.id = m.strategy_id "
                      "WHERE m.name LIKE ? OR s.name LIKE ? ORDER BY m.id DESC", (f"%{search}%", f"%{search}%"))

    def model(self, mid: int) -> sqlite3.Row | None:
        return self.one("SELECT m.*, s.name AS strategy FROM models m JOIN strategies s ON s.id = m.strategy_id WHERE m.id = ?", (mid,))

    def set_model_status(self, mid: int, status: str) -> None:
        m = self.model(mid)
        if status == "active":
            self.x("UPDATE models SET status = 'archived' WHERE strategy_id = ? AND status = 'active'", (m["strategy_id"],))
        self.x("UPDATE models SET status = ? WHERE id = ?", (status, mid))
        self._model_cache.clear()
        self.audit(f"model {status}", m["name"])
        self.emit("models")

    def delete_model(self, mid: int) -> None:
        m = self.model(mid)
        self.x("UPDATE signals SET model_id = NULL WHERE model_id = ?", (mid,))
        self.x("DELETE FROM models WHERE id = ?", (mid,))
        if m["artifact_path"]:
            Path(m["artifact_path"]).unlink(missing_ok=True)
        self._model_cache.clear()
        self.audit("delete model", m["name"])
        self.emit("models")

    def export_model_bundle(self, mid: int, dest: Path) -> Path:
        m = self.model(mid)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(m["artifact_path"], f"{m['name']}.joblib")
            z.writestr("report.json", m["report"] or "{}")
            z.writestr("model.json", json.dumps({k: m[k] for k in m.keys() if k not in ("report",)}, indent=2, default=str))
        self.audit("export model bundle", m["name"])
        return dest

    def export_model_onnx(self, mid: int, dest: Path) -> Path:
        m = self.model(mid)
        import joblib
        try:
            from skl2onnx import to_onnx  # type: ignore
        except ImportError as e:
            raise RuntimeError("ONNX export needs the 'skl2onnx' package: pip install skl2onnx") from e
        import numpy as np
        sm = joblib.load(m["artifact_path"])
        onx = to_onnx(sm.model, np.zeros((1, len(sm.features)), dtype=np.float32))
        dest.write_bytes(onx.SerializeToString())
        self.audit("export ONNX", m["name"])
        return dest

    def predict(self, strategy_key: str, features: dict) -> dict:
        s = self.strategy(strategy_key)
        if not s:
            raise ValueError("unknown strategy")
        model = _ModelCache(self).get(strategy_key)
        if model is None:
            score = int(s["baseline_score"] or 50)
            return {"score": score, "band": band_for(score).key, "model": None, "baseline": True}
        score = model.predict_score(features)
        m = self.one("SELECT name FROM models WHERE strategy_id = ? AND status = 'active'", (s["id"],))
        return {"score": score, "band": band_for(score).key, "model": m["name"], "baseline": False}

    # ================================================================ plans / payments
    def plans(self) -> list[sqlite3.Row]:
        return self.q("SELECT p.*, v.sold, v.state FROM plans p JOIN v_plan_availability v ON v.id = p.id ORDER BY p.id")

    def plan_strategy_ids(self, plan_id: int) -> set[int]:
        return {r["strategy_id"] for r in self.q("SELECT strategy_id FROM plan_strategies WHERE plan_id = ?", (plan_id,))}

    def save_plan(self, pid: int, data: dict, strategy_ids: set[int] | None = None) -> None:
        allowed = ("name_en", "name_fa", "price", "currency", "period_days", "seats", "available", "available_from",
                   "available_until", "f_mobile_signals", "f_crypto_autotrade", "f_pc_mt5_autotrade", "f_arbitrage",
                   "max_exchanges", "max_devices", "desc_en", "desc_fa")
        data = {k: v for k, v in data.items() if k in allowed}
        self.x(f"UPDATE plans SET {','.join(f'{k} = ?' for k in data)}, updated_at = ? WHERE id = ?", (*data.values(), now(), pid))
        if strategy_ids is not None:
            self.x("DELETE FROM plan_strategies WHERE plan_id = ?", (pid,))
            for sid in strategy_ids:
                self.x("INSERT INTO plan_strategies VALUES (?, ?)", (pid, sid))
        self.audit("edit plan", str(pid), f"{data.get('name_en')} {data.get('price')} {data.get('currency')}")
        self.emit("plans")

    def payment_methods(self) -> list[sqlite3.Row]:
        return self.q("SELECT * FROM payment_methods ORDER BY id")

    def save_payment_method(self, mid: int, enabled: bool, address: str, min_conf: int) -> None:
        self.x("UPDATE payment_methods SET enabled = ?, address = ?, min_confirmations = ? WHERE id = ?",
               (int(enabled), address.strip() or None, min_conf, mid))
        self.audit("payment method", str(mid), f"enabled={enabled}")
        self.emit("payments")

    def invoices(self) -> list[sqlite3.Row]:
        return self.q("SELECT i.*, a.username, p.name_en AS plan, pm.asset, pm.network, pm.min_confirmations FROM invoices i "
                      "JOIN accounts a ON a.id = i.account_id JOIN plans p ON p.id = i.plan_id "
                      "JOIN payment_methods pm ON pm.id = i.method_id ORDER BY i.id DESC")

    def create_invoice(self, aid: int, plan_id: int, method_id: int, client: str = "admin") -> sqlite3.Row:
        pm = self.one("SELECT * FROM payment_methods WHERE id = ?", (method_id,))
        if not pm["enabled"] or not pm["address"]:
            raise ValueError("This payment method is off or has no receiving address (Payments > Payment methods)")
        plan = self.one("SELECT * FROM plans WHERE id = ?", (plan_id,))
        # unique amount per open invoice so a plain address can identify the payer
        open_amounts = {round(r["amount"], 4) for r in self.q("SELECT amount FROM invoices WHERE status IN ('awaiting','confirming')")}
        amt, k = round(plan["price"], 4), 1
        while amt in open_amounts:
            amt = round(plan["price"] + 0.0001 * k, 4)
            k += 1
        n = (self.one("SELECT MAX(id) m FROM invoices")["m"] or 0) + 1001
        ref = f"INV-{n}"
        mins = int(self.setting("payments.invoice_minutes", "30"))
        self.x("INSERT INTO invoices (ref, account_id, plan_id, method_id, amount, pay_address, client, expires_at) VALUES "
               "(?, ?, ?, ?, ?, ?, ?, ?)", (ref, aid, plan_id, method_id, amt, pm["address"], client,
                                           (dt.datetime.now(UTC) + dt.timedelta(minutes=mins)).strftime("%Y-%m-%dT%H:%M:%SZ")))
        self.audit("create invoice", ref, f"{amt} {pm['asset']} {pm['network']}")
        self.emit("payments")
        return self.one("SELECT * FROM invoices WHERE ref = ?", (ref,))

    def invoice_action(self, ref: str, action: str, tx: str | None = None) -> None:
        st = {"paid": "paid", "cancel": "cancelled", "review": "review"}[action]
        if tx:
            self.x("UPDATE invoices SET tx_hash = ? WHERE ref = ?", (tx, ref))
        self.x("UPDATE invoices SET status = ? WHERE ref = ?", (st, ref))
        inv = self.one("SELECT id FROM invoices WHERE ref = ?", (ref,))
        self.x("INSERT INTO payment_events (invoice_id, kind, detail) VALUES (?, ?, ?)", (inv["id"], f"manual_{st}", tx))
        self.audit(f"invoice {st}", ref)
        self.emit("payments")

    def expire_invoices(self) -> int:
        n = self.x("UPDATE invoices SET status = 'expired' WHERE status = 'awaiting' AND expires_at < ?", (now(),)).rowcount
        if n:
            self.emit("payments")
        return n

    def revenue_30d(self) -> float:
        since = (dt.datetime.now(UTC) - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return self.one("SELECT COALESCE(SUM(amount), 0) s FROM invoices WHERE status = 'paid' AND paid_at >= ?", (since,))["s"]

    # ================================================================ exchanges
    def exchanges(self) -> list[sqlite3.Row]:
        return self.q("SELECT e.*, (SELECT COUNT(*) FROM exchange_connections c WHERE c.exchange_id = e.id AND c.status = 'ok') members "
                      "FROM exchanges e ORDER BY e.id")

    def save_exchange(self, eid: int, **kw) -> None:
        allowed = ("enabled", "adapter_status", "docs_link", "guide_en", "guide_fa", "passphrase_required", "docs")
        kw = {k: v for k, v in kw.items() if k in allowed}
        if kw.get("enabled") and self.one("SELECT adapter_status FROM exchanges WHERE id = ?", (eid,))[0] != "ready":
            raise ValueError("Only exchanges whose adapter status is Ready can be enabled")
        self.x(f"UPDATE exchanges SET {','.join(f'{k} = ?' for k in kw)} WHERE id = ?", (*kw.values(), eid))
        self.audit("edit exchange", str(eid), ",".join(kw))
        self.emit("exchanges")

    def add_exchange(self, name: str, markets: str) -> int:
        cur = self.x("INSERT INTO exchanges (name, markets) VALUES (?, ?)", (name.strip(), markets))
        self.audit("add exchange", name)
        self.emit("exchanges")
        return cur.lastrowid

    def add_exchange_doc(self, eid: int, src: Path) -> None:
        e = self.one("SELECT * FROM exchanges WHERE id = ?", (eid,))
        docs = json.loads(e["docs"] or "[]")
        dest = self.dir / "docs" / f"{e['name'].lower()}_{Path(src).name}"
        shutil.copy2(src, dest)
        docs.append({"file": Path(src).name, "path": str(dest), "size": dest.stat().st_size,
                     "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(), "uploaded": now()})
        status = e["adapter_status"] if e["adapter_status"] != "none" else "in_dev"
        self.x("UPDATE exchanges SET docs = ?, adapter_status = ? WHERE id = ?", (json.dumps(docs), status, eid))
        self.audit("upload API docs", e["name"], Path(src).name)
        self.emit("exchanges")

    def remove_exchange_doc(self, eid: int, index: int) -> None:
        e = self.one("SELECT * FROM exchanges WHERE id = ?", (eid,))
        docs = json.loads(e["docs"] or "[]")
        if 0 <= index < len(docs):
            d = docs.pop(index)
            Path(d["path"]).unlink(missing_ok=True)
            self.x("UPDATE exchanges SET docs = ? WHERE id = ?", (json.dumps(docs), eid))
            self.audit("remove API doc", e["name"], d["file"])
            self.emit("exchanges")

    def connect_exchange(self, aid: int, eid: int, key: str, secret: str, passphrase: str = "") -> None:
        """Stores a member's keys (write-only). The caller must have verified permissions first."""
        self.x("INSERT INTO exchange_connections (account_id, exchange_id, api_key_enc, api_secret_enc, passphrase_enc) "
               "VALUES (?, ?, ?, ?, ?) ON CONFLICT(account_id, exchange_id) DO UPDATE SET api_key_enc = excluded.api_key_enc, "
               "api_secret_enc = excluded.api_secret_enc, passphrase_enc = excluded.passphrase_enc, status = 'ok', last_check_at = ?",
               (aid, eid, self.enc(key, "exchange_connections.api_key_enc"), self.enc(secret, "exchange_connections.api_secret_enc"),
                self.enc(passphrase, "exchange_connections.passphrase_enc") if passphrase else None, now()))
        self.audit("connect exchange", self._uname(aid), str(eid))
        self.emit("users")

    def connection_secrets(self, conn: sqlite3.Row) -> tuple[str, str, str]:
        return (self.dec(conn["api_key_enc"], "exchange_connections.api_key_enc"),
                self.dec(conn["api_secret_enc"], "exchange_connections.api_secret_enc"),
                self.dec(conn["passphrase_enc"], "exchange_connections.passphrase_enc"))

    # ================================================================ content
    def announcements(self) -> list[sqlite3.Row]:
        return self.q("SELECT an.*, (SELECT COUNT(*) FROM announcement_reads r WHERE r.announcement_id = an.id) reads "
                      "FROM announcements an ORDER BY pinned DESC, id DESC")

    def publish_announcement(self, kind: str, title_en: str, body_en: str, title_fa: str, body_fa: str, audience: str,
                             push: bool, pinned: bool, expires: str | None) -> int:
        cur = self.x("INSERT INTO announcements (kind, title_en, title_fa, body_en, body_fa, audience, send_push, pinned, expires_at) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (kind, title_en, title_fa or None, body_en, body_fa or None,
                                                            audience, int(push), int(pinned), expires or None))
        self.audit("publish news", title_en)
        tg = self.services.get("telegram")
        if push and self.flag("telegram.enabled") and tg:
            tg.send_text(f"{kind.upper()}: {title_en}\n{body_en}")
        self.emit("news")
        return cur.lastrowid

    def set_announcement_pin(self, nid: int, pinned: bool) -> None:
        self.x("UPDATE announcements SET pinned = ? WHERE id = ?", (int(pinned), nid))
        self.emit("news")

    def delete_announcement(self, nid: int) -> None:
        r = self.one("SELECT title_en FROM announcements WHERE id = ?", (nid,))
        self.x("DELETE FROM announcements WHERE id = ?", (nid,))
        self.audit("delete news", r["title_en"] if r else str(nid))
        self.emit("news")

    def legal_docs(self) -> list[sqlite3.Row]:
        """Latest row per doc_key."""
        return self.q("SELECT d.*, (SELECT COUNT(*) FROM legal_acceptances la WHERE la.document_id = d.id) accepted "
                      "FROM legal_documents d WHERE d.id IN (SELECT MAX(id) FROM legal_documents GROUP BY doc_key) ORDER BY d.id")

    def legal_doc(self, did: int) -> sqlite3.Row | None:
        return self.one("SELECT * FROM legal_documents WHERE id = ?", (did,))

    def save_legal_draft(self, did: int, title_en: str, title_fa: str, body_en: str, body_fa: str,
                         reaccept: bool, signup: bool, effective: str) -> int:
        d = self.legal_doc(did)
        if d["status"] == "published":  # editing a published doc creates the next draft version
            cur = self.x("INSERT INTO legal_documents (doc_key, version, title_en, title_fa, body_en, body_fa, status, "
                         "require_reaccept, show_at_signup, effective_at) VALUES (?, ?, ?, ?, ?, ?, 'draft', ?, ?, ?)",
                         (d["doc_key"], d["version"] + 1, title_en, title_fa, body_en, body_fa, int(reaccept), int(signup), effective))
            did = cur.lastrowid
        else:
            self.x("UPDATE legal_documents SET title_en = ?, title_fa = ?, body_en = ?, body_fa = ?, require_reaccept = ?, "
                   "show_at_signup = ?, effective_at = ? WHERE id = ?",
                   (title_en, title_fa, body_en, body_fa, int(reaccept), int(signup), effective, did))
        self.audit("save legal draft", d["doc_key"])
        self.emit("legal")
        return did

    def publish_legal(self, did: int) -> None:
        d = self.legal_doc(did)
        self.x("UPDATE legal_documents SET status = 'retired' WHERE doc_key = ? AND status = 'published' AND id <> ?", (d["doc_key"], did))
        self.x("UPDATE legal_documents SET status = 'published', published_at = ? WHERE id = ?", (now(), did))
        self.audit("publish legal", f"{d['doc_key']} v{d['version']}", "re-accept" if d["require_reaccept"] else "")
        self.emit("legal")

    def new_legal_doc(self, key: str, title_en: str) -> int:
        v = (self.one("SELECT MAX(version) v FROM legal_documents WHERE doc_key = ?", (key,))["v"] or 0) + 1
        cur = self.x("INSERT INTO legal_documents (doc_key, version, title_en, title_fa, body_en, body_fa) VALUES (?, ?, ?, ?, '', '')",
                     (key, v, title_en, title_en))
        self.emit("legal")
        return cur.lastrowid

    # ================================================================ mode / safety
    @property
    def mode(self) -> str:
        return "HALTED" if self.flag("kill_switch") else self.setting("mode", "paper").upper()

    def set_mode(self, mode: str) -> None:
        mode = mode.lower()
        if self.flag("kill_switch"):
            self.set_setting("kill_switch", "0", log=False)
            mode = "paper"  # resume from HALTED always returns to PAPER
        self.set_setting("mode", mode, log=False)
        self.gateway.kill_switch = False
        self.audit("mode", mode.upper())
        self.emit("mode")

    def set_kill(self, on: bool) -> None:
        self.set_setting("kill_switch", "1" if on else "0", log=False)
        if not on:
            self.set_setting("mode", "paper", log=False)
        self.gateway.kill_switch = on
        self.audit("kill switch ON (new orders halted)" if on else "kill switch OFF -> PAPER")
        self.emit("mode")

    # ================================================================ backups / keys
    def backup(self) -> Path:
        tmp = self.dir / "backups" / "tmp.db"
        with self._lock:
            dst = sqlite3.connect(str(tmp))
            self.con.backup(dst)
            dst.close()
        name = self.dir / "backups" / f"gateway_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.db.enc"
        name.write_text(security.FieldCipher(self.master).encrypt(tmp.read_bytes(), aad="backup"), encoding="ascii")
        tmp.unlink()
        self.audit("encrypted backup", name.name)
        return name

    ENC_COLUMNS = [("access_codes", "code_enc"), ("exchange_connections", "api_key_enc"),
                   ("exchange_connections", "api_secret_enc"), ("exchange_connections", "passphrase_enc"),
                   ("messages", "body_enc"), ("devices", "push_token_enc"), ("telegram_links", "chat_id_enc")]

    def rotate_keys(self) -> int:
        """New data key; every encrypted field is re-encrypted; the old key is retired."""
        new_key = security.FieldCipher.generate_key()
        new = security.FieldCipher(new_key)
        n = 0
        with self._lock:
            self.con.execute("BEGIN")
            try:
                for table, col in self.ENC_COLUMNS:
                    pk = "account_id" if table == "telegram_links" else "id"
                    for r in self.con.execute(f"SELECT {pk} AS k, {col} AS v FROM {table} WHERE {col} IS NOT NULL").fetchall():
                        plain = self.cipher.decrypt(r["v"], f"{table}.{col}")
                        self.con.execute(f"UPDATE {table} SET {col} = ? WHERE {pk} = ?", (new.encrypt(plain, f"{table}.{col}"), r["k"]))
                        n += 1
                for k in SECRET_KEYS:
                    v = self.secret(k)
                    if v:
                        self.con.execute("UPDATE settings SET value = ? WHERE key = ?", (new.encrypt(v, f"settings.{k}"), k))
                        n += 1
                self.con.execute("UPDATE encryption_keys SET active = 0, retired_at = ? WHERE active = 1 AND purpose = 'fields'", (now(),))
                self.con.execute("INSERT INTO encryption_keys (purpose, wrapped_key) VALUES ('fields', ?)",
                                 (security.wrap_key(self.master, new_key),))
                self.con.execute("COMMIT")
            except Exception:
                self.con.execute("ROLLBACK")
                raise
        self.cipher = new
        self.audit("rotate keys", "", f"{n} values re-encrypted")
        return n

    def last_rotation(self) -> str:
        r = self.one("SELECT created_at FROM encryption_keys WHERE active = 1 ORDER BY id DESC LIMIT 1")
        return r["created_at"] if r else "-"

    def last_backup(self) -> str:
        files = sorted((self.dir / "backups").glob("*.enc"))
        return files[-1].name if files else "-"


class _ModelCache:
    """Loads the ACTIVE model per strategy (joblib) once per engine; cleared on model changes."""

    def __init__(self, eng: Engine):
        self.eng = eng
        self._cache = eng._model_cache

    def get(self, key: str):
        if key in self._cache:
            return self._cache[key]
        r = self.eng.one("SELECT m.artifact_path FROM models m JOIN strategies s ON s.id = m.strategy_id "
                         "WHERE s.key = ? AND m.status = 'active'", (key,))
        model = None
        if r and r["artifact_path"] and Path(r["artifact_path"]).exists():
            import joblib
            model = joblib.load(r["artifact_path"])
        self._cache[key] = model
        return model

