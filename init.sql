-- Database initialization script for Step-CA WebUI
-- Creates the necessary tables for logging and audit trails

-- Create database if it doesn't exist (handled by docker-compose)
-- CREATE DATABASE IF NOT EXISTS stepca_webui;

-- Create log_entries table for storing application logs
CREATE TABLE IF NOT EXISTS log_entries (
    entry_id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    severity VARCHAR(10) NOT NULL CHECK (severity IN ('DEBUG', 'INFO', 'WARN', 'ERROR')),
    message TEXT NOT NULL,
    trace_id UUID NOT NULL,
    command_info JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_log_entries_timestamp ON log_entries(timestamp);
CREATE INDEX IF NOT EXISTS idx_log_entries_trace_id ON log_entries(trace_id);
CREATE INDEX IF NOT EXISTS idx_log_entries_severity ON log_entries(severity);

-- Create a view for command-only logs
CREATE OR REPLACE VIEW command_logs AS
SELECT 
    entry_id,
    timestamp,
    severity,
    message,
    trace_id,
    command_info,
    created_at
FROM log_entries 
WHERE command_info IS NOT NULL;

-- Grant permissions (adjust as needed for your setup)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO stepca_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO stepca_user;
