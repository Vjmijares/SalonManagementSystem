-- ============================================================
-- Laboratory Activity 33 - Integrate Service and Payment
-- Workflow: Completed Service -> Calculate Bill -> Payment -> Receipt
--
-- From Lab 33 the bill is built from COMPLETED service transactions.
-- Appointments that were marked completed before Service Processing
-- existed (Lab 14) have no transaction rows, so their bill would be empty.
-- This adds the missing "completed" rows for those old appointments only.
-- Safe to run more than once (it never adds a row that already exists).
-- ============================================================

INSERT INTO service_transactions (appointment_id, staff_id, service_id, status, started_at, completed_at)
SELECT a.appointment_id, a.staff_id, s.service_id, 'completed',
       a.appointment_date + a.appointment_time,
       a.appointment_date + a.appointment_time
FROM appointments a
JOIN appointment_services s ON s.appointment_id = a.appointment_id
WHERE a.status = 'completed'
  AND NOT EXISTS (SELECT 1 FROM service_transactions t
                  WHERE t.appointment_id = a.appointment_id
                    AND t.service_id = s.service_id);

-- A service that was started but never closed on a completed appointment
UPDATE service_transactions t
SET status = 'completed',
    completed_at = COALESCE(t.completed_at, t.started_at)
FROM appointments a
WHERE a.appointment_id = t.appointment_id
  AND a.status = 'completed'
  AND t.status <> 'completed';

-- Proof: every completed appointment, its booked vs completed services
SELECT a.appointment_id,
       c.first_name || ' ' || c.last_name AS customer,
       a.appointment_date,
       COUNT(DISTINCT s.service_id) AS booked_services,
       COUNT(DISTINCT t.service_id) FILTER (WHERE t.status = 'completed') AS completed_services
FROM appointments a
JOIN customers c ON c.customer_id = a.customer_id
JOIN appointment_services s ON s.appointment_id = a.appointment_id
LEFT JOIN service_transactions t ON t.appointment_id = a.appointment_id AND t.service_id = s.service_id
WHERE a.status = 'completed'
GROUP BY a.appointment_id, c.first_name, c.last_name, a.appointment_date
ORDER BY a.appointment_date DESC;
