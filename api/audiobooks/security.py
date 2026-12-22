"""Protection for requests that change something (spec 016).

A browser only sends a custom header to another site after a CORS preflight, and this API
answers no preflight, so requiring the header blocks cross site requests (CSRF). The Origin,
when present, must also be one of the allowed hosts.
"""

from urllib.parse import urlsplit

from fastapi import HTTPException, Request

WRITE_HEADER = "X-Audiobooks"
WRITE_HEADER_VALUE = "1"


def require_write_header(request: Request) -> None:
    if request.headers.get(WRITE_HEADER) != WRITE_HEADER_VALUE:
        raise HTTPException(status_code=403, detail="Missing protection header.")
    origin = request.headers.get("origin")
    if origin:
        host = urlsplit(origin).hostname or ""
        if host not in request.app.state.settings.allowed_hosts:
            raise HTTPException(status_code=403, detail="Origin not allowed.")
