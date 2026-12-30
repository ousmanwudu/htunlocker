-- ============================================================================
-- Seed Data: Users (PostgreSQL)
-- ============================================================================
-- Development-only seed. Generate hashes from SEED_USER_PASSWORD before
-- applying this migration; never commit a plaintext seed password.
-- ============================================================================

INSERT INTO users (username, email, password_hash, role, is_active, created_at) VALUES
-- Superadmin / operator
('admin_root', 'admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'superadmin', TRUE, '2026-01-01 00:00:00+00'),

-- Admin users
('admin_sarah', 'sarah.admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'admin', TRUE, '2026-01-15 08:30:00+00'),
('admin_mike', 'mike.admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'admin', TRUE, '2026-02-01 14:20:00+00'),

-- Customer users (active)
('customer_john', 'john.doe@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-03-01 09:15:00+00'),
('customer_emily', 'emily.smith@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-03-05 16:45:00+00'),
('customer_robert', 'robert.jones@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-04-01 08:00:00+00'),
('customer_lisa', 'lisa.wilson@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-04-05 12:00:00+00'),
('customer_david', 'david.brown@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-05-01 09:45:00+00'),

-- Customer users
('customer_anna', 'anna.martinez@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-05-15 10:30:00+00'),
('customer_kevin', 'kevin.anderson@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-06-01 13:20:00+00'),

-- Banned / inactive customer
('customer_banned', 'banned.user@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', FALSE, '2026-01-20 15:00:00+00'),

-- Expired / low-activity customer
('customer_expired', 'expired.license@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'operator', TRUE, '2026-01-10 09:00:00+00')
ON CONFLICT (username) DO UPDATE SET
    email = EXCLUDED.email,
    password_hash = EXCLUDED.password_hash,
    role = EXCLUDED.role,
    is_active = EXCLUDED.is_active,
    created_at = EXCLUDED.created_at;

UPDATE users
SET tenant_id = (SELECT id FROM tenants WHERE slug = 'default')
WHERE tenant_id IS NULL;

-- ============================================================================
-- End of Seed Data: Users
-- ============================================================================
