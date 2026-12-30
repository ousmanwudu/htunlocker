BEGIN;

CREATE TABLE IF NOT EXISTS download_items (
    id              BIGSERIAL PRIMARY KEY,
    title           VARCHAR(200) NOT NULL,
    category        VARCHAR(80) NOT NULL,
    description     TEXT,
    file_name       VARCHAR(300),
    file_size       VARCHAR(80),
    platform        VARCHAR(80),
    telegram_url    TEXT NOT NULL,
    published       BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_download_items_published
    ON download_items(published, sort_order, created_at DESC);

COMMIT;
