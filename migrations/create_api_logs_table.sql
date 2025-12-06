-- Create API logs table for monitoring
-- This table stores all API requests for analytics and monitoring

CREATE TABLE IF NOT EXISTS api_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    method VARCHAR(10) NOT NULL,
    path TEXT NOT NULL,
    status_code INTEGER NOT NULL,
    response_time_ms NUMERIC(10, 2) NOT NULL,
    user_id UUID REFERENCES app_users(id) ON DELETE SET NULL,
    error_message TEXT,
    request_body_size INTEGER DEFAULT 0,
    response_body_size INTEGER DEFAULT 0,
    ip_address VARCHAR(45),
    user_agent TEXT,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_api_logs_timestamp ON api_logs(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_api_logs_path ON api_logs(path);
CREATE INDEX IF NOT EXISTS idx_api_logs_status_code ON api_logs(status_code);
CREATE INDEX IF NOT EXISTS idx_api_logs_user_id ON api_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_api_logs_method ON api_logs(method);

-- Create a composite index for common queries
CREATE INDEX IF NOT EXISTS idx_api_logs_timestamp_status ON api_logs(timestamp DESC, status_code);

-- Add comment to table
COMMENT ON TABLE api_logs IS 'Stores all API requests for monitoring and analytics';
COMMENT ON COLUMN api_logs.response_time_ms IS 'Response time in milliseconds';
COMMENT ON COLUMN api_logs.timestamp IS 'When the request was made';

