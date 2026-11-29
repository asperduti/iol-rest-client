"""Tests for Repos resource (all 3 Cauciones endpoints, sync & async)."""

from __future__ import annotations

import json
import uuid

import httpx
import pytest
import respx

from iol_rest_client import AsyncIOLClient, Currency, IOLClient, RepoPriceType
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

ESTIMATE_REPO_DATA = [
    {
        "fee_type": "commission",
        "commission_type": "percentage",
        "commission_currency": "ARS",
        "amount": 120.0,
        "vat_amount": 25.2,
    }
]

CREATE_REPO_DATA = {"order_id": "repo-777"}

CANCEL_REPO_DATA = {
    "order_id": "repo-777",
    "status": "cancelled",
    "cancelled": True,
}


def test_repo_limit_requires_rate(iol_client: IOLClient) -> None:
    with pytest.raises(ValueError, match="rate"):
        iol_client.repos.create(
            term_id=1,
            currency=Currency.ARS,
            amount=100000.0,
            price_type=RepoPriceType.LIMIT,
        )


def test_sync_repos_estimate_create_and_cancel(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        est_route = router.post("/broker/repos/estimate").mock(
            return_value=httpx.Response(200, json=make_envelope(ESTIMATE_REPO_DATA))
        )
        create_route = router.post("/broker/repos").mock(
            return_value=httpx.Response(201, json=make_envelope(CREATE_REPO_DATA, status_code=201))
        )
        cancel_route = router.delete("/broker/repos/repo-777").mock(
            return_value=httpx.Response(200, json=make_envelope(CANCEL_REPO_DATA))
        )

        fees = iol_client.repos.estimate(
            term_id=1,
            currency=Currency.ARS,
            amount=100000.0,
            price_type=RepoPriceType.LIMIT,
            rate=32.5,
        )
        assert fees[0].amount == 120.0
        assert json.loads(est_route.calls[0].request.content)["rate"] == 32.5

        created = iol_client.repos.create(
            term_id=1,
            currency=Currency.ARS,
            amount=100000.0,
            price_type=RepoPriceType.MARKET,
        )
        assert created.order_id == "repo-777"
        assert uuid.UUID(create_route.calls[0].request.headers["X-Idempotency-Key"]).version == 4

        cancelled = iol_client.repos.cancel("repo-777")
        assert cancelled.cancelled is True
        assert cancel_route.call_count == 1


async def test_async_repos_endpoints(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.post("/broker/repos/estimate").mock(
            return_value=httpx.Response(200, json=make_envelope(ESTIMATE_REPO_DATA))
        )
        router.post("/broker/repos").mock(
            return_value=httpx.Response(201, json=make_envelope(CREATE_REPO_DATA, status_code=201))
        )
        router.delete("/broker/repos/repo-777").mock(
            return_value=httpx.Response(200, json=make_envelope(CANCEL_REPO_DATA))
        )

        fees = await async_iol_client.repos.estimate(
            term_id=1,
            currency=Currency.ARS,
            amount=100000.0,
            price_type=RepoPriceType.MARKET,
        )
        created = await async_iol_client.repos.create(
            term_id=1,
            currency=Currency.ARS,
            amount=100000.0,
            price_type=RepoPriceType.LIMIT,
            rate=32.5,
        )
        cancelled = await async_iol_client.repos.cancel(created.order_id)

        assert len(fees) == 1
        assert created.order_id == "repo-777"
        assert cancelled.cancelled is True
