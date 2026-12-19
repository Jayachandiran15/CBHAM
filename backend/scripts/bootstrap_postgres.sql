-- Run as PostgreSQL superuser (e.g. postgres) to provision CBHAM database:
-- psql -U postgres -f backend/scripts/bootstrap_postgres.sql

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'cbham') THEN
        CREATE ROLE cbham WITH LOGIN PASSWORD 'cbham_dev_password';
    END IF;
END
$$;

SELECT 'CREATE DATABASE cbham_db OWNER cbham'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'cbham_db')\gexec

GRANT ALL PRIVILEGES ON DATABASE cbham_db TO cbham;
