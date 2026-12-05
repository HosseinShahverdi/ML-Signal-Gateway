-- =====================================================================================
-- ML Signal Gateway - install.sql (brief v5, section 10)
-- 51 tables, 7 views, 11 triggers, seed data, 20 named queries (Q01-Q20, commented).
-- Target: SQLite 3.45+ / SQLCipher. Portable types for a later PostgreSQL port.
-- Run (encrypted):  sqlcipher gateway.db  ->  PRAGMA key='...';  .read install.sql
-- The key is set by the installer from the Windows credential store (DPAPI); it is not in this file.
-- Columns named *_enc hold AES-256-GCM ciphertext (base64) produced by app/core/security.py.
-- Timestamps are UTC ISO-8601 text.
-- =====================================================================================
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ------------------------------------------------------------------ Core (4)
CREATE TABLE schema_meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE settings (
  key        TEXT PRIMARY KEY,
  value      TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE languages (
  code       TEXT PRIMARY KEY,               -- en, fa
  name       TEXT NOT NULL,
  direction  TEXT NOT NULL CHECK (direction IN ('ltr','rtl')),
  is_default INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0,1))
);

CREATE TABLE score_bands (
  key      TEXT PRIMARY KEY,                 -- strong, good, caution, risky, very_risky
  low      INTEGER NOT NULL CHECK (low BETWEEN 1 AND 100),
  high     INTEGER NOT NULL CHECK (high BETWEEN 1 AND 100),
  color    TEXT NOT NULL,
  name_en  TEXT NOT NULL,
  name_fa  TEXT NOT NULL,
  behavior TEXT NOT NULL,
  CHECK (low <= high)
);

-- ------------------------------------------------------------------ Accounts and access (13)
CREATE TABLE roles (
  id        INTEGER PRIMARY KEY,
  name      TEXT NOT NULL UNIQUE,            -- Admin, Member, PC trader, custom
  is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0,1)),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE permissions (
  key     TEXT PRIMARY KEY,                  -- e.g. signals.view
  section TEXT NOT NULL,
  name_en TEXT NOT NULL,
  name_fa TEXT NOT NULL
);

CREATE TABLE role_permissions (
  role_id        INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  permission_key TEXT NOT NULL REFERENCES permissions(key) ON DELETE CASCADE,
  allowed        INTEGER NOT NULL DEFAULT 1 CHECK (allowed IN (0,1)),
  PRIMARY KEY (role_id, permission_key)
);

