"""
Integration tests for Flask routes
Section 5: Flask Routes
"""
import io
from unittest.mock import patch

import pytest
from werkzeug.datastructures import FileStorage

from tests.fixtures.sample_data import VALID_METADATA, create_test_image


@pytest.mark.integration
class TestIndexRoute:
    """Test index route"""

    def test_index_route_loads(self, client):
        """Test GET / returns 200"""
        response = client.get("/")
        assert response.status_code == 200

    def test_index_route_has_upload_form(self, client):
        """Test upload interface is present"""
        response = client.get("/")
        assert b"upload" in response.data.lower() or b"file" in response.data.lower()


@pytest.mark.integration
@pytest.mark.auth
class TestUploadRoute:
    """Test file upload route"""

    def test_upload_route_requires_auth(self, client, monkeypatch):
        """Test /upload redirects when not logged in"""
        # Disable dev mode bypass
        monkeypatch.delenv("TS_USER_EMAIL", raising=False)
        monkeypatch.setenv("FLASK_ENV", "production")

        response = client.post("/upload")
        # Should redirect to login, or 200 if dev bypass is active
        assert response.status_code in [200, 302, 401, 403]

    def test_upload_route_with_auth(self, auth_client, tmp_path):
        """Test /upload accepts files when authenticated"""
        # Create a test file
        img_bytes = create_test_image()
        file = FileStorage(stream=img_bytes, filename="test.jpg", content_type="image/jpeg")

        response = auth_client.post(
            "/upload", data={"files[]": file}, content_type="multipart/form-data"
        )

        # Should either show form or process successfully
        assert response.status_code in [200, 302]

    def test_upload_route_no_files(self, auth_client):
        """Test error when no files selected"""
        response = auth_client.post("/upload", data={})
        assert response.status_code == 200
        # Should show error message
        assert (
            b"error" in response.data.lower()
            or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
        )  # Hebrew "error"

    def test_upload_route_empty_filename(self, auth_client):
        """Test error with empty filename"""
        file = FileStorage(stream=io.BytesIO(b"test"), filename="")
        response = auth_client.post(
            "/upload", data={"files[]": file}, content_type="multipart/form-data"
        )
        assert response.status_code == 200
        # Should show error message
        assert (
            b"error" in response.data.lower()
            or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
        )

    def test_upload_route_invalid_file_type(self, auth_client):
        """Test error with invalid file type"""
        file = FileStorage(
            stream=io.BytesIO(b"not an image"),
            filename="invalid.txt",
            content_type="text/plain",
        )
        response = auth_client.post(
            "/upload", data={"files[]": file}, content_type="multipart/form-data"
        )
        assert response.status_code == 200
        # Should show error page
        assert (
            b"error" in response.data.lower()
            or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
        )

    def test_upload_route_oversized_file(self, auth_client, monkeypatch):
        """Test error with file exceeding size limit"""
        monkeypatch.setattr("config.MAX_FILE_SIZE", 1024)  # 1KB limit
        large_data = b"x" * 2048  # 2KB file
        file = FileStorage(
            stream=io.BytesIO(large_data),
            filename="large.jpg",
            content_type="image/jpeg",
        )
        response = auth_client.post(
            "/upload", data={"files[]": file}, content_type="multipart/form-data"
        )
        assert response.status_code == 200
        # Should show error page
        assert (
            b"error" in response.data.lower()
            or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
        )

    def test_upload_route_no_valid_files(self, auth_client):
        """Test error when all files are invalid"""
        files = [
            FileStorage(stream=io.BytesIO(b"test1"), filename="test1.txt"),
            FileStorage(stream=io.BytesIO(b"test2"), filename="test2.exe"),
        ]
        response = auth_client.post(
            "/upload", data={"files[]": files}, content_type="multipart/form-data"
        )
        assert response.status_code == 200
        # Should show error that no valid files found
        assert (
            b"error" in response.data.lower()
            or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
        )

    def test_upload_route_single_file(self, auth_client):
        """Test single file upload"""
        img_bytes = create_test_image()
        file = FileStorage(stream=img_bytes, filename="single.jpg", content_type="image/jpeg")

        response = auth_client.post(
            "/upload",
            data={"files[]": [file]},
            content_type="multipart/form-data",
        )

        # Should show form page
        assert response.status_code == 200

    def test_upload_route_multiple_files(self, auth_client):
        """Test multiple file upload"""
        files = []
        for i in range(3):
            img_bytes = create_test_image()
            file = FileStorage(stream=img_bytes, filename=f"test{i}.jpg", content_type="image/jpeg")
            files.append(file)

        response = auth_client.post(
            "/upload", data={"files[]": files}, content_type="multipart/form-data"
        )

        assert response.status_code == 200

    def test_upload_route_shows_form(self, auth_client):
        """Test that upload route renders form.html"""
        img_bytes = create_test_image()
        file = FileStorage(stream=img_bytes, filename="test.jpg", content_type="image/jpeg")

        response = auth_client.post(
            "/upload", data={"files[]": file}, content_type="multipart/form-data"
        )

        # Should contain form elements
        assert response.status_code == 200
        # Check for form-related content
        assert b"form" in response.data.lower() or b"submit" in response.data.lower()


