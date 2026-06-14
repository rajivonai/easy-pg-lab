-- easy-pg-lab primary init script
-- Runs once on first container start.

-- Replication user
CREATE USER replicator WITH REPLICATION ENCRYPTED PASSWORD 'replicator_pw';

-- Monitoring user (read-only, used by postgres_exporter + pg-advisor)
CREATE USER monitor WITH PASSWORD 'monitor_pw';
GRANT pg_monitor TO monitor;

-- pg_stat_statements
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Sample lab schema in the `lab` database
\c lab

CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id          BIGSERIAL PRIMARY KEY,
    email       TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','inactive','suspended')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_users_status ON users (status);
CREATE INDEX idx_users_created ON users (created_at DESC);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id          BIGSERIAL PRIMARY KEY,
    sku         TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    price       NUMERIC(10,2) NOT NULL,
    category    TEXT NOT NULL,
    stock_qty   INT NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_products_category ON products (category);

-- Orders table (the hot table for benchmarking)
CREATE TABLE IF NOT EXISTS orders (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL REFERENCES users(id),
    status      TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','processing','shipped','delivered','cancelled')),
    total       NUMERIC(12,2) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_orders_user_id     ON orders (user_id);
CREATE INDEX idx_orders_status      ON orders (status);
CREATE INDEX idx_orders_created     ON orders (created_at DESC);
CREATE INDEX idx_orders_user_status ON orders (user_id, status);

-- Order items
CREATE TABLE IF NOT EXISTS order_items (
    id          BIGSERIAL PRIMARY KEY,
    order_id    BIGINT NOT NULL REFERENCES orders(id),
    product_id  BIGINT NOT NULL REFERENCES products(id),
    qty         INT NOT NULL,
    unit_price  NUMERIC(10,2) NOT NULL
);
CREATE INDEX idx_order_items_order   ON order_items (order_id);
CREATE INDEX idx_order_items_product ON order_items (product_id);

-- Seed some data so the lab isn't empty
INSERT INTO users (email, name, status)
SELECT
    'user' || n || '@example.com',
    'User ' || n,
    CASE WHEN n % 20 = 0 THEN 'inactive' ELSE 'active' END
FROM generate_series(1, 10000) n;

INSERT INTO products (sku, name, price, category, stock_qty)
SELECT
    'SKU-' || LPAD(n::text, 6, '0'),
    'Product ' || n,
    ROUND((RANDOM() * 500 + 1)::numeric, 2),
    (ARRAY['electronics','clothing','books','home','sports','toys'])[1 + (n % 6)],
    (RANDOM() * 1000)::int
FROM generate_series(1, 1000) n;

INSERT INTO orders (user_id, status, total, created_at)
SELECT
    (RANDOM() * 9999 + 1)::int,
    (ARRAY['pending','processing','shipped','delivered','cancelled'])[1 + (n % 5)],
    ROUND((RANDOM() * 2000 + 10)::numeric, 2),
    now() - (RANDOM() * 365 * interval '1 day')
FROM generate_series(1, 50000) n;

INSERT INTO order_items (order_id, product_id, qty, unit_price)
SELECT
    o.id,
    (RANDOM() * 999 + 1)::int,
    (RANDOM() * 5 + 1)::int,
    ROUND((RANDOM() * 500 + 1)::numeric, 2)
FROM orders o, generate_series(1, 2) -- ~2 items per order
WHERE RANDOM() < 0.9;

ANALYZE;

-- Grant monitor user read access to all tables
GRANT USAGE ON SCHEMA public TO monitor;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO monitor;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO monitor;

COMMENT ON DATABASE lab IS 'easy-pg-lab test database';
