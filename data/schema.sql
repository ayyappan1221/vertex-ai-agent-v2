-- data/schema.sql — Grand Vertex Hotel database schema

-- Rooms table
CREATE TABLE IF NOT EXISTS rooms (
    room_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    room_number      TEXT    UNIQUE NOT NULL,
    room_type        TEXT    NOT NULL CHECK(room_type IN ('standard', 'deluxe', 'suite')),
    price_per_night  REAL    NOT NULL,
    max_guests       INTEGER DEFAULT 2,
    amenities        TEXT,   -- JSON array string
    is_available     INTEGER DEFAULT 1,
    created_at       TEXT    DEFAULT CURRENT_TIMESTAMP
);

-- Bookings table
CREATE TABLE IF NOT EXISTS bookings (
    booking_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id          INTEGER NOT NULL REFERENCES rooms(room_id),
    guest_name       TEXT    NOT NULL,
    guest_phone      TEXT    NOT NULL,
    check_in_date    TEXT    NOT NULL,
    check_out_date   TEXT    NOT NULL,
    guests_count     INTEGER DEFAULT 1,
    special_requests TEXT    DEFAULT '',
    total_price      REAL    DEFAULT 0,
    status           TEXT    DEFAULT 'confirmed'
                             CHECK(status IN ('pending', 'confirmed', 'cancelled', 'completed')),
    created_at       TEXT    DEFAULT CURRENT_TIMESTAMP
);

-- Services table
CREATE TABLE IF NOT EXISTS services (
    service_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name     TEXT    UNIQUE NOT NULL,
    description      TEXT,
    price            REAL    DEFAULT 0,
    available_hours  TEXT,
    is_active        INTEGER DEFAULT 1
);

-- Sample rooms (INSERT OR IGNORE = idempotent)
INSERT OR IGNORE INTO rooms (room_number, room_type, price_per_night, max_guests, amenities) VALUES
    ('101', 'standard', 3500, 2, '["WiFi","TV","AC"]'),
    ('102', 'standard', 3500, 2, '["WiFi","TV","AC"]'),
    ('103', 'standard', 3500, 2, '["WiFi","TV","AC"]'),
    ('201', 'deluxe',   6500, 3, '["WiFi","TV","AC","Mini Bar","Breakfast"]'),
    ('202', 'deluxe',   6500, 3, '["WiFi","TV","AC","Mini Bar","Breakfast"]'),
    ('301', 'suite',   12000, 4, '["WiFi","TV","AC","Mini Bar","Breakfast","Room Service","Balcony"]');

-- Sample services
INSERT OR IGNORE INTO services (service_name, description, price, available_hours) VALUES
    ('Room Service',  'In-room dining',                100,  '07:00-23:00'),
    ('Housekeeping',  'Daily cleaning service',          0,  '08:00-18:00'),
    ('Laundry',       'Laundry and dry cleaning',       200, '08:00-20:00'),
    ('Taxi Booking',  'Airport/station pickup',         500, '00:00-23:59'),
    ('Restaurant',    'Multi-cuisine restaurant',         0, '07:00-23:00'),
    ('Gym',           '24/7 fitness center',             0,  '00:00-23:59'),
    ('Pool',          'Outdoor swimming pool',           0,  '06:00-20:00'),
    ('Spa',           'Wellness and massage',          1500, '10:00-22:00');
