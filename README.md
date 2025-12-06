# UGC Campaign Platform + Finny AI Finance Assistant

This platform combines an **AI-powered finance assistant** with a **UGC campaign system** that connects content creators with local businesses.

## Platform Overview

### UGC Campaign System
- **Customers** scan QR codes at cafes to become affiliates, create promotional videos, and earn money based on video views.
- **Cafes** create campaigns with budgets and pay rates, moderate video submissions, and pay creators for approved content.

### Finny AI Assistant
- **Conversational AI Interface**: Natural language interaction with GPT-4 for financial management
- **Expense Tracking**: Automatically record and categorize expenses through conversation
- **Goal Management**: Set and track progress on savings goals
- **Debt Monitoring**: Track debts and payment schedules

## Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.12)
- **Database**: Supabase (PostgreSQL)
- **Authentication**: JWT with Phone + OTP
- **AI**: OpenAI GPT-4
- **Server**: Uvicorn

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **State Management**: TanStack Query
- **Routing**: React Router DOM

## Project Structure

```
fintech/
├── app/                    # Backend application
│   ├── api/               # API route handlers
│   │   ├── auth.py        # Authentication (register, login, OTP)
│   │   ├── cafe.py        # Cafe profile, campaigns, moderation
│   │   ├── customer.py    # Customer profile, wallet, submissions
│   │   ├── affiliates.py  # Affiliate link creation
│   │   ├── qr.py          # QR code lookup (public)
│   │   ├── admin.py       # Admin withdrawal management
│   │   ├── chat.py        # AI chat interface
│   │   ├── expenses.py    # Expense tracking
│   │   ├── goals.py       # Financial goals
│   │   └── debts.py       # Debt management
│   ├── core/              # Core business logic
│   │   ├── auth.py        # JWT & OTP utilities, role-based access
│   │   ├── config.py      # Environment configuration
│   │   ├── supabase_client.py
│   │   └── smart_orchestrator.py  # AI conversation pipeline
│   ├── models/
│   │   └── schemas.py     # Pydantic models
│   └── main.py            # FastAPI app initialization
├── frontend/              # React frontend
│   ├── src/
│   │   ├── components/    # Reusable components
│   │   ├── pages/         # Page components
│   │   │   ├── customer/  # Customer dashboard, affiliates, account
│   │   │   └── cafe/      # Cafe dashboard, campaigns, moderation
│   │   ├── services/      # API client
│   │   ├── contexts/      # React contexts (Auth)
│   │   └── styles/        # CSS files
│   ├── package.json
│   └── vite.config.ts
├── migrations/            # SQL migration files
│   └── 002_affiliate_system.sql  # Affiliate system tables
├── requirements.txt
└── .env
```

## Setup Instructions

### 1. Database Migration

Run the migration to create new tables:

```sql
-- Execute in Supabase SQL Editor or psql
\i migrations/002_affiliate_system.sql
```

This creates:
- `cafe_profiles` - Business profiles with QR codes
- `customer_profiles` - Customer wallet and social info
- `campaigns` - UGC campaigns with budget/pay rules
- `affiliate_links` - Customer-Cafe relationships
- `video_submissions` - Video content submissions
- `withdrawals` - Withdrawal requests
- `wallet_transactions` - Wallet audit trail
- Adds `role` column to `app_users`

### 2. Backend Setup

```bash
cd /root/fintech

# Create virtual environment (if not exists)
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Supabase and OpenAI credentials

# Run the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup

```bash
cd /root/fintech/frontend

# Install dependencies
npm install

# Configure environment (optional)
echo "VITE_API_URL=http://localhost:8000" > .env

# Run development server
npm run dev
```

### 4. Access the Application

- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Frontend**: http://localhost:3000

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register with role (CUSTOMER/CAFE) |
| POST | `/auth/signin/request-otp` | Request OTP |
| POST | `/auth/signin/verify-otp` | Verify OTP & get token |
| GET | `/auth/me` | Get current user with profile |

### QR & Affiliates
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/qr/{qrCodeId}` | Get cafe info from QR (public) |
| POST | `/affiliates/link` | Create affiliate link |
| GET | `/affiliates/my` | List my affiliated cafes |

### Customer
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/customer/profile` | Get profile |
| PATCH | `/customer/profile` | Update profile |
| GET | `/customer/wallet` | Get wallet balance |
| POST | `/customer/withdrawals` | Request withdrawal |
| GET | `/customer/affiliate/{cafeId}` | Get cafe detail with campaigns |
| POST | `/customer/affiliate/{cafeId}/videos` | Submit video |

### Cafe
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/cafe/profile` | Get cafe profile |
| PATCH | `/cafe/profile` | Update cafe profile |
| GET | `/cafe/campaigns` | List campaigns |
| POST | `/cafe/campaigns` | Create campaign |
| PATCH | `/cafe/campaigns/{id}` | Update campaign |
| GET | `/cafe/campaigns/{id}/submissions` | List submissions |
| POST | `/cafe/campaigns/{id}/moderate/{submissionId}/approve` | Approve with views |
| POST | `/cafe/campaigns/{id}/moderate/{submissionId}/eliminate` | Reject with reason |

### Admin
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/withdrawals` | List all withdrawals |
| POST | `/admin/withdrawals/{id}/status` | Update withdrawal status |

## User Flows

### Customer Flow
1. Register as CUSTOMER
2. Scan cafe QR code or enter code manually
3. Become affiliate of the cafe
4. View active campaigns and requirements
5. Create promotional video on TikTok/Instagram
6. Submit video URL for review
7. Get paid when video is approved
8. Request withdrawal when balance >= $20

### Cafe Flow
1. Register as CAFE with business name
2. Complete business profile
3. Create campaigns with budget and pay rates
4. Share QR code with customers
5. Review video submissions
6. Approve (enter view count) or eliminate (with reason)
7. Budget is automatically deducted on approval

## Environment Variables

```env
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key

# OpenAI (for AI features)
OPENAI_API_KEY=sk-your-key

# Application
APP_ENV=development
APP_PORT=8000
LOG_LEVEL=INFO

# JWT
JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
```

## Development Notes

- In development mode, OTP is always `111111`
- Minimum withdrawal amount is $20
- Video metrics fetching is a placeholder (integrate with TikTok/Instagram APIs)
- QR codes can be generated from the cafe's `qr_code_id`

## License

MIT
