BEGIN;

-- ---------------------------------------------------------------------
-- Multi-tenancy
-- ---------------------------------------------------------------------
CREATE TABLE tenants (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    slug        VARCHAR(50)  NOT NULL UNIQUE,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

ALTER TABLE users          ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);
ALTER TABLE firmwares      ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);
ALTER TABLE files          ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);
ALTER TABLE devices        ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);
ALTER TABLE flash_operations ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);
ALTER TABLE api_keys       ADD COLUMN tenant_id INTEGER REFERENCES tenants(id);

-- Backfill: assign all existing rows to a default tenant
INSERT INTO tenants (name, slug) VALUES ('default', 'default')
    ON CONFLICT DO NOTHING;
UPDATE users SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
    WHERE tenant_id IS NULL;
UPDATE firmwares SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
    WHERE tenant_id IS NULL;
UPDATE files SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
    WHERE tenant_id IS NULL;
UPDATE devices SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
    WHERE tenant_id IS NULL;
UPDATE flash_operations SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
    WHERE tenant_id IS NULL;
UPDATE api_keys SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
    WHERE tenant_id IS NULL;

ALTER TABLE firmwares ALTER COLUMN tenant_id SET NOT NULL;
ALTER TABLE flash_operations ALTER COLUMN tenant_id SET NOT NULL;

-- ---------------------------------------------------------------------
-- Per-partition checkpoint for resume
-- ---------------------------------------------------------------------
CREATE TABLE flash_operation_partitions (
    id              BIGSERIAL PRIMARY KEY,
    operation_id    BIGINT NOT NULL REFERENCES flash_operations(id) ON DELETE CASCADE,
    partition_name  VARCHAR(100) NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'pending',
    -- bytes_written is engine-specific: MTK/SPD report partition-level,
    -- QCOM can report sector-level progress
    bytes_written   BIGINT NOT NULL DEFAULT 0,
    total_bytes     BIGINT,
    last_error      TEXT,
    started_at      TIMESTAMPTZ,
    finished_at     TIMESTAMPTZ,
    UNIQUE (operation_id, partition_name)
);

CREATE INDEX idx_op_partitions_op ON flash_operation_partitions (operation_id);

-- ---------------------------------------------------------------------
-- Firmware verification results
-- ---------------------------------------------------------------------
CREATE TABLE firmware_verifications (
    id              BIGSERIAL PRIMARY KEY,
    firmware_id     INTEGER NOT NULL REFERENCES firmwares(id) ON DELETE CASCADE,
    check_type      VARCHAR(30) NOT NULL,   -- pac_crc | apk_signature | sha256_manifest | auth_file
    passed          BOOLEAN     NOT NULL,
    detail          JSONB       NOT NULL DEFAULT '{}'::jsonb,
    verified_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_fw_verify_fw ON firmware_verifications (firmware_id);

COMMIT;
