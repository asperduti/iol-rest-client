"""Accounts resource (Cuentas): balances, positions, activities, operations, portfolio history."""

from __future__ import annotations

from typing import Any

from ..models.accounts import (
    AccountActivity,
    AccountBalances,
    AccountPositions,
    ActivityState,
    MovementType,
    OperationAssetType,
    OperationSpecie,
    OperationState,
    PortfolioHistory,
    TradingOperation,
    TransactionType,
)
from ..models.common import (
    Country,
    CountryFilter,
    CurrencyFilter,
    DateLike,
    SettlementTerm,
    ValuationCurrency,
    format_date,
)
from ._base import AsyncResource, SyncResource


def _build_activities_params(
    start_date: DateLike,
    end_date: DateLike,
    *,
    movement_type: MovementType | str | None = None,
    state: ActivityState | str | None = None,
    country: CountryFilter | str | None = None,
    currency: CurrencyFilter | str | None = None,
) -> dict[str, Any]:
    return {
        "start_date": format_date(start_date),
        "end_date": format_date(end_date),
        "movement_type": movement_type,
        "state": state,
        "country": country,
        "currency": currency,
    }


def _build_operations_params(
    start_date: DateLike,
    end_date: DateLike,
    *,
    country: CountryFilter | str | None = None,
    transaction_id: str | None = None,
    state: OperationState | str | None = None,
    specific_operations: DateLike | None = None,
    transaction_type: TransactionType | str | None = None,
    currency: CurrencyFilter | str | None = None,
    symbol: str | None = None,
    specie: OperationSpecie | str | None = None,
    term: SettlementTerm | str | None = None,
    asset_id: str | None = None,
    asset_type: OperationAssetType | str | None = None,
) -> dict[str, Any]:
    return {
        "start_date": format_date(start_date),
        "end_date": format_date(end_date),
        "country": country,
        "transaction_id": transaction_id,
        "state": state,
        "specific_operations": (
            format_date(specific_operations) if specific_operations is not None else None
        ),
        "transaction_type": transaction_type,
        "currency": currency,
        "symbol": symbol,
        "specie": specie,
        "term": term,
        "asset_id": asset_id,
        "asset_type": asset_type,
    }


class AccountsResource(SyncResource):
    """Synchronous brokerage account endpoints."""

    def get_balances(self, country: Country | str = Country.AR) -> AccountBalances:
        """Retrieve currency balances for a country account (AR or US)."""
        return self._transport.request(
            "GET",
            f"/broker/accounts/{country}/balances",
            AccountBalances,
        )

    def get_positions(
        self,
        country: Country | str = Country.AR,
        *,
        valuation_currency: ValuationCurrency | str | None = None,
    ) -> AccountPositions:
        """Retrieve portfolio holdings for a country account."""
        return self._transport.request(
            "GET",
            f"/broker/accounts/{country}/positions",
            AccountPositions,
            params={"valuation_currency": valuation_currency},
        )

    def get_activities(
        self,
        start_date: DateLike,
        end_date: DateLike,
        *,
        movement_type: MovementType | str | None = None,
        state: ActivityState | str | None = None,
        country: CountryFilter | str | None = None,
        currency: CurrencyFilter | str | None = None,
    ) -> list[AccountActivity]:
        """Retrieve account movements (deposits, extractions, debits, credits, operations)."""
        params = _build_activities_params(
            start_date,
            end_date,
            movement_type=movement_type,
            state=state,
            country=country,
            currency=currency,
        )
        return self._transport.request_list(
            "GET",
            "/broker/accounts/activities",
            AccountActivity,
            params=params,
        )

    def get_operations(
        self,
        start_date: DateLike,
        end_date: DateLike,
        *,
        country: CountryFilter | str | None = None,
        transaction_id: str | None = None,
        state: OperationState | str | None = None,
        specific_operations: DateLike | None = None,
        transaction_type: TransactionType | str | None = None,
        currency: CurrencyFilter | str | None = None,
        symbol: str | None = None,
        specie: OperationSpecie | str | None = None,
        term: SettlementTerm | str | None = None,
        asset_id: str | None = None,
        asset_type: OperationAssetType | str | None = None,
    ) -> list[TradingOperation]:
        """Retrieve trading operations (purchases, sales, repos, mutual funds, etc.)."""
        params = _build_operations_params(
            start_date,
            end_date,
            country=country,
            transaction_id=transaction_id,
            state=state,
            specific_operations=specific_operations,
            transaction_type=transaction_type,
            currency=currency,
            symbol=symbol,
            specie=specie,
            term=term,
            asset_id=asset_id,
            asset_type=asset_type,
        )
        return self._transport.request_list(
            "GET",
            "/broker/accounts/activities/operations",
            TradingOperation,
            params=params,
        )

    def get_portfolio_history(
        self,
        country: Country | str,
        start_date: DateLike,
        end_date: DateLike,
    ) -> PortfolioHistory:
        """Retrieve daily AUM evolution for a country account between two dates (inclusive)."""
        return self._transport.request(
            "GET",
            f"/broker/accounts/{country}/portfolio/history",
            PortfolioHistory,
            params={
                "start_date": format_date(start_date),
                "end_date": format_date(end_date),
            },
        )


