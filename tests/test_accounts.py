"""Tests for Accounts resource (all 5 Cuentas endpoints, sync & async)."""

from __future__ import annotations

from datetime import date

import httpx
import respx

from iol_rest_client import (
    ActivityState,
    AsyncIOLClient,
    Country,
    CountryFilter,
    CurrencyFilter,
    IOLClient,
    MovementType,
    OperationAssetType,
    OperationSpecie,
    OperationState,
    SettlementTerm,
    TransactionType,
    ValuationCurrency,
)
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

BALANCE_ENTRY_ARS = {
    "currency": "ARS",
    "totals": {"t0": 1000.0, "t1": 1000.0, "t2": 1000.0, "t3": 1000.0},
    "available": {"t0": 800.0, "t1": 800.0, "t2": 800.0, "t3": 800.0},
    "committed": {"t0": 200.0, "t1": 200.0, "t2": 200.0, "t3": 200.0},
    "available_for_withdrawal": 800.0,
}

BALANCE_ENTRY_USD = {
    "currency": "USD",
    "totals": {"t0": 500.0, "t1": 500.0, "t2": 500.0, "t3": 500.0},
    "available": {"t0": 500.0, "t1": 500.0, "t2": 500.0, "t3": 500.0},
    "committed": {"t0": 0.0, "t1": 0.0, "t2": 0.0, "t3": 0.0},
    "available_for_withdrawal": 500.0,
}

POSITIONS_DATA = {
    "account": "123456",
    "total_market_value": 55000.0,
    "currency": "ARS",
    "positions_count": 1,
    "positions": [
        {
            "instrument": {
                "symbol": "GGAL",
                "name": "Grupo Financiero Galicia",
                "type": "ACCIONES",
                "asset_class": "equity",
                "exchange": "BCBA",
                "currency": "ARS",
                "country": "AR",
                "tradable": True,
                "lot_size": 1,
                "minimum_quantity": 1,
            },
            "quantity": 10,
            "availability": {
                "quantity_available": 10,
                "quantity_held": 0,
                "quantity_pending": 0,
            },
            "cost_basis": {
                "average_entry_price": 5000.0,
                "total_cost": 50000.0,
                "entry_date": "2025-12-01",
                "days_held": 45,
            },
            "market_value": {
                "current_price": 5500.0,
                "price_change": 100.0,
                "price_change_percent": 1.85,
            },
            "profit_loss": {
                "unrealized_pl": 5000.0,
                "unrealized_pl_percent": 10.0,
            },
            "portfolio_weight_percent": 100.0,
            "is_accredited": True,
            "parent_instrument": None,
            "maturity_date": None,
        }
    ],
}

ACTIVITIES_DATA = [
    {
        "id": "act-1",
        "ticket_id": "tkt-1",
        "activity_type": "deposit",
        "activity_type_id": 1,
        "account_type": "inversion_argentina",
        "trade_date": "2026-01-10",
        "settlement_date": "2026-01-10",
        "qty": 1,
        "price": 10000.0,
        "currency": "ARS",
        "net_amount": 10000.0,
        "fees": {"commission": 0.0, "vat": 0.0, "other": 0.0},
        "status": "completed",
    }
]

OPERATIONS_DATA = [
    {
        "order_id": "ord-99",
        "ticket_id": "tkt-99",
        "order_date": "2026-01-12T14:00:00Z",
        "execution_date": "2026-01-12T14:00:05Z",
        "type": "purchase",
        "status": "completed",
        "symbol": "GGAL",
        "description": "Compra GGAL",
        "asset_type": "stocks",
        "term": "T1",
        "currency": "ARS",
        "order": {"qty": 10, "price": 5500.0, "amount": 55000.0},
        "executed": {"qty": 10, "price": 5500.0, "amount": 55000.0},
    }
]

HISTORY_DATA = {
    "account": "123456",
    "status": "complete",
    "history": [
        {
            "date": "2026-01-14",
            "equity": {"ars": 1000000.0, "usd_mep": 900.0, "usd_ccl": 880.0},
            "exchange_rate": {"mep": 1111.11, "ccl": 1136.36},
            "cash_flow": {
                "deposits": {"ars": 0.0, "usd": 0.0},
                "withdrawals": {"ars": 0.0, "usd": 0.0},
            },
            "has_pledged_collateral": False,
        }
    ],
    "missing_dates": [],
}


