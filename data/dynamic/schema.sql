-- Dynamic parking data managed in SQLite
-- This data changes frequently so it lives outside the vector DB

CREATE TABLE IF NOT EXISTS parking_availability (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lot_id TEXT NOT NULL,
    space_type TEXT NOT NULL,
    total_spaces INTEGER NOT NULL,
    available_spaces INTEGER NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS working_hours (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lot_id TEXT NOT NULL,
    day_type TEXT NOT NULL,  -- 'weekday' or 'weekend'
    open_time TEXT NOT NULL,
    close_time TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pricing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lot_id TEXT NOT NULL,
    space_type TEXT NOT NULL,
    hourly_rate REAL,
    daily_max REAL,
    monthly_rate REAL
);

CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    surname TEXT NOT NULL,
    car_number TEXT NOT NULL,
    lot_id TEXT NOT NULL,
    space_type TEXT DEFAULT 'standard',
    start_datetime TEXT NOT NULL,
    end_datetime TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    admin_notes TEXT DEFAULT NULL,
    reviewed_by TEXT DEFAULT NULL,
    reviewed_at TIMESTAMP DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
