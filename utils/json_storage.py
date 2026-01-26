"""
JSON-based storage manager for submissions.
Replaces SQLite database with JSON files in submission folders.
"""
import json
import os
from datetime import UTC, datetime
from typing import Any

import config


def create_submission_directory(user_uuid: str, submission_uuid: str) -> str:
    """
    Create the submission directory structure.

    Structure: uploads/{user_uuid}/{submission_uuid}/

    Args:
        user_uuid: User's deterministic UUID
        submission_uuid: Unique submission UUID

    Returns:
        str: Path to the submission directory
    """
    submission_dir = os.path.join(config.UPLOAD_FOLDER, user_uuid, submission_uuid)
    os.makedirs(submission_dir, exist_ok=True)
    return submission_dir


def save_desc_json(
    submission_dir: str,
    user_email: str,
    form_metadata: dict[str, Any],
    files_metadata: list[dict[str, Any]],
    browser_metadata: dict[str, Any],
) -> str:
    """
    Save the desc.json file in the submission directory.

    Args:
        submission_dir: Path to submission directory
        user_email: User's email address
        form_metadata: Form data (decade_written, etc.)
        files_metadata: List of file info dictionaries
        browser_metadata: Captured browser information

    Returns:
        str: Path to the created desc.json file
    """
    # Parse legibility_score safely
    legibility_score = form_metadata.get("legibility_score", 0)
    try:
        legibility_score = int(legibility_score)
    except (ValueError, TypeError):
        legibility_score = 0

    # Parse consent_given - checkbox value is "on" when checked
    consent_value = form_metadata.get("consent_given", False)
    consent_given = consent_value == "on" or consent_value is True

    desc_data = {
        "version": "1.0",
        "created_at": datetime.now(UTC).isoformat(),
        # User information
        "user": {
            "email": user_email,
        },
        # Form metadata
        "form_metadata": {
            "decade_written": form_metadata.get("decade_written"),
            "writer_age_range": form_metadata.get("writer_age_range"),
            "writer_gender": form_metadata.get("writer_gender"),
            "native_language": form_metadata.get("native_language"),
            "legibility_score": legibility_score,
            "consent_given": consent_given,
            "additional_notes": form_metadata.get("additional_notes", ""),
        },
        # Files metadata
        "files": files_metadata,
        # Browser metadata
        "browser": browser_metadata,
    }

    desc_path = os.path.join(submission_dir, "desc.json")

    with open(desc_path, "w", encoding="utf-8") as f:
        json.dump(desc_data, f, indent=2, ensure_ascii=False)

    return desc_path


def load_desc_json(submission_dir: str) -> dict[str, Any] | None:
    """
    Load the desc.json file from a submission directory.

    Args:
        submission_dir: Path to submission directory

    Returns:
        dict or None: Parsed JSON data, or None if not found
    """
    desc_path = os.path.join(submission_dir, "desc.json")

    if not os.path.exists(desc_path):
        return None

    with open(desc_path, encoding="utf-8") as f:
        return json.load(f)


def get_submission_by_uuid(submission_uuid: str) -> dict[str, Any] | None:
    """
    Find and load a submission by its UUID.

    Searches through all user directories to find the submission.

    Args:
        submission_uuid: The submission UUID to find

    Returns:
        dict or None: Submission data with added metadata, or None if not found
    """
    uploads_dir = config.UPLOAD_FOLDER

    if not os.path.exists(uploads_dir):
        return None

    # Search through all user directories
    for user_uuid in os.listdir(uploads_dir):
        user_dir = os.path.join(uploads_dir, user_uuid)
        if not os.path.isdir(user_dir):
            continue

        submission_dir = os.path.join(user_dir, submission_uuid)
        if os.path.isdir(submission_dir):
            desc_data = load_desc_json(submission_dir)
            if desc_data:
                # Add path information
                desc_data["_path"] = submission_dir
                desc_data["_user_uuid"] = user_uuid
                desc_data["_submission_uuid"] = submission_uuid
                return desc_data

    return None


