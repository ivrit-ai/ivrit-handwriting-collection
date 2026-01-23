"""
Configuration settings for Hebrew Handwriting Collection Application
"""
import os
import secrets

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Flask settings
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"
FLASK_ENV = os.environ.get("FLASK_ENV", "production")

# Google OAuth settings
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.environ.get("GOOGLE_REDIRECT_URI")  # e.g., https://collect-handwriting.ivrit.ai/login/authorized

# File upload settings
MAX_FILES = 20  # Maximum number of files per upload
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB per file
MAX_REQUEST_SIZE = 200 * 1024 * 1024  # 200 MB total request size
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".pdf"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/heic", "image/heif", "application/pdf"}

# Directory paths
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Form validation constants
VALID_DECADES = [
    "after_2020",
    "2010_2020",
    "2000_2010",
    "1990_2000",
    "1980_1990",
    "1970_1980",
    "1960_1970",
    "1950_earlier",
]

VALID_AGE_RANGES = [
    "under_10",
    "10_20",
    "20_30",
    "30_40",
    "40_50",
    "50_60",
    "60_70",
    "70_80",
    "over_80",
]

VALID_GENDERS = ["male", "female", "other"]
VALID_LANGUAGES = ["hebrew", "other"]

# License URL
LICENSE_URL = "https://www.ivrit.ai/en/the-license/"

# Application settings
APP_NAME = "Hebrew Handwriting Collection"
APP_VERSION = "1.0.0"
