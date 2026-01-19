"""
Browser metadata capture utilities.
Captures comprehensive browser information from Flask requests.
"""
from datetime import UTC, datetime
from typing import Any

from flask import request


def capture_browser_metadata() -> dict[str, Any]:
    """
    Capture comprehensive browser metadata from the current Flask request.

    Returns:
        dict: Browser metadata including:
            - user_agent: Full user-agent string
            - ip_address: Client IP (respects X-Forwarded-For)
            - timestamp: ISO 8601 timestamp
            - accept_language: Browser language preferences
            - referrer: HTTP referrer
            - cookies_enabled: Whether cookies are present
            - timezone: From form data if available
            - device_type: Detected device category
            - screen_size: From form data if available
    """
    metadata = {
        "timestamp": datetime.now(UTC).isoformat(),
        "user_agent": request.headers.get("User-Agent", ""),
        "ip_address": _get_client_ip(),
        "accept_language": request.headers.get("Accept-Language", ""),
        "referrer": request.referrer or "",
        "cookies_enabled": len(request.cookies) > 0,
        "content_type": request.content_type or "",
        "method": request.method,
        "endpoint": request.endpoint or "",
        "url": request.url,
        "device_type": _detect_device_type(request.headers.get("User-Agent", "")),
    }

    # Add screen size if sent via form data (from hidden fields)
    screen_width = request.form.get("screen_width")
    screen_height = request.form.get("screen_height")
    if screen_width and screen_height:
        try:
            metadata["screen_size"] = {
                "width": int(screen_width),
                "height": int(screen_height),
            }
        except ValueError:
            pass

    # Add timezone if sent via form data
    client_timezone = request.form.get("timezone")
    if client_timezone:
        metadata["timezone"] = client_timezone

    return metadata


def _get_client_ip() -> str:
    """Get client IP, respecting proxy headers."""
    # Check for forwarded IP (when behind proxy/load balancer)
    if request.headers.get("X-Forwarded-For"):
        # Take the first IP in the chain (original client)
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    elif request.headers.get("X-Real-IP"):
        return request.headers.get("X-Real-IP")
    else:
        return request.remote_addr or ""


def _detect_device_type(user_agent: str) -> str:
    """Detect device type from user-agent string."""
    ua_lower = user_agent.lower()

    mobile_indicators = [
        "iphone",
        "android",
        "mobile",
        "blackberry",
        "opera mini",
        "iemobile",
    ]
    tablet_indicators = ["ipad", "tablet", "kindle", "playbook"]

    if any(indicator in ua_lower for indicator in mobile_indicators):
        # Check if it's actually a tablet disguised as mobile
        if any(indicator in ua_lower for indicator in tablet_indicators):
            return "tablet"
        return "mobile"
    elif any(indicator in ua_lower for indicator in tablet_indicators):
        return "tablet"
    else:
        return "desktop"