CREATE TABLE accounts (
  id             INTEGER PRIMARY KEY,
  username       TEXT NOT NULL UNIQUE COLLATE NOCASE,
  display_name   TEXT NOT NULL,
  password_hash  TEXT,                       -- Argon2id; admin never sees it
  role_id        INTEGER NOT NULL REFERENCES roles(id),
  status         TEXT NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending','active','suspended','banned','deleted')),
  status_reason  TEXT,
  suspended_until TEXT,
  language       TEXT NOT NULL DEFAULT 'en' REFERENCES languages(code),
  theme          TEXT NOT NULL DEFAULT 'system' CHECK (theme IN ('system','light','dark')),
  joined_via_code_id INTEGER REFERENCES access_codes(id),
  failed_logins  INTEGER NOT NULL DEFAULT 0,
  locked_until   TEXT,
  last_seen_at   TEXT,
  created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  updated_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE account_permission_overrides (
  account_id     INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  permission_key TEXT NOT NULL REFERENCES permissions(key) ON DELETE CASCADE,
  allowed        INTEGER NOT NULL CHECK (allowed IN (0,1)),   -- grant (1) or deny (0)
  PRIMARY KEY (account_id, permission_key)
);

CREATE TABLE account_restrictions (
  id          INTEGER PRIMARY KEY,
  account_id  INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  kind        TEXT NOT NULL CHECK (kind IN ('no_exchange_connect','no_autotrade','no_pc_client','read_only',
                 'strategy_allow_list','max_devices','max_exchanges','signal_delay_s','autotrade_risk_cap_pct',
                 'access_ends','hide_arbitrage')),
  value       TEXT NOT NULL DEFAULT '1',
  reason      TEXT,
  preset      TEXT,
  ends_at     TEXT,
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  UNIQUE (account_id, kind)
);

CREATE TABLE account_settings (
  account_id        INTEGER PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
  persian_digits    INTEGER NOT NULL DEFAULT 0 CHECK (persian_digits IN (0,1)),
  jalali_calendar   INTEGER NOT NULL DEFAULT 0 CHECK (jalali_calendar IN (0,1)),
  notify_new        INTEGER NOT NULL DEFAULT 1,
  notify_status     INTEGER NOT NULL DEFAULT 1,
  notify_daily      INTEGER NOT NULL DEFAULT 0,
  notify_news       INTEGER NOT NULL DEFAULT 1,
  notify_min_score  INTEGER NOT NULL DEFAULT 1 CHECK (notify_min_score BETWEEN 1 AND 100),
  quiet_from        TEXT,
  quiet_to          TEXT
);

CREATE TABLE devices (
  id             INTEGER PRIMARY KEY,
  account_id     INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  kind           TEXT NOT NULL CHECK (kind IN ('android','ios','pc_client','admin_pc')),
  label          TEXT,
  push_token_enc TEXT,                         -- AES-GCM
  app_version    TEXT,
  revoked        INTEGER NOT NULL DEFAULT 0 CHECK (revoked IN (0,1)),
  last_seen_at   TEXT,
  created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE sessions (
  id           TEXT PRIMARY KEY,               -- random token id (token itself never stored)
  account_id   INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  device_id    INTEGER REFERENCES devices(id) ON DELETE CASCADE,
  token_hash   TEXT NOT NULL UNIQUE,
  expires_at   TEXT NOT NULL,
  revoked_at   TEXT,
  created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE access_codes (
  id            INTEGER PRIMARY KEY,
  code_hash     TEXT NOT NULL UNIQUE,          -- SHA-256 for lookup
  code_enc      TEXT NOT NULL,                 -- AES-GCM admin copy (view / print on PC only)
  label         TEXT NOT NULL,
  role_id       INTEGER NOT NULL REFERENCES roles(id),
  max_uses      INTEGER NOT NULL DEFAULT 1 CHECK (max_uses >= 1),
  used_count    INTEGER NOT NULL DEFAULT 0,
  expires_at    TEXT NOT NULL,
  auto_approve  INTEGER NOT NULL DEFAULT 1 CHECK (auto_approve IN (0,1)),
  plan_id       INTEGER REFERENCES plans(id),
  strategy_keys TEXT,                          -- comma list unlocked on join
  crypto_panel  INTEGER NOT NULL DEFAULT 1 CHECK (crypto_panel IN (0,1)),
  revoked_at    TEXT,
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  CHECK (used_count <= max_uses)
);

CREATE TABLE access_code_uses (
  id         INTEGER PRIMARY KEY,
  code_id    INTEGER NOT NULL REFERENCES access_codes(id) ON DELETE CASCADE,
  account_id INTEGER REFERENCES accounts(id) ON DELETE SET NULL,
  used_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE login_codes (
  id         INTEGER PRIMARY KEY,
  account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  code_hash  TEXT NOT NULL,
  purpose    TEXT NOT NULL CHECK (purpose IN ('new_device','reset_password','pc_access')),
  expires_at TEXT NOT NULL,                    -- issued + 10 minutes
  used_at    TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE login_attempts (
  id         INTEGER PRIMARY KEY,
  username   TEXT NOT NULL,
  ip         TEXT,
  success    INTEGER NOT NULL CHECK (success IN (0,1)),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- ------------------------------------------------------------------ Strategies and models (8)
CREATE TABLE strategies (
  id              INTEGER PRIMARY KEY,
  key             TEXT NOT NULL UNIQUE,
  name            TEXT NOT NULL,
  market          TEXT NOT NULL CHECK (market IN ('forex','crypto')),
  style           TEXT CHECK (style IN ('scalping','short_term','swing','long_term','arbitrage')),
  source_type     TEXT NOT NULL DEFAULT 'tradingview'
                  CHECK (source_type IN ('tradingview','python_plugin','no_code','imported')),
  entry_type      TEXT NOT NULL DEFAULT 'limit' CHECK (entry_type IN ('market','limit','stop')),
  expiry_max_pct  REAL DEFAULT 0.15,
  expiry_max_atr  REAL,
  expiry_max_age_min INTEGER NOT NULL DEFAULT 120,
  arb_min_net_edge_pct REAL,
  arb_max_life_s  INTEGER,
  timeframe       TEXT,
  holding_time    TEXT,
  risk_level      TEXT,
  execution_venue TEXT NOT NULL DEFAULT 'signals_only' CHECK (execution_venue IN ('mt5_admin','member_exchanges','signals_only')),
  min_score       INTEGER NOT NULL DEFAULT 55 CHECK (min_score BETWEEN 1 AND 100),
  desc_en         TEXT,
  desc_fa         TEXT,
  visible         INTEGER NOT NULL DEFAULT 1 CHECK (visible IN (0,1)),
  status          TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','active','disabled')),
  plugin_sha256   TEXT,
  test_alert_at   TEXT,
  baseline_score  INTEGER NOT NULL DEFAULT 50,
  created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE strategy_versions (
  id          INTEGER PRIMARY KEY,
  strategy_id INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  version     INTEGER NOT NULL,
  definition  TEXT NOT NULL,                   -- JSON export (import / backup)
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  UNIQUE (strategy_id, version)
);

CREATE TABLE strategy_instruments (
  strategy_id INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  symbol      TEXT NOT NULL,
  mt5_symbol  TEXT,
  PRIMARY KEY (strategy_id, symbol)
);

CREATE TABLE strategy_alert_map (
  strategy_id  INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  alert_field  TEXT NOT NULL,
  signal_field TEXT NOT NULL,
  required     INTEGER NOT NULL DEFAULT 1 CHECK (required IN (0,1)),
  PRIMARY KEY (strategy_id, alert_field)
);

CREATE TABLE strategy_features (
  strategy_id INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  source      TEXT NOT NULL DEFAULT 'alert' CHECK (source IN ('alert','candles','computed')),
  PRIMARY KEY (strategy_id, name)
);

CREATE TABLE datasets (
  id          INTEGER PRIMARY KEY,
  strategy_id INTEGER REFERENCES strategies(id) ON DELETE SET NULL,
  file_name   TEXT NOT NULL,
  sha256      TEXT NOT NULL,
  rows        INTEGER NOT NULL,
  label_rate  REAL,
  column_roles TEXT NOT NULL,                  -- JSON {column: role}
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE models (
  id          INTEGER PRIMARY KEY,
  name        TEXT NOT NULL UNIQUE,
  strategy_id INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  module      TEXT NOT NULL,
  status      TEXT NOT NULL DEFAULT 'archived' CHECK (status IN ('active','shadow','archived')),
  auc         REAL,
  f1          REAL,
  lift_pct    REAL,
  features    TEXT,                            -- JSON list
  band_stats  TEXT,                            -- JSON [[band, win%, n], ...]
  artifact_path TEXT,
  artifact_sha256 TEXT,
  trained_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);
CREATE UNIQUE INDEX ux_models_one_active ON models(strategy_id) WHERE status = 'active';

CREATE TABLE training_runs (
  id          INTEGER PRIMARY KEY,
  dataset_id  INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
  model_id    INTEGER REFERENCES models(id) ON DELETE SET NULL,
  module      TEXT NOT NULL,
  params      TEXT NOT NULL,                   -- JSON
  split       TEXT NOT NULL DEFAULT '70/15/15',
  status      TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running','done','failed','cancelled')),
  report      TEXT,                            -- JSON metrics
  started_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  finished_at TEXT
);

-- ------------------------------------------------------------------ Signals and trading (11)
CREATE TABLE signals (
  id            TEXT PRIMARY KEY,              -- alert id (dedupe)
  strategy_id   INTEGER NOT NULL REFERENCES strategies(id),
  model_id      INTEGER REFERENCES models(id),
  symbol        TEXT NOT NULL,
  side          TEXT NOT NULL CHECK (side IN ('buy','sell','arb')),
  timeframe     TEXT,
  entry         REAL NOT NULL,
  sl            REAL NOT NULL,
  tp            REAL NOT NULL,
  model_score   INTEGER NOT NULL CHECK (model_score BETWEEN 1 AND 100),
  score         INTEGER NOT NULL CHECK (score BETWEEN 1 AND 100),
  band          TEXT NOT NULL REFERENCES score_bands(key),
  is_baseline   INTEGER NOT NULL DEFAULT 0 CHECK (is_baseline IN (0,1)),
  flags         TEXT,                          -- JSON {flag: adjustment}
  features      TEXT,                          -- JSON
  status        TEXT NOT NULL DEFAULT 'waiting_entry'
                CHECK (status IN ('waiting_entry','in_trade','tp_hit','sl_hit','expired','cancelled')),
  status_reason TEXT,
  pinned        INTEGER NOT NULL DEFAULT 0 CHECK (pinned IN (0,1)),
  result_r      REAL,
  published_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  closed_at     TEXT
);
CREATE INDEX ix_signals_open ON signals(status) WHERE status IN ('waiting_entry','in_trade');
CREATE INDEX ix_signals_time ON signals(published_at DESC);

CREATE TABLE signal_legs (
  signal_id TEXT NOT NULL REFERENCES signals(id) ON DELETE CASCADE,
  leg_no    INTEGER NOT NULL,
  venue     TEXT NOT NULL,
  symbol    TEXT NOT NULL,
  side      TEXT NOT NULL CHECK (side IN ('buy','sell')),
  price     REAL NOT NULL,
  PRIMARY KEY (signal_id, leg_no)
);

CREATE TABLE signal_arbitrage (
  signal_id      TEXT PRIMARY KEY REFERENCES signals(id) ON DELETE CASCADE,
  kind           TEXT NOT NULL CHECK (kind IN ('statistical','cross_exchange','triangular')),
  gross_spread_pct REAL NOT NULL,
  fees_slippage_pct REAL NOT NULL,
  net_edge_pct   REAL NOT NULL,
  expires_at     TEXT NOT NULL
);

CREATE TABLE signal_events (
  id         INTEGER PRIMARY KEY,
  signal_id  TEXT NOT NULL REFERENCES signals(id) ON DELETE CASCADE,
  from_status TEXT,
  to_status  TEXT NOT NULL,
  price      REAL,
  reason     TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE signal_deliveries (
  id         INTEGER PRIMARY KEY,
  signal_id  TEXT NOT NULL REFERENCES signals(id) ON DELETE CASCADE,
  channel    TEXT NOT NULL CHECK (channel IN ('telegram','app','push','pc_client')),
  account_id INTEGER REFERENCES accounts(id) ON DELETE CASCADE,
  status     TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','sent','delivered','failed')),
  deliver_after TEXT,                          -- signal delay restriction
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE orders (
  id            INTEGER PRIMARY KEY,
  signal_id     TEXT NOT NULL REFERENCES signals(id),
  account_id    INTEGER REFERENCES accounts(id) ON DELETE SET NULL,  -- NULL = admin MT5
  venue         TEXT NOT NULL CHECK (venue IN ('mt5_admin','mt5_pc_client','exchange')),
  exchange_connection_id INTEGER REFERENCES exchange_connections(id) ON DELETE SET NULL,
  mode          TEXT NOT NULL CHECK (mode IN ('paper','demo','live')),
  symbol        TEXT NOT NULL,
  side          TEXT NOT NULL CHECK (side IN ('buy','sell')),
  volume        REAL NOT NULL,
  price         REAL,
  status        TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','accepted','filled','rejected','cancelled','closed')),
  broker_ref    TEXT,
  attempts      INTEGER NOT NULL DEFAULT 0,
  result_r      REAL,
  error         TEXT,
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);
-- no duplicate orders per signal and account / venue
CREATE UNIQUE INDEX ux_orders_once ON orders(signal_id, IFNULL(account_id, 0), venue);

CREATE TABLE autotrade_profiles (
  account_id      INTEGER PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
  enabled         INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0,1)),
  risk_pct        REAL NOT NULL DEFAULT 1.0 CHECK (risk_pct > 0 AND risk_pct <= 10),
  max_open_trades INTEGER NOT NULL DEFAULT 3,
  min_score       INTEGER NOT NULL DEFAULT 60 CHECK (min_score BETWEEN 1 AND 100),
  paused          INTEGER NOT NULL DEFAULT 0 CHECK (paused IN (0,1)),
  updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE autotrade_strategies (
  account_id  INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  strategy_id INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  PRIMARY KEY (account_id, strategy_id)
);

CREATE TABLE mt5_clients (
  id             INTEGER PRIMARY KEY,
  account_id     INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  device_id      INTEGER REFERENCES devices(id) ON DELETE CASCADE,
  broker         TEXT,
  server         TEXT,
  login_masked   TEXT,                         -- e.g. 1234*** (MT5 login never leaves the PC)
  account_type   TEXT CHECK (account_type IN ('demo','real')),
  client_version TEXT,
  paused         INTEGER NOT NULL DEFAULT 0 CHECK (paused IN (0,1)),
  last_heartbeat TEXT
);

CREATE TABLE exchanges (
  id              INTEGER PRIMARY KEY,
  name            TEXT NOT NULL UNIQUE,
  markets         TEXT NOT NULL,
  enabled         INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0,1)),
  adapter_status  TEXT NOT NULL DEFAULT 'none' CHECK (adapter_status IN ('none','in_dev','ready')),
  docs            TEXT,                        -- JSON [{file, sha256, version, size}]
  docs_link       TEXT,
  passphrase_required INTEGER NOT NULL DEFAULT 0,
  guide_en        TEXT,
  guide_fa        TEXT
);

CREATE TABLE exchange_connections (
  id             INTEGER PRIMARY KEY,
  account_id     INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  exchange_id    INTEGER NOT NULL REFERENCES exchanges(id),
  api_key_enc    TEXT NOT NULL,                -- write-only
  api_secret_enc TEXT NOT NULL,                -- sealed on device, write-only, never logged
  passphrase_enc TEXT,
  perm_read      INTEGER NOT NULL DEFAULT 1 CHECK (perm_read IN (0,1)),
  perm_trade     INTEGER NOT NULL DEFAULT 1 CHECK (perm_trade IN (0,1)),
  perm_withdraw  INTEGER NOT NULL DEFAULT 0 CHECK (perm_withdraw = 0),   -- withdrawal keys refused
  status         TEXT NOT NULL DEFAULT 'ok' CHECK (status IN ('ok','error','revoked')),
  last_check_at  TEXT,
  created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  UNIQUE (account_id, exchange_id)
);

-- ------------------------------------------------------------------ Plans and payments (7)
CREATE TABLE plans (
  id              INTEGER PRIMARY KEY CHECK (id BETWEEN 1 AND 3),   -- exactly three plans
  name_en         TEXT NOT NULL,
  name_fa         TEXT NOT NULL,
  price           REAL NOT NULL CHECK (price >= 0),
  currency        TEXT NOT NULL DEFAULT 'USDT',
  period_days     INTEGER NOT NULL CHECK (period_days > 0),
  seats           INTEGER NOT NULL CHECK (seats >= 0),
  available       INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0,1)),
  available_from  TEXT,
  available_until TEXT,
  f_mobile_signals INTEGER NOT NULL DEFAULT 1,
  f_crypto_autotrade INTEGER NOT NULL DEFAULT 0,
  f_pc_mt5_autotrade INTEGER NOT NULL DEFAULT 0,
  f_arbitrage     INTEGER NOT NULL DEFAULT 0,
  max_exchanges   INTEGER NOT NULL DEFAULT 1,
  max_devices     INTEGER NOT NULL DEFAULT 2,
  desc_en         TEXT,
  desc_fa         TEXT,
  updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE plan_strategies (
  plan_id     INTEGER NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
  strategy_id INTEGER NOT NULL REFERENCES strategies(id) ON DELETE CASCADE,
  PRIMARY KEY (plan_id, strategy_id)
);

CREATE TABLE payment_methods (
  id          INTEGER PRIMARY KEY,
  asset       TEXT NOT NULL,                   -- USDT, BTC, TON
  network     TEXT NOT NULL,                   -- TRC20, BEP20, BTC, TON
  address     TEXT,                            -- receiving address or xpub (HD wallet)
  derivation  TEXT CHECK (derivation IN ('hd_wallet','unique_amount')),
  min_confirmations INTEGER NOT NULL DEFAULT 20,
  enabled     INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0,1)),
  UNIQUE (asset, network)
);

CREATE TABLE subscriptions (
  id          INTEGER PRIMARY KEY,
  account_id  INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  plan_id     INTEGER NOT NULL REFERENCES plans(id),
  status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','grace','expired','cancelled')),
  starts_at   TEXT NOT NULL,
  ends_at     TEXT NOT NULL,
  source      TEXT NOT NULL DEFAULT 'payment' CHECK (source IN ('payment','admin_grant','access_code')),
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE invoices (
  id            INTEGER PRIMARY KEY,
  ref           TEXT NOT NULL UNIQUE,          -- INV-1042
  account_id    INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  plan_id       INTEGER NOT NULL REFERENCES plans(id),
  method_id     INTEGER NOT NULL REFERENCES payment_methods(id),
  amount        REAL NOT NULL CHECK (amount > 0),
  pay_address   TEXT NOT NULL,
  status        TEXT NOT NULL DEFAULT 'awaiting'
                CHECK (status IN ('awaiting','confirming','paid','expired','underpaid','overpaid','review','cancelled')),
  tx_hash       TEXT,
  confirmations INTEGER NOT NULL DEFAULT 0,
  client        TEXT NOT NULL DEFAULT 'app' CHECK (client IN ('app','telegram','admin')),
  expires_at    TEXT NOT NULL,                 -- created + 30 minutes
  paid_at       TEXT,
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE payment_events (
  id         INTEGER PRIMARY KEY,
  invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
  kind       TEXT NOT NULL,                    -- tx_seen, confirmation, paid, review, manual_paid, cancelled
  detail     TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE telegram_links (
  account_id   INTEGER PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
  chat_id_enc  TEXT NOT NULL,                  -- AES-GCM
  link_code_hash TEXT,
  linked_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- ------------------------------------------------------------------ Content (6)
CREATE TABLE announcements (
  id         INTEGER PRIMARY KEY,
  kind       TEXT NOT NULL CHECK (kind IN ('news','notice','alert')),
  title_en   TEXT NOT NULL,
  title_fa   TEXT,
  body_en    TEXT NOT NULL,
  body_fa    TEXT,
  audience   TEXT NOT NULL DEFAULT 'all' CHECK (audience IN ('all','forex','crypto','plan','selected')),
  send_push  INTEGER NOT NULL DEFAULT 0,
  pinned     INTEGER NOT NULL DEFAULT 0,
  expires_at TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE announcement_targets (
  announcement_id INTEGER NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
  plan_id    INTEGER REFERENCES plans(id) ON DELETE CASCADE,
  account_id INTEGER REFERENCES accounts(id) ON DELETE CASCADE,
  CHECK (plan_id IS NOT NULL OR account_id IS NOT NULL)
);

CREATE TABLE announcement_reads (
  announcement_id INTEGER NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
  account_id      INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  read_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  PRIMARY KEY (announcement_id, account_id)
);

CREATE TABLE messages (
  id           INTEGER PRIMARY KEY,
  from_account INTEGER REFERENCES accounts(id) ON DELETE SET NULL,
  to_account   INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  body_enc     TEXT NOT NULL,                  -- AES-GCM
  read_at      TEXT,
  created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE legal_documents (
  id           INTEGER PRIMARY KEY,
  doc_key      TEXT NOT NULL CHECK (doc_key IN ('tos','privacy','risk','payment')),
  version      INTEGER NOT NULL,
  title_en     TEXT NOT NULL,
  title_fa     TEXT NOT NULL,
  body_en      TEXT NOT NULL,
  body_fa      TEXT NOT NULL,
  status       TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published','retired')),
  require_reaccept INTEGER NOT NULL DEFAULT 1,
  show_at_signup INTEGER NOT NULL DEFAULT 1,
  effective_at TEXT,
  published_at TEXT,
  UNIQUE (doc_key, version)
);

CREATE TABLE legal_acceptances (
  id          INTEGER PRIMARY KEY,
  account_id  INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  document_id INTEGER NOT NULL REFERENCES legal_documents(id),
  device_id   INTEGER REFERENCES devices(id) ON DELETE SET NULL,
  accepted_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  UNIQUE (account_id, document_id)
);

-- ------------------------------------------------------------------ Security (2)
CREATE TABLE encryption_keys (
  id          INTEGER PRIMARY KEY,
  purpose     TEXT NOT NULL,                   -- fields, backups
  wrapped_key TEXT NOT NULL,                   -- data key wrapped by the DPAPI master key
  active      INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  retired_at  TEXT
);

CREATE TABLE audit_log (
  id         INTEGER PRIMARY KEY,
  actor      TEXT NOT NULL,                    -- admin, system, @username
  action     TEXT NOT NULL,
  target     TEXT,
  detail     TEXT,
  ip         TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- ===================================================================== Views (7)
CREATE VIEW v_signal_feed AS
SELECT s.id, s.published_at, s.symbol, s.side, s.timeframe, st.name AS strategy, st.style, st.market,
       s.score, s.band, b.color AS band_color, s.status, s.status_reason, s.entry, s.sl, s.tp, s.pinned, s.result_r
FROM signals s JOIN strategies st ON st.id = s.strategy_id JOIN score_bands b ON b.key = s.band;

CREATE VIEW v_open_signals AS
SELECT s.*, st.entry_type, st.expiry_max_pct, st.expiry_max_atr, st.expiry_max_age_min,
       st.arb_min_net_edge_pct, st.arb_max_life_s
FROM signals s JOIN strategies st ON st.id = s.strategy_id
WHERE s.status IN ('waiting_entry','in_trade');

CREATE VIEW v_active_subscription AS
SELECT sub.account_id, sub.plan_id, p.name_en AS plan, sub.ends_at, sub.status
FROM subscriptions sub JOIN plans p ON p.id = sub.plan_id
WHERE sub.status IN ('active','grace') AND sub.ends_at > strftime('%Y-%m-%dT%H:%M:%SZ','now');

CREATE VIEW v_user_overview AS
SELECT a.id, a.username, a.display_name, r.name AS role, a.status, a.last_seen_at,
       (SELECT plan FROM v_active_subscription v WHERE v.account_id = a.id) AS plan,
       (SELECT COUNT(*) FROM devices d WHERE d.account_id = a.id AND d.revoked = 0) AS devices,
       (SELECT COUNT(*) FROM exchange_connections c WHERE c.account_id = a.id AND c.status = 'ok') AS exchanges,
       (SELECT COUNT(*) FROM account_restrictions x WHERE x.account_id = a.id) AS restrictions,
       EXISTS (SELECT 1 FROM mt5_clients m WHERE m.account_id = a.id) AS has_pc
FROM accounts a JOIN roles r ON r.id = a.role_id
WHERE a.status <> 'deleted';

CREATE VIEW v_band_performance AS
SELECT b.key AS band, b.low, b.high,
       COUNT(s.id) AS closed,
       ROUND(100.0 * SUM(CASE WHEN s.status = 'tp_hit' THEN 1 ELSE 0 END) / NULLIF(COUNT(s.id), 0), 1) AS win_rate
FROM score_bands b LEFT JOIN signals s ON s.band = b.key AND s.status IN ('tp_hit','sl_hit')
GROUP BY b.key ORDER BY b.low DESC;

CREATE VIEW v_invoice_overview AS
SELECT i.ref, a.username, p.name_en AS plan, i.amount, pm.asset, pm.network, i.status, i.confirmations,
       pm.min_confirmations, i.created_at, i.expires_at
FROM invoices i JOIN accounts a ON a.id = i.account_id JOIN plans p ON p.id = i.plan_id
JOIN payment_methods pm ON pm.id = i.method_id;

CREATE VIEW v_plan_availability AS
SELECT p.id, p.name_en, p.name_fa, p.price, p.currency, p.period_days, p.seats,
       (SELECT COUNT(*) FROM v_active_subscription v WHERE v.plan_id = p.id) AS sold,
       CASE
         WHEN p.available = 0 THEN 'hidden'
         WHEN p.available_from IS NOT NULL AND p.available_from > date('now') THEN 'hidden'
         WHEN p.available_until IS NOT NULL AND p.available_until < date('now') THEN 'hidden'
         WHEN (SELECT COUNT(*) FROM v_active_subscription v WHERE v.plan_id = p.id) >= p.seats THEN 'sold_out'
         ELSE 'available'
       END AS state
FROM plans p;

-- ===================================================================== Triggers (11)
-- 1-2: audit log is append-only
CREATE TRIGGER trg_audit_no_update BEFORE UPDATE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
CREATE TRIGGER trg_audit_no_delete BEFORE DELETE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;

-- 3: every signal status change is stored in signal_events
CREATE TRIGGER trg_signal_status_event AFTER UPDATE OF status ON signals
WHEN OLD.status <> NEW.status
BEGIN
  INSERT INTO signal_events (signal_id, from_status, to_status, reason)
  VALUES (NEW.id, OLD.status, NEW.status, NEW.status_reason);
END;

-- 4: first event on publish
CREATE TRIGGER trg_signal_published AFTER INSERT ON signals
BEGIN
  INSERT INTO signal_events (signal_id, from_status, to_status, reason)
  VALUES (NEW.id, NULL, NEW.status, 'published');
END;

-- 5: closed statuses cannot reopen
CREATE TRIGGER trg_signal_no_reopen BEFORE UPDATE OF status ON signals
WHEN OLD.status IN ('tp_hit','sl_hit','expired','cancelled') AND NEW.status <> OLD.status
BEGIN SELECT RAISE(ABORT, 'closed signal cannot change status'); END;

-- 6: a strategy cannot become active without a style and a received test alert
CREATE TRIGGER trg_strategy_activate BEFORE UPDATE OF status ON strategies
WHEN NEW.status = 'active' AND (NEW.style IS NULL OR NEW.test_alert_at IS NULL)
BEGIN SELECT RAISE(ABORT, 'strategy needs a style and a test alert before activation'); END;

-- 7: access code use count, and refuse expired / revoked / exhausted codes
CREATE TRIGGER trg_access_code_use BEFORE INSERT ON access_code_uses
BEGIN
  SELECT CASE
    WHEN (SELECT revoked_at FROM access_codes WHERE id = NEW.code_id) IS NOT NULL
      THEN RAISE(ABORT, 'access code revoked')
    WHEN (SELECT expires_at FROM access_codes WHERE id = NEW.code_id) < strftime('%Y-%m-%dT%H:%M:%SZ','now')
      THEN RAISE(ABORT, 'access code expired')
    WHEN (SELECT used_count >= max_uses FROM access_codes WHERE id = NEW.code_id)
      THEN RAISE(ABORT, 'access code already used')
  END;
  UPDATE access_codes SET used_count = used_count + 1 WHERE id = NEW.code_id;
END;

-- 8: ban / delete ends sessions, revokes devices and pauses auto-trade
CREATE TRIGGER trg_account_block AFTER UPDATE OF status ON accounts
WHEN NEW.status IN ('banned','deleted','suspended') AND OLD.status <> NEW.status
BEGIN
  UPDATE sessions SET revoked_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
    WHERE account_id = NEW.id AND revoked_at IS NULL;
  UPDATE devices SET push_token_enc = NULL WHERE account_id = NEW.id;
  UPDATE autotrade_profiles SET paused = 1 WHERE account_id = NEW.id;
  UPDATE mt5_clients SET paused = 1 WHERE account_id = NEW.id;
END;

-- 9: deleting an account wipes stored exchange keys first
CREATE TRIGGER trg_account_delete_keys BEFORE DELETE ON accounts
BEGIN DELETE FROM exchange_connections WHERE account_id = OLD.id; END;

-- 10: paying an invoice starts or extends the subscription
CREATE TRIGGER trg_invoice_paid AFTER UPDATE OF status ON invoices
WHEN NEW.status = 'paid' AND OLD.status <> 'paid'
BEGIN
  UPDATE invoices SET paid_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id = NEW.id;
  INSERT INTO subscriptions (account_id, plan_id, status, starts_at, ends_at, source)
  SELECT NEW.account_id, NEW.plan_id, 'active',
         MAX(strftime('%Y-%m-%dT%H:%M:%SZ','now'),
             IFNULL((SELECT MAX(ends_at) FROM subscriptions WHERE account_id = NEW.account_id AND status = 'active'), '')),
         strftime('%Y-%m-%dT%H:%M:%SZ',
             MAX(strftime('%Y-%m-%dT%H:%M:%SZ','now'),
                 IFNULL((SELECT MAX(ends_at) FROM subscriptions WHERE account_id = NEW.account_id AND status = 'active'), '')),
             '+' || (SELECT period_days FROM plans WHERE id = NEW.plan_id) || ' days'),
         'payment';
  INSERT INTO payment_events (invoice_id, kind, detail) VALUES (NEW.id, 'paid', NEW.tx_hash);
END;

-- 11: keep updated_at fresh on accounts
CREATE TRIGGER trg_accounts_touch AFTER UPDATE ON accounts
WHEN NEW.updated_at = OLD.updated_at
BEGIN UPDATE accounts SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id = NEW.id; END;

-- ===================================================================== Seed data
INSERT INTO schema_meta VALUES ('schema_version','5'), ('brief','ML Signal Gateway v5');
INSERT INTO languages VALUES ('en','English','ltr',1), ('fa','فارسی','rtl',0);
INSERT INTO score_bands VALUES
 ('strong',80,100,'#2FB344','Strong','قوی','normal'),
 ('good',60,79,'#82C91E','Good','خوب','normal'),
 ('caution',40,59,'#F59F00','Caution','احتیاط','amber badge'),
 ('risky',20,39,'#F76707','Risky','پرریسک','warning banner'),
 ('very_risky',1,19,'#E03131','Very risky','بسیار پرریسک','warning; second tap to copy levels');
INSERT INTO settings (key, value) VALUES
 ('mode','paper'), ('kill_switch','0'), ('member_autotrade_paused','0'),
 ('min_app_version','1.2.0'), ('min_pc_client_version','1.0.0'), ('maintenance','0'),
 ('limit.min_score','55'), ('limit.max_open_trades','5'), ('limit.max_daily_loss_pct','3.0'),
 ('limit.drawdown_halt_pct','8.0'), ('limit.max_risk_per_trade_pct','1.0'), ('limit.spread_flag_pts','35'),
 ('risk.penalty_cap','15'), ('default.language','en'), ('default.theme','system'),
 ('switch.crypto_panel','1'), ('switch.member_autotrade','1'), ('switch.pc_client_signin','1'),
 ('switch.arbitrage_visible','1'), ('switch.low_score_popup','1'), ('switch.signups','1'), ('switch.plans_visible','1');
INSERT INTO roles (id, name, is_system) VALUES (1,'Admin',1), (2,'Member',1), (3,'PC trader',1);
INSERT INTO permissions VALUES
 ('signals.view','signals','View signals','مشاهده سیگنال‌ها'),
 ('signals.manage','signals','Publish / invalidate / pin','انتشار / ابطال / سنجاق'),
 ('strategies.view','strategies','View strategy list','مشاهده فهرست استراتژی‌ها'),
 ('strategies.edit','strategies','Create / edit strategies','ساخت / ویرایش استراتژی'),
 ('strategies.plugin','strategies','Upload Python plugin','بارگذاری افزونه پایتون'),
 ('models.manage','models','Train / manage models','آموزش / مدیریت مدل‌ها'),
 ('autotrade.mt5_pc','autotrade','MT5 auto-trade (PC client)','ترید خودکار MT5 (کلاینت PC)'),
 ('autotrade.exchange','autotrade','Exchange auto-trade (app)','ترید خودکار صرافی (اپ)'),
 ('users.manage','users','Manage users / ban','مدیریت کاربران / مسدودی'),
 ('codes.manage','users','Access codes','کدهای دسترسی'),
 ('billing.manage','users','Plans and payments','پلن‌ها و پرداخت‌ها'),
 ('billing.own','users','View own subscription','مشاهده اشتراک خود'),
 ('system.risk','system','Risk limits and settings','محدودیت‌های ریسک و تنظیمات'),
 ('system.content','system','Terms and news','قوانین و اخبار'),
 ('system.kill','system','Kill switch','توقف اضطراری'),
 ('pc.panel.signals','pc_client','PC client: Signals panel','کلاینت PC: پنل سیگنال‌ها'),
 ('pc.panel.strategies','pc_client','PC client: Strategies (view)','کلاینت PC: استراتژی‌ها'),
 ('pc.panel.models','pc_client','PC client: Models','کلاینت PC: مدل‌ها');
INSERT INTO role_permissions (role_id, permission_key) SELECT 1, key FROM permissions;
INSERT INTO role_permissions (role_id, permission_key) VALUES
 (2,'signals.view'), (2,'strategies.view'), (2,'autotrade.exchange'), (2,'billing.own'),
 (3,'signals.view'), (3,'strategies.view'), (3,'autotrade.mt5_pc'), (3,'autotrade.exchange'), (3,'billing.own'),
 (3,'pc.panel.signals');
INSERT INTO plans (id,name_en,name_fa,price,currency,period_days,seats,available,available_from,
                   f_mobile_signals,f_crypto_autotrade,f_pc_mt5_autotrade,f_arbitrage,max_exchanges,max_devices,desc_en) VALUES
 (1,'Basic','پایه',19,'USDT',30,100,1,'2026-12-01',1,0,0,0,1,2,'Signals in the app with scores.'),
 (2,'Pro','حرفه‌ای',49,'USDT',30,60,1,'2026-12-01',1,1,1,0,3,2,'Adds crypto and PC MT5 auto-trade.'),
 (3,'Elite','نخبه',99,'USDT',30,20,0,'2026-12-01',1,1,1,1,5,3,'Everything, including arbitrage.');
INSERT INTO payment_methods (asset, network, derivation, min_confirmations, enabled) VALUES
 ('USDT','TRC20','hd_wallet',20,1), ('USDT','BEP20','hd_wallet',15,1), ('BTC','BTC','hd_wallet',2,0), ('TON','TON','unique_amount',10,0);
INSERT INTO exchanges (name, markets, enabled, adapter_status) VALUES
 ('Binance','spot,futures',1,'ready'), ('Bybit','spot,futures',1,'ready'), ('OKX','spot,futures',0,'in_dev'),
 ('KuCoin','spot,futures',0,'none'), ('Bitget','spot,futures',0,'none'), ('Gate.io','spot',0,'none'), ('MEXC','spot',0,'none');
INSERT INTO strategies (key,name,market,style,source_type,entry_type,timeframe,execution_venue,min_score,desc_en,desc_fa,status,test_alert_at) VALUES
 ('pairs_spread_v2','Pairs Spread v2','forex','arbitrage','tradingview','limit','M5-M15','mt5_admin',55,
  'Statistical arbitrage on a gold/forex pair. Both legs shown.','آربیتراژ آماری روی یک جفت طلا/فارکس.','active','2026-11-15T10:00:00Z'),
 ('us30_pullback','US30 Pullback','forex','scalping','tradingview','limit','M5','mt5_admin',55,NULL,NULL,'active','2026-11-15T10:00:00Z'),
 ('gold_half_trend','Gold Half-Trend','forex','swing','tradingview','limit','H4','mt5_admin',55,NULL,NULL,'active','2026-11-15T10:00:00Z'),
 ('btc_momentum','BTC Momentum','crypto','short_term','tradingview','limit','H1','member_exchanges',60,NULL,NULL,'active','2026-11-15T10:00:00Z'),
 ('eth_btc_arb','ETH/BTC Arb','crypto','arbitrage','python_plugin','market',NULL,'member_exchanges',70,NULL,NULL,'active','2026-11-15T10:00:00Z');
UPDATE strategies SET arb_min_net_edge_pct = 0.15, arb_max_life_s = 60 WHERE key = 'eth_btc_arb';
INSERT INTO strategy_alert_map (strategy_id, alert_field, signal_field, required)
SELECT id, f.a, f.s, f.r FROM strategies, (
  SELECT 'symbol' a, 'symbol' s, 1 r UNION ALL SELECT 'side','side',1 UNION ALL SELECT 'price','entry',1
  UNION ALL SELECT 'sl','stop_loss',1 UNION ALL SELECT 'tp','take_profit',1 UNION ALL SELECT 'features.*','features',0) f;
INSERT INTO plan_strategies SELECT 1, id FROM strategies WHERE key IN ('pairs_spread_v2','us30_pullback');
INSERT INTO plan_strategies SELECT 2, id FROM strategies WHERE style <> 'arbitrage';
INSERT INTO plan_strategies SELECT 3, id FROM strategies;
INSERT INTO accounts (id, username, display_name, role_id, status) VALUES (1,'admin','Admin',1,'active');
INSERT INTO legal_documents (doc_key,version,title_en,title_fa,body_en,body_fa,status,published_at) VALUES
 ('tos',3,'Terms of Service','شرایط استفاده','Signals are published for information only. They are not personal financial advice.',
  'سیگنال‌ها فقط برای اطلاع منتشر می‌شوند. این موارد مشاوره مالی نیستند.','published','2026-10-28T00:00:00Z'),
 ('privacy',2,'Privacy Policy','حریم خصوصی','Privacy policy.','حریم خصوصی.','published','2026-10-01T00:00:00Z'),
 ('risk',2,'Risk Disclaimer','سلب مسئولیت ریسک','Trading carries a high risk of loss.','معامله همراه با ریسک زیاد است.','published','2026-10-01T00:00:00Z'),
 ('payment',1,'Payment Terms','شرایط پرداخت','Paid in crypto.','پرداخت با کریپتو.','draft',NULL);
INSERT INTO audit_log (actor, action, detail) VALUES ('system','install','install.sql schema v5');

-- ===================================================================== Named queries (Q01-Q20)
-- Parameters use :name. Kept as comments; app/core/db.py loads them by name.
-- Q01 signal_feed: SELECT * FROM v_signal_feed WHERE (:market IS NULL OR market = :market) AND score >= :min_score ORDER BY pinned DESC, published_at DESC LIMIT :limit;
-- Q02 open_signals_for_symbol: SELECT * FROM v_open_signals WHERE symbol = :symbol;
-- Q03 set_signal_status: UPDATE signals SET status = :status, status_reason = :reason, closed_at = CASE WHEN :status IN ('tp_hit','sl_hit','expired','cancelled') THEN strftime('%Y-%m-%dT%H:%M:%SZ','now') END, result_r = :result_r WHERE id = :id AND status IN ('waiting_entry','in_trade');
-- Q04 signal_timeline: SELECT created_at, from_status, to_status, reason FROM signal_events WHERE signal_id = :id ORDER BY id;
-- Q05 find_access_code: SELECT * FROM access_codes WHERE code_hash = :code_hash AND revoked_at IS NULL AND expires_at > strftime('%Y-%m-%dT%H:%M:%SZ','now') AND used_count < max_uses;
-- Q06 list_access_codes: SELECT id, code_enc, label, used_count, max_uses, expires_at, revoked_at FROM access_codes ORDER BY created_at DESC;
-- Q07 revoke_access_code: UPDATE access_codes SET revoked_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id = :id AND revoked_at IS NULL;
-- Q08 user_overview: SELECT * FROM v_user_overview WHERE (:status IS NULL OR status = :status) ORDER BY username;
-- Q09 effective_permissions: SELECT p.key, COALESCE(o.allowed, rp.allowed, 0) AS allowed FROM permissions p JOIN accounts a ON a.id = :account_id LEFT JOIN role_permissions rp ON rp.role_id = a.role_id AND rp.permission_key = p.key LEFT JOIN account_permission_overrides o ON o.account_id = a.id AND o.permission_key = p.key;
-- Q10 account_restrictions: SELECT kind, value, reason, ends_at FROM account_restrictions WHERE account_id = :account_id AND (ends_at IS NULL OR ends_at > strftime('%Y-%m-%dT%H:%M:%SZ','now'));
-- Q11 ban_account: UPDATE accounts SET status = 'banned', status_reason = :reason WHERE id = :account_id;
-- Q12 kick_account: UPDATE sessions SET revoked_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE account_id = :account_id AND revoked_at IS NULL;
-- Q13 plan_availability: SELECT * FROM v_plan_availability ORDER BY id;
-- Q14 create_invoice: INSERT INTO invoices (ref, account_id, plan_id, method_id, amount, pay_address, client, expires_at) VALUES (:ref, :account_id, :plan_id, :method_id, :amount, :pay_address, :client, strftime('%Y-%m-%dT%H:%M:%SZ','now','+30 minutes'));
-- Q15 pending_invoices: SELECT * FROM v_invoice_overview WHERE status IN ('awaiting','confirming','review','underpaid') ORDER BY created_at DESC;
-- Q16 expiring_subscriptions: SELECT account_id, plan, ends_at FROM v_active_subscription WHERE ends_at <= strftime('%Y-%m-%dT%H:%M:%SZ','now', '+' || :days || ' days');
-- Q17 band_performance: SELECT * FROM v_band_performance;
-- Q18 autotrade_eligible: SELECT a.id FROM accounts a JOIN autotrade_profiles ap ON ap.account_id = a.id JOIN autotrade_strategies ats ON ats.account_id = a.id AND ats.strategy_id = :strategy_id WHERE a.status = 'active' AND ap.enabled = 1 AND ap.paused = 0 AND ap.min_score <= :score AND NOT EXISTS (SELECT 1 FROM account_restrictions r WHERE r.account_id = a.id AND r.kind = 'no_autotrade');
-- Q19 inbox: SELECT an.*, (ar.read_at IS NOT NULL) AS is_read FROM announcements an LEFT JOIN announcement_reads ar ON ar.announcement_id = an.id AND ar.account_id = :account_id WHERE (an.expires_at IS NULL OR an.expires_at > strftime('%Y-%m-%dT%H:%M:%SZ','now')) ORDER BY an.pinned DESC, an.created_at DESC;
-- Q20 pending_terms: SELECT d.* FROM legal_documents d WHERE d.status = 'published' AND d.require_reaccept = 1 AND NOT EXISTS (SELECT 1 FROM legal_acceptances la WHERE la.document_id = d.id AND la.account_id = :account_id);
