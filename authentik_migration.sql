-- Authentik Database Migration for Step-CA WebUI
-- This script adds Authentik tables to your existing stepca_db database
-- Run this after your existing init.sql has been executed

-- Connect to the existing database (should already be connected)
-- \c stepca_db;

-- Create Authentik schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS authentik;

-- Set search path to include authentik schema
SET search_path TO authentik, public;

-- Note: Authentik will create its own tables automatically when it starts
-- This script just ensures the schema exists and sets up basic permissions

-- Grant necessary permissions to the stepca_user for Authentik
GRANT USAGE ON SCHEMA authentik TO stepca_user;
GRANT CREATE ON SCHEMA authentik TO stepca_user;

-- Create a dedicated user for Authentik (optional, can use existing stepca_user)
-- CREATE USER authentik_user WITH PASSWORD 'authentik_secure_password';
-- GRANT ALL PRIVILEGES ON SCHEMA authentik TO authentik_user;
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA authentik TO authentik_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA authentik TO authentik_user;

-- Note: When you start Authentik, it will automatically create all necessary tables
-- in the authentik schema with names like:
-- - authentik.core_user
-- - authentik.core_group  
-- - authentik.core_application
-- - authentik.providers_oauth2_oauth2provider
-- - authentik.providers_oauth2_oauth2accesstoken
-- - authentik.providers_oauth2_oauth2refreshtoken
-- - And many more...

-- The existing stepca_user will have access to both schemas:
-- - public (your Step-CA WebUI tables)
-- - authentik (Authentik's tables)

-- Verify the setup
SELECT 
    schema_name,
    table_name,
    table_type
FROM information_schema.tables 
WHERE table_schema IN ('public', 'authentik')
ORDER BY schema_name, table_name;
