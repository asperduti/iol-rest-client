"""Market Data resource (Datos de Mercado): quotes, depth, screener, options, repos, bars."""

from __future__ import annotations

from ..models.common import Country, Currency, DateLike, Market, MarketDataTerm, format_date
from ..models.market_data import (
    MarketBars,
    MarketDepth,
    MarketQuote,
    OptionContract,
    RepoQuote,
    RepoTerm,
    ScreenerItem,
)
from ._base import AsyncResource, SyncResource


class MarketDataResource(SyncResource):
    """Synchronous market data endpoints."""

    def get_quote(
        self,
        symbol: str,
        market: Market | str,
        term: MarketDataTerm | str,
    ) -> MarketQuote:
        """Retrieve real-time quote (``GET /broker/market-data/{symbol}/quote``)."""
        return self._transport.request(
            "GET",
            f"/broker/market-data/{symbol}/quote",
            MarketQuote,
            params={"market": market, "term": term},
        )

    def get_depth(
        self,
        symbol: str,
        market: Market | str,
        term: MarketDataTerm | str,
    ) -> MarketDepth:
        """Retrieve order book depth (``GET /broker/market-data/{symbol}/depth``)."""
        return self._transport.request(
            "GET",
            f"/broker/market-data/{symbol}/depth",
            MarketDepth,
            params={"market": market, "term": term},
        )

    def screener(
        self,
        country: Country | str,
        asset_type: str,
        panel: str,
        term: MarketDataTerm | str,
    ) -> list[ScreenerItem]:
        """Browse multiple assets by country, asset type, panel, and term."""
        return self._transport.request_list(
            "GET",
            "/broker/market-data/screener",
            ScreenerItem,
            params={
                "country": country,
                "asset_type": asset_type,
                "panel": panel,
                "term": term,
            },
        )

    def get_options(
        self,
        symbol: str,
        market: Market | str,
    ) -> list[OptionContract]:
        """Retrieve option chain for an underlying asset."""
        return self._transport.request_list(
            "GET",
            f"/broker/market-data/{symbol}/options",
            OptionContract,
            params={"market": market},
        )

    def get_repo_terms(self, currency: Currency | str) -> list[RepoTerm]:
        """Retrieve available repo (caución) terms for a currency."""
        return self._transport.request_list(
            "GET",
            "/broker/market-data/repos/terms",
            RepoTerm,
            params={"currency": currency},
        )

    def get_repo_quotes(
        self,
        term_id: int,
        currency: Currency | str,
    ) -> list[RepoQuote]:
        """Retrieve repo (caución) order book for a term and currency."""
        return self._transport.request_list(
            "GET",
            "/broker/market-data/repos/quotes",
            RepoQuote,
            params={"term_id": term_id, "currency": currency},
        )

    def get_bars(
        self,
        symbol: str,
        market: Market | str,
        date_from: DateLike,
        date_to: DateLike,
    ) -> MarketBars:
        """Retrieve daily historical OHLCV bars (``GET /broker/market-data/{symbol}/bars``)."""
        return self._transport.request(
            "GET",
            f"/broker/market-data/{symbol}/bars",
            MarketBars,
            params={
                "market": market,
                "from": format_date(date_from),
                "to": format_date(date_to),
            },
        )


class AsyncMarketDataResource(AsyncResource):
    """Asynchronous market data endpoints."""

    async def get_quote(
        self,
        symbol: str,
        market: Market | str,
        term: MarketDataTerm | str,
    ) -> MarketQuote:
        """Retrieve real-time quote (``GET /broker/market-data/{symbol}/quote``)."""
        return await self._transport.request(
            "GET",
            f"/broker/market-data/{symbol}/quote",
            MarketQuote,
            params={"market": market, "term": term},
        )

    async def get_depth(
        self,
        symbol: str,
        market: Market | str,
        term: MarketDataTerm | str,
    ) -> MarketDepth:
        """Retrieve order book depth (``GET /broker/market-data/{symbol}/depth``)."""
        return await self._transport.request(
            "GET",
            f"/broker/market-data/{symbol}/depth",
            MarketDepth,
            params={"market": market, "term": term},
        )

    async def screener(
        self,
        country: Country | str,
        asset_type: str,
        panel: str,
        term: MarketDataTerm | str,
    ) -> list[ScreenerItem]:
        """Browse multiple assets by country, asset type, panel, and term."""
        return await self._transport.request_list(
            "GET",
            "/broker/market-data/screener",
            ScreenerItem,
            params={
                "country": country,
                "asset_type": asset_type,
                "panel": panel,
                "term": term,
            },
        )

    async def get_options(
        self,
        symbol: str,
        market: Market | str,
    ) -> list[OptionContract]:
        """Retrieve option chain for an underlying asset."""
        return await self._transport.request_list(
            "GET",
            f"/broker/market-data/{symbol}/options",
            OptionContract,
            params={"market": market},
        )

    async def get_repo_terms(self, currency: Currency | str) -> list[RepoTerm]:
        """Retrieve available repo (caución) terms for a currency."""
        return await self._transport.request_list(
            "GET",
            "/broker/market-data/repos/terms",
            RepoTerm,
            params={"currency": currency},
        )

    async def get_repo_quotes(
        self,
        term_id: int,
        currency: Currency | str,
    ) -> list[RepoQuote]:
        """Retrieve repo (caución) order book for a term and currency."""
        return await self._transport.request_list(
            "GET",
            "/broker/market-data/repos/quotes",
            RepoQuote,
            params={"term_id": term_id, "currency": currency},
        )

    async def get_bars(
        self,
        symbol: str,
        market: Market | str,
        date_from: DateLike,
        date_to: DateLike,
    ) -> MarketBars:
        """Retrieve daily historical OHLCV bars (``GET /broker/market-data/{symbol}/bars``)."""
        return await self._transport.request(
            "GET",
            f"/broker/market-data/{symbol}/bars",
            MarketBars,
            params={
                "market": market,
                "from": format_date(date_from),
                "to": format_date(date_to),
            },
        )
