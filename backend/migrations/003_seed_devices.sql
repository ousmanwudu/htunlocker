BEGIN;

INSERT INTO users (username, email, role) VALUES
    ('admin', 'admin@example.com', 'admin'),
    ('operator', 'op@example.com', 'operator')
ON CONFLICT (username) DO NOTHING;

COMMIT;