class AsyncAccountsResource(AsyncResource):
    """Asynchronous brokerage account endpoints."""

    async def get_balances(self, country: Country | str = Country.AR) -> AccountBalances:
        """Retrieve currency balances for a country account (AR or US)."""
        return await self._transport.request(
            "GET",
            f"/broker/accounts/{country}/balances",
            AccountBalances,
        )

    async def get_positions(
        self,
        country: Country | str = Country.AR,
        *,
        valuation_currency: ValuationCurrency | str | None = None,
    ) -> AccountPositions:
        """Retrieve portfolio holdings for a country account."""
        return await self._transport.request(
            "GET",
            f"/broker/accounts/{country}/positions",
            AccountPositions,
            params={"valuation_currency": valuation_currency},
        )

    async def get_activities(
        self,
        start_date: DateLike,
        end_date: DateLike,
        *,
        movement_type: MovementType | str | None = None,
        state: ActivityState | str | None = None,
        country: CountryFilter | str | None = None,
        currency: CurrencyFilter | str | None = None,
    ) -> list[AccountActivity]:
        """Retrieve account movements (deposits, extractions, debits, credits, operations)."""
        params = _build_activities_params(
            start_date,
            end_date,
            movement_type=movement_type,
            state=state,
            country=country,
            currency=currency,
        )
        return await self._transport.request_list(
            "GET",
            "/broker/accounts/activities",
            AccountActivity,
            params=params,
        )

    async def get_operations(
        self,
        start_date: DateLike,
        end_date: DateLike,
        *,
        country: CountryFilter | str | None = None,
        transaction_id: str | None = None,
        state: OperationState | str | None = None,
        specific_operations: DateLike | None = None,
        transaction_type: TransactionType | str | None = None,
        currency: CurrencyFilter | str | None = None,
        symbol: str | None = None,
        specie: OperationSpecie | str | None = None,
        term: SettlementTerm | str | None = None,
        asset_id: str | None = None,
        asset_type: OperationAssetType | str | None = None,
    ) -> list[TradingOperation]:
        """Retrieve trading operations (purchases, sales, repos, mutual funds, etc.)."""
        params = _build_operations_params(
            start_date,
            end_date,
            country=country,
            transaction_id=transaction_id,
            state=state,
            specific_operations=specific_operations,
            transaction_type=transaction_type,
            currency=currency,
            symbol=symbol,
            specie=specie,
            term=term,
            asset_id=asset_id,
            asset_type=asset_type,
        )
        return await self._transport.request_list(
            "GET",
            "/broker/accounts/activities/operations",
            TradingOperation,
            params=params,
        )

    async def get_portfolio_history(
        self,
        country: Country | str,
        start_date: DateLike,
        end_date: DateLike,
    ) -> PortfolioHistory:
        """Retrieve daily AUM evolution for a country account between two dates (inclusive)."""
        return await self._transport.request(
            "GET",
            f"/broker/accounts/{country}/portfolio/history",
            PortfolioHistory,
            params={
                "start_date": format_date(start_date),
                "end_date": format_date(end_date),
            },
        )
