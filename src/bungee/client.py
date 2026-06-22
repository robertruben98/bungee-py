"""Synchronous and asynchronous clients for the Bungee API."""

from __future__ import annotations

import time
from types import TracebackType
from typing import Any, Dict, List, Optional, Type

import httpx

from bungee._transport import (
    build_quote_params,
    normalize_base_url,
    parse_envelope,
)
from bungee.constants import DEFAULT_BASE_URL
from bungee.models import (
    BridgeStatus,
    BuildTxResponse,
    QuoteResponse,
    SupportedChain,
    TokenListResponse,
)


class _BaseClient:
    """Shared configuration for the sync/async clients."""

    def __init__(self, base_url: str = DEFAULT_BASE_URL) -> None:
        self.base_url = normalize_base_url(base_url)


class BungeeClient(_BaseClient):
    """Synchronous client for the current Bungee API.

    Wraps the public, keyless Bungee endpoints (token list, supported chains,
    quote, build-tx, status) with typed requests and responses. The API base is
    ``https://public-backend.bungee.exchange/api/v1`` and requires no API key.
    Every method unwraps the ``{success, statusCode, result, message}`` envelope
    and raises :class:`BungeeAPIError` on an API error (including the per-IP
    rate-limit ``HTTP 429`` response).

    Use it as a context manager so the underlying ``httpx`` connection pool is
    closed for you; otherwise call :meth:`close` when done.

    Example::

        from bungee import BungeeClient
        from bungee.constants import ChainId, NATIVE_TOKEN_ADDRESS

        with BungeeClient() as client:
            quote = client.get_quote(
                user_address="0xYour",
                origin_chain_id=ChainId.ETHEREUM,
                destination_chain_id=ChainId.OPTIMISM,
                input_token=NATIVE_TOKEN_ADDRESS,
                output_token="0x0b2c639c533813f4aa9d7837caf62653d097ff85",
                input_amount="10000000000000000",  # 0.01 ETH
            )
            route = quote.auto_route
            # ...sign & broadcast route.tx_data, then:
            final = client.poll_status(route.request_hash)
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        timeout: float = 30.0,
        client: Optional[httpx.Client] = None,
    ) -> None:
        """Create a synchronous client.

        Args:
            base_url: Bungee API base URL. Defaults to the public endpoint
                (:data:`bungee.constants.DEFAULT_BASE_URL`); a trailing slash is
                tolerated. Point this at a compatible proxy if needed.
            timeout: Per-request timeout in seconds, applied when this client
                creates its own ``httpx.Client``. Ignored if ``client`` is given.
            client: An existing ``httpx.Client`` to reuse. When supplied, the
                caller owns its lifecycle and :meth:`close` will not close it.
        """
        super().__init__(base_url)
        self._client = client or httpx.Client(timeout=timeout)
        self._owns_client = client is None

    # -- lifecycle --

    def close(self) -> None:
        """Close the underlying HTTP client.

        No-op when an external ``httpx.Client`` was injected via the
        constructor (the caller owns that client's lifecycle).
        """
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> BungeeClient:
        """Enter the runtime context and return this client."""
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        """Exit the runtime context, closing the client via :meth:`close`."""
        self.close()

    # -- internal --

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        response = self._client.get(f"{self.base_url}{path}", params=params)
        return parse_envelope(response)

    # -- endpoints --

    def get_tokens(self, chain_id: Optional[int] = None) -> TokenListResponse:
        """Fetch Bungee's token list, optionally scoped to one chain.

        Calls ``GET /tokens/list``. Tokens are returned grouped by chain id;
        use :meth:`TokenListResponse.for_chain` for a typed lookup.

        Args:
            chain_id: Optional chain id (an ``int`` or
                :class:`bungee.constants.ChainId`). Omit to fetch tokens across
                all supported chains.

        Returns:
            A :class:`TokenListResponse` mapping chain id (string) -> tokens.

        Raises:
            BungeeAPIError: If the API returns an error.
        """
        params = {"chainId": int(chain_id)} if chain_id is not None else None
        result = self._get("/tokens/list", params=params)
        return TokenListResponse(tokens=result)

    def get_supported_chains(self) -> List[SupportedChain]:
        """Fetch the chains Bungee currently supports.

        Calls ``GET /supported-chains``.

        Returns:
            A list of :class:`SupportedChain` entries.

        Raises:
            BungeeAPIError: If the API returns an error.
        """
        result = self._get("/supported-chains")
        return [SupportedChain.model_validate(item) for item in result]

    def get_quote(
        self,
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
    ) -> QuoteResponse:
        """Quote a cross-chain bridge/swap and build its auto route.

        Calls ``GET /bungee/quote``. The headline ``auto_route`` in the response
        is a fully-built, single-signature route (it carries ``tx_data`` and a
        ``request_hash``); broadcast it directly. Pass ``enable_manual=True`` to
        also receive ``manual_routes`` (whose transactions you build via
        :meth:`build_tx`).

        Args:
            user_address: Address that will send the origin transaction.
            origin_chain_id: Source chain id (int or ``ChainId``).
            destination_chain_id: Destination chain id (int or ``ChainId``).
            input_token: Input token address on the source chain (use
                :data:`bungee.constants.NATIVE_TOKEN_ADDRESS` for the gas coin).
            output_token: Output token address on the destination chain.
            input_amount: Input amount in the token's smallest unit (string).
            receiver_address: Address that receives the output. Defaults to
                ``user_address``.
            enable_manual: When ``True``, also return alternative manual routes.
            slippage: Optional slippage tolerance (percent).
            extra: Additional raw query params, merged last (escape hatch).

        Returns:
            A :class:`QuoteResponse` with the resolved input, the ``auto_route``,
            and (if requested) ``manual_routes``.

        Raises:
            BungeeAPIError: If the API rejects the request (e.g. no route found,
                unsupported chain, rate limit).
        """
        params = build_quote_params(
            user_address=user_address,
            origin_chain_id=origin_chain_id,
            destination_chain_id=destination_chain_id,
            input_token=input_token,
            output_token=output_token,
            input_amount=input_amount,
            receiver_address=receiver_address,
            enable_manual=enable_manual,
            slippage=slippage,
            extra=extra,
        )
        return QuoteResponse.model_validate(self._get("/bungee/quote", params=params))

    def build_tx(self, quote_id: str) -> BuildTxResponse:
        """Build the transaction for a manual route's ``quote_id``.

        Calls ``GET /bungee/build-tx``. The headline auto route already includes
        its ``tx_data``, so this is only needed for the ``manual_routes`` from a
        quote requested with ``enable_manual=True``.

        Args:
            quote_id: The ``quote_id`` of a manual :class:`bungee.models.Route`.

        Returns:
            A :class:`BuildTxResponse` with the unsigned ``tx_data`` (and any
            required approval / typed data).

        Raises:
            BungeeAPIError: If the quote id is unknown or expired.
        """
        result = self._get("/bungee/build-tx", params={"quoteId": quote_id})
        return BuildTxResponse.model_validate(result)

    def get_status(self, request_hash: str) -> List[BridgeStatus]:
        """Fetch the status of a bridge/swap by its request hash.

        Calls ``GET /bungee/status``. The ``request_hash`` is the
        :attr:`bungee.models.Route.request_hash` from the quote (equal to the
        origin transaction hash).

        Args:
            request_hash: The route's request hash / origin tx hash.

        Returns:
            A list of :class:`BridgeStatus` entries (usually one).

        Raises:
            BungeeAPIError: If the API returns an error.
        """
        result = self._get("/bungee/status", params={"requestHash": request_hash})
        return [BridgeStatus.model_validate(item) for item in result]

    def poll_status(
        self,
        request_hash: str,
        *,
        interval: float = 5.0,
        timeout: float = 600.0,
    ) -> BridgeStatus:
        """Poll a transfer's status until it reaches a terminal state.

        Repeatedly calls :meth:`get_status`, sleeping ``interval`` seconds
        between checks, until the first entry is terminal per
        :meth:`BridgeStatus.is_terminal` — i.e. its ``bungeeStatusCode`` reaches
        ``FULFILLED``/``SETTLED`` (success) or ``EXPIRED``/``CANCELLED``/
        ``REFUND_PENDING``/``REFUNDED`` (unsuccessful). Terminality is driven by
        the integer status code, not the destination status string (which only
        ever reports ``PENDING``/``COMPLETED``); check
        :meth:`BridgeStatus.is_success` on the result to distinguish the outcome.

        Args:
            request_hash: The route's request hash / origin tx hash.
            interval: Seconds to wait between polls. ``0`` polls without
                sleeping (useful in tests).
            timeout: Maximum total seconds to wait before giving up.

        Returns:
            The terminal :class:`BridgeStatus` (whether successful or not).

        Raises:
            TimeoutError: If no terminal state is reached within ``timeout``.
            BungeeAPIError: If a status request fails.

        Example::

            final = client.poll_status(route.request_hash, interval=5, timeout=600)
            print(final.is_success(), final.bungee_status_code)
        """
        deadline = time.monotonic() + timeout
        while True:
            statuses = self.get_status(request_hash)
            status = statuses[0] if statuses else None
            if status is not None and status.is_terminal():
                return status
            if time.monotonic() >= deadline:
                last = status.bungee_status_code if status is not None else None
                raise TimeoutError(
                    f"Transfer {request_hash} did not reach a terminal status within "
                    f"{timeout}s (last bungeeStatusCode: {last})"
                )
            if interval:
                time.sleep(interval)


class AsyncBungeeClient(_BaseClient):
    """Asynchronous counterpart of :class:`BungeeClient`.

    Exposes the same endpoints as coroutines, backed by ``httpx.AsyncClient``.
    Use it as an async context manager so the connection pool is closed for you;
    otherwise call :meth:`aclose`.

    Example::

        import asyncio
        from bungee import AsyncBungeeClient

        async def main():
            async with AsyncBungeeClient() as client:
                chains = await client.get_supported_chains()
                print(len(chains))

        asyncio.run(main())
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        *,
        timeout: float = 30.0,
        client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        """Create an asynchronous client.

        Args:
            base_url: Bungee API base URL. Defaults to the public endpoint
                (:data:`bungee.constants.DEFAULT_BASE_URL`); a trailing slash is
                tolerated.
            timeout: Per-request timeout in seconds, applied when this client
                creates its own ``httpx.AsyncClient``. Ignored if ``client`` is
                given.
            client: An existing ``httpx.AsyncClient`` to reuse. When supplied,
                the caller owns its lifecycle and :meth:`aclose` will not close
                it.
        """
        super().__init__(base_url)
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._owns_client = client is None

    # -- lifecycle --

    async def aclose(self) -> None:
        """Close the underlying async HTTP client.

        No-op when an external ``httpx.AsyncClient`` was injected via the
        constructor (the caller owns that client's lifecycle).
        """
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> AsyncBungeeClient:
        """Enter the async runtime context and return this client."""
        return self

    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        """Exit the async runtime context, closing the client via :meth:`aclose`."""
        await self.aclose()

    # -- internal --

    async def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        response = await self._client.get(f"{self.base_url}{path}", params=params)
        return parse_envelope(response)

    # -- endpoints --

    async def get_tokens(self, chain_id: Optional[int] = None) -> TokenListResponse:
        """Fetch Bungee's token list, optionally scoped to one chain.

        Async equivalent of :meth:`BungeeClient.get_tokens`.

        Args:
            chain_id: Optional chain id (int or ``ChainId``); omit for all chains.

        Returns:
            A :class:`TokenListResponse` mapping chain id (string) -> tokens.

        Raises:
            BungeeAPIError: If the API returns an error.
        """
        params = {"chainId": int(chain_id)} if chain_id is not None else None
        result = await self._get("/tokens/list", params=params)
        return TokenListResponse(tokens=result)

    async def get_supported_chains(self) -> List[SupportedChain]:
        """Fetch the chains Bungee currently supports.

        Async equivalent of :meth:`BungeeClient.get_supported_chains`.

        Returns:
            A list of :class:`SupportedChain` entries.

        Raises:
            BungeeAPIError: If the API returns an error.
        """
        result = await self._get("/supported-chains")
        return [SupportedChain.model_validate(item) for item in result]

    async def get_quote(
        self,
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
    ) -> QuoteResponse:
        """Quote a cross-chain bridge/swap and build its auto route.

        Async equivalent of :meth:`BungeeClient.get_quote`; see that method for
        full argument and return documentation.

        Args:
            user_address: Address that will send the origin transaction.
            origin_chain_id: Source chain id (int or ``ChainId``).
            destination_chain_id: Destination chain id (int or ``ChainId``).
            input_token: Input token address (native sentinel for the gas coin).
            output_token: Output token address on the destination chain.
            input_amount: Input amount in the token's smallest unit (string).
            receiver_address: Output recipient; defaults to ``user_address``.
            enable_manual: When ``True``, also return alternative manual routes.
            slippage: Optional slippage tolerance (percent).
            extra: Additional raw query params, merged last.

        Returns:
            A :class:`QuoteResponse`.

        Raises:
            BungeeAPIError: If the API rejects the request.
        """
        params = build_quote_params(
            user_address=user_address,
            origin_chain_id=origin_chain_id,
            destination_chain_id=destination_chain_id,
            input_token=input_token,
            output_token=output_token,
            input_amount=input_amount,
            receiver_address=receiver_address,
            enable_manual=enable_manual,
            slippage=slippage,
            extra=extra,
        )
        return QuoteResponse.model_validate(await self._get("/bungee/quote", params=params))

    async def build_tx(self, quote_id: str) -> BuildTxResponse:
        """Build the transaction for a manual route's ``quote_id``.

        Async equivalent of :meth:`BungeeClient.build_tx`.

        Args:
            quote_id: The ``quote_id`` of a manual :class:`bungee.models.Route`.

        Returns:
            A :class:`BuildTxResponse` with the unsigned ``tx_data``.

        Raises:
            BungeeAPIError: If the quote id is unknown or expired.
        """
        result = await self._get("/bungee/build-tx", params={"quoteId": quote_id})
        return BuildTxResponse.model_validate(result)

    async def get_status(self, request_hash: str) -> List[BridgeStatus]:
        """Fetch the status of a bridge/swap by its request hash.

        Async equivalent of :meth:`BungeeClient.get_status`.

        Args:
            request_hash: The route's request hash / origin tx hash.

        Returns:
            A list of :class:`BridgeStatus` entries (usually one).

        Raises:
            BungeeAPIError: If the API returns an error.
        """
        result = await self._get("/bungee/status", params={"requestHash": request_hash})
        return [BridgeStatus.model_validate(item) for item in result]

    async def poll_status(
        self,
        request_hash: str,
        *,
        interval: float = 5.0,
        timeout: float = 600.0,
    ) -> BridgeStatus:
        """Poll a transfer's status until it reaches a terminal state.

        Async equivalent of :meth:`BungeeClient.poll_status`; awaits
        :meth:`get_status` and sleeps via ``asyncio.sleep`` between checks.

        Args:
            request_hash: The route's request hash / origin tx hash.
            interval: Seconds to wait between polls. ``0`` polls without sleeping.
            timeout: Maximum total seconds to wait before giving up.

        Returns:
            The terminal :class:`BridgeStatus`.

        Raises:
            TimeoutError: If no terminal state is reached within ``timeout``.
            BungeeAPIError: If a status request fails.
        """
        import asyncio

        deadline = time.monotonic() + timeout
        while True:
            statuses = await self.get_status(request_hash)
            status = statuses[0] if statuses else None
            if status is not None and status.is_terminal():
                return status
            if time.monotonic() >= deadline:
                last = status.bungee_status_code if status is not None else None
                raise TimeoutError(
                    f"Transfer {request_hash} did not reach a terminal status within "
                    f"{timeout}s (last bungeeStatusCode: {last})"
                )
            if interval:
                await asyncio.sleep(interval)
