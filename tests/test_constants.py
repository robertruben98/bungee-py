"""Tests for module constants and the ChainId enum."""

from bungee.constants import (
    DEFAULT_BASE_URL,
    NATIVE_TOKEN_ADDRESS,
    BungeeStatusCode,
    ChainId,
    is_success_status_code,
    is_terminal_status_code,
)


def test_default_base_url_targets_current_bungee_api() -> None:
    assert DEFAULT_BASE_URL == "https://public-backend.bungee.exchange/api/v1"


def test_native_token_sentinel() -> None:
    assert NATIVE_TOKEN_ADDRESS == "0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"


def test_chain_id_values_are_native_ids() -> None:
    assert ChainId.ETHEREUM.value == 1
    assert ChainId.OPTIMISM.value == 10
    assert ChainId.BASE.value == 8453
    assert ChainId.ARBITRUM.value == 42161


def test_chain_id_is_int_for_query_params() -> None:
    # int() must unwrap the enum to its numeric value (3.9/3.10 str() quirk).
    assert str(int(ChainId.BASE)) == "8453"


def test_status_code_enum_mapping() -> None:
    # Mapping verified against the Bungee status-codes docs.
    assert BungeeStatusCode.PENDING.value == 0
    assert BungeeStatusCode.ASSIGNED.value == 1
    assert BungeeStatusCode.EXTRACTED.value == 2
    assert BungeeStatusCode.FULFILLED.value == 3
    assert BungeeStatusCode.SETTLED.value == 4
    assert BungeeStatusCode.EXPIRED.value == 5
    assert BungeeStatusCode.CANCELLED.value == 6
    assert BungeeStatusCode.REFUND_PENDING.value == 7
    assert BungeeStatusCode.REFUNDED.value == 8


def test_is_terminal_status_code() -> None:
    # In-flight codes (0-2) are NOT terminal, or polling would stop early.
    for code in (0, 1, 2):
        assert not is_terminal_status_code(code)
    # Fulfilled/settled and every failure/refund code ARE terminal.
    for code in (3, 4, 5, 6, 7, 8):
        assert is_terminal_status_code(code)
    assert not is_terminal_status_code(None)


def test_is_success_status_code() -> None:
    # Only FULFILLED/SETTLED count as success; refund/expiry/cancel do not.
    assert is_success_status_code(3)
    assert is_success_status_code(4)
    for code in (0, 1, 2, 5, 6, 7, 8):
        assert not is_success_status_code(code)
    assert not is_success_status_code(None)
