"""Account balances, positions, activities, operations, and portfolio history models."""

from __future__ import annotations

from typing import Any, Literal

from .common import IOLBaseModel, StrEnum


class MovementType(StrEnum):
    """Account activity movement type filters."""

    ALL = "all"
    DEPOSIT = "deposit"
    EXTRACTION = "extraction"
    DEBIT = "debit"
    CREDIT = "credit"
    OPERATION = "operation"
    CURRENCY_BUY = "currency_buy"
    CURRENCY_SELL = "currency_sell"


class ActivityState(StrEnum):
    """Account activity state filters."""

    ALL = "all"
    COMPLETED = "completed"
    PENDING = "pending"
    CANCELLED = "cancelled"


class OperationState(StrEnum):
    """Trading operation state filters."""

    ALL = "all"
    COMPLETED = "completed"
    PENDING = "pending"
    CANCELLED = "cancelled"
    FINISHED = "finished"


class TransactionType(StrEnum):
    """Trading operation transaction types."""

    PURCHASE = "purchase"
    SALE = "sale"
    SUBSCRIPTION = "subscription"
    REDEMPTION = "redemption"
    REPO = "repo"
    REPO_BORROWING = "repo_borrowing"
    CAPITAL_INCREASE = "capital_increase"
    DIVIDEND_PAYMENT = "dividend_payment"
    RENT_PAYMENT = "rent_payment"
    AMORTIZATION_PAYMENT = "amortization_payment"


class OperationSpecie(StrEnum):
    """Specie filter for trading operations."""

    C = "c"
    D = "d"
    ARS = "ars"


class OperationAssetType(StrEnum):
    """Asset type filter for trading operations."""

    CEDEARS = "cedears"
    STOCKS = "stocks"
    ONS = "ons"
    GOVERNMENT_BONDS = "government_bonds"
    LETTERS = "letters"
    OPTIONS = "options"
    ADRS = "adrs"
    DEFERRED_PAYMENT_CHECK = "deferred_payment_check"
    COLLATERAL = "collateral"
    COLLATERAL_USD = "collateral_usd"
    FCI = "fci"


class BalanceTerms(IOLBaseModel):
    """Settlement horizon balances (T0-T3)."""

    t0: float
    t1: float
    t2: float
    t3: float


class CurrencyBalance(IOLBaseModel):
    """Balance breakdown for a single currency."""

    currency: str
    totals: BalanceTerms
    available: BalanceTerms
    committed: BalanceTerms
    available_for_withdrawal: float


class AccountBalances(IOLBaseModel):
    """Account balances for AR (``ars`` + ``usd``) or US (``usd`` only)."""

    usd: CurrencyBalance
    ars: CurrencyBalance | None = None


class PositionInstrument(IOLBaseModel):
    """Instrument details for a held position."""

    symbol: str
    name: str
    type: str
    asset_class: str
    exchange: str
    currency: str
    country: str | None = None
    tradable: bool
    lot_size: float
    minimum_quantity: float


class PositionAvailability(IOLBaseModel):
    """Availability breakdown for a position."""

    quantity_available: float
    quantity_held: float
    quantity_pending: float


class PositionCostBasis(IOLBaseModel):
    """Cost basis details for a position."""

    average_entry_price: float
    total_cost: float
    entry_date: str | None = None
    days_held: float


class PositionMarketValue(IOLBaseModel):
    """Current market valuation metrics for a position."""

    current_price: float
    price_change: float
    price_change_percent: float


class PositionProfitLoss(IOLBaseModel):
    """Unrealized P&L for a position."""

    unrealized_pl: float
    unrealized_pl_percent: float


class Position(IOLBaseModel):
    """Single holding inside an account portfolio."""

    instrument: PositionInstrument
    quantity: float
    availability: PositionAvailability
    cost_basis: PositionCostBasis
    market_value: PositionMarketValue
    profit_loss: PositionProfitLoss
    portfolio_weight_percent: float
    is_accredited: bool
    parent_instrument: dict[str, Any] | None = None
    maturity_date: str | None = None


class AccountPositions(IOLBaseModel):
    """Portfolio positions response for ``GET /broker/accounts/{country}/positions``."""

    account: str
    total_market_value: float
    currency: str
    positions: list[Position]
    positions_count: int


class ActivityFees(IOLBaseModel):
    """Fee breakdown on an account activity."""

    commission: float
    vat: float
    other: float


class AccountActivity(IOLBaseModel):
    """Account movement record returned by ``GET /broker/accounts/activities``."""

    id: str
    ticket_id: str
    activity_type: str
    activity_type_id: float
    account_type: str
    trade_date: str
    settlement_date: str
    qty: float
    price: float
    currency: str
    net_amount: float
    fees: ActivityFees
    status: str


class OperationAmounts(IOLBaseModel):
    """Order or executed quantity, price, and total amount."""

    qty: float
    price: float
    amount: float


class TradingOperation(IOLBaseModel):
    """Trading operation record from ``GET /broker/accounts/activities/operations``."""

    order_id: str
    ticket_id: str
    order_date: str
    execution_date: str
    type: str
    status: str
    symbol: str
    description: str
    asset_type: str | None = None
    term: str
    currency: str
    order: OperationAmounts
    executed: OperationAmounts


class PortfolioEquity(IOLBaseModel):
    """Daily account equity valued in ARS, USD MEP, and USD CCL."""

    ars: float
    usd_mep: float
    usd_ccl: float


class PortfolioExchangeRate(IOLBaseModel):
    """Daily MEP and CCL exchange rates."""

    mep: float
    ccl: float


class CurrencyCashFlow(IOLBaseModel):
    """Daily deposits or withdrawals in ARS and USD."""

    ars: float
    usd: float


class PortfolioCashFlow(IOLBaseModel):
    """Daily cash flows (deposits and withdrawals)."""

    deposits: CurrencyCashFlow
    withdrawals: CurrencyCashFlow


class PortfolioHistoryPoint(IOLBaseModel):
    """Single day snapshot in portfolio AUM evolution."""

    date: str
    equity: PortfolioEquity
    exchange_rate: PortfolioExchangeRate
    cash_flow: PortfolioCashFlow
    has_pledged_collateral: bool


class PortfolioHistory(IOLBaseModel):
    """Portfolio evolution response for ``GET /broker/accounts/{country}/portfolio/history``."""

    account: str
    status: Literal["complete", "partial"]
    history: list[PortfolioHistoryPoint]
    missing_dates: list[str]
