# Finny Backend - Quick Start Guide

Get Finny up and running in 5 minutes!

## Prerequisites

- Python 3.11+
- Supabase account (free tier works)
- OpenAI API key

## Setup Steps

### 1. Install Dependencies

```bash
cd /root/fintech
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Supabase

1. Go to https://supabase.com and create a new project
2. Wait for the project to be ready (~2 minutes)
3. Go to Project Settings > API
4. Copy your project URL and anon key
5. Go to SQL Editor and run `setup_database.sql`

### 3. Get OpenAI API Key

1. Go to https://platform.openai.com
2. Create an API key
3. Copy the key

### 4. Set Environment Variables

```bash
cp .env.example .env
nano .env  # or use your favorite editor
```

Fill in:
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
OPENAI_API_KEY=sk-your-openai-key
```

### 5. Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

Visit http://localhost:8000/docs to see the API documentation!

## Test It Out

### Create a test user in Supabase

```sql
INSERT INTO users (id, email)
VALUES ('test-123', 'test@example.com');
```

### Try the chat endpoint

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-123",
    "message": "I just spent $42 on groceries"
  }'
```

You should get a response like:
```json
{
  "reply": "Got it! I've recorded $42.00 for groceries.",
  "thread_id": "thread_abc123",
  "tool_calls": ["add_expense"]
}
```

### Check the expense was saved

```bash
curl "http://localhost:8000/expenses?user_id=test-123"
```

## What's Next?

- Read the full README.md for detailed documentation
- Check out /docs for interactive API documentation
- Build a React Native frontend to connect to this backend
- Set up proper authentication
- Configure RLS policies in Supabase

## Common Commands

```bash
# Activate virtual environment
source venv/bin/activate

# Run server
uvicorn app.main:app --reload --port 8000

# Run with debug logging
LOG_LEVEL=DEBUG uvicorn app.main:app --reload

# Deactivate virtual environment
deactivate
```

## Troubleshooting

**Can't connect to Supabase:**
- Check your SUPABASE_URL and SUPABASE_KEY in .env
- Verify your Supabase project is running

**OpenAI API errors:**
- Verify your OPENAI_API_KEY
- Check you have API credits

**Port already in use:**
```bash
# Use a different port
uvicorn app.main:app --reload --port 8001
```

Happy building! 🚀
