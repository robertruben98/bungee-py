"""Exception hierarchy for the Bungee client."""

from __future__ import annotations

from typing import Optional


class BungeeError(Exception):
    """Base class for all errors raised by this library.

    Catch this to handle any failure originating from ``bungee`` (currently
    just :class:`BungeeAPIError`). Network-level failures from the underlying
    ``httpx`` client propagate as ``httpx`` exceptions and are not wrapped.
    """


class BungeeAPIError(BungeeError):
    """Raised when the Bungee API returns an error response.

    The Bungee API wraps every response in an envelope of the shape
    ``{"success", "statusCode", "result", "message"}``. An error is signalled by
    a non-2xx HTTP status, a ``success: false`` envelope, or an unknown-path
    body of the form ``{"message", "error", "statusCode"}``.

    There is also one non-JSON failure mode: when the per-IP rate limit (~100
    requests/minute) is exceeded, the edge returns the plain-text body
    ``error code: 1015`` with HTTP 429. This is surfaced as a
    :class:`BungeeAPIError` with ``status_code=429`` so callers can back off by
    catching this single exception type rather than inspecting raw responses.

    Attributes:
        message: The API's ``message`` text, falling back to ``"HTTP <status>"``.
        status_code: The HTTP status code of the response.
        api_status_code: The envelope's ``statusCode`` field, when present (it
            usually mirrors the HTTP status but is reported separately).
        error: The envelope's ``error`` label for unknown paths (e.g.
            ``"Not Found"``), or ``None``.

    Example::

        from bungee import BungeeClient, BungeeAPIError

        with BungeeClient() as client:
            try:
                client.get_status(request_hash="0xnot-a-real-hash")
            except BungeeAPIError as exc:
                print(exc.status_code, exc.message)
    """

    def __init__(
        self,
        *,
        message: str,
        status_code: int,
        api_status_code: Optional[int] = None,
        error: Optional[str] = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.api_status_code = api_status_code
        self.error = error
        super().__init__(f"[HTTP {status_code}] {message}")
