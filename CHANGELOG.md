# Changelog

## v1.0.0 — 2026-12-06

- Real back end on the encrypted SQLite database (schema v6); no mock data.
- Sign-in, first-run admin setup, one-time codes, roles and per-user restrictions.
- PC traders sign in from their own PCs to the admin's PSB server (`/api/*`).
- TradingView webhook, prediction API, live prices (Binance, MT5), PAPER / DEMO / LIVE execution.
- Telegram signal posts and payment bot; USDT invoices with a TRC20 / BEP20 chain watcher.
- Training registers models (SHADOW / ACTIVE); strategy editor with test alert and simulator.
- In-app updates from GitHub Releases; Windows build published by GitHub Actions.
- Persian test guide: `docs/PSB_Test_Guide_FA.pdf`.
