-- Puldon Auth & Multi-User Migration Script
-- Run this AFTER setup_database.sql to add phone-based authentication
-- and convert to multi-user architecture

-- ============================================================================
-- Step 1: Create app_users table (our custom users table separate from Supabase Auth)
-- ============================================================================

CREATE TABLE IF NOT EXISTS app_users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone_number TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    gender TEXT,
    date_of_birth DATE,
    email TEXT,
    image_id TEXT,  -- Avatar/profile image identifier
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index on phone_number for fast lookups
CREATE INDEX IF NOT EXISTS idx_app_users_phone ON app_users(phone_number);

-- ============================================================================
-- Step 2: Create phone_otps table for OTP verification
-- ============================================================================

CREATE TABLE IF NOT EXISTS phone_otps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone_number TEXT NOT NULL,
    otp_code TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    used BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for OTP lookups
CREATE INDEX IF NOT EXISTS idx_phone_otps_phone ON phone_otps(phone_number);
CREATE INDEX IF NOT EXISTS idx_phone_otps_code ON phone_otps(otp_code);
CREATE INDEX IF NOT EXISTS idx_phone_otps_expires ON phone_otps(expires_at);

-- ============================================================================
-- Step 3: Create goal_contributions table for tracking contribution history
-- ============================================================================

CREATE TABLE IF NOT EXISTS goal_contributions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    goal_id UUID NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    amount NUMERIC NOT NULL CHECK (amount > 0),
    currency_type TEXT DEFAULT 'USD',
    contribution_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_goal_contributions_goal_id ON goal_contributions(goal_id);
CREATE INDEX IF NOT EXISTS idx_goal_contributions_date ON goal_contributions(contribution_date);

-- ============================================================================
-- Step 4: Add new columns to existing goals table
-- ============================================================================

-- Add fields required by the new API spec
DO $$
BEGIN
    -- Add icon column if it doesn't exist
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'goals' AND column_name = 'icon') THEN
        ALTER TABLE goals ADD COLUMN icon TEXT DEFAULT '🎯';
    END IF;

    -- Add description column if it doesn't exist
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'goals' AND column_name = 'description') THEN
        ALTER TABLE goals ADD COLUMN description TEXT;
    END IF;

    -- Add color column if it doesn't exist
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'goals' AND column_name = 'color') THEN
        ALTER TABLE goals ADD COLUMN color TEXT DEFAULT '#4CAF50';
    END IF;

    -- Add monthly_recurring_contribution column if it doesn't exist
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'goals' AND column_name = 'monthly_recurring_contribution') THEN
        ALTER TABLE goals ADD COLUMN monthly_recurring_contribution NUMERIC DEFAULT 0;
    END IF;
END $$;

-- ============================================================================
-- Step 5: Migrate existing users table data to app_users
-- ============================================================================

-- This assumes the old 'users' table exists with email-based users
-- We'll create placeholder records for existing users in app_users

