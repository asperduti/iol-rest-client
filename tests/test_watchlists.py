"""Tests for Watchlists resource (all 7 Watchlists endpoints, sync & async)."""

from __future__ import annotations

import json

import httpx
import respx

from iol_rest_client import (
    AsyncIOLClient,
    IOLClient,
    Market,
    OrderSettlementTerm,
    WatchlistItemInput,
)
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

WATCHLIST_DATA = {
    "id": 42,
    "name": "Argentina Core",
    "items_count": 1,
    "items": [
        {
            "symbol": "GGAL",
            "market": "BCBA",
            "name": "Grupo Financiero Galicia",
            "settlement_term": "T1",
            "asset_type": "stocks",
            "quote": {
                "last_price": 5500.0,
                "change_percent": 1.5,
                "volume": 100000,
                "traded_quantity": 100000,
                "traded_amount": 550000000.0,
                "average_price": 5480.0,
                "best_bid": 5495.0,
                "best_ask": 5505.0,
                "best_bid_size": 200,
                "best_ask_size": 150,
                "currency": "ARS",
                "last_updated": "2026-01-15T15:00:00Z",
            },
        }
    ],
}


def test_sync_watchlists_crud(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        create_route = router.post("/broker/watchlists").mock(
            return_value=httpx.Response(201, json=make_envelope(WATCHLIST_DATA, status_code=201))
        )
        router.get("/broker/watchlists").mock(
            return_value=httpx.Response(200, json=make_envelope([WATCHLIST_DATA]))
        )
        get_route = router.get("/broker/watchlists/42").mock(
            return_value=httpx.Response(200, json=make_envelope(WATCHLIST_DATA))
        )
        rename_route = router.put("/broker/watchlists/42").mock(
            return_value=httpx.Response(
                200, json=make_envelope({"id": 42, "name": "Renamed", "renamed": True})
            )
        )
        router.delete("/broker/watchlists/42").mock(
            return_value=httpx.Response(200, json=make_envelope({"id": 42, "deleted": True}))
        )
        add_route = router.post("/broker/watchlists/42/items").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope(
                    {"watchlist_id": 42, "symbol": "YPFD", "market": "BCBA", "added": True}
                ),
            )
        )
        rem_route = router.delete("/broker/watchlists/42/items/YPFD").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope(
                    {"watchlist_id": 42, "symbol": "YPFD", "market": "BCBA", "removed": True}
                ),
            )
        )

        created = iol_client.watchlists.create(
            "Argentina Core",
            items=[
                WatchlistItemInput(symbol="GGAL", market=Market.BCBA),
                {"symbol": "AAPL", "market": "NASDAQ"},
            ],
        )
        assert created.id == 42
        assert created.items[0].quote.last_price == 5500.0
        assert json.loads(create_route.calls[0].request.content) == {
            "name": "Argentina Core",
            "items": [
                {"symbol": "GGAL", "market": "BCBA"},
                {"symbol": "AAPL", "market": "NASDAQ"},
            ],
        }

        all_wls = iol_client.watchlists.list()
        assert len(all_wls) == 1

        detail = iol_client.watchlists.get(42, term=OrderSettlementTerm.T1)
        assert detail.items_count == 1
        assert get_route.calls[0].request.url.params["term"] == "T1"

        renamed = iol_client.watchlists.rename(42, "Renamed")
        assert renamed.renamed is True
        assert json.loads(rename_route.calls[0].request.content) == {"name": "Renamed"}

        added = iol_client.watchlists.add_item(42, symbol="YPFD", market=Market.BCBA)
        assert added.added is True
        assert json.loads(add_route.calls[0].request.content) == {
            "symbol": "YPFD",
            "market": "BCBA",
        }

        removed = iol_client.watchlists.remove_item(42, "YPFD", market=Market.BCBA)
        assert removed.removed is True
        assert rem_route.calls[0].request.url.params["market"] == "BCBA"

        deleted = iol_client.watchlists.delete(42)
        assert deleted.deleted is True


async def test_async_watchlists_crud(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.post("/broker/watchlists").mock(
            return_value=httpx.Response(201, json=make_envelope(WATCHLIST_DATA, status_code=201))
        )
        router.get("/broker/watchlists").mock(
            return_value=httpx.Response(200, json=make_envelope([WATCHLIST_DATA]))
        )
        router.get("/broker/watchlists/42").mock(
            return_value=httpx.Response(200, json=make_envelope(WATCHLIST_DATA))
        )
        router.put("/broker/watchlists/42").mock(
            return_value=httpx.Response(
                200, json=make_envelope({"id": 42, "name": "Renamed", "renamed": True})
            )
        )
        router.delete("/broker/watchlists/42").mock(
            return_value=httpx.Response(200, json=make_envelope({"id": 42, "deleted": True}))
        )
        router.post("/broker/watchlists/42/items").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope(
                    {"watchlist_id": 42, "symbol": "YPFD", "market": "BCBA", "added": True}
                ),
            )
        )
        router.delete("/broker/watchlists/42/items/YPFD").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope(
                    {"watchlist_id": 42, "symbol": "YPFD", "market": "BCBA", "removed": True}
                ),
            )
        )

        c = await async_iol_client.watchlists.create("Empty")
        ls = await async_iol_client.watchlists.list()
        g = await async_iol_client.watchlists.get(42)
        rn = await async_iol_client.watchlists.rename(42, "Renamed")
        ad = await async_iol_client.watchlists.add_item(42, symbol="YPFD", market=Market.BCBA)
        rm = await async_iol_client.watchlists.remove_item(42, "YPFD")
        dl = await async_iol_client.watchlists.delete(42)

        assert c.id == 42
        assert len(ls) == 1
        assert g.name == "Argentina Core"
        assert rn.renamed is True
        assert ad.added is True
        assert rm.removed is True
        assert dl.deleted is True
