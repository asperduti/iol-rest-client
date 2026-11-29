"""Asynchronous market data example fetching multiple symbols concurrently."""

from __future__ import annotations

import asyncio
import os
from datetime import date, timedelta

from iol_rest_client import AsyncIOLClient, Market, MarketDataTerm


async def main() -> None:
    async with AsyncIOLClient(
        username=os.environ["IOL_USERNAME"],
        password=os.environ["IOL_PASSWORD"],
    ) as client:
        symbols = ["GGAL", "YPFD", "PAMP"]
        quotes = await asyncio.gather(
            *(client.market_data.get_quote(sym, Market.BCBA, MarketDataTerm.T1) for sym in symbols)
        )
        for quote in quotes:
            print(f"{quote.symbol}: {quote.prices.current} ({quote.change.percent:+.2f}%)")

        today = date.today()
        bars = await client.market_data.get_bars(
            "GGAL",
            Market.BCBA,
            date_from=today - timedelta(days=30),
            date_to=today,
        )
        print(f"Retrieved {bars.total_bars} daily bars for {bars.symbol}")


if __name__ == "__main__":
    asyncio.run(main())
