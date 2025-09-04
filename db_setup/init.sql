-- db_setup/init.sql
-- This script establishes all necessary tables and the foundational multi-tenancy model
-- using PostgreSQL's native Row-Level Security (RLS) feature[cite: 20]. This is the lynchpin
-- of the platform's affordable SaaS business model, ensuring strict data isolation
-- in a shared database environment[cite: 16, 287].

-- Create a table for tenants. Each tenant (broker) gets a unique entry here.
-- This table is the root of the tenancy hierarchy.
CREATE TABLE tenants (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE
);

-- Create a table for users. Each user MUST belong to a tenant.
-- The UNIQUE constraint on (tenant_id, username) ensures no duplicate usernames within the same tenant.
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    tenant_id INT NOT NULL REFERENCES tenants(id),
    username VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    UNIQUE (tenant_id, username)
);

-- Create tables that will hold tenant-specific, sensitive data.
-- The 'tenant_id' column in each table is the foreign key that links every
-- piece of data back to its owner[cite: 22].
CREATE TABLE trades (
    id SERIAL PRIMARY KEY,
    tenant_id INT NOT NULL REFERENCES tenants(id),
    user_id INT NOT NULL REFERENCES users(id), -- Tracks which user submitted the trade
    symbol VARCHAR(50) NOT NULL,
    quantity INT NOT NULL,
    price NUMERIC(10, 2) NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    tenant_id INT NOT NULL REFERENCES tenants(id),
    trade_id INT REFERENCES trades(id), -- Link alert to a specific trade
    alert_type VARCHAR(255) NOT NULL,
    details TEXT,
    status VARCHAR(50) DEFAULT 'New', -- For tracking in the Alert Triage Center
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Enable Row-Level Security on all tables containing tenant-specific data[cite: 26].
-- This command activates the RLS engine for these tables.
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE trades ENABLE ROW LEVEL SECURITY;
ALTER TABLE alerts ENABLE ROW LEVEL SECURITY;

-- Create the RLS security policy.
-- This is the core enforcement rule[cite: 27]. It uses a session variable named 'rls.tenant_id',
-- which our API gateway will set for every database connection based on the user's JWT token.
-- The `USING` clause automatically and transparently appends a `WHERE tenant_id = ...`
-- condition to every query, making it impossible for one tenant to see another's data.
CREATE POLICY tenant_isolation_policy ON users
    USING (tenant_id = current_setting('rls.tenant_id')::int);

CREATE POLICY tenant_isolation_policy ON trades
    USING (tenant_id = current_setting('rls.tenant_id')::int);

CREATE POLICY tenant_isolation_policy ON alerts
    USING (tenant_id = current_setting('rls.tenant_id')::int);

-- Grant broad permissions to the main application user defined in the .env file.
-- This might seem counterintuitive, but the RLS policies above will ALWAYS apply first.
-- So, even though the user `regassure_admin` can technically INSERT into `trades`, the RLS
-- policy will prevent it unless the `rls.tenant_id` session variable is correctly set.
GRANT SELECT, INSERT, UPDATE, DELETE ON users, trades, alerts TO regassure_admin;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO regassure_admin;