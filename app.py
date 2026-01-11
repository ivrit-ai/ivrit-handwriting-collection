"""
Hebrew Handwriting Collection Web Application
Main Flask application
"""
import uuid

from flask import Flask, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

import config
from models.submission import add_file, create_submission, get_submission, init_db
from routes import auth
from routes.auth import init_oauth, login_required
from utils.file_handler import save_uploaded_file, validate_uploaded_file
from utils.validators import validate_form_data

# Initialize Flask app
app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_FILE_SIZE
app.config["LICENSE_URL"] = config.LICENSE_URL

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Initialize Google OAuth (skip if OAuth not configured)
if config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET:
    init_oauth(app)

# Register auth blueprint
app.register_blueprint(auth.bp)

# Initialize database on first run
try:
    init_db()
except Exception as e:
    print(f"Database initialization warning: {e}")


@app.route("/")
def index():
    """Landing page with upload interface"""
    return render_template("index.html", license_url=config.LICENSE_URL)


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    """Handle file uploads and show metadata form"""
    # Get uploaded files
    files = request.files.getlist("files[]")

    if not files or len(files) == 0 or files[0].filename == "":
        return render_template("error.html", errors=["לא נבחרו קבצים להעלאה"])

    # Validate all files
    validated_files = []
    errors = []

    for file in files:
        if file.filename:  # Skip empty file inputs
            validation = validate_uploaded_file(file)
            if validation["valid"]:
                validated_files.append(file)
            else:
                errors.append(validation["error"])

    if errors:
        return render_template("error.html", errors=errors)

    if not validated_files:
        return render_template("error.html", errors=["לא נמצאו קבצים תקינים"])

    # Store files temporarily in session (just count and names for display)
    session["file_count"] = len(validated_files)
    session["file_names"] = [f.filename for f in validated_files]

    # Store files in a temporary location or keep them in memory
    # For simplicity, we'll process them after form submission
    # Store file data in session (this is a simplification - in production, use temp storage)

    return render_template(
        "form.html",
        file_count=len(validated_files),
        file_names=[f.filename for f in validated_files],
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
    # Validate form data
    validation = validate_form_data(request.form)

    if not validation["valid"]:
        return render_template("error.html", errors=validation["errors"])

    # Get files again from request
    files = request.files.getlist("files[]")

    if not files or len(files) == 0 or files[0].filename == "":
        return render_template("error.html", errors=["לא נמצאו קבצים להעלאה"])

    # Generate submission UUID
    submission_uuid = str(uuid.uuid4())

    # Get user email from session
    user_email = session.get("user_email")

    try:
        # Create submission record with user email
        submission_id = create_submission(submission_uuid, user_email, request.form)

        # Save each file
        file_index = 0
        for file in files:
            if file.filename:  # Skip empty file inputs
                validation = validate_uploaded_file(file)
                if validation["valid"]:
                    # Save file to filesystem
                    file_info = save_uploaded_file(file, submission_uuid, file_index)

                    # Add file record to database
                    add_file(submission_id, file_info)

                    file_index += 1

        # Clear session data
        session.pop("file_count", None)
        session.pop("file_names", None)

        # Redirect to confirmation page
        return redirect(url_for("confirmation", submission_uuid=submission_uuid))

    except Exception as e:
        print(f"Error during submission: {e}")
        return render_template("error.html", errors=[f"שגיאה בשמירת הנתונים: {str(e)}"])


@app.route("/confirmation/<submission_uuid>")
def confirmation(submission_uuid):
    """Show confirmation page after successful submission"""
    # Optionally verify submission exists
    submission = get_submission(submission_uuid)

    if not submission:
        return render_template("error.html", errors=["ההגשה לא נמצאה"])

    return render_template(
        "confirmation.html", submission_uuid=submission_uuid, file_count=len(submission["files"])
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
