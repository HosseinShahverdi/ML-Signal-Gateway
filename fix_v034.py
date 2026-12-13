import io


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, t):
    io.open(p, "w", encoding="utf-8", newline="\n").write(t)


def rep(p, old, new):
    t = rd(p)
    if old not in t:
        print("skip", p)
        return
    wr(p, t.replace(old, new, 1))
    print("patched", p)


rep(
    "app/core/remote_engine.py",
    '        d = Path(os.environ.get("PSB_DATA_DIR", Path.home() / ".psb")); d.mkdir(parents=True, exist_ok=True)\n        return d / "ui_prefs.json"',
    '        d = data_dir()\n        return d / "ui_prefs.json"',
)
rep(
    "app/ui/shell.py",
    "        self._off_timer = QTimer(self)\n        self._off_timer.timeout.connect(self._refresh_offline)\n        self._off_timer.start(3000)",
    '        if getattr(self, "_off_timer", None) is not None:\n            self._off_timer.stop()\n        self._off_timer = QTimer(self)\n        self._off_timer.timeout.connect(self._refresh_offline)\n        self._off_timer.start(3000)',
)
rep(
    "app/ui/shell.py",
    "    def closeEvent(self, e):\n        if self.svc and not self.preview:\n            self.svc.stop()\n        super().closeEvent(e)",
    '    def closeEvent(self, e):\n        if self.svc and not self.preview:\n            if getattr(self.svc, "client", None) is not None:\n                self.svc.client.stop()\n            self.svc.stop()\n        super().closeEvent(e)',
)
rep(
    "app/main.py",
    "        def signed_out():\n            svc.stop()\n            win.hide()",
    '        def signed_out():\n            if getattr(svc, "client", None) is not None:\n                svc.client.stop()\n            svc.stop()\n            win.hide()',
)
rep(
    "app/ui/screens/signals.py",
    '        self._poll.timeout.connect(lambda: self.refresh("signals"))',
    '        self._poll.timeout.connect(lambda: self.isVisible() and self.refresh("signals"))',
)
rep(
    "server/api.php",
    "  if($st==='active'){ $sid=(int)(one($pdo,\"SELECT strategy_id FROM models WHERE id=?\",[$id])['strategy_id']??0);",
    "  if($st==='active'){ $row=one($pdo,\"SELECT strategy_id FROM models WHERE id=?\",[$id]); $sid=(int)($row?$row['strategy_id']:0);",
)
wr(
    "README.md",
    """# PSB - ML Signal Gateway (v0.3.4)

Always-online Windows client + central PHP/MySQL server (cPanel).
0.x = early development; v1.0.0/v1.1.0 were prototypes.

## Architecture
- Server (PHP `server/api.php` + MySQL `db/install_mysql.sql`) is the system of record.
- Client stores nothing critical locally; only UI prefs + read-only signals cache in `%APPDATA%\\PSB`.
- Server URL: first-run dialog once, saved to `%APPDATA%\\PSB\\connection.json`; editable in Settings > Server connection.
- MT5 executes on the trader PC. Telegram worker / payment gateway = later phases.
- Updates: Settings > Updates > Manifest URL (your host) or GitHub Releases fallback.

## Server setup
1. cPanel: create DB+user; phpMyAdmin import `db/install_mysql.sql`.
2. Upload `server/setup.php`, set creds, create first admin, DELETE setup.php.
3. Upload `server/api.php` + `server/.htaccess` + filled `server/config.php` (from config.sample.php) to public_html/psb/.
4. Run the host sync SQL below (idempotent).
5. health -> tables:51.

## Host sync SQL (run once on existing DB)
INSERT IGNORE INTO role_permissions (role_id,permission_key) VALUES (2,'pc.panel.signals');
INSERT IGNORE INTO strategies (`key`,name,market,style,status,baseline_score,test_alert_at,visible)
  VALUES ('default','Default feed','forex','swing','active',60,UTC_TIMESTAMP(),1);

## Client
pip install -r requirements.txt && python -m app
Installer: Releases PSB-Gateway-Setup-0.3.x.exe (bundles VC runtime + connection.json).
numpy pinned <2. 64-bit Windows 10+.

## Roles / security
No admin sign-up; first admin via setup.php; last-active-admin protected; members see signals only.
Keep repo private; config.php never committed.

## Legacy / dev-only
app/core/engine.py local SQLite engine retained for Session/VERSION + tools/make_admin.py + tests only;
runtime uses the central API. Raw-SQL admin subpanels show empty/error until phase 3b-b.
""",
)
wr(
    "CHANGELOG.md",
    """# Changelog
## v0.3.4
- Unify prefs/cache/connection data dir to %APPDATA%\\PSB.
- Stop offline-banner timer on rebuild; stop client poll thread on sign-out/close.
- Signals poll only when visible; guard models_set_status row lookup.
- Refresh README/CHANGELOG; document host sync SQL + legacy engine scope.
## v0.3.3
- Fix admin mode KeyError, QLabel UnboundLocal regression, online client data (CentralClient), first-run server prompt.
## v0.3.2
- Startup logging, single-instance, AppData paths, bundled VC runtime, panel build guards.
## v0.3.1 / v0.3.0
- Admin console via central API; bearer header fix; public registration; webhook->signal e2e; live polling.
## v0.2.x / v0.1.0
- Always-online client, connection.json, MySQL schema, first-admin bootstrap, pinned deps.
""",
)
print("CLEANUP COMPLETE")
