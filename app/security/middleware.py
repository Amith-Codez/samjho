"""HTTP hardening: security headers, request-size caps and a per-IP rate limit."""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

MAX_BODY_BYTES = 64 * 1024
UPLOAD_BODY_BYTES = 5 * 1024 * 1024  # a 3 MB file is about 4 MB once base64-encoded
UPLOAD_PATHS = frozenset({"/api/read"})
WINDOW_S = 60.0
LIMITS = {"/api/read": 10, "/api/explain": 30, "/api/compare": 60}
MAX_TRACKED = 5_000  # forget idle callers past this many, so memory stays bounded
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'self'; "
        "require-trusted-types-for 'script'; trusted-types 'none'"
    ),
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
Next = Callable[[Request], Awaitable[Response]]


def error(status: int, code: str, message: str) -> JSONResponse:
    """The one error shape every endpoint returns."""
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


class RateLimiter:
    """Sliding-window limit per client IP and path (in memory, so per server instance)."""

    def __init__(self, limits: dict[str, int], window_s: float = WINDOW_S) -> None:
        self._limits = limits
        self._window = window_s
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)

    def allow(self, client: str, path: str, now: float | None = None) -> bool:
        """Record a hit and say whether it is within the limit."""
        limit = self._limits.get(path)
        if limit is None:
            return True
        moment = time.monotonic() if now is None else now
        if len(self._hits) > MAX_TRACKED:
            self._forget_idle(moment)
        hits = self._hits[f"{client}|{path}"]
        while hits and moment - hits[0] > self._window:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(moment)
        return True

    def _forget_idle(self, moment: float) -> None:
        idle = [k for k, v in self._hits.items() if not v or moment - v[-1] > self._window]
        for key in idle:
            del self._hits[key]


class SecurityMiddleware(BaseHTTPMiddleware):
    """Reject oversized or too-frequent requests and add security headers to every response."""

    def __init__(self, app: object, limiter: RateLimiter | None = None) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self.limiter = limiter or RateLimiter(LIMITS)

    async def dispatch(self, request: Request, call_next: Next) -> Response:
        """Apply the checks, then the headers."""
        size = request.headers.get("content-length", "0" if request.method == "GET" else "")
        cap = UPLOAD_BODY_BYTES if request.url.path in UPLOAD_PATHS else MAX_BODY_BYTES
        if not size.isdigit():  # a chunked body has no length, so its size can't be capped
            response: Response = error(411, "length_required", "Please send a Content-Length.")
        elif int(size) > cap:
            response = error(
                413, "payload_too_large", "That is too large. Files can be up to 3 MB."
            )
        elif not self.limiter.allow(_client(request), request.url.path):
            response = error(429, "rate_limited", "Too many requests. Wait a minute and try again.")
        else:
            response = await call_next(request)
        response.headers.update(HEADERS)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"  # health data never sits in a cache
        return response


TRUSTED_IP_HEADER = "x-vercel-forwarded-for"


def _client(request: Request) -> str:
    """The caller's IP for rate limiting.

    ``X-Forwarded-For`` is ignored: anyone can send it, so trusting it would let one caller
    dodge the limit by inventing a new address per request. Vercel sets its own header
    at the edge and overwrites any copy the client sends, so it is trusted only on Vercel;
    elsewhere the socket peer is used.
    """
    on_vercel = os.environ.get("VERCEL") == "1"
    trusted = request.headers.get(TRUSTED_IP_HEADER, "").split(",")[0].strip()
    if on_vercel and trusted:
        return trusted
    return request.client.host if request.client else "unknown"
