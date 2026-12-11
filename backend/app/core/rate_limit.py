"""Sliding-window API rate limiter and HTTP security headers middleware."""
from collections import deque
import threading
import time
from typing import Deque, Dict, Tuple
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.app.core.config import settings


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by client and route bucket."""

    def __init__(self):
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = {}

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()

    def check(self, key: str, limit: int, window_seconds: int = 60) -> Tuple[bool, int, int]:
        """Record request if allowed. Returns (allowed, remaining, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets.get(key)
            if q is None:
                q = deque()
                self._buckets[key] = q

            while q and q[0] <= cutoff:
                q.popleft()

            if len(q) >= limit:
                retry_after = max(1, int(window_seconds - (now - q[0])) + 1)
                return False, 0, retry_after

            q.append(now)
            remaining = max(0, limit - len(q))

            # Periodic opportunistic cleanup of empty/stale keys
            if len(self._buckets) > 4096:
                stale = [k for k, dq in self._buckets.items() if not dq or dq[-1] <= cutoff]
                for k in stale:
                    del self._buckets[k]

            return True, remaining, 0


rate_limiter = SlidingWindowRateLimiter()


def _resolve_bucket(path: str) -> Tuple[str, int]:
    """Classify request path into rate-limit bucket and per-minute quota."""
    if "/auth/" in path:
        return "auth", settings.RATE_LIMIT_AUTH_PER_MINUTE
    if "/sandbox/execute" in path or "/benchmarks/scaling" in path or "/devtools/interview/evaluate" in path:
        return "execution", settings.RATE_LIMIT_EXECUTION_PER_MINUTE
    if "/ai/studio" in path:
        return "ai", settings.RATE_LIMIT_AI_PER_MINUTE
    return "general", settings.RATE_LIMIT_REQUESTS_PER_MINUTE


class RateLimitAndSecurityMiddleware(BaseHTTPMiddleware):
    """Apply sliding-window rate limiting, request ID correlation, and security headers."""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        path = request.url.path

        limit_applied = None
        remaining_applied = None

        if settings.RATE_LIMIT_ENABLED and path.startswith(settings.API_V1_STR) and not path.endswith("/health"):
            client_ip = request.client.host if request.client else "unknown"
            bucket, limit = _resolve_bucket(path)
            allowed, remaining, retry_after = rate_limiter.check(f"{client_ip}:{bucket}", limit=limit, window_seconds=60)
            limit_applied = limit
            remaining_applied = remaining

            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": f"Rate limit exceeded for '{bucket}' endpoints. Retry in {retry_after}s.",
                        "bucket": bucket,
                        "retry_after_seconds": retry_after,
                    },
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": "0",
                        "X-Request-ID": request_id,
                    },
                )

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if limit_applied is not None and remaining_applied is not None:
            response.headers["X-RateLimit-Limit"] = str(limit_applied)
            response.headers["X-RateLimit-Remaining"] = str(remaining_applied)
        return response
