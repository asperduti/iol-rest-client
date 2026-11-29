"""Tests for Market Data resource (all 7 Datos de Mercado endpoints, sync & async)."""

from __future__ import annotations

from datetime import date

import httpx
import respx

from iol_rest_client import AsyncIOLClient, Country, Currency, IOLClient, Market, MarketDataTerm
from tests.conftest import BASE_URL, make_envelope, mock_auth_route

QUOTE_DATA = {
    "symbol": "GGAL",
    "market": "BCBA",
    "settlement_term": "T1",
    "currency": "ARS",
    "prices": {
        "current": 5500.0,
        "open": 5400.0,
        "close": 5500.0,
        "high": 5550.0,
        "low": 5380.0,
        "previous_close": 5410.0,
    },
    "change": {"amount": 90.0, "percent": 1.66},
    "volume": {"shares": 100000, "amount": 550000000.0},
    "lot_size": 1,
    "last_updated": "2026-01-15T15:00:00Z",
    "maturity_date": None,
}

DEPTH_DATA = {
    "symbol": "GGAL",
    "market": "BCBA",
    "settlement_term": "T1",
    "bids": [{"price": 5495.0, "size": 200, "position": 1}],
    "asks": [{"price": 5505.0, "size": 150, "position": 1}],
    "lot_size": 1,
    "last_updated": "2026-01-15T15:00:00Z",
}

SCREENER_DATA = [
    {
        "instrument": {
            "symbol": "GGAL",
            "name": "Grupo Financiero Galicia",
            "market": "BCBA",
            "currency": "ARS",
        },
        "quotes": {
            "last": 5500.0,
            "open": 5400.0,
            "close": 5500.0,
            "high": 5550.0,
            "low": 5380.0,
            "change_percent": 1.66,
            "volume": 100000,
        },
        "book": {
            "bid": {"price": 5495.0, "size": 200},
            "ask": {"price": 5505.0, "size": 150},
        },
    }
]

OPTIONS_DATA = [
    {
        "symbol": "GFGC6000FE",
        "option": {"type": "Call", "strike_price": 6000.0, "state": "OTM"},
        "quotes": {
            "last": 120.0,
            "open": 115.0,
            "close": 120.0,
            "high": 125.0,
            "low": 110.0,
            "change_percent": 4.35,
            "volume": 500,
        },
        "book": {
            "bid": {"price": 118.0, "size": 10},
            "ask": {"price": 122.0, "size": 15},
        },
    }
]

REPO_TERMS_DATA = [
    {
        "term_id": 1,
        "term_days": 1,
        "max_amount": 100000000.0,
        "min_amount": 1000.0,
        "due_date": "2026-01-16",
    }
]

REPO_QUOTES_DATA = [
    {
        "position": 1,
        "bid": {"rate": 32.5, "amount": 500000.0},
        "ask": {"rate": 33.0, "amount": 400000.0},
    }
]

BARS_DATA = {
    "symbol": "GGAL",
    "market": "BCBA",
    "bars": [
        {
            "timestamp": 1768435200,
            "datetime": "2026-01-15T00:00:00Z",
            "open": 5400.0,
            "high": 5550.0,
            "low": 5380.0,
            "close": 5500.0,
            "volume": 100000,
        }
    ],
    "total_bars": 1,
}


