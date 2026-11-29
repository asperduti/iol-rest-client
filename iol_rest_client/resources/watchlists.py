"""Watchlists resource (Listas de Favoritos): full CRUD for watchlists and items."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..models.common import Market, SettlementTerm
from ..models.orders import OrderSettlementTerm
from ..models.watchlists import (
    AddWatchlistItemResponse,
    DeleteWatchlistResponse,
    RemoveWatchlistItemResponse,
    RenameWatchlistResponse,
    Watchlist,
    WatchlistItemInput,
)
from ._base import AsyncResource, SyncResource


def _build_create_body(
    name: str,
    items: Sequence[WatchlistItemInput | dict[str, Any]] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"name": name}
    if items is not None:
        serialized: list[dict[str, str]] = []
        for item in items:
            if isinstance(item, WatchlistItemInput):
                serialized.append({"symbol": item.symbol, "market": str(item.market)})
            else:
                serialized.append({"symbol": str(item["symbol"]), "market": str(item["market"])})
        body["items"] = serialized
    return body


class WatchlistsResource(SyncResource):
    """Synchronous watchlist management endpoints."""

    def create(
        self,
        name: str,
        *,
        items: Sequence[WatchlistItemInput | dict[str, Any]] | None = None,
    ) -> Watchlist:
        """Create a new watchlist (``POST /broker/watchlists``)."""
        return self._transport.request(
            "POST",
            "/broker/watchlists",
            Watchlist,
            json_body=_build_create_body(name, items),
        )

    def list(self) -> list[Watchlist]:
        """List all watchlists for the authenticated client (``GET /broker/watchlists``)."""
        return self._transport.request_list("GET", "/broker/watchlists", Watchlist)

    def get(
        self,
        watchlist_id: int | str,
        *,
        term: OrderSettlementTerm | SettlementTerm | str | None = None,
    ) -> Watchlist:
        """Retrieve a specific watchlist with item quotes."""
        return self._transport.request(
            "GET",
            f"/broker/watchlists/{watchlist_id}",
            Watchlist,
            params={"term": term},
        )

    def rename(self, watchlist_id: int | str, name: str) -> RenameWatchlistResponse:
        """Rename an existing watchlist (``PUT /broker/watchlists/{watchlist_id}``)."""
        return self._transport.request(
            "PUT",
            f"/broker/watchlists/{watchlist_id}",
            RenameWatchlistResponse,
            json_body={"name": name},
        )

    def delete(self, watchlist_id: int | str) -> DeleteWatchlistResponse:
        """Delete a watchlist and all of its items."""
        return self._transport.request(
            "DELETE",
            f"/broker/watchlists/{watchlist_id}",
            DeleteWatchlistResponse,
        )

    def add_item(
        self,
        watchlist_id: int | str,
        *,
        symbol: str,
        market: Market | str,
    ) -> AddWatchlistItemResponse:
        """Add an asset to a watchlist."""
        return self._transport.request(
            "POST",
            f"/broker/watchlists/{watchlist_id}/items",
            AddWatchlistItemResponse,
            json_body={"symbol": symbol, "market": str(market)},
        )

    def remove_item(
        self,
        watchlist_id: int | str,
        symbol: str,
        *,
        market: Market | str | None = None,
    ) -> RemoveWatchlistItemResponse:
        """Remove an asset from a watchlist."""
        return self._transport.request(
            "DELETE",
            f"/broker/watchlists/{watchlist_id}/items/{symbol}",
            RemoveWatchlistItemResponse,
            params={"market": market},
        )


class AsyncWatchlistsResource(AsyncResource):
    """Asynchronous watchlist management endpoints."""

    async def create(
        self,
        name: str,
        *,
        items: Sequence[WatchlistItemInput | dict[str, Any]] | None = None,
    ) -> Watchlist:
        """Create a new watchlist (``POST /broker/watchlists``)."""
        return await self._transport.request(
            "POST",
            "/broker/watchlists",
            Watchlist,
            json_body=_build_create_body(name, items),
        )

    async def list(self) -> list[Watchlist]:
        """List all watchlists for the authenticated client (``GET /broker/watchlists``)."""
        return await self._transport.request_list("GET", "/broker/watchlists", Watchlist)

    async def get(
        self,
        watchlist_id: int | str,
        *,
        term: OrderSettlementTerm | SettlementTerm | str | None = None,
    ) -> Watchlist:
        """Retrieve a specific watchlist with item quotes."""
        return await self._transport.request(
            "GET",
            f"/broker/watchlists/{watchlist_id}",
            Watchlist,
            params={"term": term},
        )

    async def rename(self, watchlist_id: int | str, name: str) -> RenameWatchlistResponse:
        """Rename an existing watchlist (``PUT /broker/watchlists/{watchlist_id}``)."""
        return await self._transport.request(
            "PUT",
            f"/broker/watchlists/{watchlist_id}",
            RenameWatchlistResponse,
            json_body={"name": name},
        )

    async def delete(self, watchlist_id: int | str) -> DeleteWatchlistResponse:
        """Delete a watchlist and all of its items."""
        return await self._transport.request(
            "DELETE",
            f"/broker/watchlists/{watchlist_id}",
            DeleteWatchlistResponse,
        )

    async def add_item(
        self,
        watchlist_id: int | str,
        *,
        symbol: str,
        market: Market | str,
    ) -> AddWatchlistItemResponse:
        """Add an asset to a watchlist."""
        return await self._transport.request(
            "POST",
            f"/broker/watchlists/{watchlist_id}/items",
            AddWatchlistItemResponse,
            json_body={"symbol": symbol, "market": str(market)},
        )

    async def remove_item(
        self,
        watchlist_id: int | str,
        symbol: str,
        *,
        market: Market | str | None = None,
    ) -> RemoveWatchlistItemResponse:
        """Remove an asset from a watchlist."""
        return await self._transport.request(
            "DELETE",
            f"/broker/watchlists/{watchlist_id}/items/{symbol}",
            RemoveWatchlistItemResponse,
            params={"market": market},
        )
