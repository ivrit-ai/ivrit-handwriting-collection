"""
Hebrew Handwriting Collection Web Application
Main Flask application
"""
import logging
import os
import shutil
import tempfile
import uuid

from flask import Flask, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

import config
from routes import auth
from routes.auth import init_oauth, login_required
from utils.browser_metadata import capture_browser_metadata
from utils.file_handler import validate_uploaded_file
from utils.json_storage import create_submission_directory, get_submission_by_uuid, save_desc_json
from utils.user_uuid import email_to_user_uuid
from utils.validators import validate_form_data

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_REQUEST_SIZE
app.config["LICENSE_URL"] = config.LICENSE_URL

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Initialize Google OAuth (skip if OAuth not configured)
if config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET:
    init_oauth(app)

# Register auth blueprint
app.register_blueprint(auth.bp)


@app.route("/")
def index():
    """Landing page with upload interface"""
    return render_template("index.html", license_url=config.LICENSE_URL)


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    """Handle file uploads and show metadata form"""
    logger.info("Upload request received")

    # Get uploaded files
    files = request.files.getlist("files[]")
    logger.debug(f"Files received: {len(files)} files")

    if not files or len(files) == 0 or files[0].filename == "":
        logger.warning("No files in request")
        return render_template("error.html", errors=["לא נבחרו קבצים להעלאה"])

    # Validate all files
    validated_files = []
    errors = []

    for file in files:
        if file.filename:  # Skip empty file inputs
            validation = validate_uploaded_file(file)
            if validation["valid"]:
                validated_files.append(file)
                logger.debug(f"File validated: {file.filename}")
            else:
                errors.append(validation["error"])
                logger.warning(f"File validation failed: {file.filename} - {validation['error']}")

    if errors:
        return render_template("error.html", errors=errors)

    if not validated_files:
        return render_template("error.html", errors=["לא נמצאו קבצים תקינים"])

    # Create a temporary upload ID and directory
    temp_upload_id = str(uuid.uuid4())
    temp_dir = os.path.join(tempfile.gettempdir(), "ocr_uploads", temp_upload_id)
    os.makedirs(temp_dir, exist_ok=True)
    logger.info(f"Created temp directory: {temp_dir}")

    # Save files to temp directory
    file_names = []
    for idx, file in enumerate(validated_files):
        temp_path = os.path.join(temp_dir, f"{idx}_{file.filename}")
        file.save(temp_path)
        file_names.append(file.filename)
        logger.debug(f"Saved temp file: {temp_path}")

    # Store temp upload info in session
    session["temp_upload_id"] = temp_upload_id
    session["file_count"] = len(validated_files)
    session["file_names"] = file_names

    logger.info(
        f"Upload complete: {len(validated_files)} files saved to temp, upload_id={temp_upload_id}"
    )

    return render_template(
        "form.html",
        file_count=len(validated_files),
        file_names=file_names,
        license_url=config.LICENSE_URL,
        decades=config.VALID_DECADES,
        age_ranges=config.VALID_AGE_RANGES,
        genders=config.VALID_GENDERS,
        languages=config.VALID_LANGUAGES,
    )


