# 🔧 Quick Fix: Create Monitoring Table

## The Issue

The monitoring dashboard shows "Failed to fetch metrics" because the `api_logs` table doesn't exist in your Supabase database yet.

## ✅ Quick Solution (2 Minutes)

### Step 1: Open Supabase SQL Editor

1. Go to https://supabase.com/dashboard
2. Select your project
3. Click **"SQL Editor"** in the left sidebar
4. Click **"New Query"**

### Step 2: Copy and Paste This SQL

Copy this entire SQL script and paste it into the SQL Editor:

```sql
-- Create API logs table for monitoring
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
CREATE INDEX IF NOT EXISTS idx_api_logs_timestamp_status ON api_logs(timestamp DESC, status_code);

-- Add comments
COMMENT ON TABLE api_logs IS 'Stores all API requests for monitoring and analytics';
COMMENT ON COLUMN api_logs.response_time_ms IS 'Response time in milliseconds';
COMMENT ON COLUMN api_logs.timestamp IS 'When the request was made';
```

### Step 3: Run the Query

1. Click **"Run"** (or press Ctrl+Enter / Cmd+Enter)
2. You should see: ✅ **"Success. No rows returned"**

### Step 4: Refresh Your Dashboard

1. Go back to: https://151.245.140.91/monitoring/dashboard
2. Click the **🔄 Refresh** button
3. The dashboard should now load with data!

## 🎯 That's It!

The monitoring system will now:
- ✅ Automatically log all API requests
- ✅ Track response times
- ✅ Monitor errors
- ✅ Show beautiful charts and metrics

## 🧪 Test It

Make some API calls to generate data:

```bash
# Make a few test requests
curl -k https://151.245.140.91/health
curl -k https://151.245.140.91/
curl -k https://151.245.140.91/api/info

# Check the dashboard
# You should now see requests appearing!
```

## 🔍 Verify Table Was Created

In Supabase, go to **Table Editor** → You should see `api_logs` table listed.

Or run this SQL to check:
```sql
SELECT COUNT(*) FROM api_logs;
```

---

**Still having issues?** Check:
1. Table was created successfully in Supabase
2. FastAPI is running: `pgrep -f uvicorn`
3. Nginx is running: `sudo systemctl status nginx`

