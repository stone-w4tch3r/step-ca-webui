-- Initialize the database
CREATE DATABASE stepca_webui;

-- Connect to the database
\c stepca_webui;

-- Create log_entries table
CREATE TABLE IF NOT EXISTS log_entries (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    severity VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    trace_id VARCHAR(255),
    command_info JSONB
);

-- Create certificates table for persistent storage
CREATE TABLE IF NOT EXISTS certificates (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    expiration_date TIMESTAMP WITH TIME ZONE NOT NULL,
    certificate_content TEXT NOT NULL,
    certificate_chain TEXT,
    private_key TEXT,
    csr_content TEXT,
    subject_alternative_names TEXT[],
    key_usage TEXT[],
    extended_key_usage TEXT[],
    revocation_reason VARCHAR(100),
    revocation_date TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_certificates_status ON certificates(status);
CREATE INDEX IF NOT EXISTS idx_certificates_expiration ON certificates(expiration_date);
CREATE INDEX IF NOT EXISTS idx_certificates_name ON certificates(name);
CREATE INDEX IF NOT EXISTS idx_log_entries_timestamp ON log_entries(timestamp);
CREATE INDEX IF NOT EXISTS idx_log_entries_severity ON log_entries(severity);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_certificates_updated_at 
    BEFORE UPDATE ON certificates 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Create EAB credentials table for ACME integration
CREATE TABLE IF NOT EXISTS eab_credentials (
    id SERIAL PRIMARY KEY,
    kid VARCHAR(255) UNIQUE NOT NULL,
    hmac_key TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    last_used TIMESTAMP WITH TIME ZONE,
    usage_count INTEGER DEFAULT 0
);

-- Create indexes for EAB credentials
CREATE INDEX IF NOT EXISTS idx_eab_credentials_kid ON eab_credentials(kid);
CREATE INDEX IF NOT EXISTS idx_eab_credentials_active ON eab_credentials(is_active);
CREATE INDEX IF NOT EXISTS idx_eab_credentials_created ON eab_credentials(created_at);

-- Create trigger to update updated_at for EAB credentials
CREATE TRIGGER update_eab_credentials_updated_at 
    BEFORE UPDATE ON eab_credentials 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();
