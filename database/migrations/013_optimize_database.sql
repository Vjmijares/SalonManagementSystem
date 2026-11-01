-- ============================================================
-- Laboratory Activity 43 - Prepare the System for Deployment
-- Optimize database: indexes for the searches, joins and reports
-- the system runs most. Safe to run more than once.
-- ============================================================
CREATE INDEX IF NOT EXISTS ix_appointments_date_time    ON appointments (appointment_date, appointment_time);
CREATE INDEX IF NOT EXISTS ix_appointments_staff_date   ON appointments (staff_id, appointment_date);
CREATE INDEX IF NOT EXISTS ix_appointments_customer     ON appointments (customer_id);
CREATE INDEX IF NOT EXISTS ix_appointments_status       ON appointments (status);
CREATE INDEX IF NOT EXISTS ix_appt_services_appointment ON appointment_services (appointment_id);
CREATE INDEX IF NOT EXISTS ix_appt_services_service     ON appointment_services (service_id);
CREATE INDEX IF NOT EXISTS ix_transactions_appointment  ON service_transactions (appointment_id);
CREATE INDEX IF NOT EXISTS ix_transactions_staff        ON service_transactions (staff_id, status);
CREATE INDEX IF NOT EXISTS ix_payments_appointment      ON payments (appointment_id);
CREATE INDEX IF NOT EXISTS ix_payments_status_date      ON payments (payment_status, payment_date);
CREATE INDEX IF NOT EXISTS ix_history_customer          ON customer_service_history (customer_id, service_date);
CREATE INDEX IF NOT EXISTS ix_schedules_staff_day       ON staff_schedules (staff_id, day_of_week);
CREATE INDEX IF NOT EXISTS ix_customers_last_first      ON customers (last_name, first_name);
CREATE INDEX IF NOT EXISTS ix_customers_contact         ON customers (contact_number);
CREATE INDEX IF NOT EXISTS ix_services_category         ON services (category_id);

-- Refresh the planner's statistics so it uses the new indexes
ANALYZE;

-- Proof: the indexes now in place
SELECT tablename, indexname
FROM pg_indexes
WHERE schemaname = 'public' AND indexname LIKE 'ix_%'
ORDER BY tablename, indexname;
