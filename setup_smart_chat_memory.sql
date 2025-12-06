-- ============================================================================
-- Smart Financial Coach - Memory System Setup
-- Adds pgvector support, thread summaries, and vector-based user memories
-- ============================================================================

-- Enable pgvector extension for vector similarity search
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================================================
-- Update chat_threads table to include summary
-- ============================================================================

-- Add summary column to chat_threads if it doesn't exist
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'chat_threads' AND column_name = 'summary'
    ) THEN
        ALTER TABLE chat_threads ADD COLUMN summary TEXT;
    END IF;
END $$;

-- Add updated_at column to chat_threads if it doesn't exist
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'chat_threads' AND column_name = 'updated_at'
    ) THEN
        ALTER TABLE chat_threads ADD COLUMN updated_at TIMESTAMP DEFAULT NOW();
    END IF;
END $$;

-- ============================================================================
-- User Memories Table (Vector-based long-term memory)
-- ============================================================================

CREATE TABLE IF NOT EXISTS user_memories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    memory_text TEXT NOT NULL,
    embedding vector(1536),  -- OpenAI ada-002 embedding dimension
    memory_type TEXT DEFAULT 'general' CHECK (memory_type IN ('general', 'preference', 'pattern', 'goal', 'habit')),
    importance NUMERIC DEFAULT 0.5 CHECK (importance >= 0 AND importance <= 1),
    created_at TIMESTAMP DEFAULT NOW(),
    last_accessed_at TIMESTAMP DEFAULT NOW(),
    access_count INTEGER DEFAULT 0
);

-- Create index for vector similarity search
CREATE INDEX IF NOT EXISTS idx_user_memories_embedding ON user_memories
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_user_memories_user_id ON user_memories(user_id);
CREATE INDEX IF NOT EXISTS idx_user_memories_type ON user_memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_user_memories_importance ON user_memories(importance DESC);
CREATE INDEX IF NOT EXISTS idx_user_memories_created_at ON user_memories(created_at DESC);

-- ============================================================================
-- User Financial Snapshot (for context building)
-- ============================================================================

CREATE TABLE IF NOT EXISTS user_financial_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE UNIQUE,
    total_debt NUMERIC DEFAULT 0,
    monthly_debt_obligations NUMERIC DEFAULT 0,
    total_savings NUMERIC DEFAULT 0,
    active_goals_count INTEGER DEFAULT 0,
    monthly_spending_avg NUMERIC DEFAULT 0,
    top_spending_categories JSONB DEFAULT '[]'::jsonb,
    last_updated TIMESTAMP DEFAULT NOW()
);

-- Create index for user_id lookups
CREATE INDEX IF NOT EXISTS idx_financial_snapshots_user_id ON user_financial_snapshots(user_id);

-- ============================================================================
-- Row Level Security (RLS) Policies
-- ============================================================================

-- Enable RLS on new tables
ALTER TABLE user_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_financial_snapshots ENABLE ROW LEVEL SECURITY;

-- Users can only see their own memories
CREATE POLICY "Users can view own memories" ON user_memories
    FOR ALL USING (auth.uid() = user_id);

-- Users can only see their own snapshots
CREATE POLICY "Users can view own snapshots" ON user_financial_snapshots
    FOR ALL USING (auth.uid() = user_id);

-- ============================================================================
-- Helper Functions
-- ============================================================================

-- Function to update thread summary timestamp
CREATE OR REPLACE FUNCTION update_thread_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE chat_threads
    SET updated_at = NOW()
    WHERE id = NEW.thread_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-update thread timestamp when messages are added
DROP TRIGGER IF EXISTS trigger_update_thread_timestamp ON chat_messages;
CREATE TRIGGER trigger_update_thread_timestamp
    AFTER INSERT ON chat_messages
    FOR EACH ROW
    EXECUTE FUNCTION update_thread_timestamp();

-- Function to update memory access tracking
CREATE OR REPLACE FUNCTION update_memory_access()
RETURNS TRIGGER AS $$
BEGIN
    NEW.last_accessed_at = NOW();
    NEW.access_count = OLD.access_count + 1;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- Vector Search Function
-- ============================================================================

-- Function to match user memories by vector similarity
CREATE OR REPLACE FUNCTION match_user_memories(
    query_embedding vector(1536),
    match_user_id UUID,
    match_count INT DEFAULT 5
)
RETURNS TABLE (
    id UUID,
    user_id UUID,
    memory_text TEXT,
    memory_type TEXT,
    importance NUMERIC,
    similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        user_memories.id,
        user_memories.user_id,
        user_memories.memory_text,
        user_memories.memory_type,
        user_memories.importance,
        1 - (user_memories.embedding <=> query_embedding) AS similarity
    FROM user_memories
    WHERE user_memories.user_id = match_user_id
    ORDER BY user_memories.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- ============================================================================
-- Verification
-- ============================================================================

-- Verify new tables and columns
SELECT
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE table_name IN ('user_memories', 'user_financial_snapshots', 'chat_threads')
    AND table_schema = 'public'
ORDER BY table_name, ordinal_position;

-- Verify pgvector extension
SELECT * FROM pg_extension WHERE extname = 'vector';
