"""Tests for module constants and the ChainId enum."""

from bungee.constants import (
    DEFAULT_BASE_URL,
    NATIVE_TOKEN_ADDRESS,
    TERMINAL_STATUSES,
    ChainId,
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


def test_terminal_statuses() -> None:
    assert "COMPLETED" in TERMINAL_STATUSES
    assert "REFUNDED" in TERMINAL_STATUSES
    assert "FAILED" in TERMINAL_STATUSES
    # In-flight states must NOT be terminal, or polling would stop early.
    assert "PENDING" not in TERMINAL_STATUSES
    assert "IN_PROGRESS" not in TERMINAL_STATUSES
