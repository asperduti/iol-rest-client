"""Health resource (Estado): ``GET /health``."""

from __future__ import annotations

from ..models.health import HealthStatus
from ._base import AsyncResource, SyncResource


class HealthResource(SyncResource):
    """Synchronous health check operations."""

    def check(self) -> HealthStatus:
        """Verify API availability and uptime (``GET /health``).

        Does not require authentication.
        """
        return self._transport.request("GET", "/health", HealthStatus, auth_required=False)


class AsyncHealthResource(AsyncResource):
    """Asynchronous health check operations."""

    async def check(self) -> HealthStatus:
        """Verify API availability and uptime (``GET /health``).

        Does not require authentication.
        """
        return await self._transport.request("GET", "/health", HealthStatus, auth_required=False)
