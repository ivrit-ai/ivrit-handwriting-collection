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
            "MAX_CONTENT_LENGTH": 100 * 1024 * 1024,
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

    # Monkeypatch the database path
    monkeypatch.setattr("models.submission.DATABASE_FILE", db_path)

    # Initialize database
    from models.submission import init_db

    init_db()

    yield db_path

    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def temp_uploads(monkeypatch, tmp_path):
    """Temporary uploads directory"""
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()

    # Monkeypatch the upload directory
    monkeypatch.setattr("utils.file_handler.UPLOAD_DIR", str(uploads_dir))
    monkeypatch.setattr(config, "UPLOAD_DIR", str(uploads_dir))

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
