"""Repos resource (Cauciones): estimate, create, and cancel repo operations."""

from __future__ import annotations

from typing import Any

from ..models.common import Currency, RepoPriceType
from ..models.repos import CancelRepoResponse, CreateRepoResponse, RepoFeeEstimate
from ._base import AsyncResource, SyncResource


def _build_repo_body(
    *,
    term_id: int,
    currency: Currency | str,
    amount: float,
    price_type: RepoPriceType | str,
    rate: float | None = None,
) -> dict[str, Any]:
    if str(price_type) == RepoPriceType.LIMIT.value and rate is None:
        raise ValueError("'rate' is required when price_type is 'limit'.")

    body: dict[str, Any] = {
        "term_id": term_id,
        "currency": str(currency),
        "amount": amount,
        "price_type": str(price_type),
    }
    if rate is not None:
        body["rate"] = rate
    return body


class ReposResource(SyncResource):
    """Synchronous repo (caución) endpoints."""

    def estimate(
        self,
        *,
        term_id: int,
        currency: Currency | str,
        amount: float,
        price_type: RepoPriceType | str,
        rate: float | None = None,
    ) -> list[RepoFeeEstimate]:
        """Preview commissions and taxes for a repo (``POST /broker/repos/estimate``)."""
        body = _build_repo_body(
            term_id=term_id,
            currency=currency,
            amount=amount,
            price_type=price_type,
            rate=rate,
        )
        return self._transport.request_list(
            "POST",
            "/broker/repos/estimate",
            RepoFeeEstimate,
            json_body=body,
        )

    def create(
        self,
        *,
        term_id: int,
        currency: Currency | str,
        amount: float,
        price_type: RepoPriceType | str,
        rate: float | None = None,
        idempotency_key: str | None = None,
    ) -> CreateRepoResponse:
        """Create a new repo order (``POST /broker/repos``).

        Automatically attaches a UUID v4 ``X-Idempotency-Key`` header if omitted.
        """
        body = _build_repo_body(
            term_id=term_id,
            currency=currency,
            amount=amount,
            price_type=price_type,
            rate=rate,
        )
        return self._transport.request(
            "POST",
            "/broker/repos",
            CreateRepoResponse,
            json_body=body,
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    def cancel(self, order_id: str) -> CancelRepoResponse:
        """Cancel a pending repo order (``DELETE /broker/repos/{order_id}``)."""
        return self._transport.request(
            "DELETE",
            f"/broker/repos/{order_id}",
            CancelRepoResponse,
        )


class AsyncReposResource(AsyncResource):
    """Asynchronous repo (caución) endpoints."""

    async def estimate(
        self,
        *,
        term_id: int,
        currency: Currency | str,
        amount: float,
        price_type: RepoPriceType | str,
        rate: float | None = None,
    ) -> list[RepoFeeEstimate]:
        """Preview commissions and taxes for a repo (``POST /broker/repos/estimate``)."""
        body = _build_repo_body(
            term_id=term_id,
            currency=currency,
            amount=amount,
            price_type=price_type,
            rate=rate,
        )
        return await self._transport.request_list(
            "POST",
            "/broker/repos/estimate",
            RepoFeeEstimate,
            json_body=body,
        )

    async def create(
        self,
        *,
        term_id: int,
        currency: Currency | str,
        amount: float,
        price_type: RepoPriceType | str,
        rate: float | None = None,
        idempotency_key: str | None = None,
    ) -> CreateRepoResponse:
        """Create a new repo order (``POST /broker/repos``)."""
        body = _build_repo_body(
            term_id=term_id,
            currency=currency,
            amount=amount,
            price_type=price_type,
            rate=rate,
        )
        return await self._transport.request(
            "POST",
            "/broker/repos",
            CreateRepoResponse,
            json_body=body,
            require_idempotency_key=True,
            idempotency_key=idempotency_key,
        )

    async def cancel(self, order_id: str) -> CancelRepoResponse:
        """Cancel a pending repo order (``DELETE /broker/repos/{order_id}``)."""
        return await self._transport.request(
            "DELETE",
            f"/broker/repos/{order_id}",
            CancelRepoResponse,
        )
