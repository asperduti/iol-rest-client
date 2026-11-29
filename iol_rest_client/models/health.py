"""Health check response models."""

from __future__ import annotations

from .common import IOLBaseModel


class HealthStatus(IOLBaseModel):
    """Response payload for ``GET /health``."""

    status: str
    timestamp: str
    uptime: float
    version: str
