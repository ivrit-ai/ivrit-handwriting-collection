"""
User UUID generation utilities.
Generates deterministic UUIDs from user email addresses.
"""
import uuid

# Fixed namespace UUID for this application
# This ensures the same email always produces the same user UUID
APP_NAMESPACE = uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")


def email_to_user_uuid(email: str) -> str:
    """
    Generate a deterministic UUID from an email address.

    Uses UUID5 (SHA-1 based) with a fixed application namespace.
    The same email will always produce the same UUID.

    Args:
        email: User's email address (will be lowercased and stripped)

    Returns:
        str: UUID string (e.g., "550e8400-e29b-41d4-a716-446655440000")

    Raises:
        ValueError: If email is empty
    """
    if not email:
        raise ValueError("Email cannot be empty")

    # Normalize email: lowercase and strip whitespace
    normalized_email = email.lower().strip()

    # Generate deterministic UUID using UUID5
    user_uuid = uuid.uuid5(APP_NAMESPACE, normalized_email)

    return str(user_uuid)
