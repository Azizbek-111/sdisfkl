# 📊 API Monitoring Dashboard - Setup Guide

## Overview

The API Monitoring Dashboard provides real-time analytics and insights about your API usage, including:
- 📈 Request volumes and trends
- ⚡ Response times and performance
- 🚨 Error tracking and debugging
- 👥 User activity monitoring
- 🔥 Popular endpoints analysis

## Setup Instructions

### Step 1: Create the Database Table

Run the following SQL in your Supabase SQL Editor:

**Go to:** https://supabase.com/dashboard → Your Project → SQL Editor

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
```

### Step 2: Restart the Server

The monitoring system is already integrated into the main application. Just restart your server:

```bash
# If running with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Or if using docker
docker-compose restart
```

### Step 3: Access the Dashboard

Open your browser and navigate to:

```
https://151.245.140.91/monitoring/dashboard
```

## Dashboard Features

### 📊 Real-Time Metrics

The dashboard displays:
- **Total Requests**: Total API calls in selected time period
- **Average Response Time**: Mean response time across all endpoints
- **Error Rate**: Percentage of failed requests (4xx, 5xx)
- **Requests per Hour**: Request rate over time

### 📈 Visualizations

1. **Requests by Method** - Pie chart showing GET, POST, PUT, DELETE distribution
2. **Requests by Status** - Status code distribution (200, 404, 500, etc.)
3. **Requests Over Time** - Timeline chart showing request patterns
4. **Top Endpoints** - Most frequently accessed endpoints
5. **Slowest Endpoints** - Endpoints with highest average response times

### 🚨 Error Tracking

- Recent errors with full details
- Error messages and stack traces
- User and IP tracking for debugging

### 📋 Request Logs

- Real-time log of all API calls
- Filterable by method, status, path
- Detailed information for each request

## API Endpoints

### Dashboard UI

```
GET /monitoring/dashboard
```

Returns the HTML dashboard interface.

### Metrics API

```
GET /monitoring/metrics?hours=24&path_filter=/auth
```

**Query Parameters:**
- `hours`: Number of hours to look back (1-168, default: 24)
- `path_filter`: Optional filter by path pattern

**Response:**
```json
{
  "period": {
    "start": "2025-01-15T00:00:00Z",
    "end": "2025-01-16T00:00:00Z"
  },
  "total_requests": 1523,
  "avg_response_time_ms": 145.32,
  "error_rate": 2.5,
  "error_count": 38,
  "unique_users": 42,
  "requests_by_method": {
    "GET": 856,
    "POST": 542,
    "PUT": 95,
    "DELETE": 30
  },
  "requests_by_endpoint": {
    "/auth/signin/verify-otp": 234,
    "/chat": 189,
    "/dashboard": 156
  },
  "slowest_endpoints": [...],
  "recent_errors": [...],
  "requests_per_hour": [...]
}
```

### Recent Logs API

```
GET /monitoring/logs?limit=100&status_filter=500
```

**Query Parameters:**
- `limit`: Number of logs to return (1-1000, default: 100)
- `path_filter`: Optional filter by path pattern
- `status_filter`: Optional filter by status code

**Response:**
```json
{
  "logs": [...],
  "count": 100,
  "filters": {
    "limit": 100,
    "status_filter": 500
  }
}
```

### Real-Time Stats API

```
GET /monitoring/stats/realtime?minutes=5
```

Get statistics for the last N minutes (useful for live monitoring).

**Query Parameters:**
- `minutes`: Number of minutes to look back (1-60, default: 5)

**Response:**
```json
{
  "period_minutes": 5,
  "total_requests": 45,
  "requests_per_minute": 9.0,
  "avg_response_time_ms": 132.5,
  "error_rate": 0.0,
  "error_count": 0,
  "active_users": 8,
  "top_endpoints": {...},
  "recent_errors": []
}
```

### Health Check

```
GET /monitoring/health
```

Check if the monitoring system is working properly.

## Dashboard Controls

### Time Range Selector

Choose from preset time ranges:
- Last Hour
- Last 6 Hours
- Last 24 Hours (default)
- Last 3 Days
- Last 7 Days

### Path Filter

Filter all metrics and logs by specific paths:
- `/auth` - Only authentication endpoints
- `/chat` - Only chat endpoints
- `/goals` - Only goals endpoints

### Auto-Refresh

Enable auto-refresh to update the dashboard every 30 seconds automatically.

## Performance Considerations

### Database Optimization

The `api_logs` table includes several indexes for optimal query performance:
- Timestamp index for time-range queries
- Path index for filtering by endpoint
- Status code index for error analysis
- Composite indexes for common query patterns

### Data Retention

Consider implementing a retention policy to prevent the table from growing indefinitely:

```sql
-- Delete logs older than 30 days (run as a scheduled job)
DELETE FROM api_logs 
WHERE timestamp < NOW() - INTERVAL '30 days';
```

Or create a periodic cleanup function:

```sql
CREATE OR REPLACE FUNCTION cleanup_old_logs()
RETURNS void AS $$
BEGIN
  DELETE FROM api_logs 
  WHERE timestamp < NOW() - INTERVAL '30 days';
