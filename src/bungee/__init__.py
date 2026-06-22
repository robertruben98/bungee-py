"""Typed Python client for the current Bungee API (cross-chain bridge + swap)."""

from bungee import constants
from bungee._errors import BungeeAPIError, BungeeError
from bungee.client import AsyncBungeeClient, BungeeClient
from bungee.models import (
    AffiliateFee,
    Approval,
    BridgeStatus,
    BuildTxResponse,
    ChainCurrency,
    GasFee,
    QuoteInput,
    QuoteResponse,
    Route,
    RouteDetails,
    RouteOutput,
    StatusDestinationData,
    StatusOriginData,
    SupportedChain,
    Token,
    TokenListResponse,
    TokenMeta,
    TxData,
)

__all__ = [
    "AffiliateFee",
    "Approval",
    "AsyncBungeeClient",
    "BridgeStatus",
    "BuildTxResponse",
    "BungeeAPIError",
    "BungeeClient",
    "BungeeError",
    "ChainCurrency",
    "GasFee",
    "QuoteInput",
    "QuoteResponse",
    "Route",
    "RouteDetails",
    "RouteOutput",
    "StatusDestinationData",
    "StatusOriginData",
    "SupportedChain",
    "Token",
    "TokenListResponse",
    "TokenMeta",
    "TxData",
    "constants",
]

__version__ = "0.1.0"
