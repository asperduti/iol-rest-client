"""Tests for Assets resource (all 3 Assets endpoints, sync & async)."""

from __future__ import annotations

import httpx
import respx

from iol_rest_client import AsyncIOLClient, Country, IOLClient, Market
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

ASSET_DETAILS_DATA = {
    "symbol": "GGAL",
    "name": "Grupo Financiero Galicia",
    "asset_type": "stocks",
    "country": "AR",
    "market": "BCBA",
    "currency": "ARS",
    "default_settlement_term": "T1",
    "trading_info": {
        "lot_size": 1,
        "minimum_investment": 100.0,
        "minimum_quantity": 1,
    },
}

ASSET_TYPES_DATA = [
    {"id": "stocks", "name": "Acciones"},
    {"id": "cedears", "name": "CEDEARs"},
]

PANELS_DATA = [
    {"id": "merval", "name": "Panel Líder"},
]


def test_sync_assets_endpoints(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        detail_route = router.get("/broker/assets/GGAL").mock(
            return_value=httpx.Response(200, json=make_envelope(ASSET_DETAILS_DATA))
        )
        types_route = router.get("/broker/assets/types").mock(
            return_value=httpx.Response(200, json=make_envelope(ASSET_TYPES_DATA))
        )
        panels_route = router.get("/broker/assets/panels").mock(
            return_value=httpx.Response(200, json=make_envelope(PANELS_DATA))
        )

        details = iol_client.assets.get("GGAL", Market.BCBA)
        assert details.symbol == "GGAL"
        assert details.trading_info.lot_size == 1
        assert detail_route.calls[0].request.url.params["market"] == "BCBA"

        asset_types = iol_client.assets.get_types(Country.AR)
        assert len(asset_types) == 2
        assert asset_types[0].id == "stocks"
        assert types_route.calls[0].request.url.params["country"] == "AR"

        panels = iol_client.assets.get_panels(Country.AR, "stocks")
        assert len(panels) == 1
        assert panels[0].id == "merval"
        assert panels_route.calls[0].request.url.params["asset_type"] == "stocks"


async def test_async_assets_endpoints(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/broker/assets/GGAL").mock(
            return_value=httpx.Response(200, json=make_envelope(ASSET_DETAILS_DATA))
        )
        router.get("/broker/assets/types").mock(
            return_value=httpx.Response(200, json=make_envelope(ASSET_TYPES_DATA))
        )
        router.get("/broker/assets/panels").mock(
            return_value=httpx.Response(200, json=make_envelope(PANELS_DATA))
        )

        details = await async_iol_client.assets.get("GGAL", Market.BCBA)
        types = await async_iol_client.assets.get_types(Country.AR)
        panels = await async_iol_client.assets.get_panels(Country.AR, "stocks")

        assert details.default_settlement_term == "T1"
        assert len(types) == 2
        assert len(panels) == 1
