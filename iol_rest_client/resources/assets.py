"""Assets resource: asset details, asset types, and trading panels."""

from __future__ import annotations

from ..models.assets import AssetDetails, AssetType, TradingPanel
from ..models.common import Country, Market
from ._base import AsyncResource, SyncResource


class AssetsResource(SyncResource):
    """Synchronous asset reference data endpoints."""

    def get(self, symbol: str, market: Market | str) -> AssetDetails:
        """Retrieve detailed metadata for an asset (``GET /broker/assets/{symbol}``)."""
        return self._transport.request(
            "GET",
            f"/broker/assets/{symbol}",
            AssetDetails,
            params={"market": market},
        )

    def get_types(self, country: Country | str) -> list[AssetType]:
        """Retrieve available asset types for a country (``GET /broker/assets/types``)."""
        return self._transport.request_list(
            "GET",
            "/broker/assets/types",
            AssetType,
            params={"country": country},
        )

    def get_panels(self, country: Country | str, asset_type: str) -> list[TradingPanel]:
        """Retrieve available trading panels for an asset type (``GET /broker/assets/panels``)."""
        return self._transport.request_list(
            "GET",
            "/broker/assets/panels",
            TradingPanel,
            params={"country": country, "asset_type": asset_type},
        )


class AsyncAssetsResource(AsyncResource):
    """Asynchronous asset reference data endpoints."""

    async def get(self, symbol: str, market: Market | str) -> AssetDetails:
        """Retrieve detailed metadata for an asset (``GET /broker/assets/{symbol}``)."""
        return await self._transport.request(
            "GET",
            f"/broker/assets/{symbol}",
            AssetDetails,
            params={"market": market},
        )

    async def get_types(self, country: Country | str) -> list[AssetType]:
        """Retrieve available asset types for a country (``GET /broker/assets/types``)."""
        return await self._transport.request_list(
            "GET",
            "/broker/assets/types",
            AssetType,
            params={"country": country},
        )

    async def get_panels(self, country: Country | str, asset_type: str) -> list[TradingPanel]:
        """Retrieve available trading panels for an asset type (``GET /broker/assets/panels``)."""
        return await self._transport.request_list(
            "GET",
            "/broker/assets/panels",
            TradingPanel,
            params={"country": country, "asset_type": asset_type},
        )
