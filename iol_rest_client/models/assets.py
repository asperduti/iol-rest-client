"""Asset reference data and trading metadata models (Assets)."""

from __future__ import annotations

from .common import IOLBaseModel


class AssetTradingInfo(IOLBaseModel):
    """Trading constraints for an asset."""

    lot_size: float
    minimum_investment: float
    minimum_quantity: float


class AssetDetails(IOLBaseModel):
    """Detailed asset metadata returned by ``GET /broker/assets/{symbol}``."""

    symbol: str
    name: str
    asset_type: str
    country: str
    market: str
    currency: str
    default_settlement_term: str
    trading_info: AssetTradingInfo


class AssetType(IOLBaseModel):
    """Asset type entry returned by ``GET /broker/assets/types``."""

    id: str
    name: str


class TradingPanel(IOLBaseModel):
    """Trading panel entry returned by ``GET /broker/assets/panels``."""

    id: str
    name: str
