-- ============================================================
-- Laboratory Activity 32 - Integrate Appointment and Service Transactions
-- Workflow: Appointment -> Confirmed -> In Service -> Completed
--
-- 1. Allows the new appointment status 'in_service'.
-- 2. Brings existing appointments in line with their service transactions.
-- Safe to run more than once.
-- ============================================================

-- 1. Replace the old status rule (pending/confirmed/completed/cancelled/no_show)
DO $$
DECLARE
    c RECORD;
BEGIN
    FOR c IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'appointments'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) ILIKE '%status%'
    LOOP
        EXECUTE format('ALTER TABLE appointments DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;

ALTER TABLE appointments
    ADD CONSTRAINT appointments_status_check
    CHECK (status IN ('pending', 'confirmed', 'in_service', 'completed', 'cancelled', 'no_show'));

-- 2a. A service has started but not every service is finished -> in_service
UPDATE appointments a
SET status = 'in_service'
WHERE a.status IN ('pending', 'confirmed')
  AND EXISTS (SELECT 1 FROM service_transactions t
              WHERE t.appointment_id = a.appointment_id);

-- 2b. Every booked service has a completed transaction -> completed
UPDATE appointments a
SET status = 'completed'
WHERE a.status IN ('pending', 'confirmed', 'in_service')
  AND EXISTS (SELECT 1 FROM appointment_services s WHERE s.appointment_id = a.appointment_id)
  AND NOT EXISTS (
        SELECT 1 FROM appointment_services s
        WHERE s.appointment_id = a.appointment_id
          AND NOT EXISTS (SELECT 1 FROM service_transactions t
                          WHERE t.appointment_id = s.appointment_id
                            AND t.service_id = s.service_id
                            AND t.status = 'completed'));

-- Proof: how many appointments are in each status now
SELECT status, COUNT(*) AS appointments
FROM appointments
GROUP BY status
ORDER BY status;
