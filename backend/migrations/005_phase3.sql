BEGIN;

-- Idempotency for operations: same key returns the existing operation
ALTER TABLE flash_operations
    ADD COLUMN idempotency_key VARCHAR(128),
    ADD COLUMN resume_from_step INTEGER,
    ADD CONSTRAINT uq_ops_idem_key UNIQUE (idempotency_key);

CREATE INDEX idx_ops_idem ON flash_operations (idempotency_key)
    WHERE idempotency_key IS NOT NULL;

-- API keys for worker/automation access (separate from user JWTs)
CREATE TABLE api_keys (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    key_prefix  VARCHAR(12)  NOT NULL,          -- first 12 chars for lookup
    key_hash    CHAR(64)     NOT NULL,          -- sha256 of full key
    scopes      TEXT[]       NOT NULL DEFAULT '{}',  -- e.g. {flash:write,flash:read}
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    expires_at  TIMESTAMPTZ,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (key_prefix)
);

-- Per-firmware package manifest (what a PAC/ZIP contained)
CREATE TABLE firmware_packages (
    id              BIGSERIAL PRIMARY KEY,
    firmware_id     INTEGER REFERENCES firmwares(id),
    source_file_id  UUID    REFERENCES files(id),      -- original .pac or .zip
    package_type    VARCHAR(20) NOT NULL,               -- pac | zip | mtk_scatter_zip
    manifest        JSONB   NOT NULL DEFAULT '{}'::jsonb,
    extracted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Link extracted partition images back to the package
CREATE TABLE firmware_package_entries (
    id              BIGSERIAL PRIMARY KEY,
    package_id      BIGINT  REFERENCES firmware_packages(id) ON DELETE CASCADE,
    part_name       VARCHAR(100),
    file_id         UUID    REFERENCES files(id),
    entry_type      VARCHAR(30),                       -- image | loader | scatter | xml
    size_bytes      BIGINT,
    sha256          CHAR(64)
);

COMMIT;