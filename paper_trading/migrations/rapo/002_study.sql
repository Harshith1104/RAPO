CREATE TABLE saved_account_archive (
    source_sha256 text PRIMARY KEY CHECK (length(source_sha256) = 64),
    payload jsonb NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT now()
);
