-- ============================================================
-- Laboratory Activity 40 - User Acceptance Testing
-- One row per participant evaluation (Manager, Receptionist,
-- Stylist, Cashier, System Administrator). Ratings are 1-5.
-- ============================================================
CREATE TABLE IF NOT EXISTS uat_responses (
    response_id      SERIAL PRIMARY KEY,
    user_id          INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    participant_name VARCHAR(120) NOT NULL,
    role_name        VARCHAR(50)  NOT NULL,
    tasks_done       TEXT,
    tasks_total      INTEGER NOT NULL DEFAULT 0,
    tasks_passed     INTEGER NOT NULL DEFAULT 0,
    functionality    SMALLINT NOT NULL CHECK (functionality BETWEEN 1 AND 5),
    usability        SMALLINT NOT NULL CHECK (usability BETWEEN 1 AND 5),
    accuracy         SMALLINT NOT NULL CHECK (accuracy BETWEEN 1 AND 5),
    security         SMALLINT NOT NULL CHECK (security BETWEEN 1 AND 5),
    performance      SMALLINT NOT NULL CHECK (performance BETWEEN 1 AND 5),
    reliability      SMALLINT NOT NULL CHECK (reliability BETWEEN 1 AND 5),
    accepted         BOOLEAN  NOT NULL,
    comments         TEXT,
    created_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

SELECT 'uat_responses table ready' AS result;
