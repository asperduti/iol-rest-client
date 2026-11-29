"""Authentication token models."""

from __future__ import annotations

from typing import Literal

from .common import IOLBaseModel


class TokenData(IOLBaseModel):
    """JWT token bundle returned by ``POST /auth/token``."""

    access_token: str
    refresh_token: str
    expires_in: float
    expires_at: str
    token_type: Literal["bearer"] = "bearer"

    def __repr__(self) -> str:
        return (
            f"TokenData(token_type={self.token_type!r}, "
            f"expires_in={self.expires_in!r}, "
            f"expires_at={self.expires_at!r}, "
            f"access_token='***', refresh_token='***')"
        )
