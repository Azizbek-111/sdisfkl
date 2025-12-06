# 🔌 Backend Deployment Guide - For Backend Developers

## What URL Should I Give My Frontend Developer?

Your frontend developer needs a URL to connect to your backend API. Here are your options:

---

## Option 1: Same Computer (Testing Only) ❌ Won't Work for Teammate

```
URL: http://localhost:8000
```

**When to use:** Only when testing on YOUR computer
**Problem:** Your teammate can't access localhost - it only works on your machine

---

## Option 2: Local Network (LAN) - For Development ✅ RECOMMENDED

```
URL: http://YOUR_IP_ADDRESS:8000
Example: http://192.168.1.100:8000
```

**When to use:** When your teammate is on the same WiFi/network as you
**Pros:** Quick setup, free, good for development
**Cons:** Only works on same network

### How to Set This Up:

#### Step 1: Find Your IP Address

**On Linux/Mac:**
```bash
# Get your local IP address
ip addr show | grep "inet " | grep -v 127.0.0.1
# Or simpler:
hostname -I
```

**On Windows:**
```bash
ipconfig
# Look for "IPv4 Address" under your active network adapter
```

You'll get something like: `192.168.1.100` or `10.0.0.50`

#### Step 2: Run Backend on 0.0.0.0 (Accept External Connections)

```bash
cd /root/fintech
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Important:** `--host 0.0.0.0` makes it accessible from other computers on your network

#### Step 3: Test It Works

From your computer:
```bash
curl http://localhost:8000/docs
```

From your teammate's computer:
```bash
curl http://YOUR_IP_ADDRESS:8000/docs
# Example: curl http://192.168.1.100:8000/docs
```

#### Step 4: Give This URL to Your Teammate

```
API Base URL: http://YOUR_IP_ADDRESS:8000
Example: http://192.168.1.100:8000

API Documentation: http://192.168.1.100:8000/docs
```

#### Step 5: Check Firewall (If Connection Fails)

**Linux:**
```bash
# Allow port 8000
sudo ufw allow 8000
# Or disable firewall temporarily (not recommended for production)
sudo ufw disable
```

**Mac:**
- Go to System Preferences → Security & Privacy → Firewall
- Allow incoming connections on port 8000

**Windows:**
- Go to Windows Defender Firewall → Allow an app
- Add port 8000

---

## Option 3: Deployed on Server (Production) ✅ BEST for Production

```
URL: https://api.yourapp.com
Example: https://puldon-api.railway.app
```

**When to use:** Production, or when team is remote
**Pros:** Works anywhere with internet, professional, secure (HTTPS)
**Cons:** Costs money (small for basic hosting)

### Quick Deploy Options:

#### A) Railway (Recommended - Easiest)

1. **Install Railway CLI:**
```bash
npm install -g @railway/cli
# Or: curl -fsSL https://railway.app/install.sh | sh
```

2. **Login:**
```bash
railway login
```

3. **Deploy:**
```bash
cd /root/fintech
railway init
railway up
```

4. **Get URL:**
```bash
railway domain
# You'll get: https://your-app.railway.app
```

**Cost:** Free tier available, ~$5/month for production

#### B) Render

1. Go to https://render.com
2. Create new "Web Service"
3. Connect your GitHub repo (push your code first)
4. Set:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
5. Deploy!

**Cost:** Free tier available

#### C) DigitalOcean App Platform

1. Go to https://cloud.digitalocean.com/apps
2. Create App from GitHub repo
3. Configure Python app
4. Deploy

**Cost:** $5/month minimum

---

## Option 4: ngrok (Quick Testing - Remote Team) ✅ GOOD for Quick Tests

```
URL: https://random-string.ngrok.io
Example: https://abc123.ngrok.io
```

**When to use:** Quick demo to remote teammate, temporary testing
**Pros:** Super quick (2 minutes), free, works anywhere
**Cons:** URL changes each time (unless paid), temporary

### How to Set Up ngrok:

#### Step 1: Install ngrok
```bash
# Download and install from https://ngrok.com/download
# Or on Linux:
wget https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz
tar xvzf ngrok-v3-stable-linux-amd64.tgz
sudo mv ngrok /usr/local/bin/
```

#### Step 2: Sign up and get auth token
1. Go to https://dashboard.ngrok.com/signup
2. Get your auth token
3. Run: `ngrok authtoken YOUR_AUTH_TOKEN`

#### Step 3: Start ngrok tunnel
```bash
# In one terminal, run your backend:
cd /root/fintech
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# In another terminal, run ngrok:
ngrok http 8000
```

#### Step 4: Get the URL
You'll see output like:
```
Forwarding   https://abc123.ngrok.io -> http://localhost:8000
```

#### Step 5: Give URL to teammate
```
API Base URL: https://abc123.ngrok.io
API Docs: https://abc123.ngrok.io/docs
```

**Note:** This URL changes every time you restart ngrok (unless you pay for a static domain)

---

## 📋 Complete Setup Checklist for Your Teammate

Once you have your URL, send this to your frontend developer:

```markdown
# Puldon API Connection Details

