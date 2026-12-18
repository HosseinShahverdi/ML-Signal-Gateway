# PSB - ML Signal Gateway (v0.5.0)

Always-online Windows client + central PHP/MySQL server (cPanel).
0.x = early development. The old v1.0.0 / v1.1.0 tags were prototypes and must not exist as releases
(the updater would offer them as "newer").

## Architecture
- **Server** (PHP `server/api.php` + MySQL/MariaDB) is the system of record. TradingView alerts arrive at
  `api.php?action=webhook`; every alert is logged in `webhook_log` before validation.
- **Client** keeps nothing critical locally: UI prefs, a read-only signals cache and `startup.log` in `%APPDATA%\PSB`.
  The Signals page polls the server every 8 s and only fetches changed rows.
- **MT5** executes on the trader PC. Telegram worker / payment gateway = later phases.
- **Updates**: Settings > Updates > Manifest URL (your host), or GitHub Releases as fallback.

## Server address (connection.json)
The client looks for the API URL in this order and uses the first valid one:

| Order | Source | Where | When it exists |
|---|---|---|---|
| 1 | `env` | `PSB_API_URL` environment variable | developers only |
| 2 | `user` | `%APPDATA%\PSB\connection.json` with `"override": true` | only after a user saves a different URL in Settings or in the first-run dialog |
| 3 | `bundled` | `connection.json` next to `PSB.exe` (PyInstaller puts it in `_internal\`) | written at build time from `PSB_API_URL`; this is the release default |

- Normal users never type the address; it ships inside the build.
- Old `%APPDATA%` files from builds before v0.3.9 have no `"override"` flag and are ignored.
- Settings > Server connection shows the URL in use and its source, plus **Reset to default** (deletes the user override).
- If a saved user URL is unreachable at startup and the bundled one answers, the bundled URL is used for that run and a toast says so.
- `startup.log` records `API URL ... from <source> (<path>)` on every start.

## Server setup (new install)
1. cPanel: create DB + user; phpMyAdmin import `db/install_mysql.sql`.
2. Run the migrations in order: `db/migrate_v035.sql`, then `db/migrate_v039.sql`.
   They use `ADD COLUMN IF NOT EXISTS`, which needs MariaDB 10.3+ (the usual cPanel database).
3. Upload `server/setup.php`, set creds, create the first admin, then DELETE `setup.php`.
4. Upload `server/api.php` + `server/.htaccess` + a filled `server/config.php` (from `config.sample.php`,
   with a long random `WEBHOOK_SECRET`) to `public_html/psb/`.
5. Check `https://YOUR-HOST/psb/api.php?action=health` -> `"ok":true,"tables":52`.

## Upgrading an existing server
Always migrate the database first, then upload `api.php`.
- from v0.3.8: run `db/migrate_v039.sql` (adds auto-update of `signals.updated_at`), upload `api.php`.
- from v0.3.4 or older: run `migrate_v035.sql`, then `migrate_v039.sql`, upload `api.php`.

## TradingView webhook
- URL: `https://YOUR-HOST/psb/api.php?action=webhook` (port 443 only; TradingView rejects other ports and
  cancels requests that take longer than 3 s). The server must be reachable from outside the country.
- Message (JSON):
  ```json
  {"secret":"<WEBHOOK_SECRET>","strategy":"default","symbol":"{{ticker}}","side":"buy",
   "price":{{close}},"sl":0,"tp":0,"timeframe":"{{interval}}","time":"{{timenow}}"}
  ```
  `sl` / `tp` must be real price levels (> 0). Duplicates of the same alert are ignored.
- Rejected alerts are visible in the `webhook_log` table (`result` = `rejected: secret | strategy | levels`).

## Build and release
- Local: `set PSB_API_URL=https://YOUR-HOST/psb/api.php` then `build_windows.bat`
  (the build stops if `PSB_API_URL` is empty).
- CI: set the repo secret (or variable) `PSB_API_URL`, bump `VERSION` in `app/core/engine.py`, push tag `vX.Y.Z`.
  The release workflow fails if the tag does not match `VERSION`.
- Output: `PSB-Gateway-Setup-X.Y.Z.exe` (installer, bundles VC runtime + connection.json) and
  `PSB-Gateway-Windows-X.Y.Z.zip` + `SHA256SUMS.txt` for the updater.

## Development
```
pip install -r requirements-dev.txt
python -m app
$env:QT_QPA_PLATFORM="offscreen"; python -m pytest -q      # 51 tests
```
`tests/test_remote_screens.py` opens and paints every admin and PC-client screen against a fake API that returns
MySQL-style string numbers, and fails on any logged error or unhandled exception. Keep its fixtures non-empty.
numpy pinned <2. 64-bit Windows 10+.

## Client acceptance test (v0.3.9)
Run on the client PC with the new installer. Note pass/fail for each step; on any failure send
`%APPDATA%\PSB\startup.log` and a screenshot.

**Before you start**
- Server: `migrate_v039.sql` executed and new `api.php` uploaded; `?action=health` returns `"ok":true`.
- Uninstall the old version first (your data on the server is not affected).

| # | Step | Expected |
|---|---|---|
| 1 | Install and start PSB | No server-address dialog. Intro, then sign-in. |
| 2 | Open `%APPDATA%\PSB\startup.log` | A line `API URL https://... from bundled (...)` |
| 3 | Sign in as **admin** | Workspace opens; app does not close. Band chart labels are ranges (`80-100`, `60-79`...), not `strong` / `good`. |
| 4 | Open every admin page from the menu (Workspace, Data, Train, Models, Strategies, Signals, Publish, Users, Roles, Access codes, Plans, Payments, Exchanges, App control, Legal, Trades, Risk, Settings) | Every page opens. No error dialog, no "This panel could not be loaded". |
| 5 | Signals page: leave it open for 60 s | The list stays full (does not go empty). |
| 6 | Send one TradingView test alert (or a test webhook) | The new signal appears on the Signals page within ~10 s without clicking refresh. |
| 7 | Pin that signal, then invalidate it | Within ~10 s the pin icon appears, then the status changes to cancelled. |
| 8 | Settings > Server connection | Shows the URL and `Source: bundled (...)`. |
| 9 | Change the URL to a wrong address, Save, restart PSB | App starts with the bundled server and shows "Saved server unreachable; using the bundled server URL." |
| 10 | Settings > Server connection > **Reset to default**, restart | Source is `bundled` again. |
| 11 | Sign out, sign in as a **member / PC trader** | Client console opens; Signals, Strategies (with descriptions) and Account pages open without errors. |
| 12 | Switch language to Persian (فارسی) and repeat step 4 quickly | Layout is RTL, no crash, new Settings texts are in Persian. |
| 13 | Settings > Updates > Check now | Says up to date (no offer of v1.x). |

### راهنمای تست برای مشتری (نسخه 0.3.9)
اول نسخه قبلی را حذف و نسخه جدید را نصب کنید. اگر هر مرحله خطا داد، فایل `%APPDATA%\PSB\startup.log` و اسکرین‌شات را بفرستید.
1. برنامه را اجرا کنید: نباید آدرس سرور را بپرسد.
2. در `startup.log` باید خطی با `from bundled` باشد.
3. با ادمین وارد شوید: برنامه نباید بسته شود. در نمودار باندها برچسب‌ها باید بازه‌ای باشند (مثل `80-100`).
4. همه صفحه‌های منوی ادمین را یکی‌یکی باز کنید: هیچ پیام خطایی نباید بیاید.
5. صفحه سیگنال‌ها را ۶۰ ثانیه باز بگذارید: لیست نباید خالی شود.
6. یک هشدار تست از TradingView بفرستید: سیگنال جدید باید حداکثر در ۱۰ ثانیه بدون رفرش دستی نمایش داده شود.
7. سیگنال را سنجاق و سپس باطل کنید: تغییرات باید در حدود ۱۰ ثانیه دیده شوند.
8. تنظیمات > اتصال سرور: آدرس و منبع `bundled` نمایش داده شود.
9. آدرس را عمداً اشتباه ذخیره کنید و برنامه را دوباره باز کنید: باید با آدرس پیش‌فرض وصل شود و پیغام بدهد.
10. «بازگشت به پیش‌فرض» را بزنید و برنامه را دوباره باز کنید: منبع دوباره `bundled` باشد.
11. با کاربر عادی / تریدر PC وارد شوید: صفحه‌های سیگنال، استراتژی‌ها و حساب کاربری بدون خطا باز شوند.
12. زبان را فارسی کنید و چند صفحه را باز کنید: چیدمان راست‌به‌چپ باشد و برنامه بسته نشود.
13. تنظیمات > به‌روزرسانی > بررسی: نباید نسخه 1.x پیشنهاد شود.

### v0.4.0 additions (admin editing now saves to the server)
Upload the new `api.php` first (no database migration). For each step, reopen the page afterwards to confirm it stuck.

| # | Step | Expected |
|---|---|---|
| 14 | Users: pick a member, change Role to PC trader | Toast "Saved."; list updates without leaving the page; stays after restart. |
| 15 | Users: Approve a pending account, then Suspend it | Status changes; the suspended user is signed out on their next request. |
| 16 | Users: try to suspend / demote / delete the only active admin | Error toast "Keep at least one active admin..."; nothing changes. |
| 17 | Users: toggle "Block auto-trade" on and off | Survives reopening the user. |
| 18 | Roles: switch a Member permission off, sign in as that member | The panel/action is gone; switch it back on. Admin column cannot be changed. |
| 19 | Plans: edit price, Save | New price shows after reopening; Payments KPIs still load. |
| 20 | Payments: mark an awaiting invoice Paid / Cancel | Status changes; audit log has the entry. |
| 21 | Upload / Backup / Rotate keys / Import / Export buttons | Disabled, tooltip "Not available yet in online mode". |

**راهنمای فارسی (۰.۴.۰):** بعد از آپلود `api.php` جدید، در بخش کاربران نقش، وضعیت و محدودیت‌ها را تغییر دهید و صفحه را دوباره باز کنید تا مطمئن شوید ذخیره شده است. غیرفعال کردن یا حذف تنها ادمین فعال باید خطا بدهد. در بخش نقش‌ها یک دسترسی را خاموش کنید و با همان کاربر وارد شوید تا ببینید اعمال شده است. دکمه‌های آپلود، پشتیبان‌گیری و خروجی گرفتن فعلاً غیرفعال هستند.

## Server deployment (v0.5.0 — signals run on the server)

1. Upload to `public_html/psb/`: `lib.php`, `api.php`, `webhook.php`, `cron_signals.php`, `.htaccess`,
   and your filled `config.php` (from `config.sample.php`). `config.php` must never be committed.
2. phpMyAdmin → Import, in order: `db/install_mysql.sql` (new installs), `db/migrate_v035.sql`,
   `db/migrate_v039.sql`, `db/migrate_v050.sql`. All migrations are idempotent.
3. Optional hardening in `config.php`:
   `define('WEBHOOK_IP_ALLOW', '52.89.214.238,34.212.75.30,54.218.53.128,52.32.178.7');`
   (empty/undefined = allow all).
4. cPanel → Cron Jobs (every minute):
   `* * * * * /usr/local/bin/php /home/CPANEL_USER/public_html/psb/cron_signals.php >/dev/null 2>&1`
5. Check `https://HOST/psb/api.php?action=health` → `{"ok":true,...}`, then in the app
   Settings → Server connection: the webhook URL is shown with a Copy button and the last cron run
   (red if older than 5 minutes).

### TradingView alerts (three kinds, same webhook URL)

URL: `https://HOST/psb/webhook.php`

- Signal:
  `{"secret":"...","event":"signal","strategy":"<key>","symbol":"{{ticker}}","side":"{{strategy.order.action}}","price":{{close}},"sl":{{plot("SL")}},"tp":{{plot("TP")}},"timeframe":"{{interval}}","time":"{{time}}","features":{"rsi":{{plot("rsi")}}},"atr":{{plot("atr")}}}`
- Price (one alert per symbol, on bar close — this is how Forex prices reach the server):
  `{"secret":"...","event":"price","symbol":"{{ticker}}","price":{{close}}}`
- Close (optional, strategy-driven exit):
  `{"secret":"...","event":"close","strategy":"<key>","symbol":"{{ticker}}","result":"tp_hit","price":{{close}}}`

Crypto prices are additionally refreshed every minute from Binance bookTicker by the cron.
Bad payloads return 400/401/404 (never 5xx, so TradingView does not retry-storm).

### Server tests

Notes: `.htaccess` blocks `*.json` in this folder, so host the updater manifest (update.json) in a different folder.
The tracker uses one price per tick (mid for crypto, the alert price for forex). A market-entry signal is checked
against the distance tolerance on every tick while waiting (the desktop tracker only checked it at publish time).

## Troubleshooting
| Symptom | Check |
|---|---|
| App closes right after sign-in | `startup.log`; look for `paint failed:` or `Unhandled exception`. |
| Connects to an old server | Settings > Server connection: if Source is `user`, click Reset to default. |
| Signals never arrive | `webhook_log` on the server: no row = TradingView cannot reach the host; `rejected: ...` = payload/secret problem. |
| `cannot reach server` | Open `api.php?action=health` in a browser on the same PC. |

## Roles / security
No admin sign-up; first admin via `setup.php`; the last active admin is protected; members see signals only.
Keep the repo private; `config.php` is never committed.

## Legacy / dev-only
`app/core/engine.py` (local SQLite engine) is kept for `Session` / `VERSION` and tests only;
the runtime uses the central API. Admin actions not yet on the API are listed in `RemoteEngine._NOT_MIGRATED`
(they do nothing and log `not migrated: <name>` once).
