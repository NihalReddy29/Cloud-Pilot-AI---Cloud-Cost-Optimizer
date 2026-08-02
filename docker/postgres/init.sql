-- Optional PostgreSQL bootstrap for Docker Compose.
-- The primary database is created via POSTGRES_DB; this file is reserved
-- for extensions and roles needed in later steps.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
