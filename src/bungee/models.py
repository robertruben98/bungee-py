"""Pydantic models for Bungee API payloads.

Every model uses ``extra="allow"`` so that fields Bungee adds over time (new
fee breakdowns, route tags, points, etc.) do not break parsing. Field names are
snake_case in Python and aliased to the API's camelCase via ``populate_by_name``
+ ``alias``.

Addresses and on-chain amounts are kept as strings: amounts routinely exceed
the safe integer range, and addresses span EVM (0x-hex) and non-EVM chains.
Callers convert as needed.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from bungee.constants import is_success_status_code, is_terminal_status_code


class _Model(BaseModel):
    """Base config shared by every model: alias support + forward-compat.

    ``populate_by_name=True`` lets models be built from either the API's
    camelCase aliases or the snake_case field names, and ``extra="allow"``
    preserves any fields Bungee adds in the future instead of rejecting them.
    """

    model_config = ConfigDict(populate_by_name=True, extra="allow")


# --- tokens/list ---


class Token(_Model):
    """A single token entry from ``GET /tokens/list``."""

    chain_id: int = Field(alias="chainId", description="Chain id the token lives on.")
    address: str = Field(description="Token contract address (native sentinel for the gas token).")
    name: str = Field(description="Full token name, e.g. 'USD Coin'.")
    symbol: str = Field(description="Ticker symbol, e.g. 'USDC'.")
    decimals: int = Field(description="Number of decimal places the token uses.")
    logo_uri: Optional[str] = Field(
        default=None, alias="logoURI", description="URL of the token logo, if known."
    )
    is_short_listed: Optional[bool] = Field(
        default=None,
        alias="isShortListed",
        description="Whether Bungee features the token in its shortlist.",
    )
    is_verified: Optional[bool] = Field(
        default=None,
        alias="isVerified",
        description="Whether Bungee has verified the token.",
    )
    tags: List[str] = Field(default_factory=list, description="Free-form classification tags.")


class TokenListResponse(_Model):
    """Response of ``GET /tokens/list``.

    Bungee returns tokens grouped by chain id (as string keys), so this wraps
    the raw ``{chainId: [Token, ...]}`` mapping. Use :meth:`for_chain` for a
    typed lookup that accepts an ``int`` chain id.
    """

    tokens: Dict[str, List[Token]] = Field(
        description="Mapping of chain id (string) -> list of tokens on that chain."
    )

    def for_chain(self, chain_id: int) -> List[Token]:
        """Return the tokens for ``chain_id`` (an ``int`` or ``ChainId``), or ``[]``."""
        return self.tokens.get(str(int(chain_id)), [])


# --- supported-chains ---


class ChainCurrency(_Model):
    """The native gas currency of a chain."""

    address: str = Field(description="Native token sentinel address.")
    name: str = Field(description="Native currency name, e.g. 'Ether'.")
    symbol: str = Field(description="Native currency symbol, e.g. 'ETH'.")
    decimals: int = Field(description="Native currency decimals.")
    icon: Optional[str] = Field(default=None, description="URL of the currency icon.")
    min_native_currency_for_gas: Optional[str] = Field(
        default=None,
        alias="minNativeCurrencyForGas",
        description="Minimum native balance (wei) required to cover gas on this chain.",
    )


class SupportedChain(_Model):
    """A single chain entry from ``GET /supported-chains``."""

    chain_id: int = Field(alias="chainId", description="Native chain id.")
    name: str = Field(description="Human-readable chain name.")
    icon: Optional[str] = Field(default=None, description="URL of the chain icon.")
    currency: ChainCurrency = Field(description="The chain's native gas currency.")
    explorers: List[str] = Field(
        default_factory=list, description="Block explorer base URLs for this chain."
    )
    sending_enabled: Optional[bool] = Field(
        default=None, alias="sendingEnabled", description="Whether the chain can be a source."
    )
    receiving_enabled: Optional[bool] = Field(
        default=None,
        alias="receivingEnabled",
        description="Whether the chain can be a destination.",
    )
    is_auto_enabled: Optional[bool] = Field(
        default=None,
        alias="isAutoEnabled",
        description="Whether the Bungee Auto (single-signature) flow is available.",
    )
    is_manual_enabled: Optional[bool] = Field(
        default=None,
        alias="isManualEnabled",
        description="Whether manual route selection is available.",
    )
    dexes: List[str] = Field(default_factory=list, description="DEXes integrated on this chain.")
    bridges: List[str] = Field(
        default_factory=list, description="Bridges available from this chain."
    )


# --- bungee/quote ---


class TokenMeta(_Model):
    """Token metadata embedded inside quote legs (input/output)."""

    chain_id: int = Field(alias="chainId", description="Chain id of the token.")
    address: str = Field(description="Token address.")
    name: Optional[str] = Field(default=None, description="Full token name, if known.")
    symbol: Optional[str] = Field(default=None, description="Ticker symbol, if known.")
    decimals: Optional[int] = Field(default=None, description="Token decimals, if known.")
    logo_uri: Optional[str] = Field(
        default=None, alias="logoURI", description="URL of the token logo, if known."
    )


class QuoteInput(_Model):
    """The input leg of a quote: the token and amount the user supplies."""

    token: TokenMeta = Field(description="The input token.")
    amount: str = Field(description="Input amount in the token's smallest unit (as a string).")
    price_in_usd: Optional[float] = Field(
        default=None, alias="priceInUsd", description="Unit price of the input token in USD."
    )
    value_in_usd: Optional[float] = Field(
        default=None, alias="valueInUsd", description="Total USD value of the input amount."
    )


class RouteOutput(_Model):
    """The output leg of a route: how much the recipient receives."""

    token: TokenMeta = Field(description="The output token.")
    amount: str = Field(description="Quoted output amount in the token's smallest unit.")
    min_amount_out: Optional[str] = Field(
        default=None,
        alias="minAmountOut",
        description="Minimum guaranteed output after slippage.",
    )
    effective_amount: Optional[str] = Field(
        default=None,
        alias="effectiveAmount",
        description="Output amount net of fees the user effectively receives.",
    )
    price_in_usd: Optional[float] = Field(
        default=None, alias="priceInUsd", description="Unit price of the output token in USD."
    )
    value_in_usd: Optional[float] = Field(
        default=None, alias="valueInUsd", description="Total USD value of the output amount."
    )
    effective_received_in_usd: Optional[float] = Field(
        default=None,
        alias="effectiveReceivedInUsd",
        description="USD value the user effectively receives.",
    )


class Approval(_Model):
    """ERC-20 / Permit2 approval the user must grant before broadcasting the route.

    ``None`` on the route means no approval is needed (e.g. a native-token
    input). When present, approve ``amount`` of ``token_address`` to
    ``spender_address`` (commonly the Permit2 contract).
    """

    spender_address: str = Field(
        alias="spenderAddress", description="Address that must be approved to spend the token."
    )
    amount: str = Field(description="Amount to approve, in the token's smallest unit.")
    token_address: str = Field(alias="tokenAddress", description="Token to approve.")
    user_address: str = Field(alias="userAddress", description="Owner granting the approval.")


class TxData(_Model):
    """The unsigned transaction to broadcast on the origin chain."""

    type: Optional[str] = Field(default=None, description="Transaction family, e.g. 'evm'.")
    to: str = Field(description="Target contract address.")
    data: str = Field(description="Calldata to send.")
    value: Optional[str] = Field(
        default=None, description="Native value to send in wei (as a string)."
    )
    chain_id: Optional[int] = Field(
        default=None, alias="chainId", description="Chain id the transaction targets."
    )


class GasFee(_Model):
    """Estimated gas cost of broadcasting the route's transaction."""

    gas_token: Optional[TokenMeta] = Field(
        default=None, alias="gasToken", description="Token gas is paid in (the native coin)."
    )
    gas_limit: Optional[str] = Field(
        default=None, alias="gasLimit", description="Estimated gas limit."
    )
    gas_price: Optional[str] = Field(
        default=None, alias="gasPrice", description="Estimated gas price (wei)."
    )
    estimated_fee: Optional[str] = Field(
        default=None, alias="estimatedFee", description="Estimated total fee in wei."
    )
    fee_in_usd: Optional[float] = Field(
        default=None, alias="feeInUsd", description="Estimated total fee in USD."
    )


