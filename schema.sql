DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS patient_profiles;
DROP TABLE IF EXISTS provider_profiles;
DROP TABLE IF EXISTS care_requests;
DROP TABLE IF EXISTS visit_notes;
DROP TABLE IF EXISTS doctor_reviews;
DROP TABLE IF EXISTS medication_requests;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    role TEXT NOT NULL CHECK(role IN ('patient', 'nurse', 'doctor', 'pharmacist', 'admin')),
    password_hash TEXT NOT NULL,
    approved INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE patient_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    age INTEGER,
    sex TEXT,
    disability_status TEXT,
    chronic_conditions TEXT,
    emergency_contact TEXT,
    address TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE provider_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    qualification TEXT,
    registration_number TEXT,
    service_area TEXT,
    available INTEGER DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE care_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    nurse_id INTEGER,
    service_type TEXT NOT NULL,
    description TEXT,
    address TEXT NOT NULL,
    urgency TEXT DEFAULT 'normal',
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES users(id),
    FOREIGN KEY (nurse_id) REFERENCES users(id)
);

CREATE TABLE visit_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    care_request_id INTEGER NOT NULL,
    nurse_id INTEGER NOT NULL,
    notes TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (care_request_id) REFERENCES care_requests(id),
    FOREIGN KEY (nurse_id) REFERENCES users(id)
);

CREATE TABLE doctor_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    care_request_id INTEGER NOT NULL,
    doctor_id INTEGER,
    requested_by INTEGER NOT NULL,
    reason TEXT NOT NULL,
    recommendation TEXT,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP,
    FOREIGN KEY (care_request_id) REFERENCES care_requests(id),
    FOREIGN KEY (doctor_id) REFERENCES users(id),
    FOREIGN KEY (requested_by) REFERENCES users(id)
);

CREATE TABLE medication_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    care_request_id INTEGER,
    patient_id INTEGER NOT NULL,
    pharmacist_id INTEGER,
    medication_name TEXT NOT NULL,
    notes TEXT,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (care_request_id) REFERENCES care_requests(id),
    FOREIGN KEY (patient_id) REFERENCES users(id),
    FOREIGN KEY (pharmacist_id) REFERENCES users(id)
);