"""API domain resource namespaces."""

from ._base import AsyncResource, SyncResource
from .accounts import AccountsResource, AsyncAccountsResource
from .health import AsyncHealthResource, HealthResource

__all__ = [
    "AccountsResource",
    "AsyncAccountsResource",
    "AsyncHealthResource",
    "AsyncResource",
    "HealthResource",
    "SyncResource",
]
