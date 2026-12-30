-- Repair tenant backfills and RLS policies for databases that ran 001-009.
ALTER TABLE firmwares DISABLE ROW LEVEL SECURITY;
ALTER TABLE files DISABLE ROW LEVEL SECURITY;
ALTER TABLE devices DISABLE ROW LEVEL SECURITY;
ALTER TABLE flash_operations DISABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys DISABLE ROW LEVEL SECURITY;

UPDATE users
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;
UPDATE firmwares
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;
UPDATE files
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;
UPDATE devices
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;
UPDATE flash_operations
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;
UPDATE api_keys
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = current_schema() AND tablename = 'files'
          AND policyname = 'tenant_isolation_files'
    ) THEN
        CREATE POLICY tenant_isolation_files ON files
            USING (tenant_id = current_setting('app.tenant_id', true)::int)
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = current_schema() AND tablename = 'devices'
          AND policyname = 'tenant_isolation_devices'
    ) THEN
        CREATE POLICY tenant_isolation_devices ON devices
            USING (tenant_id = current_setting('app.tenant_id', true)::int)
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = current_schema() AND tablename = 'api_keys'
          AND policyname = 'tenant_isolation_api_keys'
    ) THEN
        CREATE POLICY tenant_isolation_api_keys ON api_keys
            USING (tenant_id = current_setting('app.tenant_id', true)::int)
            WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::int);
    END IF;
END;
$$;

ALTER TABLE firmwares ENABLE ROW LEVEL SECURITY;
ALTER TABLE firmwares FORCE ROW LEVEL SECURITY;
ALTER TABLE files ENABLE ROW LEVEL SECURITY;
ALTER TABLE files FORCE ROW LEVEL SECURITY;
ALTER TABLE devices ENABLE ROW LEVEL SECURITY;
ALTER TABLE devices FORCE ROW LEVEL SECURITY;
ALTER TABLE flash_operations ENABLE ROW LEVEL SECURITY;
ALTER TABLE flash_operations FORCE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys FORCE ROW LEVEL SECURITY;
