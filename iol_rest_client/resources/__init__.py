"""API domain resource namespaces."""

from ._base import AsyncResource, SyncResource
from .accounts import AccountsResource, AsyncAccountsResource
from .assets import AssetsResource, AsyncAssetsResource
from .health import AsyncHealthResource, HealthResource
from .market_data import AsyncMarketDataResource, MarketDataResource
from .mutual_funds import AsyncMutualFundsResource, MutualFundsResource
from .orders import AsyncOrdersResource, OrdersResource
from .repos import AsyncReposResource, ReposResource
from .watchlists import AsyncWatchlistsResource, WatchlistsResource

__all__ = [
    "AccountsResource",
    "AssetsResource",
    "AsyncAccountsResource",
    "AsyncAssetsResource",
    "AsyncHealthResource",
    "AsyncMarketDataResource",
    "AsyncMutualFundsResource",
    "AsyncOrdersResource",
    "AsyncReposResource",
    "AsyncResource",
    "AsyncWatchlistsResource",
    "HealthResource",
    "MarketDataResource",
    "MutualFundsResource",
    "OrdersResource",
    "ReposResource",
    "SyncResource",
    "WatchlistsResource",
]
