"""Synchronous quickstart example using environment variables for credentials."""

from __future__ import annotations

import os

from iol_rest_client import Country, IOLClient, Market, MarketDataTerm


def main() -> None:
    username = os.environ.get("IOL_USERNAME")
    password = os.environ.get("IOL_PASSWORD")

    with IOLClient(username=username, password=password) as client:
        health = client.health.check()
        print(f"API Health: {health.status} (v{health.version}, uptime={health.uptime:.1f}s)")

        if not (username and password):
            print("Set IOL_USERNAME and IOL_PASSWORD to query authenticated endpoints.")
            return

        balances = client.accounts.get_balances(Country.AR)
        if balances.ars:
            print(f"ARS available T0: {balances.ars.available.t0:,.2f}")
        print(f"USD available T0: {balances.usd.available.t0:,.2f}")

        positions = client.accounts.get_positions(Country.AR)
        print(f"Holdings ({positions.positions_count}): total={positions.total_market_value:,.2f}")

        quote = client.market_data.get_quote("GGAL", Market.BCBA, MarketDataTerm.T1)
        print(f"GGAL: {quote.prices.current} ({quote.change.percent:+.2f}%)")


if __name__ == "__main__":
    main()