def test_sync_market_data_endpoints(iol_client: IOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/broker/market-data/GGAL/quote").mock(
            return_value=httpx.Response(200, json=make_envelope(QUOTE_DATA))
        )
        router.get("/broker/market-data/GGAL/depth").mock(
            return_value=httpx.Response(200, json=make_envelope(DEPTH_DATA))
        )
        scr_route = router.get("/broker/market-data/screener").mock(
            return_value=httpx.Response(200, json=make_envelope(SCREENER_DATA))
        )
        router.get("/broker/market-data/GGAL/options").mock(
            return_value=httpx.Response(200, json=make_envelope(OPTIONS_DATA))
        )
        router.get("/broker/market-data/repos/terms").mock(
            return_value=httpx.Response(200, json=make_envelope(REPO_TERMS_DATA))
        )
        rq_route = router.get("/broker/market-data/repos/quotes").mock(
            return_value=httpx.Response(200, json=make_envelope(REPO_QUOTES_DATA))
        )
        bars_route = router.get("/broker/market-data/GGAL/bars").mock(
            return_value=httpx.Response(200, json=make_envelope(BARS_DATA))
        )

        quote = iol_client.market_data.get_quote("GGAL", Market.BCBA, MarketDataTerm.T1)
        assert quote.prices.current == 5500.0

        depth = iol_client.market_data.get_depth("GGAL", Market.BCBA, MarketDataTerm.T1)
        assert depth.bids[0].price == 5495.0

        screener = iol_client.market_data.screener(
            Country.AR, "stocks", "merval", MarketDataTerm.T1
        )
        assert screener[0].instrument.symbol == "GGAL"
        assert scr_route.calls[0].request.url.params["panel"] == "merval"

        options = iol_client.market_data.get_options("GGAL", Market.BCBA)
        assert options[0].option.strike_price == 6000.0

        terms = iol_client.market_data.get_repo_terms(Currency.ARS)
        assert terms[0].term_days == 1

        rquotes = iol_client.market_data.get_repo_quotes(1, Currency.ARS)
        assert rquotes[0].bid.rate == 32.5
        assert rq_route.calls[0].request.url.params["term_id"] == "1"

        bars = iol_client.market_data.get_bars(
            "GGAL", Market.BCBA, date(2026, 1, 1), date(2026, 1, 15)
        )
        assert bars.total_bars == 1
        assert bars_route.calls[0].request.url.params["from"] == "2026-01-01"
        assert bars_route.calls[0].request.url.params["to"] == "2026-01-15"


async def test_async_market_data_endpoints(async_iol_client: AsyncIOLClient) -> None:
    with respx.mock(base_url=BASE_URL) as router:
        mock_auth_route(router)
        router.get("/broker/market-data/GGAL/quote").mock(
            return_value=httpx.Response(200, json=make_envelope(QUOTE_DATA))
        )
        router.get("/broker/market-data/GGAL/depth").mock(
            return_value=httpx.Response(200, json=make_envelope(DEPTH_DATA))
        )
        router.get("/broker/market-data/screener").mock(
            return_value=httpx.Response(200, json=make_envelope(SCREENER_DATA))
        )
        router.get("/broker/market-data/GGAL/options").mock(
            return_value=httpx.Response(200, json=make_envelope(OPTIONS_DATA))
        )
        router.get("/broker/market-data/repos/terms").mock(
            return_value=httpx.Response(200, json=make_envelope(REPO_TERMS_DATA))
        )
        router.get("/broker/market-data/repos/quotes").mock(
            return_value=httpx.Response(200, json=make_envelope(REPO_QUOTES_DATA))
        )
        router.get("/broker/market-data/GGAL/bars").mock(
            return_value=httpx.Response(200, json=make_envelope(BARS_DATA))
        )

        q = await async_iol_client.market_data.get_quote("GGAL", Market.BCBA, MarketDataTerm.T1)
        d = await async_iol_client.market_data.get_depth("GGAL", Market.BCBA, MarketDataTerm.T1)
        s = await async_iol_client.market_data.screener(
            Country.AR, "stocks", "merval", MarketDataTerm.T1
        )
        o = await async_iol_client.market_data.get_options("GGAL", Market.BCBA)
        rt = await async_iol_client.market_data.get_repo_terms(Currency.ARS)
        rq = await async_iol_client.market_data.get_repo_quotes(1, Currency.ARS)
        b = await async_iol_client.market_data.get_bars(
            "GGAL", Market.BCBA, "2026-01-01", "2026-01-15"
        )

        assert q.symbol == "GGAL"
        assert len(d.asks) == 1
        assert len(s) == 1
        assert len(o) == 1
        assert len(rt) == 1
        assert len(rq) == 1
        assert b.bars[0].close == 5500.0
