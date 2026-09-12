-- ============================================================
-- Migration: Add status column to service_categories
-- Needed for Laboratory Activity 3 (deactivate category).
--
-- The original schema.sql (Laboratory Activity 2) did not include
-- this column. Run this once against an existing database that
-- already has service_categories created without it.
--
-- Usage:
--   psql -U postgres -d salon_management_system -f database/migrations/001_add_category_status.sql
-- ============================================================

ALTER TABLE service_categories
    ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive'));
