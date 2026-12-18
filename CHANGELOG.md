# Changelog
## v0.5.0 (server-side signal pipeline)
- New server/lib.php: shared DB/helpers moved out of api.php, signal_transition() (transactional, refuses closed),
  psb_decide()/track_signal() = exact port of app/core/status.py PriceMonitor, score_features() (psb-model-1),
  to_binance()/binance_prices(), handle_webhook() shared by api.php and webhook.php.
- New server/webhook.php: tiny always-reachable TradingView entry point; events signal / price / close;
  optional WEBHOOK_IP_ALLOW; never 5xx for bad payloads.
- New server/cron_signals.php (CLI, GET_LOCK, cron_log): age/arb expiry + batched Binance mid prices every minute.
- api.php: requires lib.php; case 'webhook' delegates to handle_webhook(); new admin action cron_status.
- migrate_v050.sql: models.export_json, cron_log, signals(symbol,status) index.
- .htaccess: only api.php/webhook.php reachable; lib/config/cron/tests denied.
- Client: Settings > Server connection shows webhook URL + Copy + last cron run (red > 5 min);
  Strategies list has a "TradingView alert message" dialog with signal/price/close JSON and model feature placeholders.
- Tests: server/tests/{tracker_test,webhook_test,score_parity}.php and tests/test_status_parity.py (shared case table).
- Review fixes: webhook URL derived from the engine's API address (RemoteEngine.webhook_url); TradingView alert
  template uses {{strategy.order.action}} and named plots {{plot("SL")}} / {{plot("TP")}} / {{plot("<feature>")}}
  instead of sl/tp = 0 (which was always rejected); install_mysql.sql legal_documents.status VARCHAR(16)
  (fresh installs aborted on 'published'), also fixed for existing DBs in migrate_v050.sql.
- Verified on MariaDB 10.11 + PHP: tracker_test, webhook_test, cron run, HTTP webhook signal -> in_trade -> tp_hit.

## v0.4.0
- No fake success: _NOT_MIGRATED write stubs raise NotImplementedError(tr("Not available yet in online mode"));
  guard() now shows an error toast. expire_invoices migrated (server-side UPDATE, returns count).
- Migrated admin writes to api.php with engine.py business rules + transactions + audit: set_role, set_status,
  kick, revoke_keys, delete_user, send_message, set_restriction, grant_plan, set_role_permission, create_role,
  save_plan, save_payment_method, invoice_action, expire_invoices, save_exchange, add_exchange,
  publish_announcement, save_strategy (with strategy_versions snapshot).
- Removed raw-SQL e.one()/e.q() from all 15 screen call sites; named RemoteEngine reads backed by existing actions;
  deleted RemoteEngine.one()/q().
- P2 file-upload actions disabled in online mode with tooltip (W.online_disabled).
- tests/test_remote_writes.py records every _call and asserts action+payload; P2 writes raise.
- Review fixes: set_role sends the role name (custom roles no longer fall back to Member); RemoteEngine has real
  subscribe/emit so screens reload after every save; admin messages show their text; expire_invoices never breaks
  the Payments page; money.py docs delete button syntax; old users_set_role no longer blocks role changes when there
  is a single admin.
- Delete user is a soft delete: status 'deleted', username freed (renamed `name~del<id>`), sessions ended, exchange
  keys removed, active subscription cancelled, auto-trade paused; invoices/subscriptions/payments/audit kept.
  Deleted accounts are hidden from the Users list and counts (API filter status=deleted shows them).

## v0.3.9
- Fix crash right after admin login: stats_bands now returns low/high and RemoteEngine.band_stats returns ("low-high", pct, n) like Engine.
- Every paintEvent (widgets.py, splash.py) wrapped in try/except/finally p.end(): a drawing error is logged instead of killing the process.
- Excepthook shows the same error dialog at most once per 10 s.
- Signals: incremental polls merge by id (list no longer empties), redraw only when something changed; offline cache saved only on full loads; api.php uses >= and pin/invalidate set updated_at; db/migrate_v039.sql adds ON UPDATE CURRENT_TIMESTAMP.
- Server URL: order is env > user override > bundled; old APPDATA files without "override" are ignored; source logged at startup; Settings shows the source and has Reset to default; unreachable saved URL falls back to a healthy bundled URL for that run (4 s check).
- Settings: the API-URL save button no longer overrides the local gateway "Save and restart" handler (two methods shared one name).
- _norm keeps rows/count/attempts as ints; added low/high.
- VERSION 0.3.9; release workflow fails on tag builds when the tag does not match VERSION.
- Tests paint every screen with 2-row PDO-style fixtures, catch excepthook errors, test signals delta merge and connection order.

## v0.3.5
- RemoteEngine mirrors Engine signatures/shapes with normalized PDO values and explicit migration stubs.
- Central API adds native PDO types, since-cursor signals, webhook logging, strategy status/save actions, and PC client actions.
- Signals polling moved off the GUI thread with a since cursor and busy guard.
- Release builds write connection.json from PSB_API_URL and fail when the secret is empty.
- Added db/migrate_v035.sql for v0.3.5 schema and default strategy data.

## v0.3.4
- Unify prefs/cache/connection data dir to %APPDATA%\PSB.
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
