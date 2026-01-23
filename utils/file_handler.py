"""
File handling utilities for Hebrew Handwriting Collection Application
"""
import os
from typing import Union

import magic
from fastapi import UploadFile
from PIL import Image

import config

# Try to import HEIC support (might not be available on all systems)
try:
    import pillow_heif

    pillow_heif.register_heif_opener()
    HEIC_SUPPORT = True
except ImportError:
    HEIC_SUPPORT = False
    print("Warning: pillow-heif not available. HEIC files will not be converted.")

# Try to import PDF support
try:
    from PyPDF2 import PdfReader

    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("Warning: PyPDF2 not available. PDF validation will be limited.")


def allowed_file(filename):
    """
    Check if file extension is allowed

    Args:
        filename (str): Name of the file

    Returns:
        bool: True if extension is allowed
    """
    if not filename:
        return False

    ext = os.path.splitext(filename)[1].lower()
    return ext in config.ALLOWED_EXTENSIONS


def get_file_extension(filename):
    """Get lowercase file extension including the dot"""
    return os.path.splitext(filename)[1].lower()


def get_mime_type(file_path):
    """
    Detect MIME type of a file

    Args:
        file_path (str): Path to the file

    Returns:
        str: MIME type string
    """
    try:
        mime = magic.Magic(mime=True)
        return mime.from_file(file_path)
    except Exception as e:
        print(f"Error detecting MIME type: {e}")
        return "application/octet-stream"


def create_upload_directory(user_uuid: str, submission_uuid: str) -> str:
    """
    Create directory structure for uploads: uploads/{user_uuid}/{submission_uuid}/

    Args:
        user_uuid: User's deterministic UUID
        submission_uuid: UUID of the submission

    Returns:
        str: Path to the upload directory
    """
    upload_dir = os.path.join(config.UPLOAD_FOLDER, user_uuid, submission_uuid)
    os.makedirs(upload_dir, exist_ok=True)

    return upload_dir


async def save_uploaded_file_async(
    file: UploadFile, user_uuid: str, submission_uuid: str, file_index: int
):
    """
    Save an uploaded file to the filesystem (async version for FastAPI)

    Args:
        file: UploadFile object from FastAPI
        user_uuid: User's deterministic UUID
        submission_uuid: UUID of the submission
        file_index: Index of this file in the submission

    Returns:
        dict: File information including:
            - original_filename
            - stored_filename
            - file_extension
            - file_size
            - mime_type
            - converted_filename (if HEIC converted)
    """
    # Get original filename and sanitize it
    original_filename = secure_filename(file.filename)
    file_ext = get_file_extension(original_filename)

    # Create filename: {index}.{ext} (simpler naming within submission folder)
    stored_filename = f"{file_index}{file_ext}"

    # Create upload directory with new structure
    upload_dir = create_upload_directory(user_uuid, submission_uuid)
    file_path = os.path.join(upload_dir, stored_filename)

    # Save the file
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # Get file size
    file_size = os.path.getsize(file_path)

    # Get MIME type
    mime_type = get_mime_type(file_path)

    # Handle HEIC conversion if needed
    converted_filename = None
    if file_ext in [".heic", ".heif"] and HEIC_SUPPORT:
        try:
            converted_path = convert_heic_to_jpg(file_path, upload_dir, file_index)
            if converted_path:
                converted_filename = os.path.basename(converted_path)
        except Exception as e:
            print(f"HEIC conversion failed: {e}")

    return {
        "original_filename": original_filename,
        "stored_filename": stored_filename,
        "file_extension": file_ext,
        "file_size": file_size,
        "mime_type": mime_type,
        "converted_filename": converted_filename,
    }


def secure_filename(filename: str) -> str:
    """
    Sanitize a filename to be safe for filesystem use.
    Simple implementation that removes path separators and null bytes.
    """
    if not filename:
        return ""
    # Remove path components
    filename = filename.replace("/", "_").replace("\\", "_")
    # Remove null bytes
    filename = filename.replace("\x00", "")
    # Ensure it's not empty
    if not filename or filename == ".":
        filename = "unnamed"
    return filename


