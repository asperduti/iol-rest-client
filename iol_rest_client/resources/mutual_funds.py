"""Mutual Funds resource (FCI): subscriptions, redemptions, validations, cancellations."""

from __future__ import annotations

from typing import Any

from ..models.mutual_funds import (
    CancelMutualFundResponse,
    MutualFundTransactionResponse,
    MutualFundValidationResponse,
)
from ._base import AsyncResource, SyncResource


def _build_redemption_body(
    *,
    symbol: str,
    quantity: float | None = None,
    redeem_all: bool | None = None,
) -> dict[str, Any]:
    if quantity is not None and redeem_all is True:
        raise ValueError("Provide either 'quantity' or 'redeem_all=True', not both.")
    if quantity is None and not redeem_all:
        raise ValueError("Provide either 'quantity' or 'redeem_all=True'.")

    body: dict[str, Any] = {"symbol": symbol}
    if quantity is not None:
        body["quantity"] = quantity
    if redeem_all is not None:
        body["redeem_all"] = redeem_all
    return body


class MutualFundsResource(SyncResource):
    """Synchronous Mutual Fund (FCI) endpoints."""

    def subscribe(
        self,
        *,
        symbol: str,
        amount: float,
        idempotency_key: str | None = None,
    ) -> MutualFundTransactionResponse:
        """Subscribe to a mutual fund (``POST /broker/mutual-funds/subscriptions``).

        Automatically attaches a UUID v4 ``X-Idempotency-Key`` header if omitted.
        """
        return self._transport.request(
            "POST",
            "/broker/mutual-funds/subscriptions",
            MutualFundTransactionResponse,
            json_body={"symbol": symbol, "amount": amount},
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    def validate_subscription(
        self,
        *,
        symbol: str,
        amount: float,
    ) -> MutualFundValidationResponse:
        """Preview and validate an FCI subscription without executing it."""
        return self._transport.request(
            "POST",
            "/broker/mutual-funds/subscriptions/validate",
            MutualFundValidationResponse,
            json_body={"symbol": symbol, "amount": amount},
        )

    def redeem(
        self,
        *,
        symbol: str,
        quantity: float | None = None,
        redeem_all: bool | None = None,
        idempotency_key: str | None = None,
    ) -> MutualFundTransactionResponse:
        """Redeem mutual fund shares (``POST /broker/mutual-funds/redemptions``).

        Automatically attaches a UUID v4 ``X-Idempotency-Key`` header if omitted.
        """
        body = _build_redemption_body(
            symbol=symbol,
            quantity=quantity,
            redeem_all=redeem_all,
        )
        return self._transport.request(
            "POST",
            "/broker/mutual-funds/redemptions",
            MutualFundTransactionResponse,
            json_body=body,
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    def validate_redemption(
        self,
        *,
        symbol: str,
        quantity: float | None = None,
        redeem_all: bool | None = None,
    ) -> MutualFundValidationResponse:
        """Preview and validate an FCI redemption without executing it."""
        body = _build_redemption_body(
            symbol=symbol,
            quantity=quantity,
            redeem_all=redeem_all,
        )
        return self._transport.request(
            "POST",
            "/broker/mutual-funds/redemptions/validate",
            MutualFundValidationResponse,
            json_body=body,
        )

    def cancel(self, transaction_id: str) -> CancelMutualFundResponse:
        """Cancel a pending FCI subscription or redemption."""
        return self._transport.request(
            "DELETE",
            f"/broker/mutual-funds/{transaction_id}",
            CancelMutualFundResponse,
        )


class AsyncMutualFundsResource(AsyncResource):
    """Asynchronous Mutual Fund (FCI) endpoints."""

    async def subscribe(
        self,
        *,
        symbol: str,
        amount: float,
        idempotency_key: str | None = None,
    ) -> MutualFundTransactionResponse:
        """Subscribe to a mutual fund (``POST /broker/mutual-funds/subscriptions``)."""
        return await self._transport.request(
            "POST",
            "/broker/mutual-funds/subscriptions",
            MutualFundTransactionResponse,
            json_body={"symbol": symbol, "amount": amount},
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    async def validate_subscription(
        self,
        *,
        symbol: str,
        amount: float,
    ) -> MutualFundValidationResponse:
        """Preview and validate an FCI subscription without executing it."""
        return await self._transport.request(
            "POST",
            "/broker/mutual-funds/subscriptions/validate",
            MutualFundValidationResponse,
            json_body={"symbol": symbol, "amount": amount},
        )

    async def redeem(
        self,
        *,
        symbol: str,
        quantity: float | None = None,
        redeem_all: bool | None = None,
        idempotency_key: str | None = None,
    ) -> MutualFundTransactionResponse:
        """Redeem mutual fund shares (``POST /broker/mutual-funds/redemptions``)."""
        body = _build_redemption_body(
            symbol=symbol,
            quantity=quantity,
            redeem_all=redeem_all,
        )
        return await self._transport.request(
            "POST",
            "/broker/mutual-funds/redemptions",
            MutualFundTransactionResponse,
            json_body=body,
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    async def validate_redemption(
        self,
        *,
        symbol: str,
        quantity: float | None = None,
        redeem_all: bool | None = None,
    ) -> MutualFundValidationResponse:
        """Preview and validate an FCI redemption without executing it."""
        body = _build_redemption_body(
            symbol=symbol,
            quantity=quantity,
            redeem_all=redeem_all,
        )
        return await self._transport.request(
            "POST",
            "/broker/mutual-funds/redemptions/validate",
            MutualFundValidationResponse,
            json_body=body,
        )

    async def cancel(self, transaction_id: str) -> CancelMutualFundResponse:
        """Cancel a pending FCI subscription or redemption."""
        return await self._transport.request(
            "DELETE",
            f"/broker/mutual-funds/{transaction_id}",
            CancelMutualFundResponse,
        )
