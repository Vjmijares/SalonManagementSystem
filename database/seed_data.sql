-- ============================================================
-- SalonManagementSystem — Initial Test Data
-- Laboratory Activity 2, Activity 8: Insert initial test data
--
-- Usage:
--   psql -U postgres -d salon_management_system -f database/seed_data.sql
-- ============================================================

-- Roles
INSERT INTO users_roles (role_name, description) VALUES
    ('Administrator', 'Full system access'),
    ('Manager', 'Access to reports, staff, and services'),
    ('Receptionist', 'Access to customers and appointments'),
    ('Staff', 'Access to assigned appointments and services'),
    ('Cashier', 'Access to billing and payments');

-- Service categories
INSERT INTO service_categories (name, description) VALUES
    ('Hair Services', 'Haircuts, styling, and treatments'),
    ('Hair Coloring', 'Color, highlights, and balayage'),
    ('Nail Services', 'Manicure and pedicure'),
    ('Facial Services', 'Facial treatments and skincare'),
    ('Massage', 'Body and foot massage'),
    ('Makeup', 'Makeup application for events'),
    ('Spa Services', 'Full spa packages');

-- Services
INSERT INTO services (category_id, name, description, duration_minutes, price, status) VALUES
    (1, 'Haircut', 'Standard haircut and styling', 30, 250.00, 'active'),
    (1, 'Blow Dry', 'Wash and blow-dry styling', 20, 150.00, 'active'),
    (2, 'Hair Coloring', 'Full head color treatment', 120, 800.00, 'active'),
    (2, 'Highlights', 'Partial or full highlights', 90, 950.00, 'active'),
    (3, 'Manicure', 'Classic manicure', 45, 300.00, 'active'),
    (3, 'Pedicure', 'Classic pedicure', 50, 350.00, 'active'),
    (4, 'Basic Facial', 'Deep-cleansing facial', 40, 500.00, 'active'),
    (5, 'Foot Massage', '30-minute foot massage', 30, 300.00, 'active'),
    (6, 'Event Makeup', 'Full makeup application', 60, 700.00, 'active'),
    (7, 'Spa Package', 'Facial + massage + manicure bundle', 150, 1800.00, 'active');

-- Staff
INSERT INTO staff (full_name, position, specialization, contact_number, email, hire_date, status) VALUES
    ('Maria Santos', 'Senior Stylist', 'Hair Stylist', '09171234567', 'maria.santos@salon.com', '2023-01-15', 'available'),
    ('Juan Dela Cruz', 'Stylist', 'Barber', '09181234567', 'juan.delacruz@salon.com', '2023-03-01', 'available'),
    ('Ana Reyes', 'Nail Technician', 'Nail Technician', '09191234567', 'ana.reyes@salon.com', '2023-05-20', 'available'),
    ('Carlo Bautista', 'Makeup Artist', 'Makeup Artist', '09201234567', 'carlo.bautista@salon.com', '2024-02-10', 'available'),
    ('Liza Fernandez', 'Massage Therapist', 'Massage Therapist', '09211234567', 'liza.fernandez@salon.com', '2024-06-01', 'available'),
    ('Rosa Garcia', 'Facial Specialist', 'Facial Specialist', '09221234567', 'rosa.garcia@salon.com', '2024-08-15', 'on_leave');

-- Users (login accounts) — passwords are placeholder hashes; real hashing
-- will be implemented in Laboratory Activity 27 (User Login).
INSERT INTO users (username, password_hash, staff_id, role_id, status) VALUES
    ('admin', 'placeholder_hash_admin', NULL, 1, 'active'),
    ('manager1', 'placeholder_hash_manager', NULL, 2, 'active'),
    ('frontdesk1', 'placeholder_hash_receptionist', NULL, 3, 'active'),
    ('maria.santos', 'placeholder_hash_staff1', 1, 4, 'active'),
    ('cashier1', 'placeholder_hash_cashier', NULL, 5, 'active');

-- Customers
INSERT INTO customers (first_name, last_name, contact_number, email, address, status) VALUES
    ('Jose', 'Ramirez', '09171112222', 'jose.ramirez@example.com', 'Quezon City', 'active'),
    ('Elena', 'Torres', '09181112222', 'elena.torres@example.com', 'Makati City', 'active'),
    ('Michael', 'Aquino', '09191112222', 'michael.aquino@example.com', 'Pasig City', 'active'),
    ('Grace', 'Villanueva', '09201112222', 'grace.villanueva@example.com', 'Taguig City', 'active');

-- Appointments
INSERT INTO appointments (customer_id, staff_id, appointment_date, appointment_time, notes, status) VALUES
    (1, 1, CURRENT_DATE, '10:00:00', 'Regular haircut', 'confirmed'),
    (2, 3, CURRENT_DATE, '11:00:00', 'Manicure and pedicure', 'pending'),
    (3, 2, CURRENT_DATE + INTERVAL '1 day', '14:00:00', 'Haircut and hair coloring', 'pending'),
    (4, 4, CURRENT_DATE + INTERVAL '2 days', '09:30:00', 'Makeup for event', 'confirmed');

-- Appointment services (line items per appointment)
INSERT INTO appointment_services (appointment_id, service_id, price_at_booking) VALUES
    (1, 1, 250.00),
    (2, 5, 300.00),
    (2, 6, 350.00),
    (3, 1, 250.00),
    (3, 3, 800.00),
    (4, 9, 700.00);

-- Service transactions (example: appointment 1 already started)
INSERT INTO service_transactions (appointment_id, staff_id, service_id, status, started_at) VALUES
    (1, 1, 1, 'in_progress', NOW());

-- Payments (example: appointment 2 fully paid in cash)
INSERT INTO payments (appointment_id, subtotal, discount, total_amount, amount_paid, change_due, payment_method, payment_status) VALUES
    (2, 650.00, 0.00, 650.00, 700.00, 50.00, 'cash', 'paid');

-- Receipts (linked to the payment above)
INSERT INTO receipts (payment_id, receipt_number) VALUES
    (1, 'RCPT-0001');

-- Notifications
INSERT INTO notifications (user_id, message, type, is_read) VALUES
    (3, 'New appointment booked for Elena Torres.', 'info', FALSE),
    (4, 'You have an appointment with Jose Ramirez at 10:00 AM.', 'reminder', FALSE);
