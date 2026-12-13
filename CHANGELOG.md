# Changelog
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
