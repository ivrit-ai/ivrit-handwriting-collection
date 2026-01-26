# Hebrew Handwriting Collection

A mobile-first web application for collecting Hebrew handwritten pages to support OCR/HTR model training, released under the ivrit.ai open-data license.

## Overview

This application allows authenticated users to upload images of Hebrew handwriting along with structured metadata. The collected data will be used for training and improving optical character recognition (OCR) and handwritten text recognition (HTR) models for Hebrew text.

## Features

- **Google OAuth authentication** - Secure login via Google account
- **Multiple file uploads** - Support for JPG, PNG, HEIC, and PDF files (up to 25 MB each, max 20 files)
- **Mobile camera capture** - Direct camera integration for iOS and Android devices
- **Structured metadata collection** - Decade written, writer age, gender, language, and legibility
- **HEIC format support** - Automatic conversion of iOS HEIC images to JPG
- **PDF support** - Accept PDF documents containing handwritten pages
- **Mobile-first design** - Responsive interface optimized for smartphones and tablets
- **RTL support** - Right-to-left layout for Hebrew text
- **JSON-based storage** - File-based storage organized by user and submission
- **Browser metadata capture** - Automatic collection of device info for research purposes

## Tech Stack

- **Backend**: Python 3.8+ with FastAPI
- **Authentication**: Google OAuth (manual implementation)
- **Frontend**: Plain HTML5, CSS3, JavaScript (no framework)
- **Storage**: JSON files (no database required)
- **Image Processing**: Pillow, pillow-heif
- **PDF Processing**: PyPDF2
- **Testing**: pytest with comprehensive test suite

## Project Structure

```
ivrit-handwriting-collection/
├── app.py                      # Main Flask application
├── config.py                   # Configuration settings
├── pyproject.toml              # Project dependencies (uv/pip)
├── requirements.txt            # Python dependencies
├── README.md                   # This file
│
├── routes/
│   └── auth.py                 # Google OAuth routes
│
├── utils/
│   ├── file_handler.py         # File upload/conversion utilities
│   ├── validators.py           # Form validation logic
│   ├── user_uuid.py            # Deterministic UUID from email
│   ├── browser_metadata.py     # Browser/device info capture
│   └── json_storage.py         # JSON file storage operations
│
├── static/
│   ├── css/
│   │   └── styles.css          # Mobile-first responsive styles
│   └── js/
│       ├── upload.js           # File upload handling
│       └── validation.js       # Client-side validation
│
├── templates/
│   ├── base.html               # Base template with RTL support
│   ├── landing.html            # Public landing page
│   ├── login.html              # Login page
│   ├── index.html              # Upload page (authenticated)
│   ├── form.html               # Metadata collection form
│   ├── confirmation.html       # Success page
│   └── error.html              # Error page
│
├── uploads/                    # File storage directory
│   └── {user_uuid}/
│       └── {submission_uuid}/
│           ├── desc.json       # Submission metadata
│           ├── 0.jpg           # Uploaded files
│           └── 1.png
│
└── tests/                      # Test suite
    ├── unit/                   # Unit tests
    ├── integration/            # Integration tests
    └── fixtures/               # Test data
```

## Installation

### Prerequisites

- Python 3.8 or higher
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/ivrit-ai/ivrit-handwriting-collection.git
   cd ivrit-handwriting-collection
   ```

2. **Install dependencies**

   With uv (recommended):
   ```bash
   uv sync
   ```

   Or with pip:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure Google OAuth**

   Create a `.env` file in the project root:
   ```env
   GOOGLE_CLIENT_ID=your_google_client_id
   GOOGLE_CLIENT_SECRET=your_google_client_secret
   SECRET_KEY=your_secret_key_here
   ```

   To get Google OAuth credentials:
   1. Go to [Google Cloud Console](https://console.cloud.google.com/)
   2. Create a new project or select existing
   3. Enable Google+ API
   4. Create OAuth 2.0 credentials
   5. Add `http://localhost:5000/auth/callback` to authorized redirect URIs

4. **Run the application**
   ```bash
   uv run python app.py
   # Or with pip: python app.py
   ```

5. **Open your browser** and navigate to:
   ```
   http://127.0.0.1:5000
   ```

### Development Setup

For contributing or development:

1. **Install dev dependencies**
   ```bash
   uv sync --dev
   ```

2. **Install pre-commit hooks**
   ```bash
   pre-commit install
   ```

3. **Run tests**
   ```bash
   uv run pytest
   ```

4. **Run linters**
   ```bash
   # Format code with black
   black .

   # Check and fix code with ruff
   ruff check . --fix
   ```

### Running Locally Without Google OAuth

For quick local testing without setting up Google OAuth credentials:

1. **Install dependencies**
   ```bash
   uv pip install -r requirements.txt
   ```