def convert_heic_to_jpg(heic_path: str, output_dir: str, file_index: int):
    """
    Convert HEIC file to JPG format

    Args:
        heic_path: Path to the HEIC file
        output_dir: Directory to save the converted file
        file_index: Index of the file

    Returns:
        str: Path to the converted JPG file, or None if conversion failed
    """
    if not HEIC_SUPPORT:
        return None

    try:
        # Open HEIC file
        image = Image.open(heic_path)

        # Convert RGBA to RGB if needed
        if image.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            background.paste(
                image, mask=image.split()[-1] if image.mode in ("RGBA", "LA") else None
            )
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")

        # Create output filename: {index}_converted.jpg
        jpg_filename = f"{file_index}_converted.jpg"
        jpg_path = os.path.join(output_dir, jpg_filename)

        # Save as JPG with high quality
        image.save(jpg_path, "JPEG", quality=95, optimize=True)

        print(f"HEIC converted to JPG: {jpg_path}")
        return jpg_path

    except Exception as e:
        print(f"Error converting HEIC to JPG: {e}")
        return None


def validate_pdf(file_path):
    """
    Validate that a PDF file can be opened

    Args:
        file_path (str): Path to the PDF file

    Returns:
        bool: True if PDF is valid
    """
    if not PDF_SUPPORT:
        return True  # Skip validation if PyPDF2 not available

    try:
        reader = PdfReader(file_path)
        # Check if we can get the number of pages
        num_pages = len(reader.pages)
        return num_pages > 0
    except Exception as e:
        print(f"PDF validation error: {e}")
        return False


async def validate_file_size_async(file: UploadFile) -> bool:
    """
    Check if file size is within limits (async version for FastAPI)

    Args:
        file: UploadFile object

    Returns:
        bool: True if file size is acceptable
    """
    # Read file to get size
    content = await file.read()
    size = len(content)
    # Reset file position for later reading
    await file.seek(0)

    return size <= config.MAX_FILE_SIZE


async def validate_uploaded_file_async(file: UploadFile) -> dict:
    """
    Comprehensive validation of uploaded file (async version for FastAPI)

    Args:
        file: UploadFile object

    Returns:
        dict: {
            'valid': bool,
            'error': str (if not valid)
        }
    """
    # Check if file exists
    if not file or file.filename == "":
        return {"valid": False, "error": "לא נבחר קובץ"}

    # Check file extension
    if not allowed_file(file.filename):
        return {"valid": False, "error": f"סוג קובץ לא נתמך: {file.filename}"}

    # Check file size
    if not await validate_file_size_async(file):
        size_mb = config.MAX_FILE_SIZE / (1024 * 1024)
        return {"valid": False, "error": f"הקובץ גדול מדי (מקסימום {size_mb} MB)"}

    return {"valid": True}


# Keep sync versions for backward compatibility if needed
def validate_file_size(file) -> bool:
    """
    Check if file size is within limits (sync version)

    Args:
        file: File-like object with seek and tell methods

    Returns:
        bool: True if file size is acceptable
    """
    # Seek to end to get size
    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)  # Reset position

    return size <= config.MAX_FILE_SIZE


def validate_uploaded_file(file) -> dict:
    """
    Comprehensive validation of uploaded file (sync version)

    Args:
        file: File-like object

    Returns:
        dict: {
            'valid': bool,
            'error': str (if not valid)
        }
    """
    # Check if file exists
    if not file or getattr(file, "filename", "") == "":
        return {"valid": False, "error": "לא נבחר קובץ"}

    # Check file extension
    if not allowed_file(getattr(file, "filename", "")):
        return {"valid": False, "error": f"סוג קובץ לא נתמך: {file.filename}"}

    # Check file size
    if not validate_file_size(file):
        size_mb = config.MAX_FILE_SIZE / (1024 * 1024)
        return {"valid": False, "error": f"הקובץ גדול מדי (מקסימום {size_mb} MB)"}

    return {"valid": True}


def format_file_size(size_bytes):
    """
    Format file size in human-readable format

    Args:
        size_bytes (int): Size in bytes

    Returns:
        str: Formatted size (e.g., "2.5 MB")
    """
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"
