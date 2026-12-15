# Changelog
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
