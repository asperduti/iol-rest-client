"""Tests for JWT authentication lifecycle, refresh, fallback, and concurrency safety."""

from __future__ import annotations

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import respx

from iol_rest_client import AsyncIOLClient, ClientConfig, IOLAuthenticationError, IOLClient
from iol_rest_client.auth import TokenState, parse_expires_at
from iol_rest_client.models.common import IOLBaseModel
from tests.conftest import BASE_URL, make_envelope, make_error_envelope, make_token_payload


class DummyPayload(IOLBaseModel):
    ok: bool


def test_sync_lazy_login_and_token_reuse(fast_config: ClientConfig) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        auth_route = router.post("/auth/token").mock(
            return_value=httpx.Response(200, json=make_token_payload(access_token="tok-1"))
        )
        data_route = router.get("/dummy").mock(
            return_value=httpx.Response(200, json=make_envelope({"ok": True}))
        )

        with IOLClient("alice", "s3cr3t", config=fast_config) as client:
            # Lazy auth: no request made in __init__
            assert auth_route.call_count == 0
            assert "s3cr3t" not in repr(client)

            res1 = client._transport.request("GET", "/dummy", DummyPayload)
            res2 = client._transport.request("GET", "/dummy", DummyPayload)

            assert res1.ok is True
            assert res2.ok is True
            assert auth_route.call_count == 1
            assert data_route.call_count == 2
            body = json.loads(auth_route.calls[0].request.content)
            assert body == {"grant_type": "password", "username": "alice", "password": "s3cr3t"}
            assert data_route.calls[0].request.headers["Authorization"] == "Bearer tok-1"


def test_sync_proactive_refresh_and_password_fallback(fast_config: ClientConfig) -> None:
    past = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
    with respx.mock(base_url=BASE_URL) as router:
        auth_route = router.post("/auth/token").mock(
            side_effect=[
                # First refresh_token attempt fails with 401 -> fallback to password
                httpx.Response(
                    401,
                    json=make_error_envelope("Refresh token expired", code="INVALID_REFRESH"),
                ),
                httpx.Response(200, json=make_token_payload(access_token="fresh-tok")),
            ]
        )
        router.get("/dummy").mock(
            return_value=httpx.Response(200, json=make_envelope({"ok": True}))
        )

        with IOLClient(
            "alice",
            "s3cr3t",
            access_token="old-tok",
            refresh_token="expired-ref",
            expires_at=past,
            config=fast_config,
        ) as client:
            res = client._transport.request("GET", "/dummy", DummyPayload)
            assert res.ok is True
            assert auth_route.call_count == 2
            first_body = json.loads(auth_route.calls[0].request.content)
            second_body = json.loads(auth_route.calls[1].request.content)
            assert first_body["grant_type"] == "refresh_token"
            assert second_body["grant_type"] == "password"


def test_sync_401_triggers_single_refresh_no_recursion(fast_config: ClientConfig) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        auth_route = router.post("/auth/token").mock(
            side_effect=[
                httpx.Response(
                    200, json=make_token_payload(access_token="tok-1", refresh_token="ref-1")
                ),
                httpx.Response(
                    200, json=make_token_payload(access_token="tok-2", refresh_token="ref-2")
                ),
            ]
        )
        data_route = router.get("/dummy").mock(
            side_effect=[
                httpx.Response(401, json=make_error_envelope("Token revoked", status_code=401)),
                httpx.Response(200, json=make_envelope({"ok": True})),
            ]
        )

        with IOLClient("alice", "s3cr3t", config=fast_config) as client:
            res = client._transport.request("GET", "/dummy", DummyPayload)
            assert res.ok is True
            assert auth_route.call_count == 2
            assert data_route.call_count == 2
            assert data_route.calls[1].request.headers["Authorization"] == "Bearer tok-2"


def test_sync_auth_401_does_not_recurse_infinitely(fast_config: ClientConfig) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        auth_route = router.post("/auth/token").mock(
            return_value=httpx.Response(
                401,
                json=make_error_envelope("Invalid credentials", code="INVALID_CREDENTIALS"),
            )
        )

        with IOLClient("alice", "wrong", config=fast_config) as client:
            with pytest.raises(IOLAuthenticationError) as exc_info:
                client.authenticate()
            assert exc_info.value.error_code == "INVALID_CREDENTIALS"
            assert auth_route.call_count == 1


def test_sync_missing_credentials_raises(fast_config: ClientConfig) -> None:
    with IOLClient(config=fast_config) as client:
        with pytest.raises(IOLAuthenticationError) as exc_info:
            client.authenticate()
        assert exc_info.value.error_code == "MISSING_CREDENTIALS"


def test_sync_thread_safe_token_refresh(fast_config: ClientConfig) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        auth_route = router.post("/auth/token").mock(
            return_value=httpx.Response(200, json=make_token_payload(access_token="shared-tok"))
        )
        router.get("/dummy").mock(
            return_value=httpx.Response(200, json=make_envelope({"ok": True}))
        )

        with IOLClient("alice", "s3cr3t", config=fast_config) as client:

            def call() -> bool:
                return client._transport.request("GET", "/dummy", DummyPayload).ok

            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(lambda _: call(), range(12)))

            assert all(results)
            assert auth_route.call_count == 1


async def test_async_auth_and_concurrent_stampede_protection(fast_config: ClientConfig) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        auth_route = router.post("/auth/token").mock(
            return_value=httpx.Response(200, json=make_token_payload(access_token="async-tok"))
        )
        router.get("/dummy").mock(
            return_value=httpx.Response(200, json=make_envelope({"ok": True}))
        )

        async with AsyncIOLClient("alice", "s3cr3t", config=fast_config) as client:
            assert "s3cr3t" not in repr(client)
            results = await asyncio.gather(
                *(client._transport.request("GET", "/dummy", DummyPayload) for _ in range(8))
            )
            assert all(r.ok for r in results)
            assert auth_route.call_count == 1


async def test_async_401_single_refresh_and_token_redaction(fast_config: ClientConfig) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        router.post("/auth/token").mock(
            side_effect=[
                httpx.Response(200, json=make_token_payload(access_token="a1", refresh_token="r1")),
                httpx.Response(200, json=make_token_payload(access_token="a2", refresh_token="r2")),
            ]
        )
        router.get("/dummy").mock(
            side_effect=[
                httpx.Response(401, json=make_error_envelope("Expired", status_code=401)),
                httpx.Response(200, json=make_envelope({"ok": True})),
            ]
        )

        async with AsyncIOLClient("alice", "s3cr3t", config=fast_config) as client:
            token = await client.authenticate()
            assert "a1" not in repr(token)
            res = await client._transport.request("GET", "/dummy", DummyPayload)
            assert res.ok is True


def test_parse_expires_at_fallback_and_state_repr() -> None:
    dt = parse_expires_at("not-a-date", expires_in=120)
    assert dt > datetime.now(timezone.utc)
    state = TokenState(access_token="super-secret", refresh_token="refresh-secret", expires_at=dt)
    assert "super-secret" not in repr(state)
    assert "refresh-secret" not in repr(state)
    assert state.is_expired(leeway_seconds=30) is False
