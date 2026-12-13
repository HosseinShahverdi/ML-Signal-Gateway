# PSB - ML Signal Gateway (v0.3.4)

Always-online Windows client + central PHP/MySQL server (cPanel).
0.x = early development; v1.0.0/v1.1.0 were prototypes.

## Architecture
- Server (PHP `server/api.php` + MySQL `db/install_mysql.sql`) is the system of record.
- Client stores nothing critical locally; only UI prefs + read-only signals cache in `%APPDATA%\PSB`.
- Server URL: first-run dialog once, saved to `%APPDATA%\PSB\connection.json`; editable in Settings > Server connection.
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
