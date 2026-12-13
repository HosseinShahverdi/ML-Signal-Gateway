-- v0.3.5 migration (idempotent). Run on the existing cPanel DB after importing install_mysql.sql.
ALTER TABLE strategies ADD COLUMN IF NOT EXISTS test_alert_at DATETIME NULL;
ALTER TABLE strategies ADD COLUMN IF NOT EXISTS visible TINYINT NOT NULL DEFAULT 1;
ALTER TABLE signals ADD COLUMN IF NOT EXISTS updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
CREATE INDEX IF NOT EXISTS ix_signals_updated ON signals(updated_at);
CREATE TABLE IF NOT EXISTS webhook_log (
  id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ip VARCHAR(64),
  body MEDIUMTEXT,
  result VARCHAR(64) NOT NULL DEFAULT 'received'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT IGNORE INTO role_permissions (role_id,permission_key) VALUES (2,'pc.panel.signals');
INSERT IGNORE INTO strategies (`key`,name,market,style,status,baseline_score,test_alert_at,visible)
  VALUES ('default','Default feed','forex','swing','active',60,UTC_TIMESTAMP(),1);
