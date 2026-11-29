"""Client configuration settings for the IOL Inversiones REST API."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from ._version import __version__

DEFAULT_BASE_URL = "https://api.iolinversiones.com"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_RETRY_BACKOFF_BASE = 0.5
DEFAULT_RETRY_BACKOFF_MAX = 10.0
DEFAULT_REFRESH_LEEWAY_SECONDS = 60.0
DEFAULT_USER_AGENT = f"iol-rest-client/{__version__}"


@dataclass(frozen=True)
class ClientConfig:
    """Configuration for :class:`IOLClient` and :class:`AsyncIOLClient`.

    Args:
        base_url: Base URL of the IOL Inversiones API.
        timeout: Request timeout in seconds or an ``httpx.Timeout`` instance.
        max_retries: Maximum number of automatic retries for transient failures
            on idempotent requests (GET/PUT/DELETE or POST with ``X-Idempotency-Key``).
        retry_backoff_base: Initial exponential backoff delay in seconds.
        retry_backoff_max: Maximum backoff delay cap in seconds.
        refresh_leeway_seconds: Seconds before ``expires_at`` to proactively refresh
            the JWT access token.
        user_agent: ``User-Agent`` header sent on every HTTP request.
    """

    base_url: str = DEFAULT_BASE_URL
    timeout: float | httpx.Timeout = DEFAULT_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES
    retry_backoff_base: float = DEFAULT_RETRY_BACKOFF_BASE
    retry_backoff_max: float = DEFAULT_RETRY_BACKOFF_MAX
    refresh_leeway_seconds: float = DEFAULT_REFRESH_LEEWAY_SECONDS
    user_agent: str = DEFAULT_USER_AGENT

    def __post_init__(self) -> None:
        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0")
        if self.retry_backoff_base < 0:
            raise ValueError("retry_backoff_base must be >= 0")
        if self.retry_backoff_max < 0:
            raise ValueError("retry_backoff_max must be >= 0")
        if self.refresh_leeway_seconds < 0:
            raise ValueError("refresh_leeway_seconds must be >= 0")
