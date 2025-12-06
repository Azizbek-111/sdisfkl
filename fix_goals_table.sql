-- Fix goals table - Add all missing columns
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

-- Show all columns to verify
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_name = 'goals'
ORDER BY ordinal_position;
