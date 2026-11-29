"""API domain resource namespaces."""

from ._base import AsyncResource, SyncResource
from .accounts import AccountsResource, AsyncAccountsResource
from .health import AsyncHealthResource, HealthResource
from .orders import AsyncOrdersResource, OrdersResource

__all__ = [
    "AccountsResource",
    "AsyncAccountsResource",
    "AsyncHealthResource",
    "AsyncOrdersResource",
    "AsyncResource",
    "HealthResource",
    "OrdersResource",
    "SyncResource",
]
