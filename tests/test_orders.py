"""Tests for Orders resource (all 3 Órdenes endpoints, sync & async)."""

from __future__ import annotations

import json
import uuid
from datetime import date

import httpx
import pytest
import respx

from iol_rest_client import (
    AsyncIOLClient,
    IOLClient,
    Market,
    OrderSide,
    OrderType,
    SettlementTerm,
)
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

CREATE_ORDER_DATA = {
    "successful_purchase": True,
    "messages": [{"code": "OK", "message": "Order placed"}],
    "order_id": "ord-12345",
}

ESTIMATE_ORDER_DATA = {
    "amount": {"currency": "ARS", "value": 55000.0},
    "commission": {"currency": "ARS", "value": 275.0},
    "regulatory_fees": {
        "vat": {"currency": "ARS", "value": 57.75},
        "market_fee": {"currency": "ARS", "value": 44.0},
    },
}

CANCEL_ORDER_DATA = {
    "order_id": "ord-12345",
    "status": "cancelled",
    "cancelled": True,
}


def test_order_client_side_validation(iol_client: IOLClient) -> None:
    with pytest.raises(ValueError, match=r"quantity.*notional"):
        iol_client.orders.create(
            symbol="GGAL",
            market_id=Market.BCBA,
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            due_date=date(2026, 1, 20),
        )

    with pytest.raises(ValueError, match=r"quantity.*notional"):
        iol_client.orders.create(
            symbol="GGAL",
            market_id=Market.BCBA,
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            due_date=date(2026, 1, 20),
            quantity=10,
            notional=50000,
        )

    with pytest.raises(ValueError, match="limit_price"):
        iol_client.orders.estimate(
            symbol="GGAL",
            market_id=Market.BCBA,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            due_date="2026-01-20",
            quantity=10,
        )


def test_sync_orders_create_estimate_and_cancel(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        create_route = router.post("/broker/orders").mock(
            return_value=httpx.Response(201, json=make_envelope(CREATE_ORDER_DATA, status_code=201))
        )
        est_route = router.post("/broker/orders/estimate").mock(
            return_value=httpx.Response(200, json=make_envelope(ESTIMATE_ORDER_DATA))
        )
        cancel_route = router.delete("/broker/orders/ord-12345").mock(
            return_value=httpx.Response(200, json=make_envelope(CANCEL_ORDER_DATA))
        )

        estimate = iol_client.orders.estimate(
            symbol="GGAL",
            market_id=Market.BCBA,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            due_date=date(2026, 1, 20),
            quantity=10,
            limit_price=5500.0,
            settlement_term=SettlementTerm.T1,
        )
        assert estimate.commission.value == 275.0
        assert estimate.regulatory_fees.vat.value == 57.75
        est_body = json.loads(est_route.calls[0].request.content)
        assert est_body["due_date"] == "2026-01-20"
        assert est_body["limit_price"] == 5500.0

        created = iol_client.orders.create(
            symbol="GGAL",
            market_id=Market.BCBA,
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            due_date="2026-01-20",
            notional=55000.0,
        )
        assert created.order_id == "ord-12345"
        assert created.successful_purchase is True
        idem_key = create_route.calls[0].request.headers["X-Idempotency-Key"]
        assert uuid.UUID(idem_key).version == 4

        cancelled = iol_client.orders.cancel("ord-12345")
        assert cancelled.cancelled is True
        assert cancel_route.call_count == 1


async def test_async_orders_endpoints(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.post("/broker/orders").mock(
            return_value=httpx.Response(201, json=make_envelope(CREATE_ORDER_DATA, status_code=201))
        )
        router.post("/broker/orders/estimate").mock(
            return_value=httpx.Response(200, json=make_envelope(ESTIMATE_ORDER_DATA))
        )
        router.delete("/broker/orders/ord-12345").mock(
            return_value=httpx.Response(200, json=make_envelope(CANCEL_ORDER_DATA))
        )

        est = await async_iol_client.orders.estimate(
            symbol="AAPL",
            market_id=Market.NASDAQ,
            side=OrderSide.SELL,
            order_type=OrderType.MARKET,
            due_date="2026-01-20",
            quantity=2,
        )
        created = await async_iol_client.orders.create(
            symbol="AAPL",
            market_id=Market.NASDAQ,
            side=OrderSide.SELL,
            order_type=OrderType.MARKET,
            due_date="2026-01-20",
            quantity=2,
        )
        cancelled = await async_iol_client.orders.cancel(created.order_id)

        assert est.amount.value == 55000.0
        assert created.order_id == "ord-12345"
        assert cancelled.cancelled is True