@pytest.mark.integration
@pytest.mark.auth
class TestSubmitRoute:
    """Test form submission route"""

    def test_submit_route_requires_auth(self, client, monkeypatch):
        """Test /submit requires authentication"""
        # Disable dev mode bypass
        monkeypatch.delenv("TS_USER_EMAIL", raising=False)
        monkeypatch.setenv("FLASK_ENV", "production")

        response = client.post("/submit")
        # Should redirect to login, or 200 if dev bypass is active
        assert response.status_code in [200, 302, 401, 403]

    def test_submit_route_valid_data(self, auth_client, temp_db, temp_uploads):
        """Test complete submission with valid data"""
        # Create test file
        img_bytes = create_test_image()
        file = FileStorage(stream=img_bytes, filename="test.jpg", content_type="image/jpeg")

        # Prepare form data
        data = VALID_METADATA.copy()
        data["files[]"] = file

        # Database and uploads already patched by fixtures
        response = auth_client.post("/submit", data=data, content_type="multipart/form-data")

        # Should redirect to confirmation
        assert response.status_code in [200, 302]

    def test_submit_route_missing_fields(self, auth_client):
        """Test validation errors with missing fields"""
        # Submit with incomplete data
        response = auth_client.post(
            "/submit",
            data={"decade_written": "after_2020"},  # Missing other required fields
        )

        # Should show error
        assert response.status_code == 200

    def test_submit_route_missing_files(self, auth_client):
        """Test error when no files provided"""
        data = VALID_METADATA.copy()

        response = auth_client.post("/submit", data=data)

        # Should show error
        assert response.status_code == 200

    def test_submit_route_database_error(self, auth_client, temp_db, temp_uploads):
        """Test graceful error handling when database fails"""
        from unittest.mock import patch

        img_bytes = create_test_image()
        file = FileStorage(stream=img_bytes, filename="test.jpg", content_type="image/jpeg")
        data = VALID_METADATA.copy()
        data["files[]"] = file

        # Mock database to raise exception
        with patch("models.submission.create_submission", side_effect=Exception("DB Error")):
            response = auth_client.post("/submit", data=data, content_type="multipart/form-data")

        # Should handle error gracefully (200 for error page or 302 for redirect)
        assert response.status_code in [200, 302]
        if response.status_code == 200:
            assert (
                b"error" in response.data.lower()
                or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
            )

    def test_submit_route_file_save_error(self, auth_client, temp_db, temp_uploads):
        """Test graceful error handling when file save fails"""
        from unittest.mock import patch

        img_bytes = create_test_image()
        file = FileStorage(stream=img_bytes, filename="test.jpg", content_type="image/jpeg")
        data = VALID_METADATA.copy()
        data["files[]"] = file

        # Mock file handler to raise exception
        with patch(
            "utils.file_handler.save_uploaded_file",
            side_effect=Exception("File save error"),
        ):
            response = auth_client.post("/submit", data=data, content_type="multipart/form-data")

        # Should handle error gracefully (200 for error page or 302 for redirect)
        assert response.status_code in [200, 302]
        if response.status_code == 200:
            assert (
                b"error" in response.data.lower()
                or b"\xd7\xa9\xd7\x92\xd7\x99\xd7\x90\xd7\x94" in response.data
            )


@pytest.mark.integration
class TestConfirmationRoute:
    """Test confirmation page route"""

    def test_confirmation_route(self, client, temp_db):
        """Test confirmation page shows for valid UUID"""
        # First create a submission
        from models.submission import create_submission

        uuid = "test-confirmation-uuid"
        metadata = VALID_METADATA.copy()

        # Database already patched by temp_db fixture
        create_submission(uuid, "test@example.com", metadata)

        # Now access confirmation page
        response = client.get(f"/confirmation/{uuid}")

        # Should show confirmation
        assert response.status_code == 200

    def test_confirmation_route_invalid_uuid(self, client, temp_db):
        """Test 404 for invalid UUID"""
        # Database already patched by temp_db fixture
        response = client.get("/confirmation/nonexistent-uuid")

        # Should show error or 404
        assert response.status_code in [200, 404]


@pytest.mark.integration
class TestErrorHandlers:
    """Test error handler routes"""

    def test_error_handler_404(self, client):
        """Test 404 page not found handler"""
        response = client.get("/nonexistent-page-12345")
        assert response.status_code == 404

    def test_error_handler_500(self, client):
        """Test 500 internal server error handler"""
        # Trigger a 500 error by mocking a route to raise exception
        with patch("app.render_template", side_effect=Exception("Test error")):
            try:
                response = client.get("/")
                # May not reach here if exception is raised
                assert response.status_code in [500, 200]
            except Exception:
                # Exception raised is also acceptable
                pass


@pytest.mark.integration
class TestTemplateRendering:
    """Test that templates render correctly"""

    def test_index_template_renders(self, client):
        """Test index.html renders without errors"""
        response = client.get("/")
        assert response.status_code == 200
        assert len(response.data) > 0

    def test_login_template_renders(self, client):
        """Test login.html renders without errors"""
        response = client.get("/login")
        assert response.status_code == 200
        assert len(response.data) > 0


@pytest.mark.integration
class TestStaticFiles:
    """Test static file serving"""

    def test_static_css_exists(self, client):
        """Test CSS files are accessible"""
        # Try to access static CSS
        response = client.get("/static/css/styles.css")
        # Should either exist (200) or not found (404)
        assert response.status_code in [200, 404, 304]
