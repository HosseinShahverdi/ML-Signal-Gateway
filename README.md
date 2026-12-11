# PSB — ML Signal Gateway (v0.2.x)

Windows client + central server for **PSB Enterprise**.
Version line: `0.x` = early development. `v1.0.0` / `v1.1.0` were prototypes.

## Architecture (always-online)
- **Server (cPanel: PHP + MySQL)** is the system of record. Accounts, roles, signals, strategies,
  plans, invoices and settings live in MySQL (`db/install_mysql.sql`). The PHP JSON API
  (`server/api.php`) serves every client and receives the TradingView webhook.
- **Windows client (PySide6)** stores **nothing critical locally**. It always talks to the central
  API. Only non-critical UI prefs and a read-only signals cache (offline mode) live on the PC.
- **Server address** is read from `connection.json` (bundled next to the exe) or registered once via
  the first-run dialog / **Settings > Server connection**. Users are never asked for a per-user address.
- **MT5** executes on the trader's own PC (MetaTrader terminal must be open).
- **Telegram**: delivery tables prepared (`signal_deliveries`, `telegram_links`); worker disabled until
  a non-Iran host is available.
- **Payments**: invoices + manual admin confirmation now; gateway auto-confirm later.

## In-app updates (admin-controlled)
- **Settings > Updates > Manifest URL**: point to your own manifest, e.g. `https://HOST/psb/update.json`.
  When set, updates come from that URL (SHA-256 verified), **not** from GitHub.
  Manifest format: `{"version","name","url","sha256","notes"}` (see `server/update.sample.json`).
- If Manifest URL is empty, the updater falls back to GitHub Releases (`update.repo` + optional token).
- Publishing: upload the new zip to your host, compute its SHA-256, edit `update.json`, then
  Settings > Updates > Check now > Download and install.

## Server setup (once)
1. cPanel -> MySQL Databases: create DB + user, grant all privileges.
2. phpMyAdmin -> select DB -> Import `db/install_mysql.sql` (51 tables, 7 views, 63 FKs; no triggers).
3. Upload `server/setup.php`, set the four DB credentials, open it, create the first admin,
   then **DELETE setup.php**.
4. Upload `server/api.php` + a filled `server/config.php` (from `config.sample.php`) to `public_html/psb/`.
   `config.php` holds secrets: keep it on the host only, never in git.
5. Check `https://HOST/psb/api.php?action=health` -> `{"ok":true,"tables":51}`.

## Client install / run
    pip install -r requirements.txt
    python -m app
Prebuilt installer: Releases -> `PSB-Gateway-Setup-0.2.x.exe` (bundles `connection.json`).
`numpy` is pinned `<2` (NumPy 2.x breaks pyarrow / scikit-learn builds).

## Admin and roles
- No admin sign-up. First admin only via `server/setup.php`; further admins created by an admin.
- The last active admin cannot be deleted, demoted or suspended.
- Non-admins never see admin panels; every API call is permission-checked server-side.

## Stage status
- v0.2.x (current): always-online client (login/signals/strategies/users/plans/settings), server
  registration UI, offline signals cache + banner, admin-controlled update manifest.
- Stage 3b: remaining admin write panels (training/models, codes/roles, payments, exchanges,
  news/legal), MT5 auto-trade wiring, Telegram worker, payment gateway.

## Security
Keep the repository private for commercial distribution. No secrets are committed
(`server/config.php` is git-ignored).
