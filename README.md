# Hebrew Handwriting Collection Web Application

A mobile-first web application for collecting Hebrew handwritten pages to support OCR/HTR model training, released under the ivrit.ai open-data license.

## Overview

This application allows anonymous users to upload images of Hebrew handwriting along with structured metadata. The collected data will be used for training and improving optical character recognition (OCR) and handwritten text recognition (HTR) models for Hebrew text.

## Features

- **Anonymous submissions** - No user accounts or personal information required
- **Multiple file uploads** - Support for JPG, PNG, HEIC, and PDF files (up to 100 MB each)
- **Mobile camera capture** - Direct camera integration for iOS and Android devices
- **Structured metadata collection** - Required fields for decade written, writer age, gender, language, and legibility
- **HEIC format support** - Automatic conversion of iOS HEIC images to JPG
- **PDF support** - Accept PDF documents containing handwritten pages
- **Mobile-first design** - Responsive interface optimized for smartphones and tablets
- **RTL support** - Right-to-left layout for Hebrew text
- **CSRF protection** - Secure form submissions

## Tech Stack

- **Backend**: Python 3.8+ with Flask
- **Frontend**: Plain HTML5, CSS3, JavaScript (no framework)
- **Database**: SQLite
- **Image Processing**: Pillow, pillow-heif
- **PDF Processing**: PyPDF2

## Project Structure

```
OCR_ivrit/
├── app.py                      # Main Flask application
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── README.md                   # This file
│
├── models/
│   └── submission.py           # Database operations
│
├── utils/
│   ├── file_handler.py         # File upload/conversion utilities
│   └── validators.py           # Form validation logic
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
│   ├── index.html              # Landing/upload page
│   ├── form.html               # Metadata collection form
│   ├── confirmation.html       # Success page
│   └── error.html              # Error page
│
├── uploads/                    # File storage directory
└── database/
    ├── schema.sql              # SQLite schema
    └── submissions.db          # Database file (auto-created)
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or download the project**
   ```bash
   cd C:\Users\Yanir\Dropbox\Projects\OCR_ivrit
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**

   On Windows:
   ```bash
   venv\Scripts\activate
   ```

   On Mac/Linux:
   ```bash
   source venv/bin/activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Initialize the database**
   ```bash
   python models/submission.py
   ```

### Development Setup (Optional)

For contributing or development, install additional tools:

1. **Install development dependencies**
   ```bash
   pip install -r requirements-dev.txt
   ```

2. **Install pre-commit hooks**
   ```bash
   pre-commit install
   ```

   This will automatically run code formatting and linting before each commit.

3. **Manually run linters**
   ```bash
   # Format code with black
   black .

   # Check and fix code with ruff
   ruff check . --fix

   # Run all pre-commit hooks manually
   pre-commit run --all-files
   ```

**Linting Tools:**
- **Black**: Code formatter (line length: 100)
- **Ruff**: Fast Python linter (replaces flake8, isort, pyupgrade)
- **Pre-commit**: Automatic checks before commits

## Running the Application

### Development Server

1. **Activate the virtual environment** (if not already activated)
   ```bash
   venv\Scripts\activate  # Windows
   ```

2. **Run the Flask application**
   ```bash
   python app.py
   ```

3. **Open your browser** and navigate to:
   ```
   http://127.0.0.1:5000
   ```

### Access from Mobile Devices

To test on mobile devices connected to the same network:

1. Find your computer's local IP address:
   - Windows: `ipconfig` (look for IPv4 Address)
   - Mac/Linux: `ifconfig` or `ip addr`

2. On your mobile device, open the browser and navigate to:
   ```
   http://YOUR_IP_ADDRESS:5000
   ```
   Example: `http://192.168.1.100:5000`

## Configuration

Edit `config.py` to customize settings:

```python
# File upload settings
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic', '.pdf'}

# Paths
UPLOAD_FOLDER = 'uploads'
DATABASE_PATH = 'database/submissions.db'

# License URL
LICENSE_URL = 'https://www.ivrit.ai/en/the-license/'
```

## Usage Guide

### For Contributors

1. **Landing Page**
   - Read the guidelines for uploading handwriting samples
   - Click "בחר קבצים" (Select Files) or "צלם עם המצלמה" (Take Photo) on mobile
   - Select or capture multiple images of handwritten pages

2. **Metadata Form**
   - Fill in all required fields:
     - Decade when the text was written
     - Writer's age at time of writing
     - Writer's gender
     - Native language
     - Handwriting legibility (1-10 scale)
   - Optionally add notes about the handwriting
   - Check the consent box agreeing to the ivrit.ai license

3. **Confirmation**
   - Receive confirmation of successful submission
   - Option to submit more pages
   - Share the project with others

### For Administrators

**View submissions in the database:**

