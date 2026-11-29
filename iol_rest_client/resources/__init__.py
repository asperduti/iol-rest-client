"""API domain resource namespaces."""

from ._base import AsyncResource, SyncResource
from .accounts import AccountsResource, AsyncAccountsResource
from .assets import AssetsResource, AsyncAssetsResource
from .health import AsyncHealthResource, HealthResource
from .orders import AsyncOrdersResource, OrdersResource

__all__ = [
    "AccountsResource",
    "AssetsResource",
    "AsyncAccountsResource",
    "AsyncAssetsResource",
    "AsyncHealthResource",
    "AsyncOrdersResource",
    "AsyncResource",
    "HealthResource",
    "OrdersResource",
    "SyncResource",
]