class AffiliateFee(_Model):
    """The affiliate/integrator fee taken on the route, if any."""

    token: Optional[TokenMeta] = Field(default=None, description="Token the fee is charged in.")
    fee_taker_address: Optional[str] = Field(
        default=None, alias="feeTakerAddress", description="Address that receives the fee."
    )
    amount: Optional[str] = Field(
        default=None, description="Fee amount in the token's smallest unit."
    )


class RouteDetails(_Model):
    """Metadata describing the bridge/DEX route taken."""

    name: Optional[str] = Field(default=None, description="Route or bridge name.")
    logo_uri: Optional[str] = Field(
        default=None, alias="logoURI", description="URL of the route logo."
    )
    route_fee: Optional[Dict[str, Any]] = Field(
        default=None, alias="routeFee", description="Route-level fee breakdown."
    )
    dex_details: Optional[Dict[str, Any]] = Field(
        default=None, alias="dexDetails", description="DEX-specific details for the swap leg."
    )


class Route(_Model):
    """A single route for a quote (the headline ``auto_route`` or a manual one).

    The ``auto_route`` is fully built: it carries :attr:`request_hash`,
    :attr:`tx_data`, and (when needed) :attr:`approval_data`/:attr:`sign_typed_data`,
    so it can be signed and broadcast directly. A manual route carries a
    :attr:`quote_id` but **no** ``tx_data`` — call
    :meth:`BungeeClient.build_tx` with the ``quote_id`` to obtain its
    transaction.
    """

    quote_id: Optional[str] = Field(
        default=None, alias="quoteId", description="Opaque id used to build a manual route's tx."
    )
    quote_expiry: Optional[int] = Field(
        default=None, alias="quoteExpiry", description="Unix timestamp when the quote expires."
    )
    request_hash: Optional[str] = Field(
        default=None,
        alias="requestHash",
        description="Hash identifying the request; pass to ``get_status``/``poll_status``.",
    )
    request_type: Optional[str] = Field(
        default=None,
        alias="requestType",
        description="Request type, e.g. 'SINGLE_OUTPUT_REQUEST'.",
    )
    output: Optional[RouteOutput] = Field(default=None, description="The route's output leg.")
    output_amount: Optional[str] = Field(
        default=None, alias="outputAmount", description="Convenience copy of the output amount."
    )
    approval_data: Optional[Approval] = Field(
        default=None,
        alias="approvalData",
        description="Approval the user must grant first, or ``None`` if not needed.",
    )
    sign_typed_data: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="signTypedData",
        description="EIP-712 typed data to sign (Permit2), or ``None``.",
    )
    tx_data: Optional[TxData] = Field(
        default=None,
        alias="txData",
        description="Unsigned transaction (present on the auto route; None on manual routes).",
    )
    gas_fee: Optional[GasFee] = Field(
        default=None, alias="gasFee", description="Estimated gas cost of the route."
    )
    affiliate_fee: Optional[AffiliateFee] = Field(
        default=None, alias="affiliateFee", description="Affiliate/integrator fee, if any."
    )
    slippage: Optional[float] = Field(default=None, description="Slippage applied (percent).")
    suggested_client_slippage: Optional[float] = Field(
        default=None,
        alias="suggestedClientSlippage",
        description="Slippage (percent) Bungee suggests the client use.",
    )
    estimated_time: Optional[int] = Field(
        default=None, alias="estimatedTime", description="Estimated time to completion (seconds)."
    )
    route_details: Optional[RouteDetails] = Field(
        default=None, alias="routeDetails", description="Bridge/DEX route metadata."
    )
    user_op: Optional[str] = Field(
        default=None, alias="userOp", description="User-operation flavour (e.g. 'tx')."
    )