END;
$$ LANGUAGE plpgsql;

-- Schedule it to run daily (using pg_cron extension)
SELECT cron.schedule('cleanup-logs', '0 2 * * *', 'SELECT cleanup_old_logs()');
```

### Sampling for High Traffic

If your API receives extremely high traffic (>1000 req/s), consider sampling:

```python
# In app/core/monitoring.py
import random

async def log_api_request(...):
    # Only log 10% of requests
    if random.random() < 0.1:
        # Log to database
        ...
```

## Security Considerations

### Authentication

By default, the monitoring dashboard is **publicly accessible**. For production:

1. **Add authentication:**

```python
# In app/api/monitoring.py
from app.core.auth import get_current_user

@router.get("/dashboard", response_class=HTMLResponse)
async def monitoring_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    # Now requires valid JWT token
    ...
```

2. **Restrict by IP:**

```python
@app.middleware("http")
async def restrict_monitoring(request: Request, call_next):
    if request.url.path.startswith("/monitoring"):
        allowed_ips = ["127.0.0.1", "YOUR_OFFICE_IP"]
        if request.client.host not in allowed_ips:
            return JSONResponse(
                status_code=403,
                content={"error": "Access denied"}
            )
    return await call_next(request)
```

3. **Use environment variable:**

```python
# In app/core/config.py
monitoring_enabled: bool = True

# In app/api/monitoring.py
if not settings.monitoring_enabled:
    raise HTTPException(status_code=404)
```

### Sensitive Data

The monitoring system automatically avoids logging:
- Request/response bodies (only sizes are tracked)
- Authorization headers
- Passwords or tokens

User IDs are logged only if authenticated, which is useful for debugging user-specific issues.

## Troubleshooting

### Dashboard shows "No data"

1. **Check table exists:**
   ```sql
   SELECT * FROM api_logs LIMIT 1;
   ```

2. **Verify middleware is running:**
   - Check server logs for "Failed to log API request" errors

3. **Make some API calls:**
   - The dashboard will populate as requests come in

### High database load

1. **Add more specific indexes** for your most common queries
2. **Implement sampling** for very high traffic
3. **Archive old data** to a separate table
4. **Use read replicas** for analytics queries

### Charts not displaying

1. **Check browser console** for JavaScript errors
2. **Verify Chart.js is loading** from CDN
3. **Check network tab** for failed API calls to `/monitoring/metrics`

## Example Queries

### Find slowest requests

```sql
SELECT method, path, response_time_ms, timestamp
FROM api_logs
ORDER BY response_time_ms DESC
LIMIT 10;
```

### Error rate by endpoint

```sql
SELECT 
  path,
  COUNT(*) as total_requests,
  COUNT(*) FILTER (WHERE status_code >= 400) as errors,
  ROUND(COUNT(*) FILTER (WHERE status_code >= 400) * 100.0 / COUNT(*), 2) as error_rate
FROM api_logs
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY path
ORDER BY error_rate DESC;
```

### Most active users

```sql
SELECT 
  user_id,
  COUNT(*) as request_count,
  AVG(response_time_ms) as avg_response_time
FROM api_logs
WHERE user_id IS NOT NULL
  AND timestamp > NOW() - INTERVAL '24 hours'
GROUP BY user_id
ORDER BY request_count DESC
LIMIT 10;
```

### Requests per hour over the last day

```sql
SELECT 
  DATE_TRUNC('hour', timestamp) as hour,
  COUNT(*) as request_count,
  AVG(response_time_ms) as avg_response_time
FROM api_logs
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour;
```

## Integration with Other Tools

### Export to external monitoring

You can integrate with external monitoring tools:

**Prometheus:**
```python
from prometheus_client import Counter, Histogram

request_count = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint', 'status'])
request_duration = Histogram('api_request_duration_seconds', 'Request duration')

# In middleware
request_count.labels(method=method, endpoint=path, status=status_code).inc()
request_duration.observe(process_time)
```

**Datadog:**
```python
from datadog import statsd

statsd.increment('api.requests', tags=[f'method:{method}', f'status:{status_code}'])
statsd.histogram('api.response_time', process_time)
```

**Grafana:**
- Use the Supabase postgres connection
- Query the `api_logs` table directly
- Create custom dashboards

## Support

For issues or feature requests:
- Check the monitoring system health: `GET /monitoring/health`
- Review server logs for errors
- Ensure database migrations have been applied

---

**Dashboard URL:** https://151.245.140.91/monitoring/dashboard

**Happy Monitoring! 🚀**

