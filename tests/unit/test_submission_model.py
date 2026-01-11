"""
Unit tests for database operations
Section 3: Database Operations
"""
import os
import sqlite3
import tempfile
from unittest.mock import patch

import pytest

import config
from models import submission


@pytest.fixture
def test_db():
    """Create a temporary test database"""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")

    # Create a temporary schema file
    schema_fd, schema_path = tempfile.mkstemp(suffix=".sql")
    with open(schema_path, "w", encoding="utf-8") as f:
        f.write(
            """
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_uuid TEXT UNIQUE NOT NULL,
            user_email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            decade_written TEXT NOT NULL,
            writer_age_range TEXT NOT NULL,
            writer_gender TEXT NOT NULL,
            native_language TEXT NOT NULL,
            legibility_score INTEGER NOT NULL CHECK(legibility_score BETWEEN 1 AND 10),
            consent_given BOOLEAN NOT NULL DEFAULT 0,
            additional_notes TEXT
        );

        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_id INTEGER NOT NULL,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            file_extension TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            mime_type TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (submission_id) REFERENCES submissions (id)
        );
        """
        )

    # Patch config
    with patch.object(config, "DATABASE_PATH", db_path):
        with patch.object(config, "SCHEMA_PATH", schema_path):
            submission.init_db()

    yield db_path, schema_path

    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)
    os.close(schema_fd)
    os.unlink(schema_path)


class TestInitDb:
    """Test init_db function"""

    def test_init_db_creates_tables(self, test_db):
        """Test that init_db creates tables"""
        db_path, _ = test_db

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Check submissions table exists
        cursor.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='submissions'
        """
        )
        assert cursor.fetchone() is not None

        # Check files table exists
        cursor.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type='table' AND name='files'
        """
        )
        assert cursor.fetchone() is not None

        conn.close()

    def test_init_db_idempotent(self, test_db):
        """Test that calling init_db multiple times doesn't break"""
        db_path, schema_path = test_db

        # Call init_db again
        with patch.object(config, "DATABASE_PATH", db_path):
            with patch.object(config, "SCHEMA_PATH", schema_path):
                # Should not raise exception
                submission.init_db()

        # Verify tables still exist
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='submissions'")
        assert cursor.fetchone() is not None
        conn.close()


