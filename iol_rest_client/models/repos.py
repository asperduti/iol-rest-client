"""Repo (Caución) operation models."""

from __future__ import annotations

from .common import IOLBaseModel


class RepoFeeEstimate(IOLBaseModel):
    """Estimated fee item returned by ``POST /broker/repos/estimate``."""

    fee_type: str
    commission_type: str
    commission_currency: str
    amount: float
    vat_amount: float


class CreateRepoResponse(IOLBaseModel):
    """Response payload for ``POST /broker/repos`` (HTTP 201)."""

    order_id: str


class CancelRepoResponse(IOLBaseModel):
    """Response payload for ``DELETE /broker/repos/{order_id}``."""

    order_id: str
    status: str
    cancelled: bool
