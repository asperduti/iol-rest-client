# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-11-29

### Breaking Changes
- Migrated completely from legacy `https://api.invertironline.com/api/v2` to the new **IOL Inversiones API v1.0.0** (`https://api.iolinversiones.com`, OpenAPI `3.1.2`).
- Replaced `RestClient` with modular `IOLClient` (sync) and `AsyncIOLClient` (async) built on `httpx` and `pydantic>=2`.
- Dropped Python <3.10 support (`requires-python = ">=3.10"`).

### Added
- Full 35/35 endpoint coverage across 9 resources:
  - `health`: `check`
  - `accounts`: `get_balances`, `get_positions`, `get_activities`, `get_operations`, `get_portfolio_history`
  - `orders`: `create`, `estimate`, `cancel`
  - `assets`: `get`, `get_types`, `get_panels`
  - `market_data`: `get_quote`, `get_depth`, `screener`, `get_options`, `get_repo_terms`, `get_repo_quotes`, `get_bars`
  - `repos`: `estimate`, `create`, `cancel`
  - `mutual_funds`: `subscribe`, `validate_subscription`, `redeem`, `validate_redemption`, `cancel`
  - `watchlists`: `create`, `list`, `get`, `rename`, `delete`, `add_item`, `remove_item`
- Concurrency-safe JWT token manager with proactive refresh, `refresh_token` -> `password` fallback, and non-recursive single 401 retry.
- Automatic UUID v4 `X-Idempotency-Key` headers on financial write endpoints.
- Safe exponential backoff retries for transient failures (`429`, `502`, `503`, `504`, network errors) on idempotent requests.
- Typed exception hierarchy propagating `status_code`, `error_code`, `details`, and `trace_id`.
- Modern `pyproject.toml`, PEP 561 `py.typed`, strict `mypy`, `ruff`, `pytest` suite, and GitHub Actions CI.
