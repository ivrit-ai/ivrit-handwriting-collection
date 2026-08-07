"""
Storage manager for submissions, backed by the S3 object store.

Each submission is a set of objects under {user_uuid}/{submission_uuid}/,
including a desc.json holding the submission metadata.
"""
from datetime import UTC, datetime
from typing import Any

from utils import blob_storage

STATS_KEY = "stats.json"


def submission_prefix(user_uuid: str, submission_uuid: str) -> str:
    return f"{user_uuid}/{submission_uuid}/"


def desc_key(user_uuid: str, submission_uuid: str) -> str:
    return f"{submission_prefix(user_uuid, submission_uuid)}desc.json"


def build_desc(
    user_email: str,
    form_metadata: dict[str, Any],
    files_metadata: list[dict[str, Any]],
    browser_metadata: dict[str, Any],
) -> dict[str, Any]:
    """Assemble the desc.json payload for a submission."""
    try:
        legibility_score = int(form_metadata.get("legibility_score", 0))
    except (ValueError, TypeError):
        legibility_score = 0

    # Checkbox arrives as "on" when ticked
    consent_value = form_metadata.get("consent_given", False)

    return {
        "version": "1.0",
        "created_at": datetime.now(UTC).isoformat(),
        "user": {
            "email": user_email,
        },
        "form_metadata": {
            "decade_written": form_metadata.get("decade_written"),
            "writer_age_range": form_metadata.get("writer_age_range"),
            "writer_gender": form_metadata.get("writer_gender"),
            "native_language": form_metadata.get("native_language"),
            "legibility_score": legibility_score,
            "consent_given": consent_value == "on" or consent_value is True,
            "additional_notes": form_metadata.get("additional_notes", ""),
        },
        "files": files_metadata,
        "browser": browser_metadata,
    }


def save_desc_json(
    user_uuid: str,
    submission_uuid: str,
    user_email: str,
    form_metadata: dict[str, Any],
    files_metadata: list[dict[str, Any]],
    browser_metadata: dict[str, Any],
) -> dict[str, Any]:
    """Write desc.json for a submission and return the stored payload."""
    desc_data = build_desc(user_email, form_metadata, files_metadata, browser_metadata)
    blob_storage.put_json(desc_key(user_uuid, submission_uuid), desc_data)
    return desc_data


def load_desc_json(user_uuid: str, submission_uuid: str) -> dict[str, Any] | None:
    return blob_storage.get_json(desc_key(user_uuid, submission_uuid))


def get_submission_for_user(user_uuid: str, submission_uuid: str) -> dict[str, Any] | None:
    """Load a submission belonging to a known user."""
    desc_data = load_desc_json(user_uuid, submission_uuid)
    if desc_data:
        desc_data["_user_uuid"] = user_uuid
        desc_data["_submission_uuid"] = submission_uuid
    return desc_data


# ============================================
# Statistics
# ============================================


def get_upload_statistics() -> dict[str, int]:
    """Read the aggregate contributor/page counters."""
    stats = blob_storage.get_json(STATS_KEY)
    if not stats:
        return {"total_contributors": 0, "total_pages": 0}
    return {
        "total_contributors": stats.get("total_contributors", 0),
        "total_pages": stats.get("total_pages", 0),
    }


def save_upload_statistics(total_contributors: int, total_pages: int) -> None:
    blob_storage.put_json(
        STATS_KEY,
        {"total_contributors": total_contributors, "total_pages": total_pages},
    )


def update_statistics_for_submission(new_contributor: bool, pages_added: int) -> None:
    """Fold a new submission into the stored counters."""
    stats = get_upload_statistics()
    save_upload_statistics(
        stats["total_contributors"] + (1 if new_contributor else 0),
        stats["total_pages"] + pages_added,
    )
