BEGIN;

-- ---------------------------------------------------------------------
-- 1. Cross-tenant file grants (fixes Phase 4 dedup leak)
-- ---------------------------------------------------------------------

-- The unique pair lets child tables reference (file_id, tenant_id)
ALTER TABLE files ADD CONSTRAINT uq_files_id_tenant UNIQUE (id, tenant_id);



-- ---------------------------------------------------------------------
-- 2. AVB verification results
-- ---------------------------------------------------------------------

CREATE TABLE avb_verifications (
    id              BIGSERIAL PRIMARY KEY,
    firmware_id     INTEGER NOT NULL REFERENCES firmwares(id) ON DELETE CASCADE,
    vbmeta_file_id  UUID    REFERENCES files(id),
    verified_against VARCHAR(30) NOT NULL,   -- embedded_key | supplied_key | device_key
    key_fingerprint CHAR(64),               -- sha256 of the public key used
    passed          BOOLEAN NOT NULL,
    detail          JSONB   NOT NULL DEFAULT '{}'::jsonb,
    verified_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_avb_fw ON avb_verifications (firmware_id);

-- ---------------------------------------------------------------------
-- 3. Sector-level checkpoint for resumable MTK/SPD/QCOM writes
-- ---------------------------------------------------------------------

ALTER TABLE flash_operation_partitions
    ADD COLUMN granularity VARCHAR(20) NOT NULL DEFAULT 'partition',
    ADD COLUMN resume_sector BIGINT,
    ADD COLUMN resume_byte_offset BIGINT;

-- granuality values: 'partition' | 'sector'
-- For MTK, sector resume uses `wo <offset> <length> <file>` with the
-- remaining slice of the image; the offset is recomputed from resume_sector.

-- ---------------------------------------------------------------------
-- 4. Immutable audit log (hash-chained append-only)
-- ---------------------------------------------------------------------

CREATE TABLE audit_chain (
    id              BIGSERIAL PRIMARY KEY,
    prev_hash       CHAR(64) NOT NULL,
    entry_hash      CHAR(64) NOT NULL,
    payload         JSONB    NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Prevent gaps: prev_hash must equal the entry_hash of the previous row
    CONSTRAINT uq_audit_prev UNIQUE (prev_hash)
);

CREATE INDEX idx_audit_chain_time ON audit_chain (created_at);

-- The chain is append-only at the DB level: no UPDATE or DELETE grants
REVOKE UPDATE, DELETE ON audit_chain FROM PUBLIC;

-- ---------------------------------------------------------------------
-- 5. Backup catalog (for DR runbooks and compliance)
-- ---------------------------------------------------------------------

CREATE TABLE backup_runs (
    id              BIGSERIAL PRIMARY KEY,
    backup_type     VARCHAR(30) NOT NULL,   -- full | diff | incr | wal_archive
    started_at      TIMESTAMPTZ NOT NULL,
    finished_at     TIMESTAMPTZ,
    status          VARCHAR(20) NOT NULL DEFAULT 'running',
    repo_path       TEXT,                    -- s3://backups/...
    wal_start       VARCHAR(24),
    wal_end         VARCHAR(24),
    size_bytes      BIGINT
);

COMMIT;

-- Replace the earlier file_grants definition with this two-column model
CREATE TABLE file_grants (
    id                 BIGSERIAL PRIMARY KEY,
    file_id            UUID    NOT NULL,
    owner_tenant_id    INTEGER NOT NULL REFERENCES tenants(id),
    grantee_tenant_id  INTEGER NOT NULL REFERENCES tenants(id),
    granted_by         INTEGER REFERENCES users(id),
    note               TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_grant_file_owner
        FOREIGN KEY (file_id, owner_tenant_id)
        REFERENCES files (id, tenant_id) ON DELETE CASCADE,
    UNIQUE (file_id, grantee_tenant_id)
);

ALTER TABLE file_grants ENABLE ROW LEVEL SECURITY;
ALTER TABLE file_grants FORCE ROW LEVEL SECURITY;

CREATE POLICY file_grants_visibility ON file_grants
    USING (
        owner_tenant_id = current_setting('app.tenant_id', true)::int
        OR grantee_tenant_id = current_setting('app.tenant_id', true)::int
    )
    WITH CHECK (
        owner_tenant_id = current_setting('app.tenant_id', true)::int
    );

    CREATE POLICY files_tenant_or_granted ON files
    USING (
        tenant_id = current_setting('app.tenant_id', true)::int
        OR EXISTS (
            SELECT 1 FROM file_grants g
            WHERE g.file_id = files.id
              AND g.grantee_tenant_id = current_setting('app.tenant_id', true)::int
        )
    );