-- Idempotent user seed data for gsm_ht_unlock_db.
-- Default password for all seeded users: password123

INSERT INTO users (
    username, email, password_hash, role, is_banned, created_at
) VALUES
    ('admin_root', 'admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'superadmin', 0, '2026-01-01 00:00:00'),
    ('admin_sarah', 'sarah.admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'admin', 0, '2026-01-15 08:30:00'),
    ('admin_mike', 'mike.admin@gsm-platform.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'admin', 0, '2026-02-01 14:20:00'),
    ('customer_john', 'john.doe@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-03-01 09:15:00'),
    ('customer_emily', 'emily.smith@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-03-05 16:45:00'),
    ('customer_robert', 'robert.jones@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-04-01 08:00:00'),
    ('customer_lisa', 'lisa.wilson@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-04-05 12:00:00'),
    ('customer_david', 'david.brown@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-05-01 09:45:00'),
    ('customer_anna', 'anna.martinez@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-05-15 10:30:00'),
    ('customer_kevin', 'kevin.anderson@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-06-01 13:20:00'),
    ('customer_banned', 'banned.user@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 1, '2026-01-20 15:00:00'),
    ('customer_expired', 'expired.license@example.com', '$2b$10$BsazgvvOTHgXtVWyHjSPVeqXfpSKvuJbMdFO1aPiolx6mERKVH.zK', 'customer', 0, '2026-01-10 09:00:00')
ON DUPLICATE KEY UPDATE
    email = VALUES(email),
    password_hash = VALUES(password_hash),
    role = VALUES(role),
    is_banned = VALUES(is_banned),
    created_at = VALUES(created_at);