class QuoteResponse(_Model):
    """Full response of ``GET /bungee/quote``.

    Carries the resolved :attr:`input` leg plus the headline :attr:`auto_route`
    (a single-signature route, fully built and ready to broadcast). When the
    quote was requested with ``enable_manual=True``, :attr:`manual_routes` lists
    alternative routes whose transactions must be built via
    :meth:`BungeeClient.build_tx`.

    Example::

        quote = client.get_quote(
            user_address="0xYou",
            origin_chain_id=ChainId.ETHEREUM,
            destination_chain_id=ChainId.OPTIMISM,
            input_token=NATIVE_TOKEN_ADDRESS,
            output_token="0x0b2c639c533813f4aa9d7837caf62653d097ff85",  # USDC on OP
            input_amount="10000000000000000",  # 0.01 ETH
        )
        route = quote.auto_route
        print(route.output.amount, route.tx_data.to, route.request_hash)
    """

    origin_chain_id: Optional[int] = Field(
        default=None, alias="originChainId", description="Source chain id of the quote."
    )
    destination_chain_id: Optional[int] = Field(
        default=None,
        alias="destinationChainId",
        description="Destination chain id of the quote.",
    )
    user_address: Optional[str] = Field(
        default=None, alias="userAddress", description="Address that will send the transaction."
    )
    receiver_address: Optional[str] = Field(
        default=None, alias="receiverAddress", description="Address that receives the output."
    )
    input: Optional[QuoteInput] = Field(default=None, description="The resolved input leg.")
    auto_route: Optional[Route] = Field(
        default=None,
        alias="autoRoute",
        description="The headline single-signature route, ready to broadcast.",
    )
    manual_routes: Optional[List[Route]] = Field(
        default=None,
        alias="manualRoutes",
        description="Alternative routes (only when the quote was requested with enable_manual).",
    )


# --- bungee/build-tx ---


