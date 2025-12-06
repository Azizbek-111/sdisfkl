-- Migration: Affiliate System for UGC Campaign Platform
-- This migration adds tables for: roles, cafes, campaigns, affiliate links, video submissions, wallets, and withdrawals

-- ============================================================================
-- 1. Add role to app_users table
-- ============================================================================

ALTER TABLE app_users ADD COLUMN IF NOT EXISTS role VARCHAR(20) DEFAULT 'CUSTOMER' CHECK (role IN ('CUSTOMER', 'CAFE', 'ADMIN'));
CREATE INDEX IF NOT EXISTS idx_app_users_role ON app_users(role);

-- ============================================================================
-- 2. Cafe Profiles Table
-- ============================================================================

CREATE TABLE IF NOT EXISTS cafe_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES app_users(id) ON DELETE CASCADE,
    business_name VARCHAR(200) NOT NULL,
    description TEXT,
    address TEXT,
    city VARCHAR(100),
    country VARCHAR(100),
    logo_url TEXT,
    cover_image_url TEXT,
    website_url TEXT,
    instagram_handle VARCHAR(100),
    tiktok_handle VARCHAR(100),
    qr_code_id VARCHAR(50) UNIQUE NOT NULL,  -- Unique QR code identifier for this cafe
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cafe_profiles_user_id ON cafe_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_cafe_profiles_qr_code_id ON cafe_profiles(qr_code_id);
CREATE INDEX IF NOT EXISTS idx_cafe_profiles_is_active ON cafe_profiles(is_active);

-- ============================================================================
-- 3. Customer Profiles Table (extends app_users for customer-specific data)
-- ============================================================================

CREATE TABLE IF NOT EXISTS customer_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL UNIQUE REFERENCES app_users(id) ON DELETE CASCADE,
    wallet_balance NUMERIC(12, 2) DEFAULT 0.00,
    total_earned NUMERIC(12, 2) DEFAULT 0.00,
    total_withdrawn NUMERIC(12, 2) DEFAULT 0.00,
    bio TEXT,
    instagram_handle VARCHAR(100),
    tiktok_handle VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_customer_profiles_user_id ON customer_profiles(user_id);

-- ============================================================================
-- 4. Campaigns Table
-- ============================================================================

CREATE TABLE IF NOT EXISTS campaigns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cafe_id UUID NOT NULL REFERENCES cafe_profiles(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    instructions TEXT,  -- Instructions for content creators
    hashtags TEXT[],  -- Required hashtags for submissions
    platforms TEXT[] DEFAULT ARRAY['tiktok', 'instagram'],  -- Allowed platforms
    views_per_unit INTEGER NOT NULL DEFAULT 1000,  -- Views needed per payout unit
    pay_per_unit NUMERIC(10, 2) NOT NULL,  -- Amount paid per unit of views
    total_budget NUMERIC(12, 2) NOT NULL,
    remaining_budget NUMERIC(12, 2) NOT NULL,
    min_followers INTEGER DEFAULT 0,  -- Minimum follower requirement
    status VARCHAR(20) DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'PAUSED', 'COMPLETED', 'CANCELLED')),
    qr_code_id VARCHAR(50) UNIQUE NOT NULL,  -- Unique QR code for this campaign
    start_date TIMESTAMPTZ DEFAULT NOW(),
    end_date TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_campaigns_cafe_id ON campaigns(cafe_id);
CREATE INDEX IF NOT EXISTS idx_campaigns_status ON campaigns(status);
CREATE INDEX IF NOT EXISTS idx_campaigns_created_at ON campaigns(created_at DESC);

-- ============================================================================
-- 5. Affiliate Links Table (Customer <-> Cafe relationship)
-- ============================================================================

CREATE TABLE IF NOT EXISTS affiliate_links (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customer_profiles(id) ON DELETE CASCADE,
    cafe_id UUID NOT NULL REFERENCES cafe_profiles(id) ON DELETE CASCADE,
    linked_via_qr BOOLEAN DEFAULT true,  -- Whether linked via QR scan
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(customer_id, cafe_id)  -- One link per customer-cafe pair
);

CREATE INDEX IF NOT EXISTS idx_affiliate_links_customer_id ON affiliate_links(customer_id);
CREATE INDEX IF NOT EXISTS idx_affiliate_links_cafe_id ON affiliate_links(cafe_id);

-- ============================================================================
-- 6. Video Submissions Table
-- ============================================================================

