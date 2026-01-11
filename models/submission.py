"""
Database operations for Hebrew Handwriting Collection Application
"""
import sqlite3
from contextlib import contextmanager

import config


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_db():
    """Initialize the database with schema"""
    with open(config.SCHEMA_PATH, encoding="utf-8") as f:
        schema = f.read()

    with get_db_connection() as conn:
        conn.executescript(schema)

    print(f"Database initialized at {config.DATABASE_PATH}")


def create_submission(submission_uuid, user_email, metadata):
    """
    Create a new submission record

    Args:
        submission_uuid (str): Unique identifier for the submission
        user_email (str): Email address of the user submitting
        metadata (dict): Form data containing all required fields

    Returns:
        int: The ID of the created submission
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO submissions (
                submission_uuid,
                user_email,
                decade_written,
                writer_age_range,
                writer_gender,
                native_language,
                legibility_score,
                consent_given,
                additional_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                submission_uuid,
                user_email,
                metadata.get("decade_written"),
                metadata.get("writer_age_range"),
                metadata.get("writer_gender"),
                metadata.get("native_language"),
                int(metadata.get("legibility_score")),
                1 if metadata.get("consent_given") else 0,
                metadata.get("additional_notes", ""),
            ),
        )

        return cursor.lastrowid


def add_file(submission_id, file_info):
    """
    Add a file record to the database

    Args:
        submission_id (int): ID of the parent submission
        file_info (dict): File information containing:
            - original_filename
            - stored_filename
            - file_extension
            - file_size
            - mime_type

    Returns:
        int: The ID of the created file record
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO files (
                submission_id,
                original_filename,
                stored_filename,
                file_extension,
                file_size,
                mime_type
            ) VALUES (?, ?, ?, ?, ?, ?)
        """,
            (
                submission_id,
                file_info["original_filename"],
                file_info["stored_filename"],
                file_info["file_extension"],
                file_info["file_size"],
                file_info.get("mime_type", ""),
            ),
        )

        return cursor.lastrowid


def get_submission(submission_uuid):
    """
    Retrieve a submission and its files

    Args:
        submission_uuid (str): Unique identifier for the submission

    Returns:
        dict: Submission data with files, or None if not found
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Get submission
        cursor.execute(
            """
            SELECT * FROM submissions WHERE submission_uuid = ?
        """,
            (submission_uuid,),
        )
        submission = cursor.fetchone()

        if not submission:
            return None

        # Get associated files
        cursor.execute(
            """
            SELECT * FROM files WHERE submission_id = ?
        """,
            (submission["id"],),
        )
        files = cursor.fetchall()

        return {"submission": dict(submission), "files": [dict(file) for file in files]}


def get_submission_count():
    """Get total number of submissions"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM submissions")
        result = cursor.fetchone()
        return result["count"] if result else 0


def get_file_count():
    """Get total number of files uploaded"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM files")
        result = cursor.fetchone()
        return result["count"] if result else 0


def get_recent_submissions(limit=10):
    """
    Get recent submissions

    Args:
        limit (int): Number of submissions to retrieve

    Returns:
        list: List of recent submissions
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT s.*, COUNT(f.id) as file_count
            FROM submissions s
            LEFT JOIN files f ON s.id = f.submission_id
            GROUP BY s.id
            ORDER BY s.created_at DESC
            LIMIT ?
        """,
            (limit,),
        )

        return [dict(row) for row in cursor.fetchall()]


if __name__ == "__main__":
    # Initialize database when run directly
    init_db()
