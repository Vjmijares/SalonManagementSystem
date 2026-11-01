-- Laboratory Activity 30 - Integrate Customers and Appointments
-- Proof that every appointment is associated with a valid customer.
-- Run in pgAdmin (Query Tool on salon_management_system). It only READS data.

-- 1) Appointments whose customer does not exist (should return 0 rows)
SELECT a.appointment_id, a.customer_id
FROM appointments a
LEFT JOIN customers c ON c.customer_id = a.customer_id
WHERE c.customer_id IS NULL;

-- 2) The database itself enforces the link (shows the foreign key)
SELECT conname AS constraint_name, pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = 'appointments'::regclass AND contype = 'f';

-- 3) Every appointment with its customer
SELECT a.appointment_id, a.appointment_date, a.status,
       c.customer_id, c.first_name || ' ' || c.last_name AS customer, c.status AS customer_status
FROM appointments a
JOIN customers c ON c.customer_id = a.customer_id
ORDER BY a.appointment_date DESC, a.appointment_id DESC;
