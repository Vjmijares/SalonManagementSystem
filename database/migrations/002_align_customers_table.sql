-- Laboratory Activity 6 - Develop Customer Registration
-- Safe/idempotent: creates the table if it's missing, or adds any
-- missing columns if the customers table already exists from LA2.

CREATE TABLE IF NOT EXISTS customers (
    customer_id     SERIAL PRIMARY KEY,
    first_name      VARCHAR(50) NOT NULL,
    last_name       VARCHAR(50) NOT NULL,
    contact_number  VARCHAR(20) NOT NULL,
    email           VARCHAR(100),
    address         VARCHAR(255),
    date_registered TIMESTAMP NOT NULL DEFAULT NOW(),
    status          VARCHAR(10) NOT NULL DEFAULT 'active'
);

ALTER TABLE customers ADD COLUMN IF NOT EXISTS first_name      VARCHAR(50);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS last_name       VARCHAR(50);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS contact_number  VARCHAR(20);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS email           VARCHAR(100);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS address         VARCHAR(255);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS date_registered TIMESTAMP NOT NULL DEFAULT NOW();
ALTER TABLE customers ADD COLUMN IF NOT EXISTS status          VARCHAR(10) NOT NULL DEFAULT 'active';
