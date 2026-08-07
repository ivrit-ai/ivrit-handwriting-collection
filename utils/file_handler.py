"""
File handling utilities for Hebrew Handwriting Collection Application
"""
import io
import os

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

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".heif"}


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


def get_mime_type(data: bytes) -> str:
    """
    Detect MIME type from file content

    Args:
        data: Raw file bytes

    Returns:
        str: MIME type string
    """
    try:
        return magic.Magic(mime=True).from_buffer(data)
    except Exception as e:
        print(f"Error detecting MIME type: {e}")
        return "application/octet-stream"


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


def convert_heic_to_jpg(data: bytes) -> bytes | None:
    """
    Convert HEIC image bytes to JPG bytes

    Args:
        data: Raw HEIC file bytes

    Returns:
        bytes: JPG-encoded image, or None if conversion failed
    """
    if not HEIC_SUPPORT:
        return None

    try:
        image = Image.open(io.BytesIO(data))

        # Flatten transparency onto white, since JPEG has no alpha channel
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

        out = io.BytesIO()
        image.save(out, "JPEG", quality=95, optimize=True)
        return out.getvalue()

    except Exception as e:
        print(f"Error converting HEIC to JPG: {e}")
        return None


def count_pages(data: bytes, ext: str) -> int:
    """
    Count contributed pages in a file: 1 per image, actual page count for PDFs.

    Args:
        data: Raw file bytes
        ext: Lowercase file extension including the dot

    Returns:
        int: Number of pages
    """
    if ext in IMAGE_EXTENSIONS:
        return 1
    if ext == ".pdf":
        try:
            import fitz  # PyMuPDF

            with fitz.open(stream=data, filetype="pdf") as pdf:
                return pdf.page_count
        except Exception:
            return 1
    return 0


def validate_pdf(data: bytes) -> bool:
    """
    Validate that PDF bytes can be parsed

    Args:
        data: Raw PDF bytes

    Returns:
        bool: True if PDF is valid
    """
    if not PDF_SUPPORT:
        return True  # Skip validation if PyPDF2 not available

    try:
        return len(PdfReader(io.BytesIO(data)).pages) > 0
    except Exception as e:
        print(f"PDF validation error: {e}")
        return False


async def validate_file_size_async(file: UploadFile) -> bool:
    """
    Check if file size is within limits

    Args:
        file: UploadFile object

    Returns:
        bool: True if file size is acceptable
    """
    # Starlette populates .size from the part's content-length; fall back to
    # measuring the spooled file directly when it is absent.
    size = file.size
    if size is None:
        file.file.seek(0, os.SEEK_END)
        size = file.file.tell()
        await file.seek(0)

    return size <= config.MAX_FILE_SIZE


async def validate_uploaded_file_async(file: UploadFile) -> dict:
    """
    Comprehensive validation of uploaded file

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