DO $$
BEGIN
    -- Only proceed if the old users table exists and has data
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'users') THEN
        -- For each existing user in the old users table, create an app_user
        -- with a placeholder phone number (they'll need to update it)
        INSERT INTO app_users (id, phone_number, full_name, email, created_at)
        SELECT
            u.id,
            '+1000000' || substring(u.id::text from 1 for 4) as phone_number,  -- Placeholder
            COALESCE(u.email, 'Unknown User') as full_name,
            u.email,
            u.created_at
        FROM users u
        WHERE NOT EXISTS (
            SELECT 1 FROM app_users WHERE app_users.id = u.id
        )
        ON CONFLICT (phone_number) DO NOTHING;
    END IF;
END $$;

-- ============================================================================
-- Step 6: Ensure all finance tables have proper user_id references to app_users
-- ============================================================================

-- The existing tables (expenses, goals, debts, chat_threads) already have user_id
-- We just need to ensure they reference app_users properly

-- Note: If your existing data has user_ids that don't exist in app_users,
-- you may need to clean that up first or modify the migration accordingly

-- ============================================================================
-- Step 7: Row Level Security (RLS) for app_users and phone_otps
-- ============================================================================

-- Enable RLS
ALTER TABLE app_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE phone_otps ENABLE ROW LEVEL SECURITY;
ALTER TABLE goal_contributions ENABLE ROW LEVEL SECURITY;

-- Policy for app_users: users can only see/update their own profile
-- Note: In production with Supabase Auth integration, replace 'auth.uid()'
-- with your JWT user_id claim

CREATE POLICY "Users can view own profile" ON app_users
    FOR SELECT USING (true);  -- For now, allow all reads (you'll add auth logic later)

CREATE POLICY "Users can update own profile" ON app_users
    FOR UPDATE USING (true);  -- For now, allow all updates (you'll add auth logic later)

-- Policy for phone_otps: service role only (no direct user access needed)
CREATE POLICY "Service can manage OTPs" ON phone_otps
    FOR ALL USING (true);  -- Service role will bypass RLS anyway

-- Policy for goal_contributions
CREATE POLICY "Users can view own contributions" ON goal_contributions
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM goals
            WHERE goals.id = goal_contributions.goal_id
            -- Add your auth logic here when implementing JWT
        )
    );

-- ============================================================================
-- Step 8: Create helper function to clean up expired OTPs
-- ============================================================================

CREATE OR REPLACE FUNCTION cleanup_expired_otps()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM phone_otps
    WHERE expires_at < NOW() OR used = TRUE;

    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- You can call this function periodically via a cron job or manually:
-- SELECT cleanup_expired_otps();

-- ============================================================================
-- Step 9: Create view for goal summaries (includes calculated fields)
-- ============================================================================

CREATE OR REPLACE VIEW goal_summaries AS
SELECT
    g.id,
    g.user_id,
    g.name,
    g.icon,
    g.description,
    g.color,
    g.current_amount,
    g.target_amount,
    g.monthly_recurring_contribution,
    g.deadline,
    g.status,
    g.created_at,
    -- Calculate progress percentage
    CASE
        WHEN g.target_amount > 0 THEN
            ROUND((g.current_amount / g.target_amount * 100)::numeric, 2)
        ELSE 0
    END as progress_percentage,
    -- Calculate days left
    CASE
        WHEN g.deadline IS NOT NULL THEN
            EXTRACT(DAY FROM (g.deadline::date - CURRENT_DATE))::INTEGER
        ELSE NULL
    END as days_left,
    -- Get total contributions
    COALESCE(
        (SELECT SUM(amount) FROM goal_contributions WHERE goal_id = g.id),
        0
    ) as total_contributions
FROM goals g;

-- ============================================================================
-- Verification Query
-- ============================================================================

-- Run this to verify all tables were created successfully
SELECT
    table_name,
    (SELECT COUNT(*) FROM information_schema.columns
     WHERE table_name = t.table_name) as column_count
FROM information_schema.tables t
WHERE table_schema = 'public'
AND table_name IN (
    'app_users',
    'phone_otps',
    'goal_contributions',
    'expenses',
    'goals',
    'debts',
    'chat_threads',
    'chat_messages'
)
ORDER BY table_name;

-- ============================================================================
-- Migration Complete
-- ============================================================================

-- Summary of what was created:
-- 1. app_users table - Main user profiles with phone authentication
-- 2. phone_otps table - OTP codes for phone verification
-- 3. goal_contributions table - History of contributions to goals
-- 4. Enhanced goals table - Added icon, description, color, monthly_recurring_contribution
-- 5. RLS policies for security
-- 6. Helper functions and views
-- 7. Indexes for performance

-- Next steps:
-- 1. Update your backend to use JWT authentication
-- 2. Implement phone + OTP sign in flow
-- 3. Update all API endpoints to use current_user from JWT
