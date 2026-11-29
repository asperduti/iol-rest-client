"""Mutual Funds (FCI) subscription, redemption, validation, and cancellation models."""

from __future__ import annotations

from .common import IOLBaseModel, OperationMessage


class MutualFundTransactionResponse(IOLBaseModel):
    """Response payload for FCI subscription or redemption creation (HTTP 201)."""

    transaction_id: str | None = None
    successful: bool
    messages: list[OperationMessage]


class MutualFundValidationResponse(IOLBaseModel):
    """Response payload for FCI subscription or redemption validation."""

    valid: bool
    messages: list[OperationMessage]


class CancelMutualFundResponse(IOLBaseModel):
    """Response payload for ``DELETE /broker/mutual-funds/{transaction_id}``."""

    transaction_id: str
    status: str
    cancelled: bool
