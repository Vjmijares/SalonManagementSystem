-- Run this once, before schema.sql, to create the database itself.
-- (You already did this in Laboratory Activity 1 — this file is kept
-- for reference / for setting up on a new machine.)
--
-- Usage:
--   psql -U postgres -f database/create_db.sql

CREATE DATABASE salon_management_system
    WITH ENCODING 'UTF8';
