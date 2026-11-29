"""JWT token lifecycle management (sync & async, concurrency-safe)."""

from __future__ import annotations

import asyncio
import logging
import threading
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .exceptions import IOLAuthenticationError, IOLValidationError
from .models.auth import TokenData

logger = logging.getLogger("iol_rest_client.auth")


def parse_expires_at(expires_at: str | None, expires_in: float | None = None) -> datetime:
    """Parse an ISO-8601 UTC ``expires_at`` timestamp, falling back to ``expires_in``."""
    if expires_at:
        normalized = expires_at.strip()
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(normalized)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            logger.debug("Failed to parse expires_at=%r; falling back to expires_in", expires_at)

    seconds = float(expires_in) if expires_in is not None else 900.0
    return datetime.now(timezone.utc) + timedelta(seconds=seconds)


@dataclass
class TokenState:
    """In-memory JWT access/refresh token state."""

    access_token: str
    refresh_token: str | None = None
    expires_at: datetime | None = None

    def is_expired(self, leeway_seconds: float = 60.0) -> bool:
        """Return ``True`` if the token has expired or is within ``leeway_seconds`` of expiry."""
        if self.expires_at is None:
            return False
        now = datetime.now(timezone.utc)
        return now + timedelta(seconds=leeway_seconds) >= self.expires_at

    @classmethod
    def from_token_data(cls, data: TokenData) -> TokenState:
        return cls(
            access_token=data.access_token,
            refresh_token=data.refresh_token,
            expires_at=parse_expires_at(data.expires_at, data.expires_in),
        )

    def __repr__(self) -> str:
        return (
            f"TokenState(expires_at={self.expires_at!r}, "
            f"has_refresh_token={bool(self.refresh_token)})"
        )


class _BaseAuthManager:
    """Shared credential storage and grant payload builders."""

    def __init__(
        self,
        *,
        username: str | None = None,
        password: str | None = None,
        access_token: str | None = None,
        refresh_token: str | None = None,
        expires_at: datetime | str | None = None,
        leeway_seconds: float = 60.0,
    ) -> None:
        self._username = username
        self._password = password
        self._leeway_seconds = leeway_seconds
        self._state: TokenState | None = None

        if access_token:
            parsed_expiry: datetime | None = None
            if isinstance(expires_at, datetime):
                parsed_expiry = (
                    expires_at.replace(tzinfo=timezone.utc)
                    if expires_at.tzinfo is None
                    else expires_at.astimezone(timezone.utc)
                )
            elif isinstance(expires_at, str):
                parsed_expiry = parse_expires_at(expires_at)
            self._state = TokenState(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_at=parsed_expiry,
            )
        elif refresh_token:
            # Force immediate refresh on first authenticated request
            self._state = TokenState(
                access_token="",
                refresh_token=refresh_token,
                expires_at=datetime.fromtimestamp(0, tz=timezone.utc),
            )

    @property
    def token_state(self) -> TokenState | None:
        """Current in-memory token state (if authenticated)."""
        return self._state

    @property
    def has_password_credentials(self) -> bool:
        return bool(self._username and self._password)

    def _password_payload(self) -> dict[str, str]:
        if not self._username or not self._password:
            raise IOLAuthenticationError(
                "Missing credentials: provide username/password or a valid access_token.",
                status_code=401,
                error_code="MISSING_CREDENTIALS",
            )
        return {
            "grant_type": "password",
            "username": self._username,
            "password": self._password,
        }

    def _refresh_payload(self, refresh_token: str) -> dict[str, str]:
        return {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }

    def clear(self) -> None:
        """Clear cached access and refresh tokens."""
        self._state = None

    def __repr__(self) -> str:
        cls_name = type(self).__name__
        return (
            f"{cls_name}(username={self._username!r}, "
            f"has_password={bool(self._password)}, "
            f"authenticated={self._state is not None})"
        )


