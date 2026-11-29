"""Tests for Health resource (GET /health)."""

from __future__ import annotations

import httpx
import respx

from iol_rest_client import AsyncIOLClient, ClientConfig, HealthStatus, IOLClient
from tests.conftest import BASE_URL, make_envelope


def test_sync_health_check_without_credentials(fast_config: ClientConfig) -> None:
    payload = {
        "status": "ok",
        "timestamp": "2026-01-15T12:00:00.000Z",
        "uptime": 12345.67,
        "version": "1.0.0",
    }
    with respx.mock(base_url=BASE_URL) as router:
        route = router.get("/health").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope(payload, path="/health", trace_id="trace-health"),
            )
        )
        with IOLClient(config=fast_config) as client:
            health = client.health.check()
            assert isinstance(health, HealthStatus)
            assert health.status == "ok"
            assert health.version == "1.0.0"
            assert health.uptime == 12345.67
            assert client.last_trace_id == "trace-health"
            assert "Authorization" not in route.calls[0].request.headers


async def test_async_health_check_without_credentials(fast_config: ClientConfig) -> None:
    payload = {
        "status": "ok",
        "timestamp": "2026-01-15T12:00:00.000Z",
        "uptime": 99.5,
        "version": "1.0.0",
    }
    with respx.mock(base_url=BASE_URL) as router:
        route = router.get("/health").mock(
            return_value=httpx.Response(200, json=make_envelope(payload, path="/health"))
        )
        async with AsyncIOLClient(config=fast_config) as client:
            health = await client.health.check()
            assert health.status == "ok"
            assert health.uptime == 99.5
            assert "Authorization" not in route.calls[0].request.headers
