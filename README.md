# ML Signal Gateway — PC program (Phase 1)

Windows desktop program for **PSB Enterprise**: an Admin console plus a restricted PC client.
Built from `docs/ML_Signal_Gateway_Brief_v5.pdf`. The Android/iOS app is Phase 2.

TradingView strategies send signals → a model scores each one **1–100** → every signal is published with
its score and color → a price monitor tracks its status in real time → optional execution on MT5 (Forex)
or members' own exchange keys (crypto). Low scores never hide or block a signal; they only block auto-execution.

## Run

```bash
pip install -r requirements.txt
python -m app                 # admin console with the animated PSB logo intro
python -m app --client        # restricted PC client (PC trader)
python -m app --lang fa       # Persian, right-to-left
python -m app --theme light   # light / dark / system
python -m app --no-intro
python -m app --screenshots out/   # render every screen to PNG (QA)
```

On Windows you can also double-click `run.bat` (admin) or `run_client.bat` (PC client).
Build a single-folder Windows app with `build_windows.bat` (PyInstaller).

Tests: `python -m pytest -q` (27 tests: scoring, status machine, webhook pipeline, encryption, database, training).

## What works now

| Area | Status |
|---|---|
| Design system | Compact tokens from the brief (12 px body, 28 px rows, 38 px signal rows, 6 px radius, hairline borders), **light and dark** themes, **English and Persian with full RTL** (sidebar moves right, text right-aligned, symbols/prices stay LTR with Unicode isolates), Persian digits and Jalali calendar options, Vazirmatn font bundled, **Lucide icon set** (no plain circles) |
| Logo intro | PSB logo animation: the arrow mark sweeps in with a red arc, the wordmark reveals, a progress line fills, the intro pops, and the logo flies into the program's sidebar |
| 16 desktop screens | Workspace, Train (with Data step), Models, New strategy wizard, Signals, Publish, Users, Roles and PC access, Access codes, Plans, Payments, App control and news, Exchanges, Legal, Settings, restricted PC client — plus Strategies list, Trades and Risk |
| Real-time status | `PriceMonitor` drives Waiting → In trade → TP hit / SL hit, Expired (price moved too far, TP/SL touched before entry, max age, arbitrage net edge / max life) and Cancelled. In PAPER mode a demo price feed drives it live on screen |
| Scoring | Bands 1–19 / 20–39 / 40–59 / 60–79 / 80–100, smooth red→green colors, calibrated probability × 100 minus risk-flag penalties capped at −15, labelled baseline score when no model exists |
| Training | Upload Excel/CSV, column roles guessed, time-ordered 70/15/15 split, isotonic calibration, AUC / precision / recall / F1, confusion matrix, feature importance, win rate per score band, reliability error, leakage warnings. Modules: XGBoost, LightGBM (used if installed, otherwise gradient boosting), Random Forest, Logistic, Isolation Forest, K-Means regime, Ensemble. Models save as joblib |
| Webhook pipeline | `app/core/pipeline.py`: HMAC or shared secret, dedupe, validation, scoring, publish-always, price-monitor registration, execution policy, kill switch, model-failure fallback (baseline, no auto-execute) |
| Admin actions | Generate / copy / revoke access codes (stored SHA-256 hashed), rename, reset password (one-time 10-minute code), kick, suspend, ban with reason, revoke keys, delete, per-user restrictions, create PC trader access, invalidate / pin signals, mode PAPER → DEMO → LIVE (LIVE needs typed confirmation), kill switch, plans editor, manual invoice actions, news composer, feature switches, legal versioning with re-accept. Every action goes to the audit log |
| Security | Argon2id passwords, AES-256-GCM field encryption bound to table.column, data keys wrapped by a master key from Windows DPAPI, SQLCipher support |
| Database | `db/install.sql`: 51 tables, 7 views, 11 triggers, seed data, 20 named queries (Q01–Q20). Enforced rules include append-only audit log, withdraw-enabled keys refused, one ACTIVE model per strategy, no duplicate orders, strategy activation needs a style and a test alert, closed signals cannot reopen, paid invoice starts/extends the subscription, ban ends sessions and pauses auto-trade |

**Safety defaults:** the program always starts in PAPER mode. Live trading is never enabled by default.

## Project layout

```
app/
  main.py               entry point (python -m app)
  core/                 tokens, theme, i18n (+ strings_fa), icons, scoring, status machine,
                        pipeline, security, ml, db, store (UI state + actions)
  ui/                   shell (window, sidebar, top bar), splash (logo intro), widgets
  ui/screens/           workspace, strategies, signals, users, money, content, client
  assets/               PSB logo (+ transparent mark / wordmark), Lucide icons (ISC), Vazirmatn (OFL)
db/install.sql          full schema
docs/                   brief v5 (PDF), screenshots
tests/                  pytest suite
```

## Note on install.sql

The brief says an `install.sql` ships with the PDF, but only the PDF was provided. `db/install.sql` here is
written from the brief's table list (section 10) and rules. If you have the original file, add it and the
two can be reconciled.

## Next (PC program)

1. Persist the console to the encrypted database (replace the in-memory store with `app/core/db.py`).
2. Hub service: FastAPI webhook / REST / WebSocket / JWT on the VPS, wired to `Gateway`.
3. MT5 connector (MetaTrader5 package) for admin execution and PC clients; tick feed into `PriceMonitor`.
4. Plans and payments: chain watcher (TRC20 / BEP20), invoices, Telegram bot.
5. Exchange gateway (ccxt adapters for Binance and Bybit), key vault, member auto-trade.
6. Then Phase 2: Flutter Android/iOS app.

Legal note from the brief: running a signal service and trading on members' accounts can be regulated in some
countries. Review this before opening the service to others. This is not legal advice.
