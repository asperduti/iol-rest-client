"""Tests for Mutual Funds resource (all 5 FCI endpoints, sync & async)."""

from __future__ import annotations

import json
import uuid

import httpx
import pytest
import respx

from iol_rest_client import AsyncIOLClient, IOLClient
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

TX_DATA = {
    "transaction_id": "fci-101",
    "successful": True,
    "messages": [{"code": "OK", "message": "Accepted"}],
}

VALIDATION_DATA = {
    "valid": True,
    "messages": [],
}

CANCEL_DATA = {
    "transaction_id": "fci-101",
    "status": "cancelled",
    "cancelled": True,
}


def test_redemption_client_side_validation(iol_client: IOLClient) -> None:
    with pytest.raises(ValueError, match="redeem_all"):
        iol_client.mutual_funds.redeem(symbol="PREMIER")

    with pytest.raises(ValueError, match="not both"):
        iol_client.mutual_funds.validate_redemption(
            symbol="PREMIER", quantity=100.0, redeem_all=True
        )


def test_sync_mutual_funds_endpoints(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        sub_route = router.post("/broker/mutual-funds/subscriptions").mock(
            return_value=httpx.Response(201, json=make_envelope(TX_DATA, status_code=201))
        )
        router.post("/broker/mutual-funds/subscriptions/validate").mock(
            return_value=httpx.Response(200, json=make_envelope(VALIDATION_DATA))
        )
        red_route = router.post("/broker/mutual-funds/redemptions").mock(
            return_value=httpx.Response(201, json=make_envelope(TX_DATA, status_code=201))
        )
        router.post("/broker/mutual-funds/redemptions/validate").mock(
            return_value=httpx.Response(200, json=make_envelope(VALIDATION_DATA))
        )
        cancel_route = router.delete("/broker/mutual-funds/fci-101").mock(
            return_value=httpx.Response(200, json=make_envelope(CANCEL_DATA))
        )

        val_sub = iol_client.mutual_funds.validate_subscription(symbol="PREMIER", amount=50000.0)
        assert val_sub.valid is True

        sub = iol_client.mutual_funds.subscribe(symbol="PREMIER", amount=50000.0)
        assert sub.successful is True
        assert sub.transaction_id == "fci-101"
        assert uuid.UUID(sub_route.calls[0].request.headers["X-Idempotency-Key"]).version == 4

        val_red = iol_client.mutual_funds.validate_redemption(symbol="PREMIER", redeem_all=True)
        assert val_red.valid is True

        red = iol_client.mutual_funds.redeem(symbol="PREMIER", quantity=100.0)
        assert red.successful is True
        assert json.loads(red_route.calls[0].request.content) == {
            "symbol": "PREMIER",
            "quantity": 100.0,
        }
        assert uuid.UUID(red_route.calls[0].request.headers["X-Idempotency-Key"]).version == 4

        cancelled = iol_client.mutual_funds.cancel("fci-101")
        assert cancelled.cancelled is True
        assert cancel_route.call_count == 1


async def test_async_mutual_funds_endpoints(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.post("/broker/mutual-funds/subscriptions").mock(
            return_value=httpx.Response(201, json=make_envelope(TX_DATA, status_code=201))
        )
        router.post("/broker/mutual-funds/subscriptions/validate").mock(
            return_value=httpx.Response(200, json=make_envelope(VALIDATION_DATA))
        )
        router.post("/broker/mutual-funds/redemptions").mock(
            return_value=httpx.Response(201, json=make_envelope(TX_DATA, status_code=201))
        )
        router.post("/broker/mutual-funds/redemptions/validate").mock(
            return_value=httpx.Response(200, json=make_envelope(VALIDATION_DATA))
        )
        router.delete("/broker/mutual-funds/fci-101").mock(
            return_value=httpx.Response(200, json=make_envelope(CANCEL_DATA))
        )

        vs = await async_iol_client.mutual_funds.validate_subscription(
            symbol="PREMIER", amount=10000.0
        )
        s = await async_iol_client.mutual_funds.subscribe(symbol="PREMIER", amount=10000.0)
        vr = await async_iol_client.mutual_funds.validate_redemption(
            symbol="PREMIER", redeem_all=True
        )
        r = await async_iol_client.mutual_funds.redeem(symbol="PREMIER", redeem_all=True)
        c = await async_iol_client.mutual_funds.cancel("fci-101")

        assert vs.valid is True
        assert s.successful is True
        assert vr.valid is True
        assert r.successful is True
        assert c.cancelled is True