# ============================================
# Statistics Cache
# ============================================

# Global cache for upload statistics
_stats_cache: dict[str, int] = {
    "total_contributors": 0,
    "total_pages": 0,
}
_known_contributors: set[str] = set()  # Track known user_uuids
_stats_initialized: bool = False


def _count_pages_in_file(filepath: str) -> int:
    """Count pages in a single file (1 for images, actual count for PDFs)."""
    import fitz  # PyMuPDF

    ext = os.path.splitext(filepath)[1].lower()

    if ext in {".jpg", ".jpeg", ".png", ".heic"}:
        return 1
    elif ext == ".pdf":
        try:
            with fitz.open(filepath) as pdf:
                return pdf.page_count
        except Exception:
            return 1
    return 0


def init_upload_statistics() -> dict[str, int]:
    """
    Initialize statistics by scanning all uploads. Call once on server startup.

    Returns:
        dict with 'total_contributors' and 'total_pages' counts
    """
    global _stats_cache, _known_contributors, _stats_initialized

    uploads_dir = config.UPLOAD_FOLDER
    total_contributors = 0
    total_pages = 0
    known_contributors = set()

    if os.path.exists(uploads_dir):
        # Count user directories (contributors)
        for user_uuid in os.listdir(uploads_dir):
            user_dir = os.path.join(uploads_dir, user_uuid)
            if not os.path.isdir(user_dir):
                continue

            total_contributors += 1
            known_contributors.add(user_uuid)

            # Count pages in each submission
            for submission_uuid in os.listdir(user_dir):
                submission_dir = os.path.join(user_dir, submission_uuid)
                if not os.path.isdir(submission_dir):
                    continue

                for filename in os.listdir(submission_dir):
                    filepath = os.path.join(submission_dir, filename)
                    if os.path.isfile(filepath):
                        total_pages += _count_pages_in_file(filepath)

    _stats_cache = {
        "total_contributors": total_contributors,
        "total_pages": total_pages,
    }
    _known_contributors = known_contributors
    _stats_initialized = True

    return _stats_cache.copy()


def update_statistics_for_submission(
    user_uuid: str, files_metadata: list[dict], submission_dir: str
) -> None:
    """
    Update statistics after a new submission. Call after saving files.

    Args:
        user_uuid: The user's UUID
        files_metadata: List of file metadata dicts with 'stored_filename'
        submission_dir: Path to the submission directory
    """
    global _stats_cache, _known_contributors

    if not _stats_initialized:
        init_upload_statistics()
        return

    # Check if this is a new contributor
    if user_uuid not in _known_contributors:
        _stats_cache["total_contributors"] += 1
        _known_contributors.add(user_uuid)

    # Count pages in the new files
    for file_info in files_metadata:
        filepath = os.path.join(submission_dir, file_info["stored_filename"])
        if os.path.isfile(filepath):
            _stats_cache["total_pages"] += _count_pages_in_file(filepath)


def get_upload_statistics() -> dict[str, int]:
    """
    Get cached statistics about uploads.

    Returns:
        dict with 'total_contributors' and 'total_pages' counts
    """
    if not _stats_initialized:
        return init_upload_statistics()

    return _stats_cache.copy()


def get_submission_for_user(user_uuid: str, submission_uuid: str) -> dict[str, Any] | None:
    """
    Get a specific submission for a user.

    More efficient than get_submission_by_uuid when user is known.

    Args:
        user_uuid: User's UUID
        submission_uuid: Submission UUID

    Returns:
        dict or None: Submission data or None if not found
    """
    submission_dir = os.path.join(config.UPLOAD_FOLDER, user_uuid, submission_uuid)

    if not os.path.isdir(submission_dir):
        return None

    desc_data = load_desc_json(submission_dir)
    if desc_data:
        desc_data["_path"] = submission_dir
        desc_data["_user_uuid"] = user_uuid
        desc_data["_submission_uuid"] = submission_uuid

    return desc_data