## API Base URL
[Choose one based on your setup above]

Development (same network): http://192.168.1.100:8000
OR
Production: https://puldon-api.railway.app
OR
Testing (ngrok): https://abc123.ngrok.io

## Required Files
1. MOBILE_INTEGRATION_GUIDE.md - Complete API documentation
2. MOBILE_DEVELOPER_README.md - Quick start guide
3. Puldon_API.postman_collection.json - Postman collection for testing

## Quick Test
Try this in your browser or Postman:
{YOUR_URL}/docs

Example: http://192.168.1.100:8000/docs

You should see the interactive API documentation.

## Authentication Flow
1. POST /auth/signup - Create account
2. POST /auth/signin/request-otp - Request OTP
3. POST /auth/signin/verify-otp - Get access token
4. Use token in all requests: Authorization: Bearer {token}

## Support
If you have issues connecting, contact me!
```

---

## 🚀 Recommended Setup for Different Scenarios

### Scenario 1: Same Office/Same WiFi
**Use:** Local Network (Option 2)
**Steps:**
1. Get your IP: `hostname -I`
2. Run: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
3. Share: `http://YOUR_IP:8000`

### Scenario 2: Remote Team (Development)
**Use:** ngrok (Option 4)
**Steps:**
1. Install ngrok
2. Run backend on localhost
3. Run: `ngrok http 8000`
4. Share: `https://xxxxx.ngrok.io`

### Scenario 3: Production/Live App
**Use:** Railway/Render (Option 3)
**Steps:**
1. Push code to GitHub
2. Deploy to Railway/Render
3. Share: `https://your-app.railway.app`

---

## 🔧 Environment Variables for Deployment

When deploying to production, make sure to set these environment variables:

```bash
# Required
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
OPENAI_API_KEY=sk-your-key

# Security
JWT_SECRET=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Optional
LOG_LEVEL=INFO
```

---

## 🐛 Troubleshooting

### Frontend dev says: "Failed to fetch" or "CORS error"

**Solution:** CORS is already configured in your backend! Check `app/main.py` - it allows all origins in development.

If you need to restrict origins in production:
```python
# In app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-frontend-domain.com"],  # Change this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Frontend dev says: "Connection refused"

**Checklist:**
1. Is backend running? `curl http://localhost:8000/docs`
2. Did you use `--host 0.0.0.0`?
3. Is firewall blocking port 8000?
4. Are you on the same network? (for LAN option)

### Frontend dev says: "502 Bad Gateway" (deployed)

**Solution:**
1. Check your deployment logs
2. Verify environment variables are set
3. Check database connection (Supabase)

---

## 📱 What Your Frontend Dev Needs to Change

In their code, they need to update the API base URL:

**React Native:**
```typescript
// config.ts
export const API_BASE_URL = 'http://192.168.1.100:8000'; // Your URL here
```

**iOS (Swift):**
```swift
// Config.swift
let API_BASE_URL = "http://192.168.1.100:8000" // Your URL here
```

**Android (Kotlin):**
```kotlin
// Config.kt
const val API_BASE_URL = "http://192.168.1.100:8000" // Your URL here
```

**Note:** For local network testing on mobile apps:
- iOS Simulator: Use `http://localhost:8000` (runs on same Mac)
- Android Emulator: Use `http://10.0.2.2:8000` (special IP for host machine)
- Real Device: Use `http://YOUR_IP:8000` (must be on same WiFi)

---

## ✅ Quick Start Command (Copy-Paste Ready)

**For Local Network Development:**
```bash
cd /root/fintech
source venv/bin/activate

# Get your IP
MY_IP=$(hostname -I | awk '{print $1}')
echo "🌐 Share this URL with your frontend dev: http://$MY_IP:8000"

# Run backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**For ngrok (Remote Testing):**
```bash
# Terminal 1: Run backend
cd /root/fintech
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Run ngrok
ngrok http 8000
# Copy the https://xxxxx.ngrok.io URL and share it
```

---

## 📞 Next Steps

1. **Choose your option** (LAN, ngrok, or deployed)
2. **Get your URL**
3. **Test it** yourself first (open {URL}/docs in browser)
4. **Send to frontend dev:**
   - API URL
   - MOBILE_INTEGRATION_GUIDE.md
   - MOBILE_DEVELOPER_README.md
   - Puldon_API.postman_collection.json
5. **Ask them to test** the /docs endpoint first
6. **Walk through** one API call together (e.g., POST /auth/signup)

---

**Need help? Check if backend is running:**
```bash
curl http://localhost:8000/docs
# Should return HTML
```

**Good luck! 🚀**
