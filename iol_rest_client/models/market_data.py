"""Real-time quotes, order book depth, screener, options, repos market data, and OHLCV models."""

from __future__ import annotations

from .common import IOLBaseModel


class QuotePrices(IOLBaseModel):
    """Intraday price summary for a quote."""

    current: float
    open: float
    close: float
    high: float
    low: float
    previous_close: float


class QuoteChange(IOLBaseModel):
    """Absolute and percentage daily price change."""

    amount: float
    percent: float


class QuoteVolume(IOLBaseModel):
    """Daily traded volume in shares and currency amount."""

    shares: float
    amount: float


class MarketQuote(IOLBaseModel):
    """Real-time quote returned by ``GET /broker/market-data/{symbol}/quote``."""

    symbol: str
    market: str
    settlement_term: str
    currency: str
    prices: QuotePrices
    change: QuoteChange
    volume: QuoteVolume
    lot_size: float
    last_updated: str
    maturity_date: str | None = None


class OrderBookLevel(IOLBaseModel):
    """Single bid or ask level in an order book."""

    price: float
    size: float
    position: int


class MarketDepth(IOLBaseModel):
    """Order book depth returned by ``GET /broker/market-data/{symbol}/depth``."""

    symbol: str
    market: str
    settlement_term: str
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]
    lot_size: float
    last_updated: str


class TopOfBookSide(IOLBaseModel):
    """Top bid or ask level."""

    price: float
    size: float


class TopOfBook(IOLBaseModel):
    """Best bid and ask summary."""

    bid: TopOfBookSide
    ask: TopOfBookSide


class ScreenerInstrument(IOLBaseModel):
    """Instrument descriptor in a screener row."""

    symbol: str
    name: str
    market: str
    currency: str


class SummaryQuotes(IOLBaseModel):
    """Compact OHLCV quote summary used by screener and option chain rows."""

    last: float
    open: float
    close: float
    high: float
    low: float
    change_percent: float
    volume: float


class ScreenerItem(IOLBaseModel):
    """Single asset entry returned by ``GET /broker/market-data/screener``."""

    instrument: ScreenerInstrument
    quotes: SummaryQuotes
    book: TopOfBook


class OptionDetails(IOLBaseModel):
    """Option contract metadata."""

    type: str
    strike_price: float
    state: str


class OptionContract(IOLBaseModel):
    """Option chain row returned by ``GET /broker/market-data/{symbol}/options``."""

    symbol: str
    option: OptionDetails
    quotes: SummaryQuotes
    book: TopOfBook


class RepoTerm(IOLBaseModel):
    """Available repo (caución) term returned by ``GET /broker/market-data/repos/terms``."""

    term_id: int
    term_days: int
    max_amount: float
    min_amount: float
    due_date: str


class RepoBookSide(IOLBaseModel):
    """Bid or ask rate and amount in the repo order book."""

    rate: float
    amount: float


class RepoQuote(IOLBaseModel):
    """Repo order book row returned by ``GET /broker/market-data/repos/quotes``."""

    position: int
    bid: RepoBookSide
    ask: RepoBookSide


class OHLCVBar(IOLBaseModel):
    """Single daily OHLCV candlestick bar."""

    timestamp: float
    datetime: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class MarketBars(IOLBaseModel):
    """Historical OHLCV series returned by ``GET /broker/market-data/{symbol}/bars``."""

    symbol: str
    market: str
    bars: list[OHLCVBar]
    total_bars: int
