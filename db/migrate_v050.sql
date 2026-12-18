-- v0.5.0 (idempotent). Server-side signal pipeline: model export + cron log.
ALTER TABLE models ADD COLUMN IF NOT EXISTS export_json LONGTEXT NULL;
CREATE TABLE IF NOT EXISTS cron_log (
  id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  job VARCHAR(32) NOT NULL,
  started_at DATETIME NOT NULL,
  ms INT NOT NULL DEFAULT 0,
  open_signals INT NOT NULL DEFAULT 0,
  transitions INT NOT NULL DEFAULT 0,
  error VARCHAR(255) NOT NULL DEFAULT '',
  KEY ix_cron_job (job, started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX IF NOT EXISTS ix_signals_symbol_status ON signals(symbol, status);
-- fix: 'published' (9 chars) did not fit VARCHAR(8); fresh installs aborted at the legal_documents seed.
ALTER TABLE legal_documents MODIFY status VARCHAR(16) NOT NULL DEFAULT 'draft';
