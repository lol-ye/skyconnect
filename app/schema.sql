-- OWNER: Nicholas. P-16: shared prototype schema from PROJECT_PLAN.md.
-- Reset children first with foreign keys enabled. Timestamps are ISO 8601 UTC.
DROP TABLE IF EXISTS compliance_checks;
DROP TABLE IF EXISTS duty_periods;
DROP TABLE IF EXISTS crew_assignments;
DROP TABLE IF EXISTS crew_members;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS rebooking_requests;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS flights;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS event_history;

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('passenger', 'dispatcher', 'scheduler')),
    display_name TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'en',
    failed_logins INTEGER NOT NULL DEFAULT 0 CHECK (failed_logins >= 0),
    locked_until TEXT
);

CREATE TABLE flights (
    id INTEGER PRIMARY KEY,
    flight_number TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    sched_dep TEXT NOT NULL,
    sched_arr TEXT NOT NULL CHECK (sched_arr > sched_dep),
    est_dep TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'delayed', 'cancelled')),
    seats_total INTEGER NOT NULL CHECK (seats_total >= 0),
    seats_available INTEGER NOT NULL CHECK (seats_available BETWEEN 0 AND seats_total),
    version INTEGER NOT NULL DEFAULT 1,
    UNIQUE (flight_number, sched_dep)
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    flight_id INTEGER NOT NULL REFERENCES flights(id),
    status TEXT NOT NULL DEFAULT 'confirmed' CHECK (status IN ('confirmed', 'rebooked', 'cancelled')),
    version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE rebooking_requests (
    id INTEGER PRIMARY KEY,
    request_id TEXT NOT NULL UNIQUE,
    booking_id INTEGER NOT NULL REFERENCES bookings(id),
    from_flight_id INTEGER NOT NULL REFERENCES flights(id),
    to_flight_id INTEGER NOT NULL REFERENCES flights(id),
    status TEXT NOT NULL CHECK (status IN ('pending', 'confirmed', 'rejected')),
    created_at TEXT NOT NULL
);

CREATE TABLE notifications (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    flight_id INTEGER NOT NULL REFERENCES flights(id),
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at TEXT
);

CREATE TABLE crew_members (
    id INTEGER PRIMARY KEY,
    employee_no TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('captain', 'first_officer')),
    home_base TEXT NOT NULL
);

CREATE TABLE crew_assignments (
    id INTEGER PRIMARY KEY,
    crew_id INTEGER NOT NULL REFERENCES crew_members(id),
    flight_id INTEGER NOT NULL REFERENCES flights(id),
    assigned_role TEXT NOT NULL CHECK (assigned_role IN ('captain', 'first_officer')),
    assignment_start TEXT NOT NULL,
    assignment_end TEXT NOT NULL CHECK (assignment_end > assignment_start),
    status TEXT NOT NULL CHECK (status IN ('proposed', 'pending', 'approved', 'blocked')),
    approved_by INTEGER REFERENCES users(id),
    approved_at TEXT,
    version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE duty_periods (
    id INTEGER PRIMARY KEY,
    crew_id INTEGER NOT NULL REFERENCES crew_members(id),
    duty_start TEXT NOT NULL,
    duty_end TEXT NOT NULL CHECK (duty_end > duty_start),
    source TEXT NOT NULL
);

CREATE TABLE compliance_checks (
    id INTEGER PRIMARY KEY,
    assignment_id INTEGER NOT NULL REFERENCES crew_assignments(id),
    crew_id INTEGER NOT NULL REFERENCES crew_members(id),
    result TEXT NOT NULL CHECK (result IN ('pass', 'fail', 'unknown')),
    rule TEXT,
    details TEXT NOT NULL,
    checked_at TEXT NOT NULL
);

CREATE TABLE event_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT    NOT NULL UNIQUE,
    type          TEXT    NOT NULL,
    entity        TEXT    NOT NULL,
    entity_id     INTEGER,
    actor_user_id INTEGER,
    old_value     TEXT,
    new_value     TEXT,
    reason        TEXT,
    outcome       TEXT,
    occurred_at   TEXT    NOT NULL
);

-- event_history is insert-only.
CREATE TRIGGER event_history_no_update BEFORE UPDATE ON event_history
BEGIN
    SELECT RAISE(ABORT, 'event_history is insert-only');
END;

CREATE TRIGGER event_history_no_delete BEFORE DELETE ON event_history
BEGIN
    SELECT RAISE(ABORT, 'event_history is insert-only');
END;