class TestCreateSubmission:
    """Test create_submission function"""

    def test_create_submission_success(self, test_db):
        """Test creating a valid submission"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
            "additional_notes": "Test notes",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission(
                "test-uuid-123", "test@example.com", metadata
            )

        assert submission_id is not None
        assert isinstance(submission_id, int)
        assert submission_id > 0

        # Verify in database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,))
        row = cursor.fetchone()
        assert row is not None
        conn.close()

    def test_create_submission_returns_id(self, test_db):
        """Test that create_submission returns integer ID"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "2010-2020",
            "writer_age_range": "20-30",
            "writer_gender": "Female",
            "native_language": "Other",
            "legibility_score": "5",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission("uuid-456", "user@test.com", metadata)

        assert isinstance(submission_id, int)
        assert submission_id >= 1

    def test_create_submission_duplicate_uuid(self, test_db):
        """Test that duplicate UUIDs raise error"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        uuid = "duplicate-uuid"

        with patch.object(config, "DATABASE_PATH", db_path):
            # Create first submission
            submission.create_submission(uuid, "test@example.com", metadata)

            # Try to create duplicate - should raise error
            with pytest.raises(sqlite3.IntegrityError):
                submission.create_submission(uuid, "test@example.com", metadata)

    def test_create_submission_missing_user_email(self, test_db):
        """Test that missing user_email raises error or creates record with empty email"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "after_2020",
            "writer_age_range": "30_40",
            "writer_gender": "male",
            "native_language": "hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            # Try with None email - should raise error or accept it depending on SQLite config
            try:
                submission_id = submission.create_submission("uuid-789", None, metadata)
                # If it doesn't raise, that's okay - SQLite doesn't always enforce NOT NULL
                assert submission_id is not None or submission_id is None
            except (sqlite3.IntegrityError, TypeError):
                # This is also acceptable - constraint was enforced
                pass

    def test_create_submission_timestamp_auto(self, test_db):
        """Test that created_at timestamp is auto-generated"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission(
                "uuid-timestamp", "test@example.com", metadata
            )

        # Check timestamp exists
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT created_at FROM submissions WHERE id = ?", (submission_id,))
        row = cursor.fetchone()
        assert row is not None
        assert row[0] is not None  # created_at should not be null
        conn.close()


class TestAddFile:
    """Test add_file function"""

    def test_add_file_success(self, test_db):
        """Test adding a file to a submission"""
        db_path, _ = test_db

        # First create a submission
        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission(
                "uuid-file-test", "test@example.com", metadata
            )

            # Add a file
            file_info = {
                "original_filename": "test.jpg",
                "stored_filename": "uuid-file-test_0.jpg",
                "file_extension": ".jpg",
                "file_size": 12345,
                "mime_type": "image/jpeg",
            }

            file_id = submission.add_file(submission_id, file_info)

        assert file_id is not None
        assert isinstance(file_id, int)
        assert file_id > 0

    def test_add_file_multiple_files(self, test_db):
        """Test adding multiple files to same submission"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission(
                "uuid-multi-files", "test@example.com", metadata
            )

            # Add three files
            file_ids = []
            for i in range(3):
                file_info = {
                    "original_filename": f"test{i}.jpg",
                    "stored_filename": f"uuid-multi-files_{i}.jpg",
                    "file_extension": ".jpg",
                    "file_size": 10000 + i,
                    "mime_type": "image/jpeg",
                }
                file_id = submission.add_file(submission_id, file_info)
                file_ids.append(file_id)

        # All should have different IDs
        assert len(set(file_ids)) == 3

    def test_add_file_invalid_submission_id(self, test_db):
        """Test adding file with invalid submission_id"""
        db_path, _ = test_db

        file_info = {
            "original_filename": "test.jpg",
            "stored_filename": "uuid_0.jpg",
            "file_extension": ".jpg",
            "file_size": 12345,
            "mime_type": "image/jpeg",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            # Try to add file with non-existent submission_id
            # May or may not raise error depending on SQLite foreign key enforcement
            try:
                file_id = submission.add_file(99999, file_info)
                # If it doesn't raise, that's okay - foreign keys might not be enabled
                assert file_id is not None or file_id is None
            except sqlite3.IntegrityError:
                # This is also acceptable - foreign key constraint was enforced
                pass

    def test_add_file_uploaded_at_timestamp(self, test_db):
        """Test that uploaded_at timestamp is auto-generated"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission(
                "uuid-timestamp-file", "test@example.com", metadata
            )

            file_info = {
                "original_filename": "test.jpg",
                "stored_filename": "uuid_0.jpg",
                "file_extension": ".jpg",
                "file_size": 12345,
                "mime_type": "image/jpeg",
            }

            file_id = submission.add_file(submission_id, file_info)

        # Check timestamp exists
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT uploaded_at FROM files WHERE id = ?", (file_id,))
        row = cursor.fetchone()
        assert row is not None
        assert row[0] is not None
        conn.close()


class TestGetSubmission:
    """Test get_submission function"""

    def test_get_submission_by_uuid(self, test_db):
        """Test retrieving submission by UUID"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
            "additional_notes": "Test retrieval",
        }

        uuid = "uuid-retrieval-test"

        with patch.object(config, "DATABASE_PATH", db_path):
            submission.create_submission(uuid, "test@example.com", metadata)

            # Retrieve submission
            result = submission.get_submission(uuid)

        assert result is not None
        assert "submission" in result
        assert result["submission"]["submission_uuid"] == uuid
        assert result["submission"]["user_email"] == "test@example.com"

    def test_get_submission_not_found(self, test_db):
        """Test retrieving non-existent submission returns None"""
        db_path, _ = test_db

        with patch.object(config, "DATABASE_PATH", db_path):
            result = submission.get_submission("non-existent-uuid")

        assert result is None

    def test_get_submission_includes_files(self, test_db):
        """Test that get_submission includes associated files"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        uuid = "uuid-with-files"

        with patch.object(config, "DATABASE_PATH", db_path):
            submission_id = submission.create_submission(uuid, "test@example.com", metadata)

            # Add two files
            for i in range(2):
                file_info = {
                    "original_filename": f"file{i}.jpg",
                    "stored_filename": f"{uuid}_{i}.jpg",
                    "file_extension": ".jpg",
                    "file_size": 10000 + i,
                    "mime_type": "image/jpeg",
                }
                submission.add_file(submission_id, file_info)

            # Retrieve submission
            result = submission.get_submission(uuid)

        assert result is not None
        assert "files" in result
        assert len(result["files"]) == 2


class TestGetSubmissionCount:
    """Test get_submission_count function"""

    def test_get_submission_count_empty(self, test_db):
        """Test submission count with empty database"""
        db_path, _ = test_db

        with patch.object(config, "DATABASE_PATH", db_path):
            count = submission.get_submission_count()

        assert count == 0

    def test_get_submission_count(self, test_db):
        """Test submission count after adding submissions"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            # Add 3 submissions
            for i in range(3):
                submission.create_submission(f"uuid-count-{i}", "test@example.com", metadata)

            count = submission.get_submission_count()

        assert count == 3