CREATE TABLE IF NOT EXISTS video_submissions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customer_profiles(id) ON DELETE CASCADE,
    campaign_id UUID NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
    cafe_id UUID NOT NULL REFERENCES cafe_profiles(id) ON DELETE CASCADE,
    post_url TEXT NOT NULL,  -- URL to the video post
    platform VARCHAR(20) NOT NULL CHECK (platform IN ('tiktok', 'instagram', 'youtube')),
    views_count INTEGER DEFAULT 0,
    likes_count INTEGER DEFAULT 0,
    comments_count INTEGER DEFAULT 0,
    payout_amount NUMERIC(10, 2) DEFAULT 0.00,
    status VARCHAR(20) DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'ELIMINATED', 'PAID')),
    elimination_reason TEXT,  -- Reason if eliminated
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    reviewed_at TIMESTAMPTZ,
    reviewed_by UUID REFERENCES app_users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_video_submissions_customer_id ON video_submissions(customer_id);
CREATE INDEX IF NOT EXISTS idx_video_submissions_campaign_id ON video_submissions(campaign_id);
CREATE INDEX IF NOT EXISTS idx_video_submissions_cafe_id ON video_submissions(cafe_id);
CREATE INDEX IF NOT EXISTS idx_video_submissions_status ON video_submissions(status);
CREATE INDEX IF NOT EXISTS idx_video_submissions_submitted_at ON video_submissions(submitted_at DESC);

-- ============================================================================
-- 7. Withdrawals Table
-- ============================================================================

CREATE TABLE IF NOT EXISTS withdrawals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customer_profiles(id) ON DELETE CASCADE,
    amount NUMERIC(10, 2) NOT NULL,
    method VARCHAR(50) NOT NULL CHECK (method IN ('bank_transfer', 'paypal', 'mobile_money', 'crypto')),
    account_details JSONB,  -- Flexible storage for different payment methods
    status VARCHAR(20) DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'REJECTED')),
    rejection_reason TEXT,
    processed_at TIMESTAMPTZ,
    processed_by UUID REFERENCES app_users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_withdrawals_customer_id ON withdrawals(customer_id);
CREATE INDEX IF NOT EXISTS idx_withdrawals_status ON withdrawals(status);
CREATE INDEX IF NOT EXISTS idx_withdrawals_created_at ON withdrawals(created_at DESC);

-- ============================================================================
-- 8. Wallet Transactions Table (for audit trail)
-- ============================================================================

CREATE TABLE IF NOT EXISTS wallet_transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customer_profiles(id) ON DELETE CASCADE,
    type VARCHAR(20) NOT NULL CHECK (type IN ('EARNING', 'WITHDRAWAL', 'REFUND', 'ADJUSTMENT')),
    amount NUMERIC(10, 2) NOT NULL,  -- Positive for credits, negative for debits
    balance_after NUMERIC(12, 2) NOT NULL,
    reference_type VARCHAR(50),  -- 'video_submission', 'withdrawal', etc.
    reference_id UUID,  -- ID of related record
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_wallet_transactions_customer_id ON wallet_transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_wallet_transactions_type ON wallet_transactions(type);
CREATE INDEX IF NOT EXISTS idx_wallet_transactions_created_at ON wallet_transactions(created_at DESC);

-- ============================================================================
-- 9. Comments on tables
-- ============================================================================

COMMENT ON TABLE cafe_profiles IS 'Business profiles for cafes/venues running UGC campaigns';
COMMENT ON TABLE customer_profiles IS 'Extended profiles for customers with wallet information';
COMMENT ON TABLE campaigns IS 'UGC campaigns created by cafes with budget and payout rules';
COMMENT ON TABLE affiliate_links IS 'Links between customers and cafes (established via QR scan)';
COMMENT ON TABLE video_submissions IS 'Video content submissions from customers for campaigns';
COMMENT ON TABLE withdrawals IS 'Withdrawal requests from customer wallets';
COMMENT ON TABLE wallet_transactions IS 'Audit trail of all wallet balance changes';

COMMENT ON COLUMN campaigns.views_per_unit IS 'Number of views required to earn one payout unit';
COMMENT ON COLUMN campaigns.pay_per_unit IS 'Amount paid for each unit of views achieved';
COMMENT ON COLUMN video_submissions.payout_amount IS 'Calculated payout based on views and campaign rates';
