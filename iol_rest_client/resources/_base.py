"""Base resource classes shared across all API domain namespaces."""

from __future__ import annotations

from ..transport import AsyncTransport, SyncTransport


class SyncResource:
    """Base class for synchronous API domain resources."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport


class AsyncResource:
    """Base class for asynchronous API domain resources."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport
