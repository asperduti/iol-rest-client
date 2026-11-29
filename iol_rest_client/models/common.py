"""Common Pydantic base models, response envelope, enums, and helpers."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Generic, TypeAlias, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")

DateLike: TypeAlias = date | datetime | str


class StrEnum(str, Enum):
    """Python 3.10+ compatible string enum whose ``str()`` returns its value."""

    def __str__(self) -> str:
        return str(self.value)


class IOLBaseModel(BaseModel):
    """Base model for all IOL API schemas.

    Uses ``extra="allow"`` so responses remain forward-compatible when IOL adds
    new fields without breaking deserialization.
    """

    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
    )


class ResponseMeta(IOLBaseModel):
    """Metadata block included in every IOL API response envelope."""

    timestamp: str
    path: str
    method: str
    status_code: int
    trace_id: str


class APIErrorPayload(IOLBaseModel):
    """Structured error object returned when an API request fails."""

    message: str
    code: str | None = None
    details: Any = None


class APIResponse(IOLBaseModel, Generic[T]):
    """Standard IOL API envelope ``{meta, data, error}``."""

    meta: ResponseMeta
    data: T
    error: APIErrorPayload | None = None


class Country(StrEnum):
    """Supported brokerage account countries."""

    AR = "AR"
    US = "US"


class CountryFilter(StrEnum):
    """Country filter for activity and operation queries."""

    ALL = "all"
    AR = "AR"
    US = "US"


class Market(StrEnum):
    """Supported trading markets / exchanges."""

    BCBA = "BCBA"
    NYSE = "NYSE"
    NASDAQ = "NASDAQ"


class Currency(StrEnum):
    """Supported settlement currencies."""

    ARS = "ARS"
    USD = "USD"


class CurrencyFilter(StrEnum):
    """Currency filter for account activity queries."""

    ALL = "all"
    ARS = "ARS"
    USD = "USD"


class ValuationCurrency(StrEnum):
    """Valuation currency options for portfolio positions."""

    ARS = "ARS"
    USD = "USD"
    MEP = "MEP"
    CCL = "CCL"


class SettlementTerm(StrEnum):
    """Settlement term horizons."""

    T0 = "T0"
    T1 = "T1"
    T2 = "T2"
    T3 = "T3"
    T4 = "T4"


class MarketDataTerm(StrEnum):
    """Settlement terms supported by real-time market data endpoints."""

    T0 = "T0"
    T1 = "T1"


class OrderSide(StrEnum):
    """Order side."""

    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    """Order pricing type."""

    LIMIT = "limit"
    MARKET = "market"


class RepoPriceType(StrEnum):
    """Repo (caución) pricing type."""

    LIMIT = "limit"
    MARKET = "market"


class OperationMessage(IOLBaseModel):
    """Structured code/message entry returned by order and mutual-fund endpoints."""

    code: str
    message: str


def format_date(value: DateLike) -> str:
    """Format a ``date``, ``datetime``, or ``str`` into ``YYYY-MM-DD``."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value
