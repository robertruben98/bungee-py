"""Constants for the Bungee API: base URL, chain ids, sentinels, statuses."""

from __future__ import annotations

from enum import IntEnum
from typing import FrozenSet

#: Default Bungee API base URL. Override via ``BungeeClient(base_url=...)``.
DEFAULT_BASE_URL = "https://public-backend.bungee.exchange/api/v1"

#: Sentinel address Bungee uses for a chain's native gas token (e.g. ETH, BNB).
#: Pass this as ``input_token``/``output_token`` to bridge or swap the native
#: coin rather than an ERC-20.
NATIVE_TOKEN_ADDRESS = "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"


class ChainId(IntEnum):
    """Native chain ids for the major chains Bungee supports.

    Bungee identifies chains by their canonical (native) chain id, so these are
    the same ids you would use with any EVM tooling. Plain ``int`` values are
    accepted everywhere the client takes a chain id; this enum is just a typed
    convenience for the most common chains. Bungee supports many more (~36 at
    the time of writing) — call :meth:`BungeeClient.get_supported_chains` for
    the authoritative, live list.
    """

    ETHEREUM = 1
    OPTIMISM = 10
    BNB = 56
    GNOSIS = 100
    UNICHAIN = 130
    POLYGON = 137
    SONIC = 146
    ZKSYNC_ERA = 324
    WORLD_CHAIN = 480
    HYPEREVM = 999
    SEI = 1329
    SONEIUM = 1868
    MANTLE = 5000
    BASE = 8453
    MODE = 34443
    ARBITRUM = 42161
    AVALANCHE = 43114
    INK = 57073
    LINEA = 59144
    BERACHAIN = 80094
    BLAST = 81457
    SOLANA = 89999
    SCROLL = 534352


#: Bridge/swap statuses that ``poll_status`` treats as final by default.
#: ``COMPLETED`` is the success terminal; ``REFUNDED`` and ``FAILED`` are
#: unsuccessful terminals. Intermediate states such as ``PENDING`` and
#: ``IN_PROGRESS`` are deliberately excluded so polling keeps going.
TERMINAL_STATUSES: FrozenSet[str] = frozenset(
    {
        "COMPLETED",
        "REFUNDED",
        "FAILED",
    }
)
