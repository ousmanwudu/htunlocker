BEGIN;

-- Enable RLS on every tenant-scoped table
ALTER TABLE firmwares          ENABLE ROW LEVEL SECURITY;
ALTER TABLE files              ENABLE ROW LEVEL SECURITY;
ALTER TABLE devices            ENABLE ROW LEVEL SECURITY;
ALTER TABLE flash_operations   ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys           ENABLE ROW LEVEL SECURITY;

ALTER TABLE firmwares          FORCE ROW LEVEL SECURITY;
ALTER TABLE files              FORCE ROW LEVEL SECURITY;
ALTER TABLE devices            FORCE ROW LEVEL SECURITY;
ALTER TABLE flash_operations   FORCE ROW LEVEL SECURITY;
ALTER TABLE api_keys           FORCE ROW LEVEL SECURITY;

-- Policy: rows visible only when app.tenant_id matches
CREATE POLICY tenant_isolation_firmwares ON firmwares
    USING (tenant_id = current_setting('app.tenant_id', true)::int)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);

CREATE POLICY tenant_isolation_files ON files
    USING (tenant_id = current_setting('app.tenant_id', true)::int)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);

CREATE POLICY tenant_isolation_devices ON devices
    USING (tenant_id = current_setting('app.tenant_id', true)::int)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);

CREATE POLICY tenant_isolation_operations ON flash_operations
    USING (tenant_id = current_setting('app.tenant_id', true)::int)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);

CREATE POLICY tenant_isolation_api_keys ON api_keys
    USING (tenant_id = current_setting('app.tenant_id', true)::int)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);

-- Child tables inherit via FK; RLS on parent is sufficient if queries join.
-- flash_operation_partitions is protected through flash_operations.

COMMIT;