```bash
sqlite3 database/submissions.db

# View all submissions
SELECT * FROM submissions;

# View all uploaded files
SELECT * FROM files;

# Get submission count
SELECT COUNT(*) FROM submissions;

# Exit SQLite
.quit
```

**Access uploaded files:**

Files are stored in: `uploads/YYYY/MM/DD/`

**Backup the database:**

```bash
# Copy the database file
copy database\submissions.db database\submissions_backup.db
```

**Export metadata to CSV:**

```bash
sqlite3 database/submissions.db
.headers on
.mode csv
.output submissions_export.csv
SELECT * FROM submissions;
.quit
```

## File Storage

Files are organized by upload date:

```
uploads/
├── 2026/
│   ├── 01/
│   │   └── 10/
│   │       ├── {uuid}_0.jpg
│   │       ├── {uuid}_1.png
│   │       └── {uuid}_2.pdf
```

**File naming convention:** `{submission_uuid}_{file_index}.{extension}`

## Database Schema

### submissions table

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| submission_uuid | TEXT | Unique submission identifier |
| created_at | TIMESTAMP | Submission timestamp |
| decade_written | TEXT | When text was written |
| writer_age_range | TEXT | Writer's age |
| writer_gender | TEXT | Writer's gender |
| native_language | TEXT | Writer's native language |
| legibility_score | INTEGER | Readability (1-10) |
| consent_given | BOOLEAN | License agreement |
| additional_notes | TEXT | Optional notes |

### files table

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| submission_id | INTEGER | Foreign key to submissions |
| original_filename | TEXT | Original filename |
| stored_filename | TEXT | Stored filename |
| file_extension | TEXT | File extension |
| file_size | INTEGER | File size in bytes |
| mime_type | TEXT | MIME type |
| uploaded_at | TIMESTAMP | Upload timestamp |

## Testing

### Manual Testing Checklist

- [ ] Upload single JPG file
- [ ] Upload multiple files at once
- [ ] Upload HEIC file from iPhone
- [ ] Upload PDF document
- [ ] Test file size limit (try uploading >100 MB)
- [ ] Test unsupported file format
- [ ] Submit form with missing fields
- [ ] Submit form with invalid data
- [ ] Test on mobile device (iOS)
- [ ] Test on mobile device (Android)
- [ ] Test camera capture
- [ ] Test drag-and-drop upload
- [ ] Verify database entries
- [ ] Verify file storage

### End-to-End Test

1. Open application in browser
2. Select 3 test images
3. Verify file preview shows all 3 files
4. Click "המשך למילוי פרטים" (Continue to Form)
5. Fill all required fields
6. Check consent checkbox
7. Click "שלח את ההגשה" (Submit)
8. Verify confirmation page appears
9. Check database: `sqlite3 database/submissions.db "SELECT * FROM submissions;"`
10. Check uploads folder for files

## Troubleshooting

### Database Errors

**Issue:** "Database is locked"
- **Solution:** Close any SQLite browser/viewer that might have the database open

**Issue:** "Table doesn't exist"
- **Solution:** Run `python models/submission.py` to initialize the database

### File Upload Issues

**Issue:** HEIC files not converting
- **Solution:** Ensure `pillow-heif` is installed: `pip install pillow-heif`

**Issue:** "File too large" error
- **Solution:** Check that file is under 100 MB or adjust `MAX_FILE_SIZE` in config.py

**Issue:** PDF upload fails
- **Solution:** Ensure `PyPDF2` is installed: `pip install PyPDF2`

### Mobile Device Access

**Issue:** Can't access from mobile
- **Solution:**
  1. Ensure computer and mobile are on same Wi-Fi network
  2. Check firewall isn't blocking port 5000
  3. Use computer's IP address, not localhost

## Security Considerations

- **CSRF Protection**: Enabled via Flask-WTF
- **File Validation**: Extension and MIME type checking
- **Size Limits**: 100 MB per file enforced
- **No Personal Data**: Anonymous submissions only
- **Secure Filenames**: Using werkzeug's secure_filename

## License

This project collects data under the [ivrit.ai open-data license](https://www.ivrit.ai/en/the-license/).

All code is provided as-is for the purpose of collecting Hebrew handwriting data for open research.

## Future Enhancements

- Admin dashboard for viewing submissions
- Export metadata to CSV
- Bulk download of submissions
- Image thumbnail generation
- Duplicate detection via file hashing
- Rate limiting per IP
- PDF page extraction to images
- Multi-language interface (English option)

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the database and log files
3. Contact the project maintainers

## Contributing

To contribute handwriting samples:
1. Visit the application homepage
2. Follow the upload instructions
3. Share with friends and family who write in Hebrew!

Target: 10-20 pages per unique writer

---

**Version:** 1.0.0
**Last Updated:** January 2026
