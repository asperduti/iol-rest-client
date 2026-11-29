"""HTTP transport layer for sync and async IOL API communication."""

from __future__ import annotations

import asyncio
import logging
import random
import time
import uuid
from typing import Any, TypeVar

import httpx
from pydantic import TypeAdapter, ValidationError

from .auth import AsyncAuthManager, SyncAuthManager
from .config import ClientConfig
from .exceptions import (
    IOLNetworkError,
    IOLResponseParseError,
    IOLTimeoutError,
    build_api_error,
    parse_retry_after,
)
from .models.auth import TokenData
from .models.common import APIResponse, ResponseMeta

logger = logging.getLogger("iol_rest_client.transport")

T = TypeVar("T")

_RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})
_IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "PUT", "DELETE"})
_AUTH_TOKEN_PATH = "/auth/token"


def generate_idempotency_key() -> str:
    """Generate a new UUID v4 string suitable for the ``X-Idempotency-Key`` header."""
    return str(uuid.uuid4())


def _is_retryable_request(method: str, headers: dict[str, str]) -> bool:
    if method.upper() in _IDEMPOTENT_METHODS:
        return True
    return any(key.lower() == "x-idempotency-key" for key in headers)


def _compute_backoff(
    attempt: int,
    config: ClientConfig,
    retry_after: float | None = None,
) -> float:
    if retry_after is not None:
        return min(retry_after, config.retry_backoff_max)
    delay = config.retry_backoff_base * (2**attempt)
    jitter = random.uniform(0.0, delay * 0.25)
    return float(min(delay + jitter, config.retry_backoff_max))


def _clean_params(params: dict[str, Any] | None) -> dict[str, Any] | None:
    if not params:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            cleaned[key] = "true" if value else "false"
        else:
            cleaned[key] = str(value)
    return cleaned or None


def _parse_json_object(response: httpx.Response) -> dict[str, Any]:
    trace_id = response.headers.get("X-IOL-Trace-ID")
    try:
        payload = response.json()
    except ValueError as exc:
        raise IOLResponseParseError(
            f"Invalid JSON in API response (HTTP {response.status_code})",
            status_code=response.status_code,
            trace_id=trace_id,
            raw_body=response.text[:1000],
        ) from exc

    if not isinstance(payload, dict):
        raise IOLResponseParseError(
            f"Expected JSON object envelope, got {type(payload).__name__}",
            status_code=response.status_code,
            trace_id=trace_id,
            raw_body=response.text[:1000],
        )
    return payload


def _parse_envelope(
    response: httpx.Response,
    data_adapter: TypeAdapter[T],
) -> APIResponse[T]:
    payload: dict[str, Any] | None = None
    try:
        payload = _parse_json_object(response)
    except IOLResponseParseError:
        if response.is_error:
            raise build_api_error(response, None) from None
        raise

    if response.is_error or payload.get("error") is not None:
        raise build_api_error(response, payload)

    trace_id = (
        payload.get("meta", {}).get("trace_id")
        if isinstance(payload.get("meta"), dict)
        else response.headers.get("X-IOL-Trace-ID")
    )

    try:
        meta = ResponseMeta.model_validate(payload.get("meta"))
        data = data_adapter.validate_python(payload.get("data"))
        return APIResponse[T](meta=meta, data=data, error=None)
    except ValidationError as exc:
        raise IOLResponseParseError(
            f"Failed to validate API response against schema: {exc}",
            status_code=response.status_code,
            trace_id=trace_id,
            raw_body=response.text[:1000],
        ) from exc