class BuildTxResponse(_Model):
    """Response of ``GET /bungee/build-tx`` — the transaction for a manual route.

    Returns the unsigned :attr:`tx_data` for the ``quote_id`` of a manual route,
    plus any required :attr:`approval_data`/:attr:`sign_typed_data`.
    """

    tx_data: TxData = Field(
        alias="txData", description="Unsigned transaction to broadcast on the origin chain."
    )
    approval_data: Optional[Approval] = Field(
        default=None,
        alias="approvalData",
        description="Approval the user must grant first, or ``None``.",
    )
    sign_typed_data: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="signTypedData",
        description="EIP-712 typed data to sign (Permit2), or ``None``.",
    )
    user_op: Optional[str] = Field(
        default=None, alias="userOp", description="User-operation flavour (e.g. 'tx')."
    )


# --- bungee/status ---


class StatusOriginData(_Model):
    """The origin-chain side of a bridge status."""

    tx_hash: Optional[str] = Field(
        default=None, alias="txHash", description="Origin transaction hash."
    )
    status: Optional[str] = Field(default=None, description="Origin-side status string.")
    origin_chain_id: Optional[int] = Field(
        default=None, alias="originChainId", description="Origin chain id."
    )
    user_address: Optional[str] = Field(
        default=None, alias="userAddress", description="Address that initiated the transfer."
    )
    timestamp: Optional[int] = Field(
        default=None, description="Origin-side timestamp (unix), if known."
    )


class StatusDestinationData(_Model):
    """The destination-chain side of a bridge status."""

    tx_hash: Optional[str] = Field(
        default=None, alias="txHash", description="Destination transaction hash, once filled."
    )
    status: Optional[str] = Field(default=None, description="Destination-side status string.")
    destination_chain_id: Optional[int] = Field(
        default=None, alias="destinationChainId", description="Destination chain id."
    )
    receiver_address: Optional[str] = Field(
        default=None, alias="receiverAddress", description="Address that received the output."
    )
    timestamp: Optional[int] = Field(
        default=None, description="Destination-side timestamp (unix), if known."
    )


class BridgeStatus(_Model):
    """One status entry from ``GET /bungee/status``.

    Terminality and success are judged from the integer
    :attr:`bungee_status_code` (a :class:`bungee.constants.BungeeStatusCode`),
    **not** from the ``destination_data`` / ``origin_data`` status strings: those
    strings only ever report ``PENDING`` or ``COMPLETED`` and never surface a
    refund, expiry, or cancellation. The code runs
    ``PENDING -> ASSIGNED -> EXTRACTED -> FULFILLED -> SETTLED`` for a
    successful transfer, or ends in ``EXPIRED`` / ``CANCELLED`` /
    ``REFUND_PENDING`` / ``REFUNDED`` otherwise.

    Use :meth:`is_terminal` to tell whether the transfer has finished (in either
    direction) and :meth:`is_success` to tell whether it finished successfully.
    :meth:`overall_status` still returns the destination-side status string for
    display.
    """

    hash: Optional[str] = Field(default=None, description="The request hash being tracked.")
    origin_data: Optional[StatusOriginData] = Field(
        default=None, alias="originData", description="Origin-chain status detail."
    )
    destination_data: Optional[StatusDestinationData] = Field(
        default=None, alias="destinationData", description="Destination-chain status detail."
    )
    route_details: Optional[RouteDetails] = Field(
        default=None, alias="routeDetails", description="Route metadata, once known."
    )
    bungee_status_code: Optional[int] = Field(
        default=None,
        alias="bungeeStatusCode",
        description="Authoritative integer status (see bungee.constants.BungeeStatusCode): "
        "0 PENDING, 1 ASSIGNED, 2 EXTRACTED, 3 FULFILLED, 4 SETTLED, 5 EXPIRED, "
        "6 CANCELLED, 7 REFUND_PENDING, 8 REFUNDED.",
    )
    refund: Optional[Dict[str, Any]] = Field(
        default=None, description="Refund details, present if the transfer was refunded."
    )

    def is_terminal(self) -> bool:
        """Return ``True`` once the transfer has finished (succeeded, refunded, or expired).

        Driven by :attr:`bungee_status_code`. A populated :attr:`refund` object
        also counts as terminal, in case a refund is reported before the code
        advances.
        """
        return is_terminal_status_code(self.bungee_status_code) or self.refund is not None

    def is_success(self) -> bool:
        """Return ``True`` if the transfer finished successfully (fulfilled/settled)."""
        return is_success_status_code(self.bungee_status_code)

    def overall_status(self) -> Optional[str]:
        """Return the destination-side status string (for display, not terminality)."""
        if self.destination_data is not None:
            return self.destination_data.status
        return None
