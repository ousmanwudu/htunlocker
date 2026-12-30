
-- =====================================================================
-- Flash Platform Schema — PostgreSQL 14+
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- Extensions
-- ---------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pgcrypto;      -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ---------------------------------------------------------------------
-- ENUM types
-- ---------------------------------------------------------------------
CREATE TYPE chipset_family AS ENUM ('MTK', 'SPD', 'QCOM');

CREATE TYPE storage_type AS ENUM ('EMMC', 'UFS', 'NAND', 'NOR', 'UNKNOWN');

CREATE TYPE operation_status AS ENUM (
    'pending', 'running', 'done', 'failed', 'cancelled', 'timeout'
);

CREATE TYPE operation_mode AS ENUM (
    'read', 'write', 'erase', 'flash_pac', 'flash_package',
    'unlock', 'lock', 'dump_gpt', 'info', 'reboot'
);

CREATE TYPE file_kind AS ENUM (
    'scatter',        -- MTK scatter file
    'da',             -- MTK Download Agent
    'preloader',      -- MTK preloader
    'fdl1',           -- SPD first-stage loader
    'fdl2',           -- SPD second-stage loader
    'pac',            -- SPD firmware package
    'programmer',     -- QCOM Firehose programmer
    'rawprogram',     -- QCOM rawprogram XML
    'patch',          -- QCOM patch XML
    'payload',        -- exploit payload (stage1/stage2)
    'image'           -- generic partition image
);

CREATE TYPE exploit_type AS ENUM (
    'kamakiri', 'amonet', 'hashimoto', 'carbonara',
    'heapbait', 'bypass_utility', 'none'
);

