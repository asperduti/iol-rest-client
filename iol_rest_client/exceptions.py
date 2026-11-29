"""Typed exception hierarchy for the IOL Inversiones REST client."""

from __future__ import annotations

from email.utils import parsedate_to_datetime
from typing import Any

import httpx


class IOLError(Exception):
    """Base exception for all errors raised by ``iol-rest-client``."""


class IOLNetworkError(IOLError):
    """Raised when an HTTP request fails at the network/transport layer."""

    def __init__(self, message: str, *, cause: Exception | None = None) -> None:
        super().__init__(message)
        self.cause = cause


class IOLTimeoutError(IOLNetworkError):
    """Raised when an HTTP request times out."""


class IOLResponseParseError(IOLError):
    """Raised when the API returns invalid JSON or an unexpected payload shape."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        trace_id: str | None = None,
        raw_body: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.trace_id = trace_id
        self.raw_body = raw_body


class IOLAPIError(IOLError):
    """Raised when the IOL API returns an HTTP error or error envelope."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str | None = None,
        details: Any = None,
        trace_id: str | None = None,
        path: str | None = None,
        method: str | None = None,
        response: httpx.Response | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details
        self.trace_id = trace_id
        self.path = path
        self.method = method
        self.response = response
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        parts = [f"HTTP {self.status_code}"]
        if self.error_code:
            parts.append(f"[{self.error_code}]")
        parts.append(self.message)
        if self.trace_id:
            parts.append(f"(trace_id={self.trace_id})")
        return " ".join(parts)


class IOLValidationError(IOLAPIError):
    """Raised on HTTP 400 or 422 validation/bad-request errors."""


class IOLAuthenticationError(IOLAPIError):
    """Raised on HTTP 401 unauthorized / invalid credentials errors."""


class IOLPermissionError(IOLAPIError):
    """Raised on HTTP 403 forbidden errors."""


class IOLNotFoundError(IOLAPIError):
    """Raised on HTTP 404 not-found errors."""


class IOLConflictError(IOLAPIError):
    """Raised on HTTP 409 conflict / duplicate idempotency key errors."""


class IOLRateLimitError(IOLAPIError):
    """Raised on HTTP 429 rate-limit exceeded errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 429,
        error_code: str | None = None,
        details: Any = None,
        trace_id: str | None = None,
        path: str | None = None,
        method: str | None = None,
        response: httpx.Response | None = None,
        retry_after: float | None = None,
    ) -> None:
        self.retry_after = retry_after
        super().__init__(
            message,
            status_code=status_code,
            error_code=error_code,
            details=details,
            trace_id=trace_id,
            path=path,
            method=method,
            response=response,
        )


class IOLServerError(IOLAPIError):
    """Raised on HTTP 5xx server-side errors."""


def parse_retry_after(header_value: str | None) -> float | None:
    """Parse an HTTP ``Retry-After`` header (seconds or HTTP-date) into delay seconds."""
    if not header_value:
        return None
    stripped = header_value.strip()
    try:
        seconds = float(stripped)
        return max(0.0, seconds)
    except ValueError:
        pass
    try:
        from datetime import datetime, timezone

        retry_dt = parsedate_to_datetime(stripped)
        if retry_dt.tzinfo is None:
            retry_dt = retry_dt.replace(tzinfo=timezone.utc)
        delta = (retry_dt - datetime.now(timezone.utc)).total_seconds()
        return max(0.0, delta)
    except (TypeError, ValueError):
        return None


def build_api_error(
    response: httpx.Response,
    payload: dict[str, Any] | None = None,
) -> IOLAPIError:
    """Construct the most specific :class:`IOLAPIError` subclass for a response."""
    status_code = response.status_code
    meta = payload.get("meta") if isinstance(payload, dict) else None
    error_obj = payload.get("error") if isinstance(payload, dict) else None

    trace_id: str | None = None
    path: str | None = None
    method: str | None = None
    if isinstance(meta, dict):
        trace_id = meta.get("trace_id")
        path = meta.get("path")
        method = meta.get("method")
    if not trace_id:
        trace_id = response.headers.get("X-IOL-Trace-ID")

    message = response.reason_phrase or f"Request failed with status {status_code}"
    error_code: str | None = None
    details: Any = None
    if isinstance(error_obj, dict):
        if error_obj.get("message"):
            message = str(error_obj["message"])
        if error_obj.get("code") is not None:
            error_code = str(error_obj["code"])
        details = error_obj.get("details")
    elif isinstance(error_obj, str):
        message = error_obj

    kwargs: dict[str, Any] = {
        "status_code": status_code,
        "error_code": error_code,
        "details": details,
        "trace_id": trace_id,
        "path": path,
        "method": method,
        "response": response,
    }

    if status_code in (400, 422):
        return IOLValidationError(message, **kwargs)
    if status_code == 401:
        return IOLAuthenticationError(message, **kwargs)
    if status_code == 403:
        return IOLPermissionError(message, **kwargs)
    if status_code == 404:
        return IOLNotFoundError(message, **kwargs)
    if status_code == 409:
        return IOLConflictError(message, **kwargs)
    if status_code == 429:
        retry_after = parse_retry_after(response.headers.get("Retry-After"))
        return IOLRateLimitError(message, retry_after=retry_after, **kwargs)
    if status_code >= 500:
        return IOLServerError(message, **kwargs)
    return IOLAPIError(message, **kwargs)
