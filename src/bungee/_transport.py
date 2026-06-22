"""Shared request-building and response/error-handling helpers.

These are VM-agnostic and used by both the sync and async clients so the
behaviour (query construction, envelope unwrapping, error detection) is
identical.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from bungee._errors import BungeeAPIError


def normalize_base_url(base_url: str) -> str:
    """Strip a single trailing slash so path joins are predictable."""
    return base_url.rstrip("/")


def build_quote_params(
    *,
    user_address: str,
    origin_chain_id: int,
    destination_chain_id: int,
    input_token: str,
    output_token: str,
    input_amount: str,
    receiver_address: Optional[str] = None,
    enable_manual: bool = False,
    slippage: Optional[float] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Build the query params for ``GET /bungee/quote``.

    ``receiver_address`` defaults to ``user_address`` (the swap is sent to the
    same wallet) when omitted. ``enable_manual=True`` asks the API to also
    return the ``manual_routes`` list alongside the headline ``auto_route``.
    """
    params: Dict[str, str] = {
        # int() unwraps IntEnum members (e.g. ChainId.BASE) so they render as
        # "8453" rather than "ChainId.BASE" (Python < 3.11 str() behaviour).
        "userAddress": user_address,
        "originChainId": str(int(origin_chain_id)),
        "destinationChainId": str(int(destination_chain_id)),
        "inputToken": input_token,
        "outputToken": output_token,
        "inputAmount": input_amount,
        "receiverAddress": receiver_address or user_address,
    }
    if enable_manual:
        params["enableManual"] = "true"
    if slippage is not None:
        params["slippage"] = str(slippage)
    if extra:
        params.update({k: str(v) for k, v in extra.items()})
    return params


def parse_envelope(response: httpx.Response) -> Any:
    """Return the unwrapped ``result`` from a Bungee envelope.

    Bungee wraps successful responses as
    ``{"success": true, "statusCode": 200, "result": <T>, "message": ...}``;
    this returns the inner ``result``. Errors are raised as
    :class:`BungeeAPIError` in three cases:

    * a non-2xx HTTP status,
    * a ``success: false`` envelope, and
    * the rate-limit edge response (plain-text ``error code: 1015`` with HTTP
      429), which is not JSON.

    Unknown paths return ``{"message", "error", "statusCode"}`` (no ``result``);
    those are surfaced via the HTTP status check.
    """
    try:
        data = response.json()
    except ValueError:
        # Non-JSON body. The common case is the edge rate limiter returning
        # the plain text "error code: 1015" with HTTP 429.
        text = response.text.strip()
        message = text or f"HTTP {response.status_code}"
        raise BungeeAPIError(
            message=message,
            status_code=response.status_code,
        ) from None

    if not isinstance(data, dict):
        raise BungeeAPIError(
            message="Expected a JSON object response",
            status_code=response.status_code,
        )

    # Error if the HTTP status is non-2xx or the envelope reports failure.
    if response.is_error or data.get("success") is False:
        message = str(data.get("message") or "") or f"HTTP {response.status_code}"
        raise BungeeAPIError(
            message=message,
            status_code=response.status_code,
            api_status_code=data.get("statusCode"),
            error=data.get("error"),
        )

    # Successful envelope: hand back the inner result (may be a dict or a list).
    return data.get("result")