-- ---------------------------------------------------------------------
-- Reference: chipsets
-- ---------------------------------------------------------------------
CREATE TABLE chipsets (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(50)  NOT NULL UNIQUE,       -- MT6781, SC9863A, SM8550
    family          chipset_family NOT NULL,
    vendor          VARCHAR(50),                        -- MediaTek / Unisoc / Qualcomm
    -- Capability flags relevant to flashing
    supports_brom   BOOLEAN      NOT NULL DEFAULT FALSE,
    supports_preloader BOOLEAN   NOT NULL DEFAULT FALSE,
    supports_edl    BOOLEAN      NOT NULL DEFAULT FALSE,
    supports_fdl    BOOLEAN      NOT NULL DEFAULT FALSE,
    requires_auth   BOOLEAN      NOT NULL DEFAULT FALSE, -- DAA/SLA/SBC
    protocol_version VARCHAR(20),                       -- e.g. 'xflash_v5', 'xml_v6'
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Seed common chipsets
INSERT INTO chipsets (name, family, vendor, supports_brom, supports_preloader,
                      supports_edl, supports_fdl, requires_auth, protocol_version)
VALUES
    ('MT6260',   'MTK',  'MediaTek',  TRUE, FALSE, FALSE, FALSE, FALSE, 'legacy'),
    ('MT6765',   'MTK',  'MediaTek',  TRUE, TRUE,  FALSE, FALSE, TRUE,  'xflash_v5'),
    ('MT6781',   'MTK',  'MediaTek',  TRUE, TRUE,  FALSE, FALSE, TRUE,  'xml_v6'),
    ('MT6789',   'MTK',  'MediaTek',  TRUE, TRUE,  FALSE, FALSE, TRUE,  'xml_v6'),
    ('MT6983',   'MTK',  'MediaTek',  TRUE, TRUE,  FALSE, FALSE, TRUE,  'xml_v6'),
    ('SC9863A',  'SPD',  'Unisoc',    TRUE, FALSE, FALSE, TRUE,  TRUE,  'fdl'),
    ('T310',     'SPD',  'Unisoc',    TRUE, FALSE, FALSE, TRUE,  TRUE,  'fdl'),
    ('UMS9117',  'SPD',  'Unisoc',    TRUE, FALSE, FALSE, TRUE,  TRUE,  'fdl'),
    ('SM7325',   'QCOM', 'Qualcomm',  FALSE, FALSE, TRUE, FALSE, TRUE,  'firehose_v2'),
    ('SM8550',   'QCOM', 'Qualcomm',  FALSE, FALSE, TRUE, FALSE, TRUE,  'firehose_v3'),
    ('MSM8998',  'QCOM', 'Qualcomm',  FALSE, FALSE, TRUE, FALSE, TRUE,  'firehose_v1');

-- ---------------------------------------------------------------------
-- Files: object storage abstraction (S3/MinIO/local)
-- ---------------------------------------------------------------------
CREATE TABLE files (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bucket          VARCHAR(100) NOT NULL,             -- s3 bucket / minio bucket
    object_key      TEXT         NOT NULL,             -- path inside bucket
    filename        VARCHAR(255) NOT NULL,             -- original name
    kind            file_kind    NOT NULL,
    size_bytes      BIGINT       NOT NULL CHECK (size_bytes >= 0),
    sha256          CHAR(64)     NOT NULL,
    content_type    VARCHAR(100) DEFAULT 'application/octet-stream',
    uploaded_by     INTEGER,                            -- FK added later
    uploaded_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (bucket, object_key)
);

CREATE INDEX idx_files_kind     ON files (kind);
CREATE INDEX idx_files_sha256   ON files (sha256);

-- ---------------------------------------------------------------------
-- Firmwares: base record (common attributes)
-- ---------------------------------------------------------------------
CREATE TABLE firmwares (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(200) NOT NULL,
    chipset_id      INTEGER      NOT NULL REFERENCES chipsets(id),
    android_version VARCHAR(20),
    build_number    VARCHAR(100),
    region          VARCHAR(20),                        -- e.g. 'global', 'eu'
    storage         storage_type NOT NULL DEFAULT 'UNKNOWN',
    notes           TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_firmwares_chipset ON firmwares (chipset_id);
CREATE INDEX idx_firmwares_android ON firmwares (android_version);

-- ---------------------------------------------------------------------
-- MTK-specific firmware details
-- ---------------------------------------------------------------------
CREATE TABLE mtk_firmware_details (
    firmware_id     INTEGER PRIMARY KEY REFERENCES firmwares(id) ON DELETE CASCADE,
    scatter_file_id UUID    NOT NULL REFERENCES files(id),
    da_file_id      UUID    REFERENCES files(id),
    preloader_file_id UUID  REFERENCES files(id),
    protocol        VARCHAR(20) NOT NULL DEFAULT 'xflash_v5',  -- xflash_v5 | xml_v6
    is_v6           BOOLEAN     NOT NULL DEFAULT FALSE,
    exploit         exploit_type NOT NULL DEFAULT 'none',
    da_is_stock     BOOLEAN     NOT NULL DEFAULT FALSE          -- --stock flag
);

-- ---------------------------------------------------------------------
-- SPD-specific firmware details
-- ---------------------------------------------------------------------
CREATE TABLE spd_firmware_details (
    firmware_id     INTEGER PRIMARY KEY REFERENCES firmwares(id) ON DELETE CASCADE,
    fdl1_file_id    UUID    REFERENCES files(id),
    fdl1_addr       BIGINT,                             -- e.g. 0x5500
    fdl2_file_id    UUID    REFERENCES files(id),
    fdl2_addr       BIGINT,                             -- e.g. 0x9efffe00
    pac_file_id     UUID    REFERENCES files(id),
    CHECK (
        (pac_file_id IS NOT NULL)
        OR (fdl1_file_id IS NOT NULL AND fdl2_file_id IS NOT NULL)
    )
);

-- ---------------------------------------------------------------------
-- QCOM-specific firmware details
-- ---------------------------------------------------------------------
CREATE TABLE qcom_firmware_details (
    firmware_id     INTEGER PRIMARY KEY REFERENCES firmwares(id) ON DELETE CASCADE,
    programmer_file_id UUID NOT NULL REFERENCES files(id),
    rawprogram_file_id UUID REFERENCES files(id),
    patch_file_id   UUID REFERENCES files(id),
    storage         storage_type NOT NULL DEFAULT 'UFS',
    pkhash          CHAR(64),                           -- programmer match hash
    edl_variant     VARCHAR(30) DEFAULT 'firehose'
);

-- ---------------------------------------------------------------------
-- Devices (known handsets / serials)
-- ---------------------------------------------------------------------
CREATE TABLE devices (
    id              SERIAL PRIMARY KEY,
    serial          VARCHAR(100) UNIQUE,               -- IMEI or serial
    model           VARCHAR(100),
    chipset_id      INTEGER REFERENCES chipsets(id),
    android_version VARCHAR(20),
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_devices_chipset ON devices (chipset_id);

-- ---------------------------------------------------------------------
-- Flash operations (audit trail)
-- ---------------------------------------------------------------------
CREATE TABLE flash_operations (
    id              BIGSERIAL PRIMARY KEY,
    firmware_id     INTEGER REFERENCES firmwares(id),
    device_id       INTEGER REFERENCES devices(id),
    engine          chipset_family NOT NULL,           -- MTK / SPD / QCOM
    mode            operation_mode NOT NULL,
    partition_name  VARCHAR(100),
    image_file_id   UUID REFERENCES files(id),
    status          operation_status NOT NULL DEFAULT 'pending',
    error_message   TEXT,
    started_at      TIMESTAMPTZ,
    finished_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    triggered_by    INTEGER,                            -- user id
    metadata        JSONB NOT NULL DEFAULT '{}'::jsonb  -- tool-specific extras
);

CREATE INDEX idx_ops_firmware    ON flash_operations (firmware_id);
CREATE INDEX idx_ops_device      ON flash_operations (device_id);
CREATE INDEX idx_ops_status      ON flash_operations (status);
CREATE INDEX idx_ops_created_at  ON flash_operations (created_at DESC);

-- Optional partitioning hint for large deployments:
-- CREATE TABLE flash_operations (...) PARTITION BY RANGE (created_at);

-- ---------------------------------------------------------------------
-- Operation steps: granular progress per operation
-- ---------------------------------------------------------------------
CREATE TABLE flash_operation_steps (
    id              BIGSERIAL PRIMARY KEY,
    operation_id    BIGINT NOT NULL REFERENCES flash_operations(id) ON DELETE CASCADE,
    step_no         INTEGER NOT NULL,
    step_name       VARCHAR(100) NOT NULL,
    status          operation_status NOT NULL DEFAULT 'pending',
    message         TEXT,
    started_at      TIMESTAMPTZ,
    finished_at     TIMESTAMPTZ,
    UNIQUE (operation_id, step_no)
);

CREATE INDEX idx_op_steps_op ON flash_operation_steps (operation_id);

-- ---------------------------------------------------------------------
-- Users (minimal; extend with your auth provider)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(100) NOT NULL UNIQUE,
    email           VARCHAR(200) UNIQUE,
    role            VARCHAR(30)  NOT NULL DEFAULT 'operator',
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

ALTER TABLE users ADD COLUMN password_hash TEXT;

ALTER TABLE files
    ADD CONSTRAINT fk_files_uploaded_by
    FOREIGN KEY (uploaded_by) REFERENCES users(id);

ALTER TABLE flash_operations
    ADD CONSTRAINT fk_ops_triggered_by
    FOREIGN KEY (triggered_by) REFERENCES users(id);

-- ---------------------------------------------------------------------
-- Audit log
-- ---------------------------------------------------------------------
CREATE TABLE audit_log (
    id              BIGSERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id),
    action          VARCHAR(100) NOT NULL,
    entity_type     VARCHAR(50),
    entity_id       VARCHAR(100),
    payload         JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_user ON audit_log (user_id);
CREATE INDEX idx_audit_time ON audit_log (created_at DESC);

-- ---------------------------------------------------------------------
-- Trigger: auto-update firmwares.updated_at
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_firmwares_updated_at
    BEFORE UPDATE ON firmwares
    FOR EACH ROW EXECUTE FUNCTION trg_set_updated_at();

-- ---------------------------------------------------------------------
-- Trigger: auto-fill operation started_at when status -> running
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_set_started_at()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'running' AND NEW.started_at IS NULL THEN
        NEW.started_at = NOW();
    END IF;
    IF NEW.status IN ('done','failed','timeout','cancelled')
       AND NEW.finished_at IS NULL THEN
        NEW.finished_at = NOW();
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_ops_timestamps
    BEFORE INSERT OR UPDATE ON flash_operations
    FOR EACH ROW EXECUTE FUNCTION trg_set_started_at();

-- ---------------------------------------------------------------------
-- Views
-- ---------------------------------------------------------------------

-- Unified firmware view
CREATE VIEW v_firmware_full AS
SELECT
    f.id,
    f.name,
    c.name            AS chipset,
    c.family          AS chipset_family,
    c.vendor,
    f.android_version,
    f.build_number,
    f.region,
    f.storage,
    -- MTK
    m.scatter_file_id,
    m.da_file_id,
    m.preloader_file_id,
    m.protocol        AS mtk_protocol,
    m.is_v6           AS mtk_is_v6,
    m.exploit,
    -- SPD
    s.fdl1_file_id,
    s.fdl1_addr,
    s.fdl2_file_id,
    s.fdl2_addr,
    s.pac_file_id,
    -- QCOM
    q.programmer_file_id,
    q.rawprogram_file_id,
    q.patch_file_id,
    q.storage         AS qcom_storage,
    q.pkhash
FROM firmwares f
JOIN chipsets c ON c.id = f.chipset_id
LEFT JOIN mtk_firmware_details  m ON m.firmware_id = f.id
LEFT JOIN spd_firmware_details  s ON s.firmware_id = f.id
LEFT JOIN qcom_firmware_details q ON q.firmware_id = f.id;

-- Recent operations with firmware + device info
CREATE VIEW v_operations_recent AS
SELECT
    o.id,
    o.engine,
    o.mode,
    o.partition_name,
    o.status,
    o.created_at,
    o.started_at,
    o.finished_at,
    o.error_message,
    f.name AS firmware_name,
    c.name AS chipset,
    d.serial AS device_serial,
    d.model  AS device_model
FROM flash_operations o
LEFT JOIN firmwares f ON f.id = o.firmware_id
LEFT JOIN chipsets  c ON c.id = f.chipset_id
LEFT JOIN devices   d ON d.id = o.device_id
ORDER BY o.created_at DESC;

COMMIT;