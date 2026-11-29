"""Tests for HTTP transport retries, idempotency keys, error parsing, and config validation."""

from __future__ import annotations

import uuid

import httpx
import pytest
import respx

from iol_rest_client import (
    AsyncIOLClient,
    ClientConfig,
    IOLClient,
    IOLNetworkError,
    IOLRateLimitError,
    IOLResponseParseError,
    IOLServerError,
    IOLTimeoutError,
)
from iol_rest_client.models.common import IOLBaseModel
from tests.conftest import BASE_URL, make_envelope, make_error_envelope, mock_auth_route


class ItemModel(IOLBaseModel):
    id: int
    name: str


def test_config_rejects_negative_values() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        ClientConfig(max_retries=-1)
    with pytest.raises(ValueError, match="retry_backoff_base"):
        ClientConfig(retry_backoff_base=-0.1)
    with pytest.raises(ValueError, match="retry_backoff_max"):
        ClientConfig(retry_backoff_max=-1.0)
    with pytest.raises(ValueError, match="refresh_leeway_seconds"):
        ClientConfig(refresh_leeway_seconds=-5.0)


def test_sync_retries_transient_503_and_429_on_get(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        route = router.get("/items").mock(
            side_effect=[
                httpx.Response(503, json=make_error_envelope("Unavailable", status_code=503)),
                httpx.Response(
                    429,
                    headers={"Retry-After": "0"},
                    json=make_error_envelope("Slow down", status_code=429),
                ),
                httpx.Response(
                    200,
                    json=make_envelope(
                        [{"id": 1, "name": "GGAL"}],
                        path="/items",
                        trace_id="trace-items-ok",
                    ),
                ),
            ]
        )

        items = iol_client._transport.request_list("GET", "/items", ItemModel)
        assert len(items) == 1
        assert items[0].name == "GGAL"
        assert route.call_count == 3
        assert iol_client.last_trace_id == "trace-items-ok"


def test_sync_does_not_retry_non_idempotent_post(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        route = router.post("/non-idempotent").mock(
            return_value=httpx.Response(
                503, json=make_error_envelope("Server down", status_code=503)
            )
        )

        with pytest.raises(IOLServerError):
            iol_client._transport.request("POST", "/non-idempotent", ItemModel, json_body={})
        assert route.call_count == 1


def test_sync_auto_generates_idempotency_key_and_retries_post(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        route = router.post("/idempotent").mock(
            side_effect=[
                httpx.Response(502, json=make_error_envelope("Bad gateway", status_code=502)),
                httpx.Response(
                    201,
                    json=make_envelope({"id": 7, "name": "order"}, status_code=201),
                ),
            ]
        )

        item = iol_client._transport.request(
            "POST",
            "/idempotent",
            ItemModel,
            json_body={"a": 1},
            require_idempotency_key=True,
        )
        assert item.id == 7
        assert route.call_count == 2
        key1 = route.calls[0].request.headers["X-Idempotency-Key"]
        key2 = route.calls[1].request.headers["X-Idempotency-Key"]
        # Same UUID v4 reused across retries
        assert key1 == key2
        parsed = uuid.UUID(key1)
        assert parsed.version == 4


def test_sync_respects_caller_idempotency_key(iol_client: IOLClient) -> None:
    custom_key = "11111111-2222-4333-8444-555555555555"
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        route = router.post("/idempotent").mock(
            return_value=httpx.Response(201, json=make_envelope({"id": 1, "name": "ok"}))
        )
        iol_client._transport.request(
            "POST",
            "/idempotent",
            ItemModel,
            json_body={},
            require_idempotency_key=True,
            idempotency_key=custom_key,
        )
        assert route.calls[0].request.headers["X-Idempotency-Key"] == custom_key


def test_sync_network_and_timeout_errors(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/timeout").mock(side_effect=httpx.ReadTimeout("timed out"))
        router.get("/neterr").mock(side_effect=httpx.ConnectError("connection refused"))

        with pytest.raises(IOLTimeoutError):
            iol_client._transport.request("GET", "/timeout", ItemModel)

        with pytest.raises(IOLNetworkError):
            iol_client._transport.request("GET", "/neterr", ItemModel)


def test_sync_invalid_json_and_schema_mismatch_raise_parse_error(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/bad-json").mock(return_value=httpx.Response(200, text="<html>not json</html>"))
        router.get("/bad-schema").mock(
            return_value=httpx.Response(200, json=make_envelope({"id": "not-int"}))
        )

        with pytest.raises(IOLResponseParseError):
            iol_client._transport.request("GET", "/bad-json", ItemModel)

        with pytest.raises(IOLResponseParseError):
            iol_client._transport.request("GET", "/bad-schema", ItemModel)


async def test_async_transport_retries_and_rate_limit_exhausted(
    async_iol_client: AsyncIOLClient,
) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        route = router.get("/limited").mock(
            return_value=httpx.Response(
                429,
                headers={"Retry-After": "0"},
                json=make_error_envelope("Rate limit exceeded", status_code=429),
            )
        )

        with pytest.raises(IOLRateLimitError):
            await async_iol_client._transport.request("GET", "/limited", ItemModel)
        # 1 initial + 2 retries
        assert route.call_count == 3
