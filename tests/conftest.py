"""
Shared pytest fixtures for testing
"""
import io
import os
import tempfile

import pytest
from PIL import Image

import config


@pytest.fixture
def app():
    """Create Flask app with test configuration"""
    # Import here to avoid circular imports
    from app import app as flask_app

    flask_app.config.update(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "WTF_CSRF_ENABLED": False,  # Disable CSRF for testing
            "MAX_CONTENT_LENGTH": 200 * 1024 * 1024,
        }
    )

    yield flask_app


@pytest.fixture
def client(app):
    """Flask test client"""
    return app.test_client()


@pytest.fixture
def auth_client(client):
    """Authenticated test client with session"""
    with client.session_transaction() as sess:
        sess["user_email"] = "test@example.com"
    return client


@pytest.fixture
def temp_db(monkeypatch):
    """Temporary test database"""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")

    # Create a temporary schema file
    schema_fd, schema_path = tempfile.mkstemp(suffix=".sql")
    with open(schema_path, "w", encoding="utf-8") as f:
        # Use the actual schema from database/schema.sql
        schema_content = """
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
        f.write(schema_content)

    # Monkeypatch both DATABASE_PATH and SCHEMA_PATH
    monkeypatch.setattr(config, "DATABASE_PATH", db_path)
    monkeypatch.setattr(config, "SCHEMA_PATH", schema_path)

    # Initialize database
    from models.submission import init_db

    init_db()

    yield db_path

    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)
    os.close(schema_fd)
    os.unlink(schema_path)


@pytest.fixture
def temp_uploads(monkeypatch, tmp_path):
    """Temporary uploads directory"""
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()

    # Monkeypatch the upload directory (config uses UPLOAD_FOLDER not UPLOAD_DIR)
    monkeypatch.setattr(config, "UPLOAD_FOLDER", str(uploads_dir))

    yield uploads_dir


@pytest.fixture
def sample_jpg():
    """Create a sample JPG file for testing"""
    # Create a minimal valid JPG image
    img = Image.new("RGB", (100, 100), color="red")
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="JPEG")
    img_bytes.seek(0)
    return img_bytes


@pytest.fixture
def sample_png():
    """Create a sample PNG file for testing"""
    img = Image.new("RGB", (100, 100), color="blue")
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="PNG")
    img_bytes.seek(0)
    return img_bytes


@pytest.fixture
def sample_form_data():
    """Valid form metadata for testing"""
    return {
        "decade_written": "after_2020",
        "writer_age_range": "30_40",
        "writer_gender": "male",
        "native_language": "hebrew",
        "legibility_score": "8",
        "consent_given": "on",
        "additional_notes": "Test submission",
    }


@pytest.fixture
def invalid_form_data():
    """Invalid form metadata for testing"""
    return {
        "decade_written": "Invalid decade",
        "writer_age_range": "Invalid age",
        "writer_gender": "Invalid gender",
        "native_language": "Invalid language",
        "legibility_score": "15",  # Out of range
        "consent_given": "",  # Missing consent
        "additional_notes": "",
    }


@pytest.fixture
def sample_file_object():
    """Create a mock file object for testing"""
    from werkzeug.datastructures import FileStorage

    img = Image.new("RGB", (100, 100), color="green")
    img_bytes = io.BytesIO()
    img.save(img_bytes, format="JPEG")
    img_bytes.seek(0)

    return FileStorage(
        stream=img_bytes,
        filename="test_image.jpg",
        content_type="image/jpeg",
    )