class SyncAuthManager(_BaseAuthManager):
    """Thread-safe JWT authentication manager for :class:`IOLClient`."""

    def __init__(
        self,
        *,
        username: str | None = None,
        password: str | None = None,
        access_token: str | None = None,
        refresh_token: str | None = None,
        expires_at: datetime | str | None = None,
        leeway_seconds: float = 60.0,
    ) -> None:
        super().__init__(
            username=username,
            password=password,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
            leeway_seconds=leeway_seconds,
        )
        self._lock = threading.Lock()

    def get_access_token(
        self,
        post_token: Callable[[dict[str, str]], TokenData],
    ) -> str:
        """Return a valid bearer access token, refreshing or logging in if needed."""
        state = self._state
        if state and state.access_token and not state.is_expired(self._leeway_seconds):
            return state.access_token

        with self._lock:
            state = self._state
            if state and state.access_token and not state.is_expired(self._leeway_seconds):
                return state.access_token
            token_data = self._obtain_token_locked(post_token)
            return token_data.access_token

    def authenticate(
        self,
        post_token: Callable[[dict[str, str]], TokenData],
        *,
        force_password: bool = False,
    ) -> TokenData:
        """Explicitly authenticate or refresh the current token."""
        with self._lock:
            return self._obtain_token_locked(post_token, force_password=force_password)

    def refresh_after_unauthorized(
        self,
        post_token: Callable[[dict[str, str]], TokenData],
        *,
        failed_token: str,
    ) -> str:
        """Refresh token after a 401 response without stampeding concurrent threads."""
        with self._lock:
            state = self._state
            if (
                state
                and state.access_token
                and state.access_token != failed_token
                and not state.is_expired(self._leeway_seconds)
            ):
                return state.access_token
            token_data = self._obtain_token_locked(post_token)
            return token_data.access_token

    def _obtain_token_locked(
        self,
        post_token: Callable[[dict[str, str]], TokenData],
        *,
        force_password: bool = False,
    ) -> TokenData:
        if not force_password and self._state and self._state.refresh_token:
            try:
                logger.debug("Refreshing IOL access token via refresh_token grant")
                data = post_token(self._refresh_payload(self._state.refresh_token))
                self._state = TokenState.from_token_data(data)
                return data
            except (IOLAuthenticationError, IOLValidationError):
                if not self.has_password_credentials:
                    self._state = None
                    raise
                logger.debug("Refresh token rejected; falling back to password grant")

        logger.debug("Authenticating with IOL API via password grant")
        data = post_token(self._password_payload())
        self._state = TokenState.from_token_data(data)
        return data


class AsyncAuthManager(_BaseAuthManager):
    """Asyncio-safe JWT authentication manager for :class:`AsyncIOLClient`."""

    def __init__(
        self,
        *,
        username: str | None = None,
        password: str | None = None,
        access_token: str | None = None,
        refresh_token: str | None = None,
        expires_at: datetime | str | None = None,
        leeway_seconds: float = 60.0,
    ) -> None:
        super().__init__(
            username=username,
            password=password,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
            leeway_seconds=leeway_seconds,
        )
        self._lock = asyncio.Lock()

    async def get_access_token(
        self,
        post_token: Callable[[dict[str, str]], Awaitable[TokenData]],
    ) -> str:
        """Return a valid bearer access token, refreshing or logging in if needed."""
        state = self._state
        if state and state.access_token and not state.is_expired(self._leeway_seconds):
            return state.access_token

        async with self._lock:
            state = self._state
            if state and state.access_token and not state.is_expired(self._leeway_seconds):
                return state.access_token
            token_data = await self._obtain_token_locked(post_token)
            return token_data.access_token

    async def authenticate(
        self,
        post_token: Callable[[dict[str, str]], Awaitable[TokenData]],
        *,
        force_password: bool = False,
    ) -> TokenData:
        """Explicitly authenticate or refresh the current token."""
        async with self._lock:
            return await self._obtain_token_locked(post_token, force_password=force_password)

    async def refresh_after_unauthorized(
        self,
        post_token: Callable[[dict[str, str]], Awaitable[TokenData]],
        *,
        failed_token: str,
    ) -> str:
        """Refresh token after a 401 response without stampeding concurrent coroutines."""
        async with self._lock:
            state = self._state
            if (
                state
                and state.access_token
                and state.access_token != failed_token
                and not state.is_expired(self._leeway_seconds)
            ):
                return state.access_token
            token_data = await self._obtain_token_locked(post_token)
            return token_data.access_token

    async def _obtain_token_locked(
        self,
        post_token: Callable[[dict[str, str]], Awaitable[TokenData]],
        *,
        force_password: bool = False,
    ) -> TokenData:
        if not force_password and self._state and self._state.refresh_token:
            try:
                logger.debug("Refreshing IOL access token via refresh_token grant")
                data = await post_token(self._refresh_payload(self._state.refresh_token))
                self._state = TokenState.from_token_data(data)
                return data
            except (IOLAuthenticationError, IOLValidationError):
                if not self.has_password_credentials:
                    self._state = None
                    raise
                logger.debug("Refresh token rejected; falling back to password grant")

        logger.debug("Authenticating with IOL API via password grant")
        data = await post_token(self._password_payload())
        self._state = TokenState.from_token_data(data)
        return data
