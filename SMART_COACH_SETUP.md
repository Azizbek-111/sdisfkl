# Smart Financial Coach - Setup & Architecture Guide

## Overview

The Smart Financial Coach is an intelligent, proactive chatbot built for Puldon that combines:
- **Active memory** (short-term conversation context)
- **Passive memory** (long-term vectorized facts)
- **Proactive suggestions** (anticipates user needs)
- **Clean, concise responses** (sharp communication)

## Architecture

### 11-Step Pipeline

Every chat message goes through this complete pipeline:

1. **Resolve thread** - Create new or use existing conversation thread
2. **Save user message** - Store in database
3. **Build active memory** - Gather recent context:
   - Thread summary (condensed conversation history)
   - Last 10-20 messages
   - Financial snapshot (goals, debts, spending)
4. **Retrieve passive memories** - Vector search for relevant long-term facts
5. **Build enriched prompt** - Combine context with system prompt
6. **LLM tool selection** - AI decides which tools to use
7. **LLM generates reply** - Creates concise, actionable response
8. **Save assistant reply** - Store in database
9. **Update thread summary** - Condense conversation for future context
10. **Extract new memories** - Identify long-term facts to remember
11. **Return response** - Send clean reply to user

### Components

```
app/
├── api/
│   └── chat.py                  # Chat endpoint (implements steps 1-2, 8, 11)
├── core/
│   ├── smart_orchestrator.py    # Main orchestrator (steps 3-10)
│   ├── memory_manager.py        # Memory retrieval & writing
│   ├── prompts.py               # System prompts (coach, memory writer, summarizer)
│   ├── tools.py                 # Tool definitions & implementations
│   └── supabase_client.py       # Database operations
└── models/
    └── schemas.py               # Request/response models
```

## Database Schema

### New Tables

#### `user_memories` - Long-term vectorized memory
```sql
CREATE TABLE user_memories (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    memory_text TEXT NOT NULL,
    embedding vector(1536),        -- OpenAI ada-002 embeddings
    memory_type TEXT,               -- general|preference|pattern|goal|habit
    importance NUMERIC,             -- 0.0-1.0 relevance score
    created_at TIMESTAMP,
    last_accessed_at TIMESTAMP,
    access_count INTEGER
);
```

#### `chat_threads` - Enhanced with summary
```sql
ALTER TABLE chat_threads ADD COLUMN summary TEXT;
ALTER TABLE chat_threads ADD COLUMN updated_at TIMESTAMP;
```

#### `user_financial_snapshots` - Quick context cache
```sql
CREATE TABLE user_financial_snapshots (
    user_id UUID PRIMARY KEY,
    total_debt NUMERIC,
    monthly_debt_obligations NUMERIC,
    total_savings NUMERIC,
    active_goals_count INTEGER,
    monthly_spending_avg NUMERIC,
    top_spending_categories JSONB,
    last_updated TIMESTAMP
);
```

### Vector Search Function

```sql
CREATE FUNCTION match_user_memories(
    query_embedding vector(1536),
    match_user_id UUID,
    match_count INT
)
RETURNS TABLE (...)
```

## Setup Instructions

### 1. Install Dependencies

```bash
cd /root/fintech
source venv/bin/activate
pip install -r requirements.txt
```

New dependencies:
- `anthropic>=0.40.0` - Claude AI SDK
- `pgvector>=0.3.0` - Vector database support

### 2. Set Up Database

Run the database migration in your Supabase SQL Editor:

```bash
cat setup_smart_chat_memory.sql
```

This creates:
- `user_memories` table with pgvector extension
- Thread summary columns
- Vector similarity search function
- Indexes for performance

### 3. Environment Variables

Ensure `.env` contains:

```bash
# Supabase
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_service_key

# OpenAI (for embeddings)
OPENAI_API_KEY=your_openai_key

# Anthropic Claude (for chat)
ANTHROPIC_API_KEY=your_claude_key

# App config
CLAUDE_MODEL=claude-3-5-sonnet-20241022
CLAUDE_MAX_TOKENS=1024
CLAUDE_TEMPERATURE=0.7
```

### 4. Run the Application

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## How It Works

### Active Memory (Short-term)

Built fresh for each message:

**Thread Summary:**
```
Topics: Budget planning, vacation savings
Actions: Created $5000 vacation goal, reviewed September spending
Concerns: Overspending on dining
Next: Set dining budget for October
```

**Financial Snapshot:**
```json
{
  "active_goals": 2,
  "total_savings": 1200.00,
  "total_debt": 1800.00,
  "monthly_spending": 2340.00,
  "top_categories": [
    ["dining", 450.00],
    ["groceries", 380.00],
    ["transportation", 220.00]
  ]
}
```

### Passive Memory (Long-term)

Stored permanently, retrieved via vector search:

**Example Memories:**
- "User is a college student with irregular freelance income"
- "User tends to overspend on food delivery"
- "User's long-term goal is saving for a MacBook Pro"
- "User prefers weekly spending summaries over daily"

**Retrieval Process:**
1. User sends: "I'm thinking about getting a new laptop"
2. System embeds query with OpenAI ada-002
3. Vector search finds: "User's long-term goal is saving for a MacBook Pro"
4. AI responds with context: "Great timing! You already have a MacBook savings goal..."

### Memory Extraction

After each conversation, the system extracts new memories:

**Conversation:**
```
User: "I'm a college student with irregular income from freelancing"
Assistant: "Got it. This affects budgeting. Want flexible goals?"
```

