"""Trading order request/response models (Órdenes)."""

from __future__ import annotations

from .common import IOLBaseModel, OperationMessage, StrEnum


class OrderSettlementTerm(StrEnum):
    """Settlement terms supported for trading orders."""

    T0 = "T0"
    T1 = "T1"
    T2 = "T2"


class MonetaryAmount(IOLBaseModel):
    """Monetary value paired with its currency code."""

    currency: str
    value: float


class RegulatoryFees(IOLBaseModel):
    """Regulatory fee breakdown for an estimated order."""

    vat: MonetaryAmount
    market_fee: MonetaryAmount


class OrderEstimate(IOLBaseModel):
    """Response payload for ``POST /broker/orders/estimate``."""

    amount: MonetaryAmount
    commission: MonetaryAmount
    regulatory_fees: RegulatoryFees


class CreateOrderResponse(IOLBaseModel):
    """Response payload for ``POST /broker/orders`` (HTTP 201)."""

    successful_purchase: bool
    messages: list[OperationMessage]
    order_id: str


class CancelOrderResponse(IOLBaseModel):
    """Response payload for ``DELETE /broker/orders/{order_id}``."""

    order_id: str
    status: str
    cancelled: bool
