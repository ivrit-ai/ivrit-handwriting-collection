"""
Hebrew Handwriting Collection Web Application
Main FastAPI application
"""
import asyncio
import hmac
import logging
import os
import secrets
import uuid
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime, timedelta

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

import config
from routes.auth import get_current_user, init_oauth
from routes.auth import router as auth_router
from utils import aws_replication, blob_storage
from utils.browser_metadata import capture_browser_metadata
from utils.file_handler import (
    count_pages,
    get_file_extension,
    get_mime_type,
    secure_filename,
    validate_uploaded_file_async,
)
from utils.json_storage import (
    get_submission_for_user,
    get_upload_statistics,
    save_desc_json,
    update_statistics_for_submission,
)
from utils.user_uuid import email_to_user_uuid
from utils.validators import validate_form_data

# Staging area for files awaiting the metadata form, cleared on submit
TEMP_PREFIX = ".tmp/"
STAGING_TTL = timedelta(hours=24)


def generate_csrf_token(session: dict) -> str:
    """Generate or retrieve CSRF token from session"""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf_token(session: dict, token: str) -> bool:
    """Validate CSRF token"""
    expected = session.get("csrf_token")
    if not expected or not token:
        return False
    return hmac.compare_digest(expected, token)


# Configure logging
logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(aws_replication.replication_worker())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


# Initialize FastAPI app
app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION, lifespan=lifespan)

# Add session middleware
app.add_middleware(
    SessionMiddleware,
    secret_key=config.SECRET_KEY,
    https_only=not config.DEBUG,  # Secure cookies in production
    same_site="lax",  # CSRF protection
)

# Mount static files if directory exists
static_dir = os.path.join(config.BASE_DIR, "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Setup Jinja2 templates
templates = Jinja2Templates(directory=os.path.join(config.BASE_DIR, "templates"))

# Add global template variables
templates.env.globals["app_name"] = config.APP_NAME
templates.env.globals["license_url"] = config.LICENSE_URL


def make_context(request: Request, **kwargs) -> dict:
    """Create template context with common variables including CSRF token"""
    csrf_token_value = generate_csrf_token(request.session)
    context = {
        "request": request,
        "session": request.session,
        "csrf_token": lambda: csrf_token_value,
    }
    context.update(kwargs)
    return context


# Initialize Google OAuth (skip if OAuth not configured)
if config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET:
    init_oauth()

# Include auth router
app.include_router(auth_router)


def sweep_abandoned_staging() -> None:
    """Drop files staged by uploads that never reached the submit step."""
    cutoff = datetime.now(UTC) - STAGING_TTL
    for obj in blob_storage.list_objects(TEMP_PREFIX):
        if obj["LastModified"] < cutoff:
            try:
                blob_storage.delete(obj["Key"])
                logger.info(f"Swept abandoned staged object: {obj['Key']}")
            except Exception as e:
                logger.warning(f"Failed to sweep staged object {obj['Key']}: {e}")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, user_email: str = Depends(get_current_user)):
    """Landing page with upload interface"""
    stats = get_upload_statistics()
    return templates.TemplateResponse(
        request,
        "index.html",
        make_context(
            request,
            license_url=config.LICENSE_URL,
            total_contributors=stats["total_contributors"],
            total_pages=stats["total_pages"],
        ),
    )


