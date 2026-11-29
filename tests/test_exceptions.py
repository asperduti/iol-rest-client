"""Tests for typed exception hierarchy and error envelope mapping."""

from __future__ import annotations

import httpx
import pytest

from iol_rest_client.exceptions import (
    IOLAPIError,
    IOLAuthenticationError,
    IOLConflictError,
    IOLNotFoundError,
    IOLPermissionError,
    IOLRateLimitError,
    IOLServerError,
    IOLValidationError,
    build_api_error,
    parse_retry_after,
)
from tests.conftest import make_error_envelope


@pytest.mark.parametrize(
    ("status_code", "expected_cls"),
    [
        (400, IOLValidationError),
        (422, IOLValidationError),
        (401, IOLAuthenticationError),
        (403, IOLPermissionError),
        (404, IOLNotFoundError),
        (409, IOLConflictError),
        (429, IOLRateLimitError),
        (500, IOLServerError),
        (503, IOLServerError),
        (418, IOLAPIError),
    ],
)
def test_build_api_error_maps_status_codes(
    status_code: int,
    expected_cls: type[IOLAPIError],
) -> None:
    payload = make_error_envelope(
        "Something went wrong",
        code="TEST_CODE",
        details={"field": "symbol"},
        status_code=status_code,
        trace_id="trace-xyz",
    )
    resp = httpx.Response(status_code, json=payload)
    err = build_api_error(resp, payload)
    assert isinstance(err, expected_cls)
    assert err.status_code == status_code
    assert err.error_code == "TEST_CODE"
    assert err.details == {"field": "symbol"}
    assert err.trace_id == "trace-xyz"
    assert "TEST_CODE" in str(err)
    assert "trace-xyz" in str(err)


def test_build_api_error_uses_trace_header_fallback() -> None:
    resp = httpx.Response(502, text="Bad Gateway", headers={"X-IOL-Trace-ID": "hdr-trace"})
    err = build_api_error(resp, None)
    assert isinstance(err, IOLServerError)
    assert err.trace_id == "hdr-trace"


def test_build_api_error_rate_limit_retry_after() -> None:
    resp = httpx.Response(429, headers={"Retry-After": "12"})
    err = build_api_error(resp, make_error_envelope("Too many requests", status_code=429))
    assert isinstance(err, IOLRateLimitError)
    assert err.retry_after == 12.0


def test_parse_retry_after_variants() -> None:
    assert parse_retry_after(None) is None
    assert parse_retry_after("5") == 5.0
    assert parse_retry_after("invalid-value") is None
    assert parse_retry_after("Wed, 21 Oct 2015 07:28:00 GMT") == 0.0
