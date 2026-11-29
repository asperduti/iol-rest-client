"""Watchlists (Listas de Favoritos) request/response models."""

from __future__ import annotations

from .common import IOLBaseModel, Market


class WatchlistItemInput(IOLBaseModel):
    """Input item used when creating a watchlist with initial assets."""

    symbol: str
    market: Market | str


class WatchlistItemQuote(IOLBaseModel):
    """Embedded quote snapshot attached to a watchlist item."""

    last_price: float | None = None
    change_percent: float | None = None
    volume: float | None = None
    traded_quantity: float | None = None
    traded_amount: float | None = None
    average_price: float | None = None
    best_bid: float | None = None
    best_ask: float | None = None
    best_bid_size: float | None = None
    best_ask_size: float | None = None
    currency: str | None = None
    last_updated: str | None = None


class WatchlistItem(IOLBaseModel):
    """Asset entry inside a watchlist."""

    symbol: str
    market: str | None = None
    name: str | None = None
    settlement_term: str | None = None
    asset_type: str | None = None
    quote: WatchlistItemQuote


class Watchlist(IOLBaseModel):
    """Watchlist payload returned by create, list, and get endpoints."""

    id: int
    name: str | None = None
    items: list[WatchlistItem]
    items_count: int


class RenameWatchlistResponse(IOLBaseModel):
    """Response payload for ``PUT /broker/watchlists/{watchlist_id}``."""

    id: int
    name: str
    renamed: bool


class DeleteWatchlistResponse(IOLBaseModel):
    """Response payload for ``DELETE /broker/watchlists/{watchlist_id}``."""

    id: int
    deleted: bool


class AddWatchlistItemResponse(IOLBaseModel):
    """Response payload for ``POST /broker/watchlists/{watchlist_id}/items``."""

    watchlist_id: int
    symbol: str
    market: str
    added: bool


class RemoveWatchlistItemResponse(IOLBaseModel):
    """Response payload for ``DELETE /broker/watchlists/{watchlist_id}/items/{symbol}``."""

    watchlist_id: int
    symbol: str
    market: str | None = None
    removed: bool