@app.post("/upload", response_class=HTMLResponse)
async def upload(
    request: Request,
    files: list[UploadFile] = File(..., alias="files[]"),
    user_email: str = Depends(get_current_user),
):
    """Handle file uploads and show metadata form"""
    logger.info("Upload request received")
    logger.debug(f"Files received: {len(files)} files")

    if not files or len(files) == 0 or (len(files) == 1 and files[0].filename == ""):
        logger.warning("No files in request")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["לא נבחרו קבצים להעלאה"]),
        )

    # Validate all files
    validated_files = []
    errors = []

    for file in files:
        if file.filename:  # Skip empty file inputs
            validation = await validate_uploaded_file_async(file)
            if validation["valid"]:
                validated_files.append(file)
                logger.debug(f"File validated: {file.filename}")
            else:
                errors.append(validation["error"])
                logger.warning(f"File validation failed: {file.filename} - {validation['error']}")

    if errors:
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=errors),
        )

    if not validated_files:
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["לא נמצאו קבצים תקינים"]),
        )

    sweep_abandoned_staging()

    # Stage files in the object store until the metadata form is submitted
    temp_upload_id = str(uuid.uuid4())
    staged = []
    file_names = []

    for idx, file in enumerate(validated_files):
        original_filename = secure_filename(file.filename)
        file_ext = get_file_extension(original_filename)
        stored_filename = f"{idx}{file_ext}"

        content = await file.read()
        blob_storage.put_bytes(f"{TEMP_PREFIX}{temp_upload_id}/{stored_filename}", content)

        staged.append(
            {
                "original_filename": original_filename,
                "stored_filename": stored_filename,
                "file_extension": file_ext,
                "file_size": len(content),
                "mime_type": get_mime_type(content),
                "page_count": count_pages(content, file_ext),
                "converted_filename": None,
            }
        )
        file_names.append(file.filename)
        logger.debug(f"Staged file: {stored_filename} ({len(content)} bytes)")

    blob_storage.put_json(f"{TEMP_PREFIX}{temp_upload_id}/meta.json", staged)

    # Store temp upload info in session
    request.session["temp_upload_id"] = temp_upload_id
    request.session["file_count"] = len(validated_files)
    request.session["file_names"] = file_names

    logger.info(f"Upload complete: {len(validated_files)} files staged, upload_id={temp_upload_id}")

    return templates.TemplateResponse(
        request,
        "form.html",
        make_context(
            request,
            file_count=len(validated_files),
            file_names=file_names,
            license_url=config.LICENSE_URL,
            decades=config.VALID_DECADES,
            age_ranges=config.VALID_AGE_RANGES,
            genders=config.VALID_GENDERS,
            languages=config.VALID_LANGUAGES,
        ),
    )


