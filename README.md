# PSB — ML Signal Gateway (Windows program, v1.1.0)

Windows desktop program for **PSB Enterprise**, built from `docs/ML_Signal_Gateway_Brief_v5.pdf`.
One program, two roles:

- **Admin PC** — runs the PSB server: receives TradingView alerts, scores them 1–100, publishes every
  signal, tracks its status from live prices, executes on MT5 (Forex) and members' exchange keys (crypto),
  and manages users, codes, plans, payments, news, legal texts, models and settings.
- **PC trader** — the same program on another PC, signed in to the admin's server with a restricted
  account. Sees only the panels the admin allows and auto-trades on **their own** MT5.

The Android app is Phase 2 (see `docs/UPDATES.md` for the shared update channel).

Test guide (Persian): `docs/PSB_Test_Guide_FA.pdf`.

## Install and run

```bat
pip install -r requirements.txt
python -m app            :: or double-click run.bat
```

First run asks how the PC is used: **Admin** or **PC trader** (enter the admin's server address,
username and the one-time code the admin gave you).

**Admin sign-up is disabled.** Choosing Admin seeds a default admin in the database
(`admin` / `PSB-Admin-2026`; override with `PSB_ADMIN_USER` / `PSB_ADMIN_PASSWORD` before first start).
Sign in with it, set a new password (forced), create your own admin in **Users**, then delete the
default account. Admins can also be defined directly in the database on the server PC:
`python tools/make_admin.py --username boss --password "..."`. The last active admin can never be
deleted, demoted or suspended, access codes can never create admins, and admins cannot sign in
remotely (server PC only).

Data lives in `%APPDATA%\PSB\MLSignalGateway` (encrypted database, models, datasets, backups).
Use `--data DIR` for a separate test folder.

Windows build: `build_windows.bat` → `dist\PSB\PSB.exe`. Pushing a tag `vX.Y.Z` builds the Windows zip
in GitHub Actions and publishes a Release, which the in-app updater installs.

Tests: `python -m pytest -q` (39 tests, including HTTP webhook → signal → status → order end to end).

## What is real now

| Area | How it works |
|---|---|
| Database | `db/install.sql` (51 tables, 7 views, 11 triggers, 20 named queries) on SQLite. Every screen reads and writes it; nothing is mock data. A fresh install starts empty |
| Encryption | AES-256-GCM for every secret column and secret setting; data key wrapped by a master key protected with Windows DPAPI; Argon2id passwords; key rotation re-encrypts everything; encrypted backups |
| Sign-in and roles | First-run admin setup, sign-in with lockout, one-time login codes (reset / new device / PC access), forced password change, join with access code (typed, no QR), editable role permissions, per-user restrictions |
| Webhook server | Built-in HTTP server: `POST /webhook` (TradingView), `POST /predict`, `GET /health`, and `/api/*` for PC traders. Secret in body or HMAC header, de-duplication, validation |
| Signals | Score from the strategy's ACTIVE model (or a labelled baseline), risk-flag penalties capped at −15, always published, status machine (waiting → in trade → TP / SL, expired, cancelled), survives restarts |
| Prices | Binance public prices for crypto (no key needed), MT5 ticks for Forex; a demo feed exists only for testing and is labelled in the top bar |
| Execution | PAPER (recorded fills) → DEMO → LIVE (typed confirmation). MT5 orders via the MetaTrader5 package; exchange orders via Binance / Bybit adapters (testnet in DEMO); limits, kill switch, no duplicate orders |
| Strategies | Create, edit, version, export / import JSON, test alert (real HTTP to the server), activate only after style + test alert, signal simulator |
| Training | Excel / CSV upload, editable column roles, 7 modules, time-ordered split, calibration, metrics, band win rates; trained models are registered (SHADOW → ACTIVE), exportable (.zip, ONNX) |
| Telegram | Signal posts with your template, test connection, payment bot (`/plans /link /status /pay /renew`, long polling — no public URL needed) |
| Payments | Invoices with unique amounts, TRC20 (TronGrid) / BEP20 (BscScan) chain watcher every 60 s, manual paid / cancel, subscriptions start automatically |
| Exchanges | Enable per exchange (only Ready adapters), upload API docs, key guide EN/FA, key permission test (withdraw-enabled keys refused) |
| Updates | Settings > Updates: checks GitHub Releases, verifies SHA-256, installs after closing and restarts |
| UI | Light / dark, English / Persian RTL, Persian digits, Jalali dates, compact tokens, Lucide icons, animated PSB logo intro |

## Needs your accounts to go live

The code for these is in place, but they only work with your own credentials:
TradingView alerts need the server reachable from the internet (router port-forward, a VPS, or a tunnel)
and its address in Settings > Connections; MT5 needs the terminal installed and logged in; Telegram needs
bot tokens; payments need your receiving addresses (and a BscScan key for BEP20); exchange trading needs
member keys; updates from this private repo need a GitHub token with read access.

## Layout

```
app/core/       engine (back end), db, security, scoring, status machine, pipeline, ml, i18n, theme
app/services/   HTTP server + API, price feed, MT5, Telegram, payments, exchanges, updater, remote client
app/ui/         shell, sign-in dialogs, splash, widgets, screens/
db/install.sql  schema v6
tests/          pytest suite
docs/           brief, test guide, update design
```

Legal note from the brief: running a signal service and trading on members' accounts can be regulated in
some countries. Review this before opening the service to others. This is not legal advice.
