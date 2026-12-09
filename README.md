# PSB - ML Signal Gateway (v0.1.0)

Windows client + central server for PSB Enterprise.
Version line: 0.x = early development. v1.0.0 / v1.1.0 were prototypes.

## Architecture
- Server (cPanel: PHP + MySQL) is the system of record. Accounts, roles, signals, strategies,
  plans, invoices and settings live in MySQL (db/install_mysql.sql). A PHP JSON API (Stage 2)
  serves the clients and receives the TradingView webhook.
- Windows client (PySide6): Admin console + restricted trader client. Stores NOTHING critical
  locally; only a read-only signals cache for offline mode (with an offline banner).
- MT5 always executes on the trader's own PC (MetaTrader terminal must be open).
- Telegram: delivery infrastructure prepared (signal_deliveries, telegram_links); worker disabled
  until a non-Iran host is available.
- Payments: invoices + manual admin confirmation now; automatic verification via a payment
  gateway adapter later.

## Stage status
- v0.1.0 (current): MySQL schema + first-admin bootstrap + pinned dependencies.
- Stage 2: PHP API (auth/RBAC, signals, webhook, strategies, users, plans, invoices, settings).
- Stage 3: client on the API + offline signals cache.
- Stage 4: MT5 wiring, Telegram worker, payment gateway.

## Server setup (once)
1. cPanel -> MySQL Databases: create DB + user, grant all privileges.
2. phpMyAdmin -> select DB -> Import db/install_mysql.sql.
3. Upload server/setup.php to public_html and set the four DB credentials at the top.
4. Open https://YOUR-DOMAIN/setup.php, create the first admin, then DELETE setup.php.

## Client install / run
    pip install -r requirements.txt
    python -mapp
Prebuilt installer: Releases -> PSB-Gateway-Setup-0.1.0.exe.
numpy is pinned <2 (NumPy 2.x breaks pyarrow / scikit-learn builds).

## Admin and roles
- No admin sign-up. First admin only via server/setup.php; further admins created in Users.
- The last active admin cannot be deleted, demoted or suspended.
- Non-admins never see admin panels; every API call is permission-checked server-side.

## Updates
GitHub Releases, SHA-256 verified, in-app updater. Release by tagging v0.x.y.

## Security
Keep the repository private for commercial distribution. No secrets are committed.
