"""Tests for the transport helpers: param building and envelope parsing."""

import httpx
import pytest

from bungee._errors import BungeeAPIError
from bungee._transport import build_quote_params, normalize_base_url, parse_envelope
from bungee.constants import ChainId


def test_normalize_base_url_strips_trailing_slash() -> None:
    assert normalize_base_url("https://x/api/v1/") == "https://x/api/v1"
    assert normalize_base_url("https://x/api/v1") == "https://x/api/v1"


def test_build_quote_params_defaults_receiver_to_user() -> None:
    params = build_quote_params(
        user_address="0xUSER",
        origin_chain_id=1,
        destination_chain_id=10,
        input_token="0xee",
        output_token="0x0b",
        input_amount="100",
    )
    assert params["userAddress"] == "0xUSER"
    assert params["receiverAddress"] == "0xUSER"
    assert params["originChainId"] == "1"
    assert params["destinationChainId"] == "10"
    assert "enableManual" not in params
    assert "slippage" not in params


def test_build_quote_params_unwraps_intenum() -> None:
    # IntEnum must serialize to the number, not "ChainId.BASE".
    params = build_quote_params(
        user_address="0xUSER",
        origin_chain_id=ChainId.BASE,
        destination_chain_id=ChainId.ARBITRUM,
        input_token="0xee",
        output_token="0x0b",
        input_amount="100",
    )
    assert params["originChainId"] == "8453"
    assert params["destinationChainId"] == "42161"


def test_build_quote_params_optionals() -> None:
    params = build_quote_params(
        user_address="0xUSER",
        origin_chain_id=1,
        destination_chain_id=10,
        input_token="0xee",
        output_token="0x0b",
        input_amount="100",
        receiver_address="0xRECV",
        enable_manual=True,
        slippage=0.5,
        extra={"foo": "bar"},
    )
    assert params["receiverAddress"] == "0xRECV"
    assert params["enableManual"] == "true"
    assert params["slippage"] == "0.5"
    assert params["foo"] == "bar"


def test_parse_envelope_unwraps_result() -> None:
    resp = httpx.Response(
        200, json={"success": True, "statusCode": 200, "result": {"k": "v"}, "message": None}
    )
    assert parse_envelope(resp) == {"k": "v"}


def test_parse_envelope_returns_list_result() -> None:
    resp = httpx.Response(200, json={"success": True, "statusCode": 200, "result": [1, 2, 3]})
    assert parse_envelope(resp) == [1, 2, 3]


def test_parse_envelope_raises_on_http_error() -> None:
    resp = httpx.Response(
        404,
        json={"message": "Cannot GET /api/v1/nope", "error": "Not Found", "statusCode": 404},
    )
    with pytest.raises(BungeeAPIError) as exc:
        parse_envelope(resp)
    assert exc.value.status_code == 404
    assert exc.value.error == "Not Found"
    assert "Cannot GET" in exc.value.message


def test_parse_envelope_raises_on_success_false() -> None:
    resp = httpx.Response(
        200, json={"success": False, "statusCode": 200, "result": None, "message": "no route"}
    )
    with pytest.raises(BungeeAPIError) as exc:
        parse_envelope(resp)
    assert exc.value.message == "no route"
    assert exc.value.status_code == 200


def test_parse_envelope_handles_rate_limit_text() -> None:
    # The edge returns plain text (not JSON) with HTTP 429 when rate limited.
    resp = httpx.Response(429, text="error code: 1015")
    with pytest.raises(BungeeAPIError) as exc:
        parse_envelope(resp)
    assert exc.value.status_code == 429
    assert "1015" in exc.value.message


def test_parse_envelope_raises_on_non_object_json() -> None:
    resp = httpx.Response(200, json=[1, 2, 3])
    with pytest.raises(BungeeAPIError):
        parse_envelope(resp)
