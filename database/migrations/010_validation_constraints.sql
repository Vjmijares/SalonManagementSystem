-- ============================================================
-- Laboratory Activity 35 - Implement System-Wide Validation
-- Database-level safety nets, so bad data is refused even if a
-- form check is ever skipped. Each rule is added only when the
-- existing data already passes it (otherwise you get a NOTICE
-- telling you what to fix first). Safe to run more than once.
-- ============================================================

-- Invalid service prices: must be more than 0
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM services WHERE price <= 0) THEN
        RAISE NOTICE 'Skipped services price check: some services have a price of 0 or less.';
    ELSIF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'services_price_positive') THEN
        ALTER TABLE services ADD CONSTRAINT services_price_positive CHECK (price > 0);
    END IF;
END $$;

-- Invalid durations: at least 1 minute
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM services WHERE duration_minutes <= 0) THEN
        RAISE NOTICE 'Skipped duration check: some services have a duration of 0 or less.';
    ELSIF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'services_duration_positive') THEN
        ALTER TABLE services ADD CONSTRAINT services_duration_positive CHECK (duration_minutes > 0);
    END IF;
END $$;

-- Duplicate transactions: one service transaction per service per appointment
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM service_transactions GROUP BY appointment_id, service_id HAVING COUNT(*) > 1) THEN
        RAISE NOTICE 'Skipped unique service transaction rule: duplicates exist.';
    ELSE
        CREATE UNIQUE INDEX IF NOT EXISTS ux_service_transactions_appt_service
            ON service_transactions (appointment_id, service_id);
    END IF;
END $$;

-- Duplicate transactions: an appointment can be PAID only once
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM payments WHERE payment_status = 'paid' GROUP BY appointment_id HAVING COUNT(*) > 1) THEN
        RAISE NOTICE 'Skipped one-paid-payment rule: an appointment has two paid payments.';
    ELSE
        CREATE UNIQUE INDEX IF NOT EXISTS ux_payments_one_paid
            ON payments (appointment_id) WHERE payment_status = 'paid';
    END IF;
END $$;

-- Duplicate bookings: the same customer at the same date and time (not cancelled)
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM appointments WHERE status NOT IN ('cancelled', 'no_show')
               GROUP BY customer_id, appointment_date, appointment_time HAVING COUNT(*) > 1) THEN
        RAISE NOTICE 'Skipped duplicate booking rule: a customer has two bookings at the same time.';
    ELSE
        CREATE UNIQUE INDEX IF NOT EXISTS ux_appointments_customer_slot
            ON appointments (customer_id, appointment_date, appointment_time)
            WHERE status NOT IN ('cancelled', 'no_show');
    END IF;
END $$;

-- Proof: the rules now in place
SELECT 'constraint' AS kind, conname AS name FROM pg_constraint
WHERE conname IN ('services_price_positive', 'services_duration_positive')
UNION ALL
SELECT 'unique index', indexname FROM pg_indexes
WHERE indexname IN ('ux_service_transactions_appt_service', 'ux_payments_one_paid', 'ux_appointments_customer_slot')
ORDER BY 1, 2;