def test_sync_get_balances_ar_and_us(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/broker/accounts/AR/balances").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope({"ars": BALANCE_ENTRY_ARS, "usd": BALANCE_ENTRY_USD}),
            )
        )
        router.get("/broker/accounts/US/balances").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope({"usd": BALANCE_ENTRY_USD}),
            )
        )

        ar = iol_client.accounts.get_balances(Country.AR)
        assert ar.ars is not None
        assert ar.ars.available_for_withdrawal == 800.0
        assert ar.usd.totals.t0 == 500.0

        us = iol_client.accounts.get_balances(Country.US)
        assert us.ars is None
        assert us.usd.currency == "USD"


def test_sync_get_positions_activities_operations_and_history(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        pos_route = router.get("/broker/accounts/AR/positions").mock(
            return_value=httpx.Response(200, json=make_envelope(POSITIONS_DATA))
        )
        act_route = router.get("/broker/accounts/activities").mock(
            return_value=httpx.Response(200, json=make_envelope(ACTIVITIES_DATA))
        )
        op_route = router.get("/broker/accounts/activities/operations").mock(
            return_value=httpx.Response(200, json=make_envelope(OPERATIONS_DATA))
        )
        hist_route = router.get("/broker/accounts/AR/portfolio/history").mock(
            return_value=httpx.Response(200, json=make_envelope(HISTORY_DATA))
        )

        positions = iol_client.accounts.get_positions(
            Country.AR, valuation_currency=ValuationCurrency.MEP
        )
        assert positions.positions_count == 1
        assert positions.positions[0].instrument.symbol == "GGAL"
        assert pos_route.calls[0].request.url.params["valuation_currency"] == "MEP"

        activities = iol_client.accounts.get_activities(
            date(2026, 1, 1),
            date(2026, 1, 15),
            movement_type=MovementType.DEPOSIT,
            state=ActivityState.COMPLETED,
            country=CountryFilter.AR,
            currency=CurrencyFilter.ARS,
        )
        assert len(activities) == 1
        assert activities[0].net_amount == 10000.0
        assert act_route.calls[0].request.url.params["start_date"] == "2026-01-01"
        assert act_route.calls[0].request.url.params["movement_type"] == "deposit"

        operations = iol_client.accounts.get_operations(
            "2026-01-01",
            "2026-01-15",
            country=CountryFilter.AR,
            transaction_id="ord-99",
            state=OperationState.COMPLETED,
            specific_operations=date(2026, 1, 12),
            transaction_type=TransactionType.PURCHASE,
            currency=CurrencyFilter.ARS,
            symbol="GGAL",
            specie=OperationSpecie.ARS,
            term=SettlementTerm.T1,
            asset_id="123",
            asset_type=OperationAssetType.STOCKS,
        )
        assert len(operations) == 1
        assert operations[0].order_id == "ord-99"
        op_params = op_route.calls[0].request.url.params
        assert op_params["symbol"] == "GGAL"
        assert op_params["specific_operations"] == "2026-01-12"
        assert op_params["asset_type"] == "stocks"

        history = iol_client.accounts.get_portfolio_history(
            Country.AR, date(2026, 1, 1), date(2026, 1, 15)
        )
        assert history.status == "complete"
        assert history.history[0].equity.usd_mep == 900.0
        assert hist_route.calls[0].request.url.params["end_date"] == "2026-01-15"


async def test_async_accounts_endpoints(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/broker/accounts/AR/balances").mock(
            return_value=httpx.Response(
                200,
                json=make_envelope({"ars": BALANCE_ENTRY_ARS, "usd": BALANCE_ENTRY_USD}),
            )
        )
        router.get("/broker/accounts/AR/positions").mock(
            return_value=httpx.Response(200, json=make_envelope(POSITIONS_DATA))
        )
        router.get("/broker/accounts/activities").mock(
            return_value=httpx.Response(200, json=make_envelope(ACTIVITIES_DATA))
        )
        router.get("/broker/accounts/activities/operations").mock(
            return_value=httpx.Response(200, json=make_envelope(OPERATIONS_DATA))
        )
        router.get("/broker/accounts/AR/portfolio/history").mock(
            return_value=httpx.Response(200, json=make_envelope(HISTORY_DATA))
        )

        bal = await async_iol_client.accounts.get_balances(Country.AR)
        pos = await async_iol_client.accounts.get_positions(Country.AR)
        acts = await async_iol_client.accounts.get_activities("2026-01-01", "2026-01-15")
        ops = await async_iol_client.accounts.get_operations("2026-01-01", "2026-01-15")
        hist = await async_iol_client.accounts.get_portfolio_history(
            Country.AR, "2026-01-01", "2026-01-15"
        )

        assert bal.usd.available_for_withdrawal == 500.0
        assert pos.total_market_value == 55000.0
        assert len(acts) == 1
        assert len(ops) == 1
        assert len(hist.history) == 1
