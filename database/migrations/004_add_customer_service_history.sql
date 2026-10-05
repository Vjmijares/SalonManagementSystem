-- Laboratory Activity 20 - Update Customer Service History
-- Run this ONCE in pgAdmin (Query Tool) on your salon database.

CREATE TABLE IF NOT EXISTS customer_service_history (
    history_id      SERIAL PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id),
    appointment_id  INTEGER NOT NULL UNIQUE REFERENCES appointments(appointment_id),
    payment_id      INTEGER REFERENCES payments(payment_id),
    customer_name   VARCHAR(170) NOT NULL,
    service_date    DATE NOT NULL,
    services        TEXT NOT NULL,
    staff_name      VARCHAR(150),
    amount          NUMERIC(10, 2) NOT NULL DEFAULT 0,
    payment_status  VARCHAR(20) NOT NULL,
    recorded_at     TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_history_customer ON customer_service_history(customer_id);
CREATE INDEX IF NOT EXISTS idx_history_date ON customer_service_history(service_date);
