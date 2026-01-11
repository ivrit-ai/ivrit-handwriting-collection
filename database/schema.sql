-- Hebrew Handwriting Collection Database Schema

-- Submissions table: stores metadata for each submission
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_uuid TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- User information
    user_email TEXT NOT NULL,

    -- Metadata fields (all required except additional_notes)
    decade_written TEXT NOT NULL,
    writer_age_range TEXT NOT NULL,
    writer_gender TEXT NOT NULL,
    native_language TEXT NOT NULL,
    legibility_score INTEGER NOT NULL CHECK(legibility_score BETWEEN 1 AND 10),
    consent_given BOOLEAN NOT NULL CHECK(consent_given = 1),
    additional_notes TEXT
);

-- Files table: stores information about uploaded files
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    file_extension TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    mime_type TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (submission_id) REFERENCES submissions(id) ON DELETE CASCADE
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_submission_uuid ON submissions(submission_uuid);
CREATE INDEX IF NOT EXISTS idx_submission_created ON submissions(created_at);
CREATE INDEX IF NOT EXISTS idx_files_submission ON files(submission_id);
