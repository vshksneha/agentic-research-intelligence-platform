"""
FastAPI middleware for observability, error handling, and security
"""

import time
import uuid
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from src.observability.logging import (
    get_logger,
    set_trace_context,
    get_metrics_collector,
)

logger = get_logger(__name__)
metrics_collector = get_metrics_collector()


class TraceContextMiddleware(BaseHTTPMiddleware):
    """Middleware to add distributed trace context to requests."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add trace context to request."""
        # Generate or get trace ID from headers
        trace_id = request.headers.get("X-Trace-ID", str(uuid.uuid4()))
        span_id = request.headers.get("X-Span-ID", str(uuid.uuid4()))
        user_id = request.headers.get("X-User-ID", "anonymous")

        # Set context
        set_trace_context(trace_id=trace_id, span_id=span_id, user_id=user_id)

        # Process request
        start_time = time.time()
        response = await call_next(request)

        # Add trace headers to response
        response.headers["X-Trace-ID"] = trace_id
        response.headers["X-Span-ID"] = span_id

        # Log request
        duration_ms = (time.time() - start_time) * 1000
        logger.info(
            f"{request.method} {request.url.path}",
            status_code=response.status_code,
            duration_ms=duration_ms,
            trace_id=trace_id,
        )

        # Record metrics
        if response.status_code >= 400:
            metrics_collector.record_error(
                execution_id=trace_id,
                error=f"HTTP {response.status_code}",
            )
        else:
            metrics_collector.record_latency(
                execution_id=trace_id,
                latency_ms=duration_ms,
                phase=request.url.path,
            )

        return response


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware for error handling and logging."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Handle errors during request processing."""
        try:
            return await call_next(request)
        except Exception as e:
            logger.error(
                f"Unhandled exception in {request.method} {request.url.path}",
                exception=e,
            )
            raise


class RequestValidationMiddleware(BaseHTTPMiddleware):
    """Middleware for request validation."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate incoming requests."""
        # Check required headers
        if request.method in ["POST", "PUT", "PATCH"]:
            if "content-type" not in request.headers:
                logger.warning(
                    f"Missing Content-Type header in {request.method} {request.url.path}")

        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for basic rate limiting."""

    def __init__(self, app, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.request_times = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Check rate limit."""
        user_id = request.headers.get("X-User-ID", "anonymous")

        current_time = time.time()
        if user_id not in self.request_times:
            self.request_times[user_id] = []

        # Clean old requests (older than 1 minute)
        self.request_times[user_id] = [
            t for t in self.request_times[user_id] if current_time - t < 60
        ]

        # Check if over limit
        if len(self.request_times[user_id]) >= self.requests_per_minute:
            logger.warning(
                f"Rate limit exceeded for user {user_id}",
                request_count=len(self.request_times[user_id]),
            )
            from fastapi import HTTPException
            raise HTTPException(status_code=429, detail="Rate limit exceeded")

        # Record this request
        self.request_times[user_id].append(current_time)

        return await call_next(request)
