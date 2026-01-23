"""
Browser metadata capture utilities.
Captures comprehensive browser information from FastAPI requests.
"""
from datetime import UTC, datetime
from typing import Any, Optional

from fastapi import Request


def capture_browser_metadata(
    request: Request,
    screen_width: Optional[str] = None,
    screen_height: Optional[str] = None,
    timezone: Optional[str] = None,
) -> dict[str, Any]:
    """
    Capture comprehensive browser metadata from the current FastAPI request.

    Args:
        request: FastAPI Request object
        screen_width: Screen width from form data
        screen_height: Screen height from form data
        timezone: Client timezone from form data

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
        "user_agent": request.headers.get("user-agent", ""),
        "ip_address": _get_client_ip(request),
        "accept_language": request.headers.get("accept-language", ""),
        "referrer": request.headers.get("referer", ""),
        "cookies_enabled": len(request.cookies) > 0,
        "content_type": request.headers.get("content-type", ""),
        "method": request.method,
        "url": str(request.url),
        "device_type": _detect_device_type(request.headers.get("user-agent", "")),
    }

    # Add screen size if provided
    if screen_width and screen_height:
        try:
            metadata["screen_size"] = {
                "width": int(screen_width),
                "height": int(screen_height),
            }
        except ValueError:
            pass

    # Add timezone if provided
    if timezone:
        metadata["timezone"] = timezone

    return metadata


def _get_client_ip(request: Request) -> str:
    """Get client IP, respecting proxy headers."""
    # Check for forwarded IP (when behind proxy/load balancer)
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        # Take the first IP in the chain (original client)
        return forwarded_for.split(",")[0].strip()
    
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip
    
    # Fall back to client host
    if request.client:
        return request.client.host
    return ""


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
