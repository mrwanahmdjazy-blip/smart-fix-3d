from __future__ import annotations

from urllib.parse import urlsplit


def safe_http_url(value: object) -> str:
    """Return the URL only if it is an absolute http(s) URL. Otherwise return an empty string.

    Keeps javascript:, data:, vbscript: and similar schemes out of href and redirect sinks.
    """
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if not url or len(url) > 2000:
        return ""
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in url):
        return ""
    try:
        parsed = urlsplit(url)
    except Exception:
        return ""
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    return url
