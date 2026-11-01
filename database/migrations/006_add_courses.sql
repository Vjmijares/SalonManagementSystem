-- Exam Case: Course Management (CRUD)
-- Run ONCE in pgAdmin (Query Tool) on salon_management_system.

-- 1) Course table
CREATE TABLE IF NOT EXISTS courses (
    course_id     SERIAL PRIMARY KEY,
    course_code   VARCHAR(20)  NOT NULL UNIQUE,
    course_name   VARCHAR(150) NOT NULL,
    description   TEXT,
    created_at    TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 2) Link the existing Staff Registration form to a course (new field)
ALTER TABLE staff ADD COLUMN IF NOT EXISTS course_id INTEGER REFERENCES courses(course_id);

-- 3) Starting course choices (you can add/edit/delete more in the Courses page)
INSERT INTO courses (course_code, course_name, description) VALUES
  ('HD-NCII', 'Hairdressing NC II',     'Haircut, hair coloring and styling'),
  ('BC-NCII', 'Beauty Care NC II',      'Manicure, pedicure, facial and make-up'),
  ('MT-NCII', 'Massage Therapy NC II',  'Body massage and spa services'),
  ('BS-COS',  'BS Cosmetology',         'Degree program in cosmetology')
ON CONFLICT (course_code) DO NOTHING;

SELECT * FROM courses ORDER BY course_code;
