-- Laboratory Activity 9 - Develop Staff Management and Availability
--
-- Adds a weekly working-schedule table for staff. This is a NEW table --
-- it wasn't part of the original 12-table design from Laboratory
-- Activity 2, because a working schedule wasn't in scope until now.

CREATE TABLE IF NOT EXISTS staff_schedules (
    schedule_id  SERIAL PRIMARY KEY,
    staff_id     INTEGER NOT NULL REFERENCES staff(staff_id) ON DELETE CASCADE,
    day_of_week  VARCHAR(10) NOT NULL,   -- 'Monday' .. 'Sunday'
    is_working   BOOLEAN NOT NULL DEFAULT TRUE,
    start_time   TIME,
    end_time     TIME,
    UNIQUE (staff_id, day_of_week)
);
