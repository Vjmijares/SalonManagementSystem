-- One-time data fix (run once in pgAdmin on salon_management_system)
--
-- Appointments paid back in Lab 17 - before Lab 18 required services to be
-- completed first - are still 'pending'/'confirmed' and have no completed
-- service transactions. This finishes them the same way Service Processing
-- (Lab 14) would, so the Staff Performance report is consistent.
--
-- It only touches appointments that have a PAID payment and are not yet
-- completed. Running it again changes nothing.

BEGIN;

-- 1) Finish any service that was started but never completed
UPDATE service_transactions t
SET status = 'completed',
    completed_at = COALESCE(t.completed_at, NOW())
FROM appointments a
WHERE a.appointment_id = t.appointment_id
  AND a.status IN ('pending', 'confirmed')
  AND t.status <> 'completed'
  AND EXISTS (SELECT 1 FROM payments p
              WHERE p.appointment_id = a.appointment_id AND p.payment_status = 'paid');

-- 2) Record a completed transaction for every service that was never started
INSERT INTO service_transactions (appointment_id, staff_id, service_id, status, started_at, completed_at)
SELECT a.appointment_id,
       a.staff_id,
       s.service_id,
       'completed',
       a.appointment_date + a.appointment_time,
       a.appointment_date + a.appointment_time + make_interval(mins => s.duration_minutes)
FROM appointments a
JOIN appointment_services aps ON aps.appointment_id = a.appointment_id
JOIN services s ON s.service_id = aps.service_id
WHERE a.status IN ('pending', 'confirmed')
  AND EXISTS (SELECT 1 FROM payments p
              WHERE p.appointment_id = a.appointment_id AND p.payment_status = 'paid')
  AND NOT EXISTS (SELECT 1 FROM service_transactions t
                  WHERE t.appointment_id = a.appointment_id AND t.service_id = aps.service_id);

-- 3) Mark those appointments completed
UPDATE appointments a
SET status = 'completed'
WHERE a.status IN ('pending', 'confirmed')
  AND EXISTS (SELECT 1 FROM payments p
              WHERE p.appointment_id = a.appointment_id AND p.payment_status = 'paid');

COMMIT;

-- Check: every paid appointment should now be 'completed'
SELECT a.appointment_id, c.first_name || ' ' || c.last_name AS customer, a.status,
       COUNT(t.transaction_id) FILTER (WHERE t.status = 'completed') AS completed_services
FROM appointments a
JOIN customers c ON c.customer_id = a.customer_id
LEFT JOIN service_transactions t ON t.appointment_id = a.appointment_id
WHERE EXISTS (SELECT 1 FROM payments p WHERE p.appointment_id = a.appointment_id AND p.payment_status = 'paid')
GROUP BY a.appointment_id, c.first_name, c.last_name, a.status
ORDER BY a.appointment_id;
