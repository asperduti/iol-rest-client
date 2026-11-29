"""Trading workflow example: estimate order, validate FCI, and preview repo costs."""

from __future__ import annotations

import os
from datetime import date

from iol_rest_client import (
    Currency,
    IOLClient,
    Market,
    OrderSide,
    OrderType,
    RepoPriceType,
    SettlementTerm,
)


def main() -> None:
    with IOLClient(
        username=os.environ["IOL_USERNAME"],
        password=os.environ["IOL_PASSWORD"],
    ) as client:
        # 1. Estimate commissions and regulatory fees before placing an order
        estimate = client.orders.estimate(
            symbol="GGAL",
            market_id=Market.BCBA,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=10,
            limit_price=5000.0,
            due_date=date.today(),
            settlement_term=SettlementTerm.T1,
        )
        print(f"Order amount: {estimate.amount.value} {estimate.amount.currency}")
        print(f"Commission:   {estimate.commission.value} {estimate.commission.currency}")

        # 2. Check available repo terms and estimate a 1-day ARS repo
        terms = client.market_data.get_repo_terms(Currency.ARS)
        if terms:
            fees = client.repos.estimate(
                term_id=terms[0].term_id,
                currency=Currency.ARS,
                amount=max(terms[0].min_amount, 10000.0),
                price_type=RepoPriceType.MARKET,
            )
            print(f"Repo fee items for {terms[0].term_days}d term: {len(fees)}")


if __name__ == "__main__":
    main()
