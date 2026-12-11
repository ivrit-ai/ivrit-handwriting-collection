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
FLASK_ENV=development TS_USER_EMAIL=local@test.com DEBUG=true uv run -- python -m uvicorn app:app --host 127.0.0.1 --port 8120 --reload
```

The app will be available at http://127.0.0.1:8120

Submissions are stored in S3, so the `S3_*` variables below must be set even
locally. Fetch a set pointed at a non-production channel with the xhost MCP
tool `get_blob_credentials`; reaching a bucket from outside the container also
requires the console's external-access toggle to be on.

### Environment Variables for Local Development

- `FLASK_ENV=development` - Enables development mode
- `TS_USER_EMAIL=local@test.com` - Sets a fake user email to bypass Google OAuth
- `DEBUG=true` - Required over plain HTTP; otherwise session cookies are
  `Secure`-only and login silently fails
- `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`,
  `S3_REGION` - Object store holding submissions
- `LOG_LEVEL` - Defaults to `INFO`; `DEBUG` also turns on botocore's very
  verbose request logging
- `AWS_REPLICATION_BUCKET` - Destination AWS bucket (production:
  `ocr-raw-donated`)
- `AWS_REPLICATION_REGION` - Destination region (defaults to `eu-north-1`)
- `AWS_REPLICATION_ACCESS_KEY_ID`, `AWS_REPLICATION_SECRET_ACCESS_KEY` - AWS
  IAM credentials; store these as xhostd secrets, not plain variables

When all three required AWS replication settings are present, a background
worker scans completed submissions on startup and every five minutes. It copies
missing objects to AWS, never overwrites existing objects, and verifies their
contents using SHA-256 before recording a marker under `.aws-replicated/` in
the xhostd bucket. Failed copies remain in xhostd and are retried. The source
objects are never deleted. Existing matching AWS objects are verified on the
first scan, which can take time and incur transfer costs. Markers prevent
subsequent scans from rechecking objects deleted or modified in AWS.

The AWS IAM identity needs `s3:ListBucket` on the destination bucket and
`s3:GetObject` and `s3:PutObject` on its objects. Failures and conflicts are
logged. If AWS settings are missing, replication is disabled and a warning is
logged; submissions continue to be stored in xhostd.
Each scan logs checked, already verified, newly verified and failed submission
counts and duration. Its latest result is stored in
`.aws-replication-status.json` in the xhostd bucket, including scan timestamps,
counts and a sanitized error category. An incomplete scan's counts are partial;
the record cannot be updated if xhostd storage itself is unavailable. A stale
record may indicate that the worker has stopped. No external alert is configured.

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
- `utils/blob_storage.py` - S3 client and object helpers
- `utils/json_storage.py` - Submission metadata and statistics
- `Dockerfile` - Image built by xhost on every deploy

## Deployment

Hosted on xhost as app `ivrit-handwriting-collection` (docker template). The
container filesystem is ephemeral, so all submissions live in the channel's S3
bucket under `{user_uuid}/{submission_uuid}/`, alongside two special keys:

- `stats.json` - Aggregate contributor and page counters, updated incrementally
  on submit. Recomputing it means walking every object, so it is stored rather
  than derived at startup.
- `.tmp/` - Files staged between the upload step and the metadata form. Swept
  after 24 hours by `sweep_abandoned_staging()`, since uploads that are never
  submitted would otherwise consume quota forever.

## Testing

```bash
uv run pytest
```

## Code Style

The project uses:
- Black for formatting
- Ruff for linting