class SyncTransport:
    """Synchronous HTTP transport with JWT auth, idempotency, and safe retries."""

    def __init__(
        self,
        config: ClientConfig,
        auth: SyncAuthManager,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.config = config
        self.auth = auth
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            base_url=config.base_url.rstrip("/"),
            timeout=config.timeout,
            headers={
                "Accept": "application/json",
                "User-Agent": config.user_agent,
            },
        )
        self.last_meta: ResponseMeta | None = None

    @property
    def last_trace_id(self) -> str | None:
        return self.last_meta.trace_id if self.last_meta else None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _post_token(self, payload: dict[str, str]) -> TokenData:
        envelope = self.request_envelope(
            "POST",
            _AUTH_TOKEN_PATH,
            TypeAdapter(TokenData),
            json_body=payload,
            auth_required=False,
        )
        return envelope.data

    def authenticate(self, *, force_password: bool = False) -> TokenData:
        return self.auth.authenticate(self._post_token, force_password=force_password)

    def request_envelope(
        self,
        method: str,
        path: str,
        data_adapter: TypeAdapter[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> APIResponse[T]:
        req_headers: dict[str, str] = dict(headers) if headers else {}
        if require_idempotency_key:
            key = idempotency_key or generate_idempotency_key()
            req_headers["X-Idempotency-Key"] = key
        elif idempotency_key:
            req_headers["X-Idempotency-Key"] = idempotency_key

        cleaned_params = _clean_params(params)
        can_retry = _is_retryable_request(method, req_headers)

        token_used: str | None = None
        if auth_required:
            token_used = self.auth.get_access_token(self._post_token)
            req_headers["Authorization"] = f"Bearer {token_used}"

        response = self._send_with_retries(
            method,
            path,
            params=cleaned_params,
            json_body=json_body,
            headers=req_headers,
            can_retry=can_retry,
        )

        # Single non-recursive 401 refresh & retry
        if response.status_code == 401 and auth_required and token_used is not None:
            logger.debug(
                "Received HTTP 401 on %s %s; attempting single token refresh", method, path
            )
            new_token = self.auth.refresh_after_unauthorized(
                self._post_token,
                failed_token=token_used,
            )
            req_headers["Authorization"] = f"Bearer {new_token}"
            response = self._send_with_retries(
                method,
                path,
                params=cleaned_params,
                json_body=json_body,
                headers=req_headers,
                can_retry=can_retry,
            )

        envelope = _parse_envelope(response, data_adapter)
        self.last_meta = envelope.meta
        return envelope

    def request_adapter(
        self,
        method: str,
        path: str,
        data_adapter: TypeAdapter[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> T:
        envelope = self.request_envelope(
            method,
            path,
            data_adapter,
            params=params,
            json_body=json_body,
            headers=headers,
            auth_required=auth_required,
            require_idempotency_key=require_idempotency_key,
            idempotency_key=idempotency_key,
        )
        return envelope.data

    def request(
        self,
        method: str,
        path: str,
        model: type[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> T:
        return self.request_adapter(
            method,
            path,
            TypeAdapter(model),
            params=params,
            json_body=json_body,
            headers=headers,
            auth_required=auth_required,
            require_idempotency_key=require_idempotency_key,
            idempotency_key=idempotency_key,
        )

    def request_list(
        self,
        method: str,
        path: str,
        item_model: type[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> list[T]:
        adapter: TypeAdapter[list[T]] = TypeAdapter(list[item_model])  # type: ignore[valid-type]
        return self.request_adapter(
            method,
            path,
            adapter,
            params=params,
            json_body=json_body,
            headers=headers,
            auth_required=auth_required,
            require_idempotency_key=require_idempotency_key,
            idempotency_key=idempotency_key,
        )

    def _send_with_retries(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None,
        json_body: dict[str, Any] | None,
        headers: dict[str, str],
        can_retry: bool,
    ) -> httpx.Response:
        max_attempts = (self.config.max_retries + 1) if can_retry else 1

        for attempt in range(max_attempts):
            try:
                response = self._client.request(
                    method,
                    path,
                    params=params,
                    json=json_body,
                    headers=headers,
                )
            except httpx.TimeoutException as exc:
                if attempt + 1 < max_attempts:
                    delay = _compute_backoff(attempt, self.config)
                    logger.warning(
                        "Timeout on %s %s (attempt %d/%d); retrying in %.2fs",
                        method,
                        path,
                        attempt + 1,
                        max_attempts,
                        delay,
                    )
                    time.sleep(delay)
                    continue
                raise IOLTimeoutError(f"Request timed out: {method} {path}", cause=exc) from exc
            except httpx.RequestError as exc:
                if attempt + 1 < max_attempts:
                    delay = _compute_backoff(attempt, self.config)
                    logger.warning(
                        "Network error on %s %s (attempt %d/%d); retrying in %.2fs",
                        method,
                        path,
                        attempt + 1,
                        max_attempts,
                        delay,
                    )
                    time.sleep(delay)
                    continue
                raise IOLNetworkError(
                    f"Network error during {method} {path}: {exc}",
                    cause=exc,
                ) from exc

            if response.status_code in _RETRYABLE_STATUS_CODES and attempt + 1 < max_attempts:
                retry_after = parse_retry_after(response.headers.get("Retry-After"))
                delay = _compute_backoff(attempt, self.config, retry_after=retry_after)
                logger.warning(
                    "HTTP %d on %s %s (attempt %d/%d); retrying in %.2fs",
                    response.status_code,
                    method,
                    path,
                    attempt + 1,
                    max_attempts,
                    delay,
                )
                time.sleep(delay)
                continue

            return response

        raise AssertionError("Unreachable retry loop termination")  # pragma: no cover


class AsyncTransport:
    """Asynchronous HTTP transport with JWT auth, idempotency, and safe retries."""

    def __init__(
        self,
        config: ClientConfig,
        auth: AsyncAuthManager,
        *,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self.auth = auth
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            base_url=config.base_url.rstrip("/"),
            timeout=config.timeout,
            headers={
                "Accept": "application/json",
                "User-Agent": config.user_agent,
            },
        )
        self.last_meta: ResponseMeta | None = None

    @property
    def last_trace_id(self) -> str | None:
        return self.last_meta.trace_id if self.last_meta else None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _post_token(self, payload: dict[str, str]) -> TokenData:
        envelope = await self.request_envelope(
            "POST",
            _AUTH_TOKEN_PATH,
            TypeAdapter(TokenData),
            json_body=payload,
            auth_required=False,
        )
        return envelope.data

    async def authenticate(self, *, force_password: bool = False) -> TokenData:
        return await self.auth.authenticate(self._post_token, force_password=force_password)

    async def request_envelope(
        self,
        method: str,
        path: str,
        data_adapter: TypeAdapter[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> APIResponse[T]:
        req_headers: dict[str, str] = dict(headers) if headers else {}
        if require_idempotency_key:
            key = idempotency_key or generate_idempotency_key()
            req_headers["X-Idempotency-Key"] = key
        elif idempotency_key:
            req_headers["X-Idempotency-Key"] = idempotency_key

        cleaned_params = _clean_params(params)
        can_retry = _is_retryable_request(method, req_headers)

        token_used: str | None = None
        if auth_required:
            token_used = await self.auth.get_access_token(self._post_token)
            req_headers["Authorization"] = f"Bearer {token_used}"

        response = await self._send_with_retries(
            method,
            path,
            params=cleaned_params,
            json_body=json_body,
            headers=req_headers,
            can_retry=can_retry,
        )

        if response.status_code == 401 and auth_required and token_used is not None:
            logger.debug(
                "Received HTTP 401 on %s %s; attempting single token refresh", method, path
            )
            new_token = await self.auth.refresh_after_unauthorized(
                self._post_token,
                failed_token=token_used,
            )
            req_headers["Authorization"] = f"Bearer {new_token}"
            response = await self._send_with_retries(
                method,
                path,
                params=cleaned_params,
                json_body=json_body,
                headers=req_headers,
                can_retry=can_retry,
            )

        envelope = _parse_envelope(response, data_adapter)
        self.last_meta = envelope.meta
        return envelope

    async def request_adapter(
        self,
        method: str,
        path: str,
        data_adapter: TypeAdapter[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> T:
        envelope = await self.request_envelope(
            method,
            path,
            data_adapter,
            params=params,
            json_body=json_body,
            headers=headers,
            auth_required=auth_required,
            require_idempotency_key=require_idempotency_key,
            idempotency_key=idempotency_key,
        )
        return envelope.data

    async def request(
        self,
        method: str,
        path: str,
        model: type[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> T:
        return await self.request_adapter(
            method,
            path,
            TypeAdapter(model),
            params=params,
            json_body=json_body,
            headers=headers,
            auth_required=auth_required,
            require_idempotency_key=require_idempotency_key,
            idempotency_key=idempotency_key,
        )

    async def request_list(
        self,
        method: str,
        path: str,
        item_model: type[T],
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        auth_required: bool = True,
        require_idempotency_key: bool = False,
        idempotency_key: str | None = None,
    ) -> list[T]:
        adapter: TypeAdapter[list[T]] = TypeAdapter(list[item_model])  # type: ignore[valid-type]
        return await self.request_adapter(
            method,
            path,
            adapter,
            params=params,
            json_body=json_body,
            headers=headers,
            auth_required=auth_required,
            require_idempotency_key=require_idempotency_key,
            idempotency_key=idempotency_key,
        )

    async def _send_with_retries(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None,
        json_body: dict[str, Any] | None,
        headers: dict[str, str],
        can_retry: bool,
    ) -> httpx.Response:
        max_attempts = (self.config.max_retries + 1) if can_retry else 1

        for attempt in range(max_attempts):
            try:
                response = await self._client.request(
                    method,
                    path,
                    params=params,
                    json=json_body,
                    headers=headers,
                )
            except httpx.TimeoutException as exc:
                if attempt + 1 < max_attempts:
                    delay = _compute_backoff(attempt, self.config)
                    logger.warning(
                        "Timeout on %s %s (attempt %d/%d); retrying in %.2fs",
                        method,
                        path,
                        attempt + 1,
                        max_attempts,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise IOLTimeoutError(f"Request timed out: {method} {path}", cause=exc) from exc
            except httpx.RequestError as exc:
                if attempt + 1 < max_attempts:
                    delay = _compute_backoff(attempt, self.config)
                    logger.warning(
                        "Network error on %s %s (attempt %d/%d); retrying in %.2fs",
                        method,
                        path,
                        attempt + 1,
                        max_attempts,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise IOLNetworkError(
                    f"Network error during {method} {path}: {exc}",
                    cause=exc,
                ) from exc

            if response.status_code in _RETRYABLE_STATUS_CODES and attempt + 1 < max_attempts:
                retry_after = parse_retry_after(response.headers.get("Retry-After"))
                delay = _compute_backoff(attempt, self.config, retry_after=retry_after)
                logger.warning(
                    "HTTP %d on %s %s (attempt %d/%d); retrying in %.2fs",
                    response.status_code,
                    method,
                    path,
                    attempt + 1,
                    max_attempts,
                    delay,
                )
                await asyncio.sleep(delay)
                continue

            return response

        raise AssertionError("Unreachable retry loop termination")  # pragma: no cover