@app.post("/submit")
async def submit(
    request: Request,
    decade_written: str = Form(...),
    writer_age_range: str = Form(...),
    writer_gender: str = Form(...),
    native_language: str = Form(...),
    legibility_score: str = Form(...),
    consent_given: str = Form(None),
    additional_notes: str = Form(""),
    screen_width: str = Form(None),
    screen_height: str = Form(None),
    timezone: str = Form(None),
    user_email: str = Depends(get_current_user),
):
    """Process form submission and save files"""
    logger.info("Submit request received")

    # Build form data dict for validation
    form_data = {
        "decade_written": decade_written,
        "writer_age_range": writer_age_range,
        "writer_gender": writer_gender,
        "native_language": native_language,
        "legibility_score": legibility_score,
        "consent_given": consent_given,
        "additional_notes": additional_notes,
    }

    # Validate form data
    validation = validate_form_data(form_data)

    if not validation["valid"]:
        logger.warning(f"Form validation failed: {validation['errors']}")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=validation["errors"]),
        )

    # Get temp upload info from session
    temp_upload_id = request.session.get("temp_upload_id")
    file_names = request.session.get("file_names", [])

    logger.debug(f"Session data: temp_upload_id={temp_upload_id}, file_names={file_names}")

    if not temp_upload_id:
        logger.error("No temp_upload_id in session")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["לא נמצאו קבצים להעלאה. אנא התחל מחדש."]),
        )

    staged = blob_storage.get_json(f"{TEMP_PREFIX}{temp_upload_id}/meta.json")

    if not staged:
        logger.error(f"Staged upload not found: {temp_upload_id}")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["הקבצים פגו תוקף. אנא העלה מחדש."]),
        )

    # Generate submission UUID
    submission_uuid = str(uuid.uuid4())

    # Get user email from session and generate user UUID
    user_uuid = email_to_user_uuid(user_email)

    logger.info(f"Processing submission: user_uuid={user_uuid}, submission_uuid={submission_uuid}")

    # Capture browser metadata
    browser_metadata = capture_browser_metadata(
        request,
        screen_width=screen_width,
        screen_height=screen_height,
        timezone=timezone,
    )

    try:
        # Determined before the copy, while the user's prefix is still empty
        new_contributor = not blob_storage.prefix_exists(f"{user_uuid}/")

        # Promote staged objects to their permanent keys
        files_metadata = []

        for item in staged:
            stored_filename = item["stored_filename"]
            blob_storage.copy(
                f"{TEMP_PREFIX}{temp_upload_id}/{stored_filename}",
                f"{user_uuid}/{submission_uuid}/{stored_filename}",
            )
            files_metadata.append(item)
            logger.debug(f"Stored file: {user_uuid}/{submission_uuid}/{stored_filename}")

        # Save desc.json with all metadata
        save_desc_json(
            user_uuid=user_uuid,
            submission_uuid=submission_uuid,
            user_email=user_email,
            form_metadata=form_data,
            files_metadata=files_metadata,
            browser_metadata=browser_metadata,
        )
        logger.info(f"Saved desc.json for submission {submission_uuid}")

        update_statistics_for_submission(
            new_contributor=new_contributor,
            pages_added=sum(f.get("page_count", 0) for f in files_metadata),
        )

        # Clean up staged objects
        for key in blob_storage.list_keys(f"{TEMP_PREFIX}{temp_upload_id}/"):
            try:
                blob_storage.delete(key)
            except Exception as e:
                logger.warning(f"Failed to remove staged object {key}: {e}")

        # Clear session data
        request.session.pop("temp_upload_id", None)
        request.session.pop("file_count", None)
        request.session.pop("file_names", None)

        logger.info(f"Submission complete: {submission_uuid}")

        # Redirect to confirmation page
        return RedirectResponse(
            url=f"/confirmation/{submission_uuid}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    except Exception as e:
        logger.exception(f"Error during submission: {e}")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=[f"שגיאה בשמירת הנתונים: {str(e)}"]),
        )


@app.get("/confirmation/{submission_uuid}", response_class=HTMLResponse)
async def confirmation(
    request: Request,
    submission_uuid: str,
    user_email: str = Depends(get_current_user),
):
    """Show confirmation page after successful submission"""
    submission = get_submission_for_user(email_to_user_uuid(user_email), submission_uuid)

    if not submission:
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["ההגשה לא נמצאה"]),
        )

    return templates.TemplateResponse(
        request,
        "confirmation.html",
        make_context(
            request,
            submission_uuid=submission_uuid,
            file_count=len(submission.get("files", [])),
        ),
    )


def make_error_context(request: Request, **kwargs) -> dict:
    """Create template context for error handlers where session may not be available"""
    session = getattr(request, "session", {})
    csrf_token_value = session.get("csrf_token", "")
    context = {
        "request": request,
        "session": session,
        "csrf_token": lambda: csrf_token_value,
    }
    context.update(kwargs)
    return context


# Exception handlers
@app.exception_handler(413)
async def file_too_large(request: Request, exc):
    """Handle file too large error"""
    max_size_mb = config.MAX_FILE_SIZE / (1024 * 1024)
    return templates.TemplateResponse(
        request,
        "error.html",
        make_error_context(
            request, errors=[f"הקובץ גדול מדי. הגודל המקסימלי המותר הוא {max_size_mb} MB"]
        ),
        status_code=413,
    )


@app.exception_handler(500)
async def internal_error(request: Request, exc):
    """Handle internal server error"""
    return templates.TemplateResponse(
        request,
        "error.html",
        make_error_context(request, errors=["אירעה שגיאה פנימית. אנא נסה שוב מאוחר יותר."]),
        status_code=500,
    )


@app.exception_handler(404)
async def not_found(request: Request, exc):
    """Handle page not found"""
    return templates.TemplateResponse(
        request,
        "error.html",
        make_error_context(request, errors=["העמוד לא נמצא"]),
        status_code=404,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8120)
