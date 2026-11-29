"""Shared pytest fixtures and helpers for mocking IOL Inversiones API responses."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
import pytest
import respx

from iol_rest_client import AsyncIOLClient, ClientConfig, IOLClient

BASE_URL = "https://api.iolinversiones.com"


def make_envelope(
    data: Any,
    *,
    path: str = "/test",
    method: str = "GET",
    status_code: int = 200,
    trace_id: str = "trace-1234",
) -> dict[str, Any]:
    return {
        "meta": {
            "timestamp": "2026-01-15T12:00:00.000Z",
            "path": path,
            "method": method,
            "status_code": status_code,
            "trace_id": trace_id,
        },
        "data": data,
        "error": None,
    }


def make_error_envelope(
    message: str,
    *,
    code: str = "ERROR",
    details: Any = None,
    path: str = "/test",
    method: str = "GET",
    status_code: int = 400,
    trace_id: str = "trace-err-1234",
) -> dict[str, Any]:
    error_obj: dict[str, Any] = {"message": message, "code": code}
    if details is not None:
        error_obj["details"] = details
    return {
        "meta": {
            "timestamp": "2026-01-15T12:00:00.000Z",
            "path": path,
            "method": method,
            "status_code": status_code,
            "trace_id": trace_id,
        },
        "data": None,
        "error": error_obj,
    }


def make_token_payload(
    *,
    access_token: str = "access-token-1",
    refresh_token: str = "refresh-token-1",
    expires_in: float = 900.0,
    expires_at: str | None = None,
) -> dict[str, Any]:
    if expires_at is None:
        dt = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        expires_at = dt.isoformat().replace("+00:00", "Z")
    return make_envelope(
        {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": expires_in,
            "expires_at": expires_at,
            "token_type": "bearer",
        },
        path="/auth/token",
        method="POST",
        status_code=200,
        trace_id="trace-auth",
    )


def mock_auth_route(
    router: respx.MockRouter,
    *,
    access_token: str = "access-token-1",
    refresh_token: str = "refresh-token-1",
    expires_in: float = 900.0,
) -> respx.Route:
    return router.post("/auth/token").mock(
        return_value=httpx.Response(
            200,
            json=make_token_payload(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=expires_in,
            ),
        )
    )


@pytest.fixture
def fast_config() -> ClientConfig:
    return ClientConfig(
        base_url=BASE_URL,
        timeout=5.0,
        max_retries=2,
        retry_backoff_base=0.0,
        retry_backoff_max=0.0,
        refresh_leeway_seconds=60.0,
    )


@pytest.fixture
def iol_client(fast_config: ClientConfig) -> IOLClient:
    client = IOLClient(username="user@example.com", password="secret", config=fast_config)
    yield client
    client.close()


@pytest.fixture
async def async_iol_client(fast_config: ClientConfig) -> AsyncIOLClient:
    client = AsyncIOLClient(username="user@example.com", password="secret", config=fast_config)
    yield client
    await client.aclose()
