-- ============================================================
-- SalonManagementSystem — Database Schema
-- Laboratory Activity 2: Design and Create the Database
--
-- Run this AFTER the database itself has been created
-- (see database/create_db.sql, or the LA1 setup step).
--
-- Usage:
--   psql -U postgres -d salon_management_system -f database/schema.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. service_categories — Groups services
-- ------------------------------------------------------------
CREATE TABLE service_categories (
    category_id     SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL UNIQUE,
    description     TEXT,
    status          VARCHAR(20) NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active', 'inactive')),
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------
-- 2. services — Stores salon services
-- ------------------------------------------------------------
CREATE TABLE services (
    service_id        SERIAL PRIMARY KEY,
    category_id       INTEGER NOT NULL REFERENCES service_categories(category_id) ON DELETE RESTRICT,
    name              VARCHAR(150) NOT NULL,
    description       TEXT,
    duration_minutes  INTEGER NOT NULL CHECK (duration_minutes > 0),
    price             NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    status            VARCHAR(20) NOT NULL DEFAULT 'active'
                          CHECK (status IN ('active', 'inactive')),
    created_at        TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_services_category ON services(category_id);

-- ------------------------------------------------------------
-- 3. customers — Stores customer information
-- ------------------------------------------------------------
CREATE TABLE customers (
    customer_id      SERIAL PRIMARY KEY,
    first_name       VARCHAR(80) NOT NULL,
    last_name        VARCHAR(80) NOT NULL,
    contact_number   VARCHAR(20),
    email            VARCHAR(150) UNIQUE,
    address          TEXT,
    date_registered  TIMESTAMP NOT NULL DEFAULT NOW(),
    status           VARCHAR(20) NOT NULL DEFAULT 'active'
                          CHECK (status IN ('active', 'inactive'))
);

-- ------------------------------------------------------------
-- 4. staff — Stores salon staff
-- ------------------------------------------------------------
CREATE TABLE staff (
    staff_id         SERIAL PRIMARY KEY,
    full_name        VARCHAR(150) NOT NULL,
    position         VARCHAR(50),
    specialization   VARCHAR(50),
    contact_number   VARCHAR(20),
    email            VARCHAR(150) UNIQUE,
    hire_date        DATE,
    status           VARCHAR(20) NOT NULL DEFAULT 'available'
                          CHECK (status IN ('available', 'unavailable', 'on_leave'))
);

-- ------------------------------------------------------------
-- 5. users_roles — Defines user permissions
-- ------------------------------------------------------------
CREATE TABLE users_roles (
    role_id      SERIAL PRIMARY KEY,
    role_name    VARCHAR(50) NOT NULL UNIQUE,
    description  TEXT
);

-- ------------------------------------------------------------
-- 6. users — Stores login accounts
-- ------------------------------------------------------------
CREATE TABLE users (
    user_id        SERIAL PRIMARY KEY,
    username       VARCHAR(50) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    staff_id       INTEGER REFERENCES staff(staff_id) ON DELETE SET NULL,
    role_id        INTEGER NOT NULL REFERENCES users_roles(role_id) ON DELETE RESTRICT,
    status         VARCHAR(20) NOT NULL DEFAULT 'active'
                       CHECK (status IN ('active', 'inactive')),
    created_at     TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_users_role ON users(role_id);

-- ------------------------------------------------------------
-- 7. appointments — Stores appointments
-- ------------------------------------------------------------
CREATE TABLE appointments (
    appointment_id    SERIAL PRIMARY KEY,
    customer_id       INTEGER NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    staff_id          INTEGER NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT,
    appointment_date  DATE NOT NULL,
    appointment_time  TIME NOT NULL,
    notes             TEXT,
    status            VARCHAR(20) NOT NULL DEFAULT 'pending'
                          CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled', 'no_show')),
    created_at        TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_appointments_customer ON appointments(customer_id);
CREATE INDEX idx_appointments_staff ON appointments(staff_id);
CREATE INDEX idx_appointments_date ON appointments(appointment_date);

-- ------------------------------------------------------------
-- 8. appointment_services — Services included in an appointment
--    (junction table: many-to-many between appointments and services)
-- ------------------------------------------------------------
CREATE TABLE appointment_services (
    appointment_service_id  SERIAL PRIMARY KEY,
    appointment_id          INTEGER NOT NULL REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    service_id              INTEGER NOT NULL REFERENCES services(service_id) ON DELETE RESTRICT,
    price_at_booking        NUMERIC(10, 2) NOT NULL CHECK (price_at_booking >= 0),
    UNIQUE (appointment_id, service_id)
);
CREATE INDEX idx_appt_services_appt ON appointment_services(appointment_id);
CREATE INDEX idx_appt_services_service ON appointment_services(service_id);

-- ------------------------------------------------------------
-- 9. service_transactions — Records completed services
-- ------------------------------------------------------------
CREATE TABLE service_transactions (
    transaction_id  SERIAL PRIMARY KEY,
    appointment_id  INTEGER NOT NULL REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    staff_id        INTEGER NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT,
    service_id      INTEGER NOT NULL REFERENCES services(service_id) ON DELETE RESTRICT,
    status          VARCHAR(20) NOT NULL DEFAULT 'in_progress'
                        CHECK (status IN ('in_progress', 'completed')),
    started_at      TIMESTAMP,
    completed_at    TIMESTAMP
);
CREATE INDEX idx_transactions_appt ON service_transactions(appointment_id);

-- ------------------------------------------------------------
-- 10. payments — Stores payment information
-- ------------------------------------------------------------
CREATE TABLE payments (
    payment_id       SERIAL PRIMARY KEY,
    appointment_id   INTEGER NOT NULL REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    subtotal         NUMERIC(10, 2) NOT NULL CHECK (subtotal >= 0),
    discount         NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (discount >= 0),
    total_amount     NUMERIC(10, 2) NOT NULL CHECK (total_amount >= 0),
    amount_paid      NUMERIC(10, 2) NOT NULL CHECK (amount_paid >= 0),
    change_due       NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (change_due >= 0),
    payment_method   VARCHAR(20) NOT NULL
                          CHECK (payment_method IN ('cash', 'debit_card', 'credit_card', 'e_wallet')),
    payment_status   VARCHAR(20) NOT NULL DEFAULT 'pending'
                          CHECK (payment_status IN ('pending', 'paid', 'refunded')),
    payment_date     TIMESTAMP NOT NULL DEFAULT NOW(),
    CHECK (amount_paid >= total_amount OR payment_status <> 'paid')
);
CREATE INDEX idx_payments_appt ON payments(appointment_id);

-- ------------------------------------------------------------
-- 11. receipts — Stores receipt information
-- ------------------------------------------------------------
CREATE TABLE receipts (
    receipt_id      SERIAL PRIMARY KEY,
    payment_id      INTEGER NOT NULL UNIQUE REFERENCES payments(payment_id) ON DELETE CASCADE,
    receipt_number  VARCHAR(30) NOT NULL UNIQUE,
    issued_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------
-- 12. notifications — Stores reminders/notifications
-- ------------------------------------------------------------
CREATE TABLE notifications (
    notification_id  SERIAL PRIMARY KEY,
    user_id          INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    message          TEXT NOT NULL,
    type             VARCHAR(30) NOT NULL DEFAULT 'reminder'
                          CHECK (type IN ('reminder', 'alert', 'info')),
    is_read          BOOLEAN NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_notifications_user ON notifications(user_id);
