"""Public sync and async clients for the IOL Inversiones REST API."""

from __future__ import annotations

from datetime import datetime
from types import TracebackType

import httpx

from .auth import AsyncAuthManager, SyncAuthManager
from .config import (
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_REFRESH_LEEWAY_SECONDS,
    DEFAULT_TIMEOUT,
    ClientConfig,
)
from .models.auth import TokenData
from .models.common import ResponseMeta
from .resources.accounts import AccountsResource, AsyncAccountsResource
from .resources.assets import AssetsResource, AsyncAssetsResource
from .resources.health import AsyncHealthResource, HealthResource
from .resources.market_data import AsyncMarketDataResource, MarketDataResource
from .resources.mutual_funds import AsyncMutualFundsResource, MutualFundsResource
from .resources.orders import AsyncOrdersResource, OrdersResource
from .resources.repos import AsyncReposResource, ReposResource
from .resources.watchlists import AsyncWatchlistsResource, WatchlistsResource
from .transport import AsyncTransport, SyncTransport


def _resolve_config(
    *,
    config: ClientConfig | None,
    base_url: str | None,
    timeout: float | httpx.Timeout | None,
    max_retries: int | None,
    refresh_leeway_seconds: float | None,
) -> ClientConfig:
    if config is not None:
        return config
    return ClientConfig(
        base_url=base_url if base_url is not None else DEFAULT_BASE_URL,
        timeout=timeout if timeout is not None else DEFAULT_TIMEOUT,
        max_retries=max_retries if max_retries is not None else DEFAULT_MAX_RETRIES,
        refresh_leeway_seconds=(
            refresh_leeway_seconds
            if refresh_leeway_seconds is not None
            else DEFAULT_REFRESH_LEEWAY_SECONDS
        ),
    )


class IOLClient:
    """Synchronous production client for the IOL Inversiones REST API.

    Supports lazy JWT authentication, automatic token refresh, UUID v4 idempotency
    keys on financial writes, safe retries with backoff, and context-managed
    connection pooling.
    """

    def __init__(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        access_token: str | None = None,
        refresh_token: str | None = None,
        expires_at: datetime | str | None = None,
        base_url: str | None = None,
        timeout: float | httpx.Timeout | None = None,
        max_retries: int | None = None,
        refresh_leeway_seconds: float | None = None,
        config: ClientConfig | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._config = _resolve_config(
            config=config,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            refresh_leeway_seconds=refresh_leeway_seconds,
        )
        self._auth = SyncAuthManager(
            username=username,
            password=password,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
            leeway_seconds=self._config.refresh_leeway_seconds,
        )
        self._transport = SyncTransport(
            self._config,
            self._auth,
            http_client=http_client,
        )
        self.health = HealthResource(self._transport)
        self.accounts = AccountsResource(self._transport)
        self.orders = OrdersResource(self._transport)
        self.assets = AssetsResource(self._transport)
        self.market_data = MarketDataResource(self._transport)
        self.repos = ReposResource(self._transport)
        self.mutual_funds = MutualFundsResource(self._transport)
        self.watchlists = WatchlistsResource(self._transport)

    @property
    def config(self) -> ClientConfig:
        """Active client configuration."""
        return self._config

    @property
    def last_meta(self) -> ResponseMeta | None:
        """Envelope metadata from the most recent successful API response."""
        return self._transport.last_meta

    @property
    def last_trace_id(self) -> str | None:
        """``trace_id`` from the most recent successful API response."""
        return self._transport.last_trace_id

    def authenticate(self, *, force_password: bool = False) -> TokenData:
        """Explicitly obtain or refresh the JWT access token via ``POST /auth/token``."""
        return self._transport.authenticate(force_password=force_password)

    def close(self) -> None:
        """Close the underlying ``httpx.Client`` connection pool."""
        self._transport.close()

    def __enter__(self) -> IOLClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"IOLClient(base_url={self._config.base_url!r}, auth={self._auth!r})"


class AsyncIOLClient:
    """Asynchronous production client for the IOL Inversiones REST API."""

    def __init__(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        access_token: str | None = None,
        refresh_token: str | None = None,
        expires_at: datetime | str | None = None,
        base_url: str | None = None,
        timeout: float | httpx.Timeout | None = None,
        max_retries: int | None = None,
        refresh_leeway_seconds: float | None = None,
        config: ClientConfig | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._config = _resolve_config(
            config=config,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            refresh_leeway_seconds=refresh_leeway_seconds,
        )
        self._auth = AsyncAuthManager(
            username=username,
            password=password,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
            leeway_seconds=self._config.refresh_leeway_seconds,
        )
        self._transport = AsyncTransport(
            self._config,
            self._auth,
            http_client=http_client,
        )
        self.health = AsyncHealthResource(self._transport)
        self.accounts = AsyncAccountsResource(self._transport)
        self.orders = AsyncOrdersResource(self._transport)
        self.assets = AsyncAssetsResource(self._transport)
        self.market_data = AsyncMarketDataResource(self._transport)
        self.repos = AsyncReposResource(self._transport)
        self.mutual_funds = AsyncMutualFundsResource(self._transport)
        self.watchlists = AsyncWatchlistsResource(self._transport)

    @property
    def config(self) -> ClientConfig:
        """Active client configuration."""
        return self._config

    @property
    def last_meta(self) -> ResponseMeta | None:
        """Envelope metadata from the most recent successful API response."""
        return self._transport.last_meta

    @property
    def last_trace_id(self) -> str | None:
        """``trace_id`` from the most recent successful API response."""
        return self._transport.last_trace_id

    async def authenticate(self, *, force_password: bool = False) -> TokenData:
        """Explicitly obtain or refresh the JWT access token via ``POST /auth/token``."""
        return await self._transport.authenticate(force_password=force_password)

    async def aclose(self) -> None:
        """Close the underlying ``httpx.AsyncClient`` connection pool."""
        await self._transport.aclose()

    async def __aenter__(self) -> AsyncIOLClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    def __repr__(self) -> str:
        return f"AsyncIOLClient(base_url={self._config.base_url!r}, auth={self._auth!r})"
