-- Development-only seed data for PostgreSQL. All sample accounts use a
-- shared demo password; do not apply this seed in production.
INSERT INTO users (
    username, email, password_hash, role, is_active, tenant_id, created_at
) VALUES
    ('admin_root', 'admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'superadmin', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-01-01 00:00:00+00'),
    ('admin_sarah', 'sarah.admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'admin', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-01-15 08:30:00+00'),
    ('admin_mike', 'mike.admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'admin', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-02-01 14:20:00+00'),
    ('customer_john', 'john.doe@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-03-01 09:15:00+00'),
    ('customer_emily', 'emily.smith@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-03-05 16:45:00+00'),
    ('customer_robert', 'robert.jones@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-04-01 08:00:00+00'),
    ('customer_lisa', 'lisa.wilson@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-04-05 12:00:00+00'),
    ('customer_david', 'david.brown@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-05-01 09:45:00+00'),
    ('customer_anna', 'anna.martinez@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-05-15 10:30:00+00'),
    ('customer_kevin', 'kevin.anderson@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-06-01 13:20:00+00'),
    ('customer_banned', 'banned.user@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', FALSE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-01-20 15:00:00+00'),
    ('customer_expired', 'expired.license@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', TRUE, (SELECT id FROM tenants WHERE slug = 'default'), '2026-01-10 09:00:00+00')
ON CONFLICT (username) DO UPDATE SET
    email = EXCLUDED.email,
    password_hash = EXCLUDED.password_hash,
    role = EXCLUDED.role,
    is_active = EXCLUDED.is_active,
    tenant_id = EXCLUDED.tenant_id,
    created_at = EXCLUDED.created_at;
