"""Shared test fixtures: the API base URL and realistic mock payloads.

The payloads below are trimmed copies of real responses captured live from the
Bungee API, so the models are exercised against shapes the server actually
returns.
"""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

BASE = "https://public-backend.bungee.exchange/api/v1"


def envelope(result: Any) -> Dict[str, Any]:
    """Wrap ``result`` in Bungee's standard success envelope."""
    return {"success": True, "statusCode": 200, "result": result, "message": None}


TOKENS_RESULT: Dict[str, Any] = {
    "1": [
        {
            "chainId": 1,
            "address": "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
            "name": "Ether",
            "symbol": "ETH",
            "decimals": 18,
            "logoURI": "https://media.socket.tech/networks/ethereum.svg",
            "isShortListed": True,
            "isVerified": True,
            "tags": [],
        },
        {
            "chainId": 1,
            "address": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
            "name": "USDC",
            "symbol": "USDC",
            "decimals": 6,
            "isVerified": True,
            "tags": [],
        },
    ]
}

CHAINS_RESULT = [
    {
        "chainId": 1,
        "name": "Ethereum",
        "icon": "https://media.socket.tech/networks/ethereum.svg",
        "currency": {
            "address": "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
            "name": "Ether",
            "symbol": "ETH",
            "decimals": 18,
            "minNativeCurrencyForGas": "15000000000000000",
        },
        "explorers": ["https://etherscan.io"],
        "sendingEnabled": True,
        "receivingEnabled": True,
        "isAutoEnabled": True,
        "isManualEnabled": True,
        "isDepositEnabled": True,
        "dexes": ["zeroxv2", "oneinch"],
        "bridges": ["across", "cctp", "stargate-v2"],
    },
    {
        "chainId": 10,
        "name": "Optimism",
        "icon": "https://media.socket.tech/networks/optimism.svg",
        "currency": {
            "address": "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
            "name": "Ether",
            "symbol": "ETH",
            "decimals": 18,
        },
        "explorers": ["https://optimistic.etherscan.io"],
        "sendingEnabled": True,
        "receivingEnabled": True,
        "dexes": [],
        "bridges": ["across", "cctp"],
    },
]

QUOTE_RESULT: Dict[str, Any] = {
    "originChainId": 1,
    "destinationChainId": 10,
    "userAddress": "0x000000000000000000000000000000000000dead",
    "receiverAddress": "0x000000000000000000000000000000000000dead",
    "input": {
        "token": {
            "chainId": 1,
            "address": "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
            "name": "Ether",
            "symbol": "ETH",
            "decimals": 18,
        },
        "amount": "10000000000000000",
        "priceInUsd": 1760.47,
        "valueInUsd": 17.6047,
    },
    "autoRoute": {
        "userOp": "tx",
        "requestHash": "0xdd814748249756d6f523a8dadbb14a9d7cf7e615d5491586b4e56c8b93963aca",
        "output": {
            "token": {
                "chainId": 10,
                "address": "0x0b2c639c533813f4aa9d7837caf62653d097ff85",
                "name": "USDC",
                "symbol": "USDC",
                "decimals": 6,
            },
            "priceInUsd": 1,
            "valueInUsd": 17.57959,
            "minAmountOut": "17366209",
            "amount": "17579590",
            "effectiveAmount": "17418465",
            "effectiveReceivedInUsd": 17.57959,
        },
        "requestType": "SINGLE_OUTPUT_REQUEST",
        "approvalData": None,
        "affiliateFee": {
            "token": {"chainId": 1, "address": "0xa0", "symbol": "USDC", "decimals": 6},
            "feeTakerAddress": "0xe3D091bcb9406Ddb9a121e37f4eb1345336AFBBf",
            "amount": "35145",
        },
        "signTypedData": None,
        "gasFee": {
            "gasToken": {"chainId": 1, "address": "0xee", "symbol": "ETH", "decimals": 18},
            "gasLimit": "500000",
            "gasPrice": "139276977",
            "estimatedFee": "69638488500000",
            "feeInUsd": 0.1225964698,
        },
        "slippage": 0.3,
        "suggestedClientSlippage": 0.3,
        "txData": {
            "type": "evm",
            "to": "0x5e0f8e7337c8955d2124b8e85ca74af884b3e124",
            "data": "0x4cdfec6e",
            "value": "10000000000000000",
            "chainId": 1,
        },
        "estimatedTime": 10,
        "routeDetails": {
            "name": "Bungee Auto",
            "logoURI": "https://media.socket.tech/bungee.svg",
            "routeFee": {},
            "dexDetails": {},
        },
        "refuel": None,
        "quoteId": "auto-quote-1",
        "quoteExpiry": 1782128663,
        "outputAmount": "17579590",
        "routeTags": None,
    },
}

MANUAL_ROUTE: Dict[str, Any] = {
    "quoteId": "b2f044c1c406d497",
    "quoteExpiry": 1782128700,
    "output": {
        "token": {"chainId": 10, "address": "0x0b", "symbol": "USDC", "decimals": 6},
        "amount": "17400000",
        "minAmountOut": "17200000",
        "effectiveAmount": "17300000",
    },
    "affiliateFee": None,
    "approvalData": None,
    "gasFee": {"gasLimit": "400000"},
    "slippage": 0.3,
    "estimatedTime": 60,
    "routeDetails": {"name": "across", "logoURI": "https://x/across.svg"},
    "refuel": None,
}

BUILD_TX_RESULT: Dict[str, Any] = {
    "approvalData": {
        "spenderAddress": "0x000000000022D473030F116dDEE9F6B43aC78BA3",
        "amount": "20000000",
        "tokenAddress": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
        "userAddress": "0x000000000000000000000000000000000000dead",
    },
    "txData": {
        "type": "evm",
        "to": "0x5e0f8e7337c8955d2124b8e85ca74af884b3e124",
        "data": "0x000001be",
        "value": "0",
        "chainId": 1,
    },
    "userOp": "tx",
}


def status_result(
    origin: str,
    destination: str,
    *,
    bungee_status_code: int = 0,
    refund: Any = None,
) -> List[Dict[str, Any]]:
    """Build a one-entry ``/bungee/status`` result.

    ``bungee_status_code`` is the authoritative terminality signal (the
    destination status string only ever reports PENDING/COMPLETED, so it is set
    independently here to mirror the real API).
    """
    return [
        {
            "hash": "0xdd814748249756d6f523a8dadbb14a9d7cf7e615d5491586b4e56c8b93963aca",
            "originData": {
                "txHash": "0xdd814748249756d6f523a8dadbb14a9d7cf7e615d5491586b4e56c8b93963aca",
                "input": None,
                "status": origin,
                "originChainId": 1,
                "userAddress": None,
                "timestamp": None,
            },
            "destinationData": {
                "output": None,
                "status": destination,
                "destinationChainId": 10,
                "receiverAddress": None,
                "txHash": None,
                "timestamp": None,
            },
            "routeDetails": None,
            "bungeeStatusCode": bungee_status_code,
            "refund": refund,
        }
    ]


@pytest.fixture
def base() -> str:
    return BASE