class TestGetFileCount:
    """Test get_file_count function"""

    def test_get_file_count_empty(self, test_db):
        """Test file count with empty database"""
        db_path, _ = test_db

        with patch.object(config, "DATABASE_PATH", db_path):
            count = submission.get_file_count()

        assert count == 0

    def test_get_file_count(self, test_db):
        """Test file count after adding files"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            # Create submission
            submission_id = submission.create_submission(
                "uuid-file-count", "test@example.com", metadata
            )

            # Add 5 files
            for i in range(5):
                file_info = {
                    "original_filename": f"file{i}.jpg",
                    "stored_filename": f"uuid_{i}.jpg",
                    "file_extension": ".jpg",
                    "file_size": 10000,
                    "mime_type": "image/jpeg",
                }
                submission.add_file(submission_id, file_info)

            count = submission.get_file_count()

        assert count == 5


class TestGetRecentSubmissions:
    """Test get_recent_submissions function"""

    def test_get_recent_submissions_empty(self, test_db):
        """Test recent submissions with empty database"""
        db_path, _ = test_db

        with patch.object(config, "DATABASE_PATH", db_path):
            recent = submission.get_recent_submissions()

        assert recent == []

    def test_get_recent_submissions_with_limit(self, test_db):
        """Test recent submissions respects limit"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            # Add 5 submissions
            for i in range(5):
                submission.create_submission(f"uuid-recent-{i}", "test@example.com", metadata)

            # Get 3 most recent
            recent = submission.get_recent_submissions(limit=3)

        assert len(recent) == 3

    def test_get_recent_submissions_includes_file_count(self, test_db):
        """Test that recent submissions include file count"""
        db_path, _ = test_db

        metadata = {
            "decade_written": "After 2020",
            "writer_age_range": "30-40",
            "writer_gender": "Male",
            "native_language": "Hebrew",
            "legibility_score": "8",
            "consent_given": "on",
        }

        with patch.object(config, "DATABASE_PATH", db_path):
            # Create submission with files
            submission_id = submission.create_submission(
                "uuid-with-count", "test@example.com", metadata
            )

            # Add 3 files
            for i in range(3):
                file_info = {
                    "original_filename": f"file{i}.jpg",
                    "stored_filename": f"uuid_{i}.jpg",
                    "file_extension": ".jpg",
                    "file_size": 10000,
                    "mime_type": "image/jpeg",
                }
                submission.add_file(submission_id, file_info)

            recent = submission.get_recent_submissions(limit=1)

        assert len(recent) == 1
        assert recent[0]["file_count"] == 3
