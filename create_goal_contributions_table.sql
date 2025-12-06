-- Create goal_contributions table
-- This table tracks contribution history for financial goals
-- Run this in your Supabase SQL Editor

CREATE TABLE IF NOT EXISTS goal_contributions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    goal_id UUID NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    amount NUMERIC NOT NULL CHECK (amount > 0),
    currency_type TEXT DEFAULT 'USD',
    contribution_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_goal_contributions_goal_id ON goal_contributions(goal_id);
CREATE INDEX IF NOT EXISTS idx_goal_contributions_date ON goal_contributions(contribution_date);

-- Enable Row Level Security
ALTER TABLE goal_contributions ENABLE ROW LEVEL SECURITY;

-- Allow users to view contributions for their own goals
CREATE POLICY "Users can view own contributions" ON goal_contributions
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM goals
            WHERE goals.id = goal_contributions.goal_id
            AND goals.user_id = auth.uid()
        )
    );

-- Allow users to insert contributions for their own goals
CREATE POLICY "Users can insert own contributions" ON goal_contributions
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM goals
            WHERE goals.id = goal_contributions.goal_id
            AND goals.user_id = auth.uid()
        )
    );

-- Verify the table was created
SELECT
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE table_name = 'goal_contributions'
ORDER BY ordinal_position;