**Extracted Memories:**
```json
[
  {
    "memory_text": "User is a college student with irregular freelance income",
    "memory_type": "general",
    "importance": 0.8
  },
  {
    "memory_text": "User needs flexible budgeting due to variable income",
    "memory_type": "preference",
    "importance": 0.7
  }
]
```

### Proactive Behavior

The assistant suggests actions based on implied intent:

| User Statement | AI Response |
|---|---|
| "I have a debt of $2000" | "Should I add this to your debt tracking?" |
| "I want to buy a laptop" | "Should I create a savings goal for this?" |
| "I overspent this week" | "Want me to track overspending patterns?" |
| "I'm traveling next month" | "Should I set up a travel budget?" |

### Response Formatting

**Guidelines:**
- Keep under 150 words when possible
- Use bullet points for lists
- Short paragraphs (2-3 sentences max)
- No escaped characters (\\n, \\t)
- No unnecessary emojis
- Be direct and actionable

**Good Response:**
```
Recorded $50 for groceries.

You've spent $245 on groceries this month, 20% over your usual average.

Want me to:
- Set a grocery budget for next month?
- Track weekly grocery spending?
```

**Bad Response:**
```
Great! I've successfully recorded your $50.00 expense in the groceries category! 🛒✨

You know, looking at your spending patterns, I've noticed that you've been spending quite a bit on groceries lately - about $245 this month which is actually 20% higher than your typical monthly average of around $204.17 based on the last 3 months of data that I have analyzed.

Would you perhaps be interested in having me create a monthly budget specifically allocated for grocery shopping, or maybe you'd prefer if I tracked your weekly grocery expenditure so you can keep a closer eye on it? I'm here to help you manage your finances better! 💰📊
```

## Tool Definitions

Available tools for the AI:

- `get_spending_summary` - Get spending for a time period
- `add_expense` - Record new expense
- `get_goal_progress` - View savings goals
- `create_goal` - Create new savings goal
- `update_goal_progress` - Update goal amount
- `get_debt_summary` - View debts and payments
- `add_debt` - Record new debt

The AI automatically selects and executes tools based on conversation context.

## Testing

### Unit Testing

Test memory retrieval:
```python
from app.core.memory_manager import get_memory_manager

mm = get_memory_manager()
memories = await mm.retrieve_relevant_memories(
    user_id="test_user",
    query="spending habits",
    limit=5
)
```

Test summary updates:
```python
summary = await mm.update_thread_summary(
    thread_id="test_thread",
    new_messages=[...],
    current_summary="..."
)
```

### Integration Testing

Use Postman collection to test:
1. Send proactive test messages
2. Verify AI suggests actions
3. Check memory persistence across conversations
4. Confirm clean response formatting

See `POSTMAN_TESTING_GUIDE.md` for detailed test cases.

## Performance Considerations

**Vector Search:**
- Uses IVFFlat index for fast similarity search
- Embedding generation: ~100ms per query
- Search across 1000s of memories: <50ms

**Memory Updates:**
- Summary updates: Async, doesn't block response
- Memory extraction: Async, doesn't block response
- Total overhead: <200ms per message

**Caching:**
- Financial snapshots computed on-demand
- Can add Redis caching layer if needed

## Troubleshooting

### Issue: "pgvector extension not found"

**Solution:** Run in Supabase SQL Editor:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### Issue: "Embedding dimension mismatch"

**Cause:** Using different embedding model
**Solution:** Update vector dimension in schema to match model (e.g., 1536 for ada-002)

### Issue: "Memory retrieval returns empty"

**Debug:**
1. Check if memories exist: `SELECT * FROM user_memories WHERE user_id = 'xxx'`
2. Verify RPC function exists: `SELECT * FROM pg_proc WHERE proname = 'match_user_memories'`
3. Test embedding generation in code

### Issue: "Responses too long"

**Solution:** Adjust in `prompts.py`:
- Emphasize "under 100 words" in prompt
- Reduce CLAUDE_MAX_TOKENS in config
- Add post-processing to truncate

### Issue: "AI not proactive enough"

**Solution:**
- Review examples in `FINANCIAL_COACH_PROMPT`
- Add more proactive examples to prompt
- Increase temperature slightly (0.8 instead of 0.7)

## Future Enhancements

Potential improvements:

1. **Memory Pruning** - Remove low-importance memories automatically
2. **Semantic Deduplication** - Merge similar memories
3. **Context Compression** - Smarter summarization for long threads
4. **Multi-turn Planning** - AI plans multi-step financial advice
5. **Emotional Intelligence** - Detect financial stress and adapt tone
6. **Goal Recommendations** - Suggest goals based on spending patterns

## API Changes

### Chat Endpoint Behavior Change

**Before:**
- Simple request/response
- No memory
- Basic tool calling

**After:**
- Full 11-step pipeline
- Context-aware with memory
- Proactive suggestions
- Summary tracking

**Breaking Changes:** None - API contract unchanged
**New Fields:** None - response format identical

## Monitoring

Key metrics to track:

- Average response time (target: <2s)
- Memory retrieval accuracy (user feedback)
- Tool usage frequency
- Thread summary quality
- Memory database size growth

## Support

For issues or questions:
1. Check this documentation
2. Review `POSTMAN_TESTING_GUIDE.md`
3. Check application logs
4. Test with sample data

---

**Last Updated:** 2025-11-20
**Version:** 1.0.0
**Author:** Built with Claude Code
