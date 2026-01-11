"""
Authentication routes for Google OAuth
"""
import os
from functools import wraps

from authlib.integrations.flask_client import OAuth
from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

bp = Blueprint("auth", __name__)

oauth = OAuth()


def login_required(f):
    """Decorator to require login for routes"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Skip authentication in development mode if TS_USER_EMAIL is set
        in_dev = os.environ.get("FLASK_ENV") == "development"
        if in_dev and os.environ.get("TS_USER_EMAIL"):
            session["user_email"] = os.environ["TS_USER_EMAIL"]

        if "user_email" not in session:
            # Store the requested URL in session
            session["next_url"] = request.url
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)

    return decorated_function


def init_oauth(app):
    """Initialize OAuth with the Flask app"""
    oauth.init_app(app)

    # Configure Google OAuth
    google = oauth.register(
        name="google",
        client_id=os.environ.get("GOOGLE_CLIENT_ID"),
        client_secret=os.environ.get("GOOGLE_CLIENT_SECRET"),
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

    return google


@bp.route("/login")
def login():
    """Login page"""
    return render_template("login.html", license_url=current_app.config.get("LICENSE_URL"))


@bp.route("/authorize")
def authorize():
    """Initiate Google OAuth flow"""
    # Store the next URL if not already in session
    if "next_url" not in session:
        session["next_url"] = url_for("index")

    google = oauth.google
    redirect_uri = url_for("auth.authorized", _external=True)
    return google.authorize_redirect(redirect_uri)


@bp.route("/login/authorized")
def authorized():
    """OAuth callback"""
    google = oauth.google

    try:
        token = google.authorize_access_token()
    except Exception as e:
        print(f"OAuth error: {e}")
        return redirect(url_for("auth.login"))

    # Get user info from Google
    userinfo = token.get("userinfo")
    if userinfo:
        session["user_email"] = userinfo["email"]
    else:
        # Fallback: fetch userinfo
        resp = google.get("userinfo")
        session["user_email"] = resp.json()["email"]

    print(f"User logged in: {session['user_email']}")

    # Get the next URL from session or default to home
    next_url = session.pop("next_url", url_for("index"))

    # Redirect to the next URL
    return redirect(next_url)


@bp.route("/logout")
def logout():
    """Logout route"""
    user_email = session.get("user_email")
    if user_email:
        print(f"User logged out: {user_email}")

    # Clear session
    session.pop("user_email", None)

    return redirect(url_for("index"))
