# IOL Python REST Client (`iol-rest-client`)

[![CI](https://github.com/asperduti/iol-rest-client/actions/workflows/ci.yml/badge.svg)](https://github.com/asperduti/iol-rest-client/actions/workflows/ci.yml)
[![MIT License](https://img.shields.io/github/license/asperduti/iol-rest-client.svg?style=flat-square)](https://github.com/asperduti/iol-rest-client/blob/master/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg?style=flat-square)](https://www.python.org/)

Production-ready, strictly typed **sync & async** Python client for the [IOL Inversiones API v1.0.0](https://api.iolinversiones.com/#description/introduction) (`https://api.iolinversiones.com`, OpenAPI `3.1.2`).

## Features

- **Complete API coverage (35 / 35 endpoints)** across all 9 domains: Health, Auth, Accounts, Orders, Market Data, Assets, Repos (Cauciones), Mutual Funds (FCI), and Watchlists.
- **Sync & Async clients** (`IOLClient` and `AsyncIOLClient`) built on `httpx` with connection pooling and context managers.
- **Strict Pydantic v2 models** (`extra="allow"` for forward compatibility) and PEP 561 `py.typed` support.
- **Concurrency-safe JWT lifecycle**: lazy login (`POST /auth/token`), proactive refresh before `expires_at`, automatic `refresh_token` -> `password` fallback, single non-recursive `401` retry, and lock-protected refresh (`threading.Lock` / `asyncio.Lock`).
- **Automatic UUID v4 `X-Idempotency-Key` headers** on financial write endpoints (`orders.create`, `repos.create`, `mutual_funds.subscribe`, `mutual_funds.redeem`) with optional caller override.
- **Safe retries & backoff**: exponential backoff + jitter + `Retry-After` handling on `429`/`502`/`503`/`504` and network errors — strictly limited to idempotent requests.
- **Typed exception hierarchy** (`IOLAPIError`, `IOLAuthenticationError`, `IOLValidationError`, `IOLNotFoundError`, `IOLConflictError`, `IOLRateLimitError`, `IOLServerError`, `IOLTimeoutError`, `IOLNetworkError`) preserving `status_code`, `error_code`, `details`, and `trace_id`.

## Installation

```bash
pip install git+https://github.com/asperduti/iol-rest-client.git
```

For local development:

```bash
git clone https://github.com/asperduti/iol-rest-client.git
cd iol-rest-client
pip install -e ".[dev]"
```

## Quickstart

### Synchronous (`IOLClient`)

```python
import os
from datetime import date
from iol_rest_client import Country, IOLClient, Market, MarketDataTerm, OrderSide, OrderType

with IOLClient(
    username=os.environ["IOL_USERNAME"],
    password=os.environ["IOL_PASSWORD"],
) as client:
    # Public health check (works even without credentials)
    health = client.health.check()
    print(f"API status: {health.status} (v{health.version})")

    # Balances & portfolio positions
    balances = client.accounts.get_balances(Country.AR)
    print(f"ARS available T0: {balances.ars.available.t0 if balances.ars else 0}")
    print(f"USD available T0: {balances.usd.available.t0}")

    # Real-time quote
    quote = client.market_data.get_quote("GGAL", Market.BCBA, MarketDataTerm.T1)
    print(f"GGAL last: {quote.prices.current}")

    # Estimate before placing an order
    estimate = client.orders.estimate(
        symbol="GGAL",
        market_id=Market.BCBA,
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        quantity=10,
        limit_price=quote.prices.current,
        due_date=date.today(),
    )
    print(f"Estimated commission: {estimate.commission.value} {estimate.commission.currency}")
```

### Asynchronous (`AsyncIOLClient`)

```python
import asyncio
import os
from iol_rest_client import AsyncIOLClient, Market, MarketDataTerm


async def main() -> None:
    async with AsyncIOLClient(
        username=os.environ["IOL_USERNAME"],
        password=os.environ["IOL_PASSWORD"],
    ) as client:
        ggal, ypfd, pamp = await asyncio.gather(
            client.market_data.get_quote("GGAL", Market.BCBA, MarketDataTerm.T1),
            client.market_data.get_quote("YPFD", Market.BCBA, MarketDataTerm.T1),
            client.market_data.get_quote("PAMP", Market.BCBA, MarketDataTerm.T1),
        )
        for q in (ggal, ypfd, pamp):
            print(f"{q.symbol}: {q.prices.current} ({q.change.percent:+.2f}%)")


asyncio.run(main())
```

### Error Handling & Trace IDs

```python
from iol_rest_client import IOLAuthenticationError, IOLClient, IOLRateLimitError, IOLValidationError

with IOLClient(username="...", password="...") as client:
    try:
        client.orders.cancel("non-existent-id")
    except IOLAuthenticationError as err:
        print(f"Auth failed: {err.message} (trace_id={err.trace_id})")
    except IOLValidationError as err:
        print(f"Validation error [{err.error_code}]: {err.details} (trace_id={err.trace_id})")
    except IOLRateLimitError as err:
        print(f"Rate limited; retry after {err.retry_after}s (trace_id={err.trace_id})")
```

## API Reference (All 35 Endpoints)

| Domain | Client Namespace | Methods |
| :--- | :--- | :--- |
| **Estado** | `client.health` | `check()` |
| **Autenticación** | `client` | `authenticate(force_password=False)` *(also handled automatically)* |
| **Cuentas** | `client.accounts` | `get_balances`, `get_positions`, `get_activities`, `get_operations`, `get_portfolio_history` |
| **Órdenes** | `client.orders` | `create`, `estimate`, `cancel` |
| **Datos de Mercado** | `client.market_data` | `get_quote`, `get_depth`, `screener`, `get_options`, `get_repo_terms`, `get_repo_quotes`, `get_bars` |
| **Assets** | `client.assets` | `get`, `get_types`, `get_panels` |
| **Cauciones** | `client.repos` | `estimate`, `create`, `cancel` |
| **FCI** | `client.mutual_funds` | `subscribe`, `validate_subscription`, `redeem`, `validate_redemption`, `cancel` |
| **Watchlists** | `client.watchlists` | `create`, `list`, `get`, `rename`, `delete`, `add_item`, `remove_item` |

More runnable scripts are available in [`examples/`](./examples).

## Development

```bash
ruff check .
ruff format --check .
mypy iol_rest_client
pytest --cov=iol_rest_client
```

## Disclaimer

Use this client at your own risk. Verify all order, repo, and mutual fund parameters carefully before submitting live financial operations.

## License

MIT — see [LICENSE](./LICENSE).