@app.route("/submit", methods=["POST"])
@login_required
def submit():
    """Process form submission and save files"""
    logger.info("Submit request received")

    # Validate form data
    validation = validate_form_data(request.form)

    if not validation["valid"]:
        logger.warning(f"Form validation failed: {validation['errors']}")
        return render_template("error.html", errors=validation["errors"])

    # Get temp upload info from session
    temp_upload_id = session.get("temp_upload_id")
    file_names = session.get("file_names", [])

    logger.debug(f"Session data: temp_upload_id={temp_upload_id}, file_names={file_names}")

    if not temp_upload_id:
        logger.error("No temp_upload_id in session")
        return render_template("error.html", errors=["לא נמצאו קבצים להעלאה. אנא התחל מחדש."])

    # Check temp directory exists
    temp_dir = os.path.join(tempfile.gettempdir(), "ocr_uploads", temp_upload_id)
    if not os.path.exists(temp_dir):
        logger.error(f"Temp directory not found: {temp_dir}")
        return render_template("error.html", errors=["הקבצים פגו תוקף. אנא העלה מחדש."])

    # Get list of temp files
    temp_files = sorted(
        [f for f in os.listdir(temp_dir) if os.path.isfile(os.path.join(temp_dir, f))]
    )
    logger.debug(f"Temp files found: {temp_files}")

    if not temp_files:
        logger.error("No files in temp directory")
        return render_template("error.html", errors=["לא נמצאו קבצים להעלאה"])

    # Generate submission UUID
    submission_uuid = str(uuid.uuid4())

    # Get user email from session and generate user UUID
    user_email = session.get("user_email")
    user_uuid = email_to_user_uuid(user_email)

    logger.info(f"Processing submission: user_uuid={user_uuid}, submission_uuid={submission_uuid}")

    # Capture browser metadata
    browser_metadata = capture_browser_metadata()

    try:
        # Create submission directory
        submission_dir = create_submission_directory(user_uuid, submission_uuid)
        logger.debug(f"Created submission directory: {submission_dir}")

        # Move files from temp to final location and collect metadata
        files_metadata = []

        for file_index, temp_filename in enumerate(temp_files):
            temp_path = os.path.join(temp_dir, temp_filename)

            # Extract original filename (remove index prefix)
            original_filename = (
                temp_filename.split("_", 1)[1] if "_" in temp_filename else temp_filename
            )
            file_ext = os.path.splitext(original_filename)[1].lower()

            # Final filename: {index}{ext}
            stored_filename = f"{file_index}{file_ext}"
            final_path = os.path.join(submission_dir, stored_filename)

            # Move file
            shutil.move(temp_path, final_path)
            logger.debug(f"Moved file: {temp_path} -> {final_path}")

            # Get file info
            file_size = os.path.getsize(final_path)

            files_metadata.append(
                {
                    "original_filename": original_filename,
                    "stored_filename": stored_filename,
                    "file_extension": file_ext,
                    "file_size": file_size,
                    "mime_type": None,  # Could add mime detection if needed
                    "converted_filename": None,
                }
            )

        # Save desc.json with all metadata
        save_desc_json(
            submission_dir=submission_dir,
            user_email=user_email,
            form_metadata=dict(request.form),
            files_metadata=files_metadata,
            browser_metadata=browser_metadata,
        )
        logger.info(f"Saved desc.json for submission {submission_uuid}")

        # Clean up temp directory
        try:
            shutil.rmtree(temp_dir)
            logger.debug(f"Removed temp directory: {temp_dir}")
        except Exception as e:
            logger.warning(f"Failed to remove temp directory: {e}")

        # Clear session data
        session.pop("temp_upload_id", None)
        session.pop("file_count", None)
        session.pop("file_names", None)

        logger.info(f"Submission complete: {submission_uuid}")

        # Redirect to confirmation page
        return redirect(url_for("confirmation", submission_uuid=submission_uuid))

    except Exception as e:
        logger.exception(f"Error during submission: {e}")
        return render_template("error.html", errors=[f"שגיאה בשמירת הנתונים: {str(e)}"])


@app.route("/confirmation/<submission_uuid>")
def confirmation(submission_uuid):
    """Show confirmation page after successful submission"""
    # Load submission from JSON
    submission = get_submission_by_uuid(submission_uuid)

    if not submission:
        return render_template("error.html", errors=["ההגשה לא נמצאה"])

    return render_template(
        "confirmation.html",
        submission_uuid=submission_uuid,
        file_count=len(submission.get("files", [])),
    )


@app.errorhandler(413)
def file_too_large(e):
    """Handle file too large error"""
    max_size_mb = config.MAX_FILE_SIZE / (1024 * 1024)
    return (
        render_template(
            "error.html", errors=[f"הקובץ גדול מדי. הגודל המקסימלי המותר הוא {max_size_mb} MB"]
        ),
        413,
    )


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server error"""
    return (
        render_template("error.html", errors=["אירעה שגיאה פנימית. אנא נסה שוב מאוחר יותר."]),
        500,
    )


@app.errorhandler(404)
def not_found(e):
    """Handle page not found"""
    return render_template("error.html", errors=["העמוד לא נמצא"]), 404


@app.context_processor
def inject_config():
    """Inject config variables into all templates"""
    return {"app_name": config.APP_NAME, "license_url": config.LICENSE_URL}


if __name__ == "__main__":
    # Run development server
    app.run(debug=config.DEBUG, host="0.0.0.0", port=5000)
