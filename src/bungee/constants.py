"""Constants for the Bungee API: base URL, chain ids, sentinels, statuses."""

from __future__ import annotations

from enum import IntEnum
from typing import FrozenSet, Optional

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


class BungeeStatusCode(IntEnum):
    """The integer ``bungeeStatusCode`` returned in ``GET /bungee/status``.

    This integer — not the ``destinationData.status`` string — is the
    authoritative signal for a transfer's progress and outcome. The string
    statuses only ever report ``PENDING`` or ``COMPLETED`` and never surface a
    refund/expiry, so terminality and success are judged from this code.

    The lifecycle runs ``PENDING -> ASSIGNED -> EXTRACTED -> FULFILLED ->
    SETTLED`` for a successful transfer, or terminates in ``EXPIRED`` /
    ``CANCELLED`` / ``REFUND_PENDING`` / ``REFUNDED`` when it does not complete.
    """

    PENDING = 0
    ASSIGNED = 1
    EXTRACTED = 2
    FULFILLED = 3
    SETTLED = 4
    EXPIRED = 5
    CANCELLED = 6
    REFUND_PENDING = 7
    REFUNDED = 8


#: ``bungeeStatusCode`` values that ``poll_status`` treats as final. A transfer
#: is done once the destination is fulfilled/settled, or once it has expired,
#: been cancelled, or entered the refund flow. Codes 0-2 (``PENDING`` /
#: ``ASSIGNED`` / ``EXTRACTED``) are in-flight and keep polling going.
TERMINAL_STATUS_CODES: FrozenSet[int] = frozenset(
    {
        int(BungeeStatusCode.FULFILLED),
        int(BungeeStatusCode.SETTLED),
        int(BungeeStatusCode.EXPIRED),
        int(BungeeStatusCode.CANCELLED),
        int(BungeeStatusCode.REFUND_PENDING),
        int(BungeeStatusCode.REFUNDED),
    }
)

#: Terminal ``bungeeStatusCode`` values that represent a *successful* transfer
#: (the output was delivered on the destination chain).
SUCCESS_STATUS_CODES: FrozenSet[int] = frozenset(
    {
        int(BungeeStatusCode.FULFILLED),
        int(BungeeStatusCode.SETTLED),
    }
)


def is_terminal_status_code(code: Optional[int]) -> bool:
    """Return ``True`` if ``code`` is a final ``bungeeStatusCode`` (success or not)."""
    return code is not None and code in TERMINAL_STATUS_CODES


def is_success_status_code(code: Optional[int]) -> bool:
    """Return ``True`` if ``code`` is a *successful* terminal ``bungeeStatusCode``."""
    return code is not None and code in SUCCESS_STATUS_CODES
