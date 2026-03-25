-- ============================================================
-- MMCC Student Complaint Box — PostgreSQL Schema
-- Run this in psql or pgAdmin to set up the database
-- ============================================================

-- Create database (run this separately in psql as superuser)
-- CREATE DATABASE mmcc_complaints;
-- \c mmcc_complaints

-- ─── STUDENTS TABLE ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS students (
    id            SERIAL PRIMARY KEY,
    first_name    VARCHAR(100)        NOT NULL,
    last_name     VARCHAR(100)        NOT NULL,
    email         VARCHAR(200) UNIQUE NOT NULL,
    password_hash TEXT                NOT NULL,
    roll_number   VARCHAR(50)  UNIQUE NOT NULL,
    department    VARCHAR(100)        NOT NULL,
    year          VARCHAR(50)         NOT NULL,
    phone         VARCHAR(20),
    created_at    TIMESTAMP DEFAULT NOW()
);

-- ─── ADMINS TABLE ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admins (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(100) UNIQUE NOT NULL,
    password_hash TEXT                NOT NULL,
    full_name     VARCHAR(200),
    created_at    TIMESTAMP DEFAULT NOW()
);

-- ─── COMPLAINTS TABLE ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS complaints (
    id                  SERIAL PRIMARY KEY,
    ticket_id           VARCHAR(20) UNIQUE NOT NULL,
    student_id          INTEGER REFERENCES students(id) ON DELETE SET NULL,
    student_name        VARCHAR(200),
    roll_number         VARCHAR(50),
    department          VARCHAR(100),
    year                VARCHAR(50),

    category            VARCHAR(100) NOT NULL,
    priority            VARCHAR(20)  DEFAULT 'Low',
    description         TEXT         NOT NULL,
    expected_resolution TEXT,
    incident_date       DATE,

    is_anonymous        BOOLEAN DEFAULT FALSE,
    status              VARCHAR(30) DEFAULT 'Pending',
    admin_reply         TEXT,

    submitted_at        TIMESTAMP DEFAULT NOW(),
    reviewed_at         TIMESTAMP,
    resolved_at         TIMESTAMP,
    updated_at          TIMESTAMP DEFAULT NOW()
);

-- ─── INDEXES ────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_complaints_ticket   ON complaints(ticket_id);
CREATE INDEX IF NOT EXISTS idx_complaints_status   ON complaints(status);
CREATE INDEX IF NOT EXISTS idx_complaints_student  ON complaints(student_id);
CREATE INDEX IF NOT EXISTS idx_complaints_category ON complaints(category);
CREATE INDEX IF NOT EXISTS idx_complaints_date     ON complaints(submitted_at DESC);

-- ─── DEFAULT ADMIN ACCOUNT ──────────────────────────────────
-- Password is: admin123 (change immediately in production!)
-- Generated with: werkzeug.security.generate_password_hash('admin123')
INSERT INTO admins (username, password_hash, full_name)
VALUES (
    'admin',
    'scrypt:32768:8:1$yourhashhere',   -- Replace with actual hash (see note below)
    'System Administrator'
) ON CONFLICT (username) DO NOTHING;

-- ─────────────────────────────────────────────────────────────
-- NOTE: To create a proper admin password hash, run this in Python:
--
--   from werkzeug.security import generate_password_hash
--   print(generate_password_hash('your_password_here'))
--
-- Then replace 'scrypt:32768:8:1$yourhashhere' above with the result.
-- Or use the helper script below:
-- ─────────────────────────────────────────────────────────────

-- ─── SAMPLE DATA (optional, for testing) ────────────────────
-- INSERT INTO complaints (ticket_id, student_name, roll_number, department, year, category, priority, description, status)
-- VALUES
-- ('MMCC-0001', 'Ravi Kumar',   '2024CS001', 'Computer Science', '3rd Year', 'Academic',       'High',   'Exam timetable not released.',        'Pending'),
-- ('MMCC-0002', 'Priya Singh',  '2024EC002', 'Electronics',      '2nd Year', 'Infrastructure', 'Medium', 'Lab projector not working.',          'In Review'),
-- ('MMCC-0003', 'Anonymous',    '',          'Commerce',          '1st Year', 'Faculty',        'Urgent', 'Faculty not coming to class.',        'Pending'),
-- ('MMCC-0004', 'Aman Sharma',  '2023ME004', 'Mechanical',       '4th Year', 'Administration', 'Low',    'Scholarship form unavailable.',       'Resolved');
