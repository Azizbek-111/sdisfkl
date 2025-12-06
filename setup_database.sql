-- Finny Database Setup Script
-- Run this in your Supabase SQL Editor to create all required tables

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- Users Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- Expenses Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS expenses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    amount NUMERIC NOT NULL CHECK (amount > 0),
    category TEXT NOT NULL,
    note TEXT,
    timestamp TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- Goals Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS goals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    target_amount NUMERIC NOT NULL CHECK (target_amount > 0),
    current_amount NUMERIC DEFAULT 0 CHECK (current_amount >= 0),
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled')),
    deadline TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- Debts Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS debts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    creditor TEXT NOT NULL,
    total_amount NUMERIC NOT NULL CHECK (total_amount > 0),
    remaining_amount NUMERIC NOT NULL CHECK (remaining_amount >= 0),
    monthly_payment NUMERIC NOT NULL CHECK (monthly_payment > 0),
    due_date INTEGER NOT NULL CHECK (due_date BETWEEN 1 AND 31),
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- Chat Threads Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS chat_threads (
    id TEXT PRIMARY KEY,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- Chat Messages Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS chat_messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    thread_id TEXT REFERENCES chat_threads(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    tool_calls JSONB,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- ============================================================================
-- Indexes for Performance
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_expenses_user_id ON expenses(user_id);
CREATE INDEX IF NOT EXISTS idx_expenses_timestamp ON expenses(timestamp);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category);
CREATE INDEX IF NOT EXISTS idx_goals_user_id ON goals(user_id);
CREATE INDEX IF NOT EXISTS idx_goals_status ON goals(status);
CREATE INDEX IF NOT EXISTS idx_debts_user_id ON debts(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_threads_user_id ON chat_threads(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_thread_id ON chat_messages(thread_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_timestamp ON chat_messages(timestamp);

-- ============================================================================
-- Sample Data for Testing (Optional)
-- ============================================================================

-- Insert a test user
INSERT INTO users (id, email)
VALUES ('123e4567-e89b-12d3-a456-426614174000', 'test@finny.app')
ON CONFLICT (email) DO NOTHING;

-- Insert sample expenses
INSERT INTO expenses (user_id, amount, category, note, timestamp)
VALUES
    ('123e4567-e89b-12d3-a456-426614174000', 42.50, 'groceries', 'Weekly shopping', NOW() - INTERVAL '2 days'),
    ('123e4567-e89b-12d3-a456-426614174000', 15.00, 'dining', 'Lunch at cafe', NOW() - INTERVAL '1 day'),
    ('123e4567-e89b-12d3-a456-426614174000', 120.00, 'utilities', 'Electric bill', NOW() - INTERVAL '5 days')
ON CONFLICT DO NOTHING;

-- Insert sample goal
INSERT INTO goals (user_id, name, target_amount, current_amount, status)
VALUES
    ('123e4567-e89b-12d3-a456-426614174000', 'Emergency Fund', 5000.00, 1200.00, 'active')
ON CONFLICT DO NOTHING;

-- Insert sample debt
INSERT INTO debts (user_id, creditor, total_amount, remaining_amount, monthly_payment, due_date)
VALUES
    ('123e4567-e89b-12d3-a456-426614174000', 'Credit Card', 2500.00, 1800.00, 150.00, 15)
ON CONFLICT DO NOTHING;

-- ============================================================================
-- Row Level Security (RLS) Policies (Recommended for Production)
-- ============================================================================

-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE expenses ENABLE ROW LEVEL SECURITY;
ALTER TABLE goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE debts ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_threads ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;

-- Users can only see their own data
CREATE POLICY "Users can view own data" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can view own expenses" ON expenses
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users can view own goals" ON goals
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users can view own debts" ON debts
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users can view own threads" ON chat_threads
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users can view own messages" ON chat_messages
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM chat_threads
            WHERE chat_threads.id = chat_messages.thread_id
            AND chat_threads.user_id = auth.uid()
        )
    );

-- ============================================================================
-- Database Setup Complete
-- ============================================================================

-- Verify tables were created
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('users', 'expenses', 'goals', 'debts', 'chat_threads', 'chat_messages')
ORDER BY table_name;
