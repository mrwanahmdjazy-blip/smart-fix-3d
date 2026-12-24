from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

_lock = threading.Lock()
_hits: dict[str, deque[float]] = defaultdict(deque)


def client_key(request: Request, scope: str, user_id: str | None = None) -> str:
    if user_id:
        return f"{scope}:user:{user_id}"
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
    return f"{scope}:ip:{ip}"


def enforce_rate_limit(request: Request, scope: str, limit: int, window_seconds: int, user_id: str | None = None) -> None:
    key = client_key(request, scope, user_id)
    now = time.monotonic()
    with _lock:
        bucket = _hits[key]
        while bucket and bucket[0] <= now - window_seconds:
            bucket.popleft()
        if len(bucket) >= limit:
            retry = max(1, int(window_seconds - (now - bucket[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={"code": "RATE_LIMITED", "message": "Too many requests. Try again shortly.", "retry_after": retry},
                headers={"Retry-After": str(retry)},
            )
        bucket.append(now)


def reset_limits() -> None:
    with _lock:
        _hits.clear()
