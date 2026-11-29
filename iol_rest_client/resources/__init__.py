"""API domain resource namespaces."""

from ._base import AsyncResource, SyncResource
from .accounts import AccountsResource, AsyncAccountsResource
from .assets import AssetsResource, AsyncAssetsResource
from .health import AsyncHealthResource, HealthResource
from .market_data import AsyncMarketDataResource, MarketDataResource
from .orders import AsyncOrdersResource, OrdersResource
from .repos import AsyncReposResource, ReposResource

__all__ = [
    "AccountsResource",
    "AssetsResource",
    "AsyncAccountsResource",
    "AsyncAssetsResource",
    "AsyncHealthResource",
    "AsyncMarketDataResource",
    "AsyncOrdersResource",
    "AsyncReposResource",
    "AsyncResource",
    "HealthResource",
    "MarketDataResource",
    "OrdersResource",
    "ReposResource",
    "SyncResource",
]
