# Changelog

## v1.1.0 - Launch hardening
- Admin sign-up removed: first run seeds a default admin (admin / PSB-Admin-2026, forced password
  change; PSB_ADMIN_USER / PSB_ADMIN_PASSWORD overrides; tools/make_admin.py for direct DB definition).
- Last-active-admin protection (delete / demote / suspend), access codes can never create admins,
  admin remote sign-in blocked, per-permission gates on /api/signals and auto-trade endpoints (403).
- Fixed ON CONFLICT SQL bug in create_pc_access (PC access creation crashed on SQLite).
- Windows installer (PSB-Gateway-Setup-X.Y.Z.exe, Inno Setup) added to the release workflow;
  in-app updates keep using the verified zip.


## v1.0.0 — 2026-12-06

- Real back end on the encrypted SQLite database (schema v6); no mock data.
- Sign-in, first-run admin setup, one-time codes, roles and per-user restrictions.
- PC traders sign in from their own PCs to the admin's PSB server (`/api/*`).
- TradingView webhook, prediction API, live prices (Binance, MT5), PAPER / DEMO / LIVE execution.
- Telegram signal posts and payment bot; USDT invoices with a TRC20 / BEP20 chain watcher.
- Training registers models (SHADOW / ACTIVE); strategy editor with test alert and simulator.
- In-app updates from GitHub Releases; Windows build published by GitHub Actions.
- Persian test guide: `docs/PSB_Test_Guide_FA.pdf`.
