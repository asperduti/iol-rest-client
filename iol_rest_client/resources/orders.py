"""Orders resource (Órdenes): create, estimate, and cancel trading orders."""

from __future__ import annotations

from typing import Any

from ..models.common import DateLike, Market, OrderSide, OrderType, SettlementTerm, format_date
from ..models.orders import (
    CancelOrderResponse,
    CreateOrderResponse,
    OrderEstimate,
    OrderSettlementTerm,
)
from ._base import AsyncResource, SyncResource


def _build_order_body(
    *,
    symbol: str,
    market_id: Market | str,
    side: OrderSide | str,
    order_type: OrderType | str,
    due_date: DateLike,
    quantity: float | None = None,
    notional: float | None = None,
    limit_price: float | None = None,
    settlement_term: OrderSettlementTerm | SettlementTerm | str | None = None,
) -> dict[str, Any]:
    if (quantity is None) == (notional is None):
        raise ValueError("Provide either 'quantity' or 'notional', but not both.")
    if str(order_type) == OrderType.LIMIT.value and limit_price is None:
        raise ValueError("'limit_price' is required when order_type is 'limit'.")

    body: dict[str, Any] = {
        "symbol": symbol,
        "market_id": str(market_id),
        "side": str(side),
        "order_type": str(order_type),
        "due_date": format_date(due_date),
    }
    if quantity is not None:
        body["quantity"] = quantity
    if notional is not None:
        body["notional"] = notional
    if limit_price is not None:
        body["limit_price"] = limit_price
    if settlement_term is not None:
        body["settlement_term"] = str(settlement_term)
    return body


class OrdersResource(SyncResource):
    """Synchronous trading order endpoints."""

    def create(
        self,
        *,
        symbol: str,
        market_id: Market | str,
        side: OrderSide | str,
        order_type: OrderType | str,
        due_date: DateLike,
        quantity: float | None = None,
        notional: float | None = None,
        limit_price: float | None = None,
        settlement_term: OrderSettlementTerm | SettlementTerm | str | None = None,
        idempotency_key: str | None = None,
    ) -> CreateOrderResponse:
        """Place a new buy or sell order (``POST /broker/orders``).

        Automatically attaches a UUID v4 ``X-Idempotency-Key`` header if none is
        supplied by the caller.
        """
        body = _build_order_body(
            symbol=symbol,
            market_id=market_id,
            side=side,
            order_type=order_type,
            due_date=due_date,
            quantity=quantity,
            notional=notional,
            limit_price=limit_price,
            settlement_term=settlement_term,
        )
        return self._transport.request(
            "POST",
            "/broker/orders",
            CreateOrderResponse,
            json_body=body,
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    def estimate(
        self,
        *,
        symbol: str,
        market_id: Market | str,
        side: OrderSide | str,
        order_type: OrderType | str,
        due_date: DateLike,
        quantity: float | None = None,
        notional: float | None = None,
        limit_price: float | None = None,
        settlement_term: OrderSettlementTerm | SettlementTerm | str | None = None,
    ) -> OrderEstimate:
        """Estimate commissions and fees for an order (``POST /broker/orders/estimate``)."""
        body = _build_order_body(
            symbol=symbol,
            market_id=market_id,
            side=side,
            order_type=order_type,
            due_date=due_date,
            quantity=quantity,
            notional=notional,
            limit_price=limit_price,
            settlement_term=settlement_term,
        )
        return self._transport.request(
            "POST",
            "/broker/orders/estimate",
            OrderEstimate,
            json_body=body,
        )

    def cancel(self, order_id: str) -> CancelOrderResponse:
        """Cancel a pending or in-progress order (``DELETE /broker/orders/{order_id}``)."""
        return self._transport.request(
            "DELETE",
            f"/broker/orders/{order_id}",
            CancelOrderResponse,
        )


class AsyncOrdersResource(AsyncResource):
    """Asynchronous trading order endpoints."""

    async def create(
        self,
        *,
        symbol: str,
        market_id: Market | str,
        side: OrderSide | str,
        order_type: OrderType | str,
        due_date: DateLike,
        quantity: float | None = None,
        notional: float | None = None,
        limit_price: float | None = None,
        settlement_term: OrderSettlementTerm | SettlementTerm | str | None = None,
        idempotency_key: str | None = None,
    ) -> CreateOrderResponse:
        """Place a new buy or sell order (``POST /broker/orders``)."""
        body = _build_order_body(
            symbol=symbol,
            market_id=market_id,
            side=side,
            order_type=order_type,
            due_date=due_date,
            quantity=quantity,
            notional=notional,
            limit_price=limit_price,
            settlement_term=settlement_term,
        )
        return await self._transport.request(
            "POST",
            "/broker/orders",
            CreateOrderResponse,
            json_body=body,
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    async def estimate(
        self,
        *,
        symbol: str,
        market_id: Market | str,
        side: OrderSide | str,
        order_type: OrderType | str,
        due_date: DateLike,
        quantity: float | None = None,
        notional: float | None = None,
        limit_price: float | None = None,
        settlement_term: OrderSettlementTerm | SettlementTerm | str | None = None,
    ) -> OrderEstimate:
        """Estimate commissions and fees for an order (``POST /broker/orders/estimate``)."""
        body = _build_order_body(
            symbol=symbol,
            market_id=market_id,
            side=side,
            order_type=order_type,
            due_date=due_date,
            quantity=quantity,
            notional=notional,
            limit_price=limit_price,
            settlement_term=settlement_term,
        )
        return await self._transport.request(
            "POST",
            "/broker/orders/estimate",
            OrderEstimate,
            json_body=body,
        )

    async def cancel(self, order_id: str) -> CancelOrderResponse:
        """Cancel a pending or in-progress order (``DELETE /broker/orders/{order_id}``)."""
        return await self._transport.request(
            "DELETE",
            f"/broker/orders/{order_id}",
            CancelOrderResponse,
        )
