BEGIN;

-- Licenses (per customer, tied to a plan)
CREATE TABLE licenses (
    id              BIGSERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    tenant_id       INTEGER NOT NULL REFERENCES tenants(id),
    plan            VARCHAR(30) NOT NULL DEFAULT 'basic',   -- basic | pro | enterprise
    max_devices     INTEGER NOT NULL DEFAULT 1,
    credits         INTEGER NOT NULL DEFAULT 100,           -- flash credits
    credits_used    INTEGER NOT NULL DEFAULT 0,
    status          VARCHAR(20) NOT NULL DEFAULT 'active',  -- active | expired | revoked
    expires_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_licenses_user ON licenses(user_id);

-- Orders
CREATE TABLE orders (
    id              BIGSERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    tenant_id       INTEGER NOT NULL REFERENCES tenants(id),
    license_id      BIGINT REFERENCES licenses(id),
    order_no        VARCHAR(40) NOT NULL UNIQUE,
    plan            VARCHAR(30) NOT NULL,
    amount_cents    INTEGER NOT NULL,
    currency        CHAR(3) NOT NULL DEFAULT 'USD',
    status          VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending | paid | failed | refunded
    payment_method  VARCHAR(30),
    paid_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);

-- Blogs
CREATE TABLE blog_posts (
    id              BIGSERIAL PRIMARY KEY,
    slug            VARCHAR(200) NOT NULL UNIQUE,
    title           VARCHAR(300) NOT NULL,
    excerpt         TEXT,
    body            TEXT NOT NULL,
    cover_url       TEXT,
    author_id       INTEGER REFERENCES users(id),
    tags            TEXT[] NOT NULL DEFAULT '{}',
    published       BOOLEAN NOT NULL DEFAULT FALSE,
    published_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_blogs_published ON blog_posts(published, published_at DESC);

-- Contact messages
CREATE TABLE contact_messages (
    id              BIGSERIAL PRIMARY KEY,
    name            VARCHAR(200) NOT NULL,
    email           VARCHAR(200) NOT NULL,
    subject         VARCHAR(300),
    message         TEXT NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'new', -- new | read | replied
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed a few blog posts
INSERT INTO blog_posts (slug, title, excerpt, body, published, published_at) VALUES
('mtk-brom-explained', 'MTK BROM Explained', 'Deep-dive into MediaTek Boot ROM mode.',
 'BROM mode is the lowest-level recovery mode on MediaTek chipsets...', TRUE, NOW()),
('qcom-edl-guide', 'Qualcomm EDL Guide', 'Everything about Emergency Download mode.',
 'EDL mode allows flashing signed firehose programmers...', TRUE, NOW());

COMMIT;