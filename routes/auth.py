"""
Authentication routes for Google OAuth
Manual implementation following ref-app.py pattern
"""
import logging
import os
import secrets
import uuid
from urllib.parse import urlencode

import aiohttp
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

import config

logger = logging.getLogger(__name__)

router = APIRouter()

# Setup templates
templates = Jinja2Templates(directory=os.path.join(config.BASE_DIR, "templates"))
templates.env.globals["app_name"] = config.APP_NAME
templates.env.globals["license_url"] = config.LICENSE_URL


def make_context(request: Request, **kwargs) -> dict:
    """Create template context with common variables including CSRF token"""
    if "csrf_token" not in request.session:
        request.session["csrf_token"] = secrets.token_hex(32)
    csrf_token_value = request.session["csrf_token"]
    context = {
        "request": request,
        "session": request.session,
        "csrf_token": lambda: csrf_token_value,
    }
    context.update(kwargs)
    return context

# Google OAuth constants (loaded from environment via dotenv in config.py)
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.environ.get("GOOGLE_REDIRECT_URI")

# Required OAuth2 scopes for Google authentication
REQUIRED_OAUTH_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]


async def get_current_user(request: Request) -> str:
    """Dependency to require login for routes"""
    # Skip authentication in development mode if TS_USER_EMAIL is set
    in_dev = os.environ.get("FLASK_ENV") == "development"
    if in_dev and os.environ.get("TS_USER_EMAIL"):
        request.session["user_email"] = os.environ["TS_USER_EMAIL"]

    user_email = request.session.get("user_email")
    if not user_email:
        # Store the requested URL in session
        request.session["next_url"] = str(request.url)
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    return user_email


def init_oauth():
    """Initialize OAuth configuration - validates that credentials are present"""
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        logger.warning("Google OAuth credentials not configured")
        return None
    logger.info("Google OAuth initialized")
    return True


@router.get("/login", response_class=HTMLResponse, name="auth.login")
async def login(request: Request):
    """Login page"""
    return templates.TemplateResponse(
        request,
        "login.html",
        make_context(request, license_url=config.LICENSE_URL),
    )


@router.get("/authorize", name="auth.authorize")
async def authorize(request: Request):
    """Redirect to Google OAuth"""
    # Generate state parameter for security
    state = str(uuid.uuid4())
    request.session["oauth_state"] = state

    # Store the next URL if not already in session
    if "next_url" not in request.session:
        request.session["next_url"] = "/"

    # Use configured redirect URI (not dynamic url_for to avoid proxy issues)
    redirect_uri = GOOGLE_REDIRECT_URI

    # Build Google OAuth URL using v2 endpoints
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": " ".join(REQUIRED_OAUTH_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    return RedirectResponse(url=auth_url)


@router.get("/login/authorized", name="auth.authorized")
async def authorized(
    request: Request,
    code: str = None,
    state: str = None,
    error: str = None,
):
    """Handle Google OAuth callback"""
    if error:
        logger.warning(f"OAuth error: {error}")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=[f"Access denied: {error}"]),
        )

    if not code or not state:
        logger.warning("Missing authorization code or state")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["Missing authorization code or state"]),
        )

    # Verify state parameter
    if state != request.session.get("oauth_state"):
        logger.warning("Invalid state parameter")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=["Invalid state parameter"]),
        )

    # Use configured redirect URI (must match the one used in authorize)
    redirect_uri = GOOGLE_REDIRECT_URI

    try:
        # Exchange code for access token using v2 endpoint
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
            ) as token_response:
                token_data = await token_response.json()

                if "error" in token_data:
                    error_message = token_data.get("error_description", "Unknown error")
                    logger.error(f"Token exchange failed: {error_message}")
                    return templates.TemplateResponse(
                        request,
                        "error.html",
                        make_context(request, errors=[f"Token exchange failed: {error_message}"]),
                    )

                # Validate that all required scopes were granted
                required_scopes = set(REQUIRED_OAUTH_SCOPES)
                granted_scopes_str = token_data.get("scope", "")
                granted_scopes = set(granted_scopes_str.split())

                # Check if all required scopes are present in granted scopes
                missing_scopes = required_scopes - granted_scopes
                if missing_scopes:
                    logger.warning(f"User did not grant all required scopes. Missing: {missing_scopes}")
                    # Clean up OAuth state
                    request.session.pop("oauth_state", None)
                    return templates.TemplateResponse(
                        request,
                        "error.html",
                        make_context(request, errors=["נדרשות הרשאות נוספות. אנא נסה שוב ואשר את כל ההרשאות."]),
                    )

                access_token = token_data["access_token"]

                # Get user info using v2 endpoint
                async with session.get(
                    "https://www.googleapis.com/oauth2/v2/userinfo",
                    headers={"Authorization": f"Bearer {access_token}"},
                ) as user_response:
                    user_data = await user_response.json()

                    # Store user email in session
                    user_email = user_data["email"]
                    request.session["user_email"] = user_email

                    # Clean up OAuth state
                    request.session.pop("oauth_state", None)

                    logger.info(f"User logged in: {user_email}")

                    # Get the next URL from session or default to home
                    next_url = request.session.pop("next_url", "/")

                    # Redirect to the next URL
                    return RedirectResponse(url=next_url, status_code=status.HTTP_303_SEE_OTHER)

    except Exception as e:
        logger.exception(f"Authentication failed: {e}")
        return templates.TemplateResponse(
            request,
            "error.html",
            make_context(request, errors=[f"Authentication failed: {str(e)}"]),
        )


@router.get("/logout", name="auth.logout")
async def logout(request: Request):
    """Logout route"""
    user_email = request.session.get("user_email")
    if user_email:
        logger.info(f"User logged out: {user_email}")

    # Clear session
    request.session.pop("user_email", None)
    request.session.pop("oauth_state", None)

    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
