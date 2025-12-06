# 🚀 API Monitoring Dashboard - Quick Start

## ✅ What's Been Created

Your API now has a complete monitoring dashboard system with:

### 🎯 Features
- ✅ **Real-time monitoring** of all API calls
- ✅ **Performance metrics** (response times, request volumes)
- ✅ **Error tracking** with detailed logs
- ✅ **Beautiful web dashboard** with charts
- ✅ **User activity analytics**
- ✅ **Endpoint popularity analysis**
- ✅ **Historical data** with flexible time ranges

### 📁 Files Created

1. **`app/core/monitoring.py`** - Core monitoring logic and database operations
2. **`app/api/monitoring.py`** - API endpoints for dashboard and metrics
3. **`static/monitoring_dashboard.html`** - Beautiful web interface
4. **`migrations/create_api_logs_table.sql`** - Database schema
5. **`MONITORING_SETUP.md`** - Detailed setup and configuration guide

### 🔧 Integration Complete

- ✅ Middleware integrated in `app/main.py`
- ✅ Automatic logging of all API requests
- ✅ Static files mounted for dashboard
- ✅ Monitoring router registered

## 🏃 Quick Setup (2 Steps)

### Step 1: Create Database Table

Go to your **Supabase Dashboard**:
1. Visit https://supabase.com/dashboard
2. Select your project
3. Click **SQL Editor** in the sidebar
4. Click **New Query**
5. Copy and paste this SQL:

```sql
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

CREATE INDEX idx_api_logs_timestamp ON api_logs(timestamp DESC);
CREATE INDEX idx_api_logs_path ON api_logs(path);
CREATE INDEX idx_api_logs_status_code ON api_logs(status_code);
CREATE INDEX idx_api_logs_user_id ON api_logs(user_id);
CREATE INDEX idx_api_logs_method ON api_logs(method);
CREATE INDEX idx_api_logs_timestamp_status ON api_logs(timestamp DESC, status_code);
```

6. Click **Run** (or press Ctrl+Enter)
7. You should see "Success. No rows returned"

### Step 2: Access Dashboard

**That's it!** The monitoring is already integrated. Just open your browser to:

```
https://151.245.140.91/monitoring/dashboard
```

The dashboard will populate automatically as API calls are made.

## 🎨 Dashboard Preview

The dashboard shows:

**📊 Stats Cards:**
- Total Requests
- Average Response Time
- Error Rate
- Requests per Hour

**📈 Charts:**
- Requests by HTTP Method (GET, POST, etc.)
- Requests by Status Code (200, 404, 500, etc.)
- Timeline of requests over time
- Top 10 most popular endpoints
- 10 slowest endpoints

**🚨 Error Tracking:**
- Recent errors with full details
- Timestamp, method, path, status code
- Error messages
- User ID and IP address

**📋 Request Logs:**
- Last 50 API calls in real-time
- Method, path, status, response time
- User and IP tracking

**⚙️ Controls:**
- Time range selector (1 hour to 7 days)
- Path filter (e.g., filter by `/auth`)
- Manual refresh button
- Auto-refresh toggle (30s intervals)

## 🔗 API Endpoints

All monitoring endpoints are available:

### Dashboard UI
```
GET /monitoring/dashboard
```

### Metrics API
```
GET /monitoring/metrics?hours=24
```

### Logs API
```
GET /monitoring/logs?limit=100
```

### Real-time Stats
```
GET /monitoring/stats/realtime?minutes=5
```

### Health Check
```
GET /monitoring/health
```

## 🧪 Test It Out

1. **Make some API calls:**
```bash
# Sign up
curl -X POST https://151.245.140.91/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890", "full_name": "Test User"}'

# Request OTP
curl -X POST https://151.245.140.91/auth/signin/request-otp \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+1234567890"}'

# Get dashboard
curl https://151.245.140.91/dashboard
```

2. **Refresh your monitoring dashboard** to see the requests appear!

## 📖 Examples

### Get metrics for last 6 hours
```bash
curl -k "https://151.245.140.91/monitoring/metrics?hours=6"
```

### Get only authentication endpoint logs
```bash
curl -k "https://151.245.140.91/monitoring/logs?path_filter=/auth&limit=50"
```

### Get real-time stats
```bash
curl -k "https://151.245.140.91/monitoring/stats/realtime?minutes=10"
```

## 🔒 Production Security

**Important:** The dashboard is currently **publicly accessible**.

For production, add authentication:

```python
# In app/api/monitoring.py
from app.core.auth import get_current_user

@router.get("/dashboard", response_class=HTMLResponse)
async def monitoring_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    # Now requires JWT token
    ...
```

Or restrict by IP:
```python
# In app/main.py
@app.middleware("http")
async def restrict_monitoring(request: Request, call_next):
    if request.url.path.startswith("/monitoring"):
        allowed_ips = ["YOUR_OFFICE_IP"]
        if request.client.host not in allowed_ips:
            return JSONResponse(
                status_code=403,
                content={"error": "Access denied"}
            )
    return await call_next(request)
```

## 📊 Sample Queries

Query the database directly for custom analytics:

```sql
-- Most active endpoints
SELECT path, COUNT(*) as hits
FROM api_logs
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY path
ORDER BY hits DESC
LIMIT 10;

-- Average response time by endpoint
SELECT path, AVG(response_time_ms) as avg_ms
FROM api_logs
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY path
ORDER BY avg_ms DESC;

-- Error rate by hour
SELECT 
  DATE_TRUNC('hour', timestamp) as hour,
  COUNT(*) as total,
  COUNT(*) FILTER (WHERE status_code >= 400) as errors,
  ROUND(100.0 * COUNT(*) FILTER (WHERE status_code >= 400) / COUNT(*), 2) as error_rate_pct
FROM api_logs
WHERE timestamp > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour;
```

## 🎯 Next Steps

1. ✅ **Set up the database table** (Step 1 above)
2. ✅ **Access the dashboard** to see it in action
3. 📚 Read `MONITORING_SETUP.md` for advanced configuration
4. 🔒 Add authentication for production use
5. 📈 Set up data retention policy for old logs
6. 🔔 Configure alerts for high error rates (optional)

## 💡 Tips

- **Auto-refresh** is great for live monitoring during deployments
- Use **path filters** to focus on specific API sections
- The **7-day view** helps identify weekly patterns
- Check **slowest endpoints** to find optimization opportunities
- **Recent errors** table is perfect for debugging issues

## 🆘 Troubleshooting

### Dashboard shows "Loading..." forever
- Check browser console for errors
- Verify the `api_logs` table exists in Supabase
- Make sure the server is running

### No data in dashboard
- Make a few API calls to populate it
- Check that the table was created correctly
- Verify monitoring middleware is running (check server logs)

### Charts not rendering
- Ensure Chart.js CDN is accessible
- Check browser console for JavaScript errors
- Try hard refresh (Ctrl+Shift+R)

## 📞 Support

For detailed documentation, see:
- **MONITORING_SETUP.md** - Complete setup guide
- **API_DOCUMENTATION.md** - Full API reference

Dashboard URL: **https://151.245.140.91/monitoring/dashboard**

---

**Created:** January 2025  
**Status:** ✅ Ready to use (just create the database table!)

🎉 **Happy Monitoring!**

