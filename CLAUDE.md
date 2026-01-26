# CLAUDE.md - Development Notes

## Quick Start (Local Development)

### Running Locally Without Google Auth

To run the app locally without setting up Google OAuth:

```bash
# Install dependencies
uv pip install -r requirements.txt

# On Windows only: install python-magic binaries
uv pip install python-magic-bin

# Run with local auth bypass
FLASK_ENV=development TS_USER_EMAIL=local@test.com uv run -- python -m uvicorn app:app --host 127.0.0.1 --port 8120 --reload
```

The app will be available at http://127.0.0.1:8120

### Environment Variables for Local Development

- `FLASK_ENV=development` - Enables development mode
- `TS_USER_EMAIL=local@test.com` - Sets a fake user email to bypass Google OAuth

### Common Issues

**python-magic errors on Windows:**
```
OSError: exception: access violation writing 0x0000000000000000
```
Solution: Install `python-magic-bin` which includes Windows binaries:
```bash
uv pip install python-magic-bin
```

## Project Structure

- `app.py` - Main FastAPI application
- `routes/auth.py` - Google OAuth routes (bypassed in dev mode)
- `utils/json_storage.py` - JSON file storage operations
- `uploads/` - File storage directory (user_uuid/submission_uuid/files)

## Testing

```bash
uv run pytest
```

## Code Style

The project uses:
- Black for formatting
- Ruff for linting
