"""API middleware for referral-pathfinder."""

import logging
import time
from collections import defaultdict
from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import ENABLE_RATE_LIMIT, RATE_LIMIT_PER_MINUTE

logger = logging.getLogger("api.middleware")

# In-memory rate limit storage: {client_ip: [(timestamp, count)]}
_rate_limit_store: dict[str, list[tuple[float, int]]] = defaultdict(list)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware to restrict requests per IP per minute.

    Limits requests to RATE_LIMIT_PER_MINUTE per client IP within a sliding
    one-minute window.
    """

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        """Process the request with rate limiting.

        Args:
            request: The incoming request.
            call_next: The next middleware/handler in the chain.

        Returns:
            Response from the handler or 429 if rate limited.
        """
        # Skip rate limiting if disabled
        if not ENABLE_RATE_LIMIT:
            return await call_next(request)

        client_ip = self._get_client_ip(request)
        current_time = time.time()
        window_start = current_time - 60

        # Clean old entries and count requests in current window
        request_times = _rate_limit_store[client_ip]
        request_times = [(ts, count) for ts, count in request_times if ts > window_start]
        _rate_limit_store[client_ip] = request_times

        request_count = sum(count for _, count in request_times)

        if request_count >= RATE_LIMIT_PER_MINUTE:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Too Many Requests",
                    "detail": f"Rate limit exceeded. Maximum {RATE_LIMIT_PER_MINUTE} requests per minute.",
                    "retry_after_seconds": 60,
                },
            )

        # Record this request
        request_times.append((current_time, 1))
        _rate_limit_store[client_ip] = request_times

        logger.debug(
            f"Request from {client_ip} count={request_count + 1}/{RATE_LIMIT_PER_MINUTE}"
        )

        return await call_next(request)

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request, checking X-Forwarded-For header.

        Args:
            request: The incoming request.

        Returns:
            Client IP address string.
        """
        # Check for proxy forwarded header
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP in the chain (original client)
            return forwarded_for.split(",")[0].strip()

        # Check for X-Real-IP header
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()

        # Fall back to direct client IP
        if request.client:
            return request.client.host

        return "unknown"


def reset_rate_limit_store() -> None:
    """Reset the rate limit store. Useful for testing."""
    _rate_limit_store.clear()
