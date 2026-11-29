"""API domain resource namespaces."""

from ._base import AsyncResource, SyncResource
from .health import AsyncHealthResource, HealthResource

__all__ = ["AsyncHealthResource", "AsyncResource", "HealthResource", "SyncResource"]