2. **On Windows only** - Install python-magic binaries:
   ```bash
   uv pip install python-magic-bin
   ```

3. **Run with local auth bypass**
   ```bash
   FLASK_ENV=development TS_USER_EMAIL=local@test.com uv run -- python -m uvicorn app:app --host 127.0.0.1 --port 8120 --reload
   ```

4. **Open your browser** at http://127.0.0.1:8120

This bypasses Google OAuth and uses `local@test.com` as the authenticated user.

## Configuration

Edit `config.py` or set environment variables:

```python
# File upload settings
MAX_FILES = 20                           # Maximum files per upload
MAX_FILE_SIZE = 25 * 1024 * 1024         # 25 MB per file
MAX_REQUEST_SIZE = 200 * 1024 * 1024     # 200 MB total request
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic', '.pdf'}

# Paths
UPLOAD_FOLDER = 'uploads'

# License URL
LICENSE_URL = 'https://www.ivrit.ai/en/the-license/'
```

## Usage Guide

### For Contributors

1. **Login** - Click "התחבר עם Google" to authenticate
2. **Upload** - Drag files or click to select (up to 20 files, 25 MB each)
3. **Fill Metadata**:
   - Decade when the text was written
   - Writer's age at time of writing
   - Writer's gender
   - Native language
   - Handwriting legibility (1-10 scale)
4. **Submit** - Check consent and submit
5. **Repeat** - Upload more samples!

### File Storage Structure

Files are organized by user and submission:

```
uploads/
└── {user_uuid}/                    # Deterministic UUID from email
    └── {submission_uuid}/          # Random UUID per submission
        ├── desc.json               # All metadata
        ├── 0.jpg                   # First file
        ├── 1.png                   # Second file
        └── 1_converted.jpg         # HEIC conversion (if applicable)
```

### desc.json Structure

Each submission contains a `desc.json` file with:

```json
{
  "version": "1.0",
  "created_at": "2026-01-19T14:30:00.000Z",
  "user": {
    "email": "user@example.com"
  },
  "form_metadata": {
    "decade_written": "1990_2000",
    "writer_age_range": "30_40",
    "writer_gender": "male",
    "native_language": "hebrew",
    "legibility_score": 8,
    "consent_given": true,
    "additional_notes": ""
  },
  "files": [
    {
      "original_filename": "page1.jpg",
      "stored_filename": "0.jpg",
      "file_extension": ".jpg",
      "file_size": 245678,
      "mime_type": "image/jpeg"
    }
  ],
  "browser": {
    "timestamp": "2026-01-19T14:30:00.000Z",
    "user_agent": "Mozilla/5.0...",
    "ip_address": "192.168.1.100",
    "accept_language": "he,en-US;q=0.9",
    "device_type": "desktop",
    "screen_size": {"width": 1920, "height": 1080},
    "timezone": "Asia/Jerusalem"
  }
}
```

## Testing

### Run Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=. --cov-report=html

# Run specific test file
uv run pytest tests/unit/test_validators.py

# Run with verbose output
uv run pytest -v
```

### Test Coverage

The project includes ~185 tests covering:
- Unit tests for validators, file handlers, config
- Integration tests for routes and auth flow
- End-to-end tests for complete user journeys

## Troubleshooting

### OAuth Issues

**Issue:** "OAuth error" or redirect issues
- **Solution:** Ensure redirect URI in Google Console matches exactly: `http://localhost:5000/auth/callback`

**Issue:** Missing credentials
- **Solution:** Check `.env` file has `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`

### File Upload Issues

**Issue:** HEIC files not converting
- **Solution:** Ensure `pillow-heif` is installed: `pip install pillow-heif`

**Issue:** "File too large" error
- **Solution:** Files must be under 25 MB each

**Issue:** "Too many files" error
- **Solution:** Maximum 20 files per upload

### Mobile Device Access

**Issue:** Can't access from mobile
- **Solution:**
  1. Ensure computer and mobile are on same Wi-Fi network
  2. Check firewall isn't blocking port 5000
  3. Use computer's IP address, not localhost

## Security

- **Google OAuth** - Secure authentication
- **CSRF Protection** - Enabled via Flask-WTF
- **File Validation** - Extension and size checking
- **Size Limits** - 25 MB per file, 200 MB total
- **Secure Filenames** - Using werkzeug's secure_filename

## License

This project collects data under the [ivrit.ai open-data license](https://www.ivrit.ai/en/the-license/).

## Contributing

### Contributing Code

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `uv run pytest`
5. Submit a pull request

### Contributing Handwriting Samples

1. Visit the application
2. Login with Google
3. Upload 10-20 pages per unique writer
4. Share with friends and family who write in Hebrew!

---

**Version:** 2.0.0
**Repository:** https://github.com/ivrit-ai/ivrit-handwriting-collection
