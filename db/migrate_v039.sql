-- v0.3.9: keep signals.updated_at fresh on every UPDATE (DB session tz is +00:00, matches PHP now()).
ALTER TABLE signals MODIFY updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;
