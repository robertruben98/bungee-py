"""Tests for the synchronous BungeeClient using respx (no real network)."""

from typing import Iterator

import httpx
import pytest
import respx

from bungee import BungeeAPIError, BungeeClient
from bungee.constants import NATIVE_TOKEN_ADDRESS, ChainId
from tests.conftest import (
    BASE,
    BUILD_TX_RESULT,
    CHAINS_RESULT,
    MANUAL_ROUTE,
    QUOTE_RESULT,
    TOKENS_RESULT,
    envelope,
    status_result,
)


@pytest.fixture
def client() -> Iterator[BungeeClient]:
    c = BungeeClient()
    yield c
    c.close()


@respx.mock
def test_get_tokens_all_chains(client: BungeeClient) -> None:
    route = respx.get(f"{BASE}/tokens/list").mock(
        return_value=httpx.Response(200, json=envelope(TOKENS_RESULT))
    )
    resp = client.get_tokens()
    assert route.called
    assert "chainId" not in route.calls.last.request.url.params
    assert resp.for_chain(1)[0].symbol == "ETH"


@respx.mock
def test_get_tokens_passes_chain_id_enum(client: BungeeClient) -> None:
    route = respx.get(f"{BASE}/tokens/list").mock(
        return_value=httpx.Response(200, json=envelope(TOKENS_RESULT))
    )
    client.get_tokens(chain_id=ChainId.ETHEREUM)
    assert route.calls.last.request.url.params["chainId"] == "1"


@respx.mock
def test_get_supported_chains(client: BungeeClient) -> None:
    route = respx.get(f"{BASE}/supported-chains").mock(
        return_value=httpx.Response(200, json=envelope(CHAINS_RESULT))
    )
    chains = client.get_supported_chains()
    assert route.called
    names = {c.name for c in chains}
    assert names == {"Ethereum", "Optimism"}


@respx.mock
def test_get_quote_builds_query_and_parses(client: BungeeClient) -> None:
    route = respx.get(f"{BASE}/bungee/quote").mock(
        return_value=httpx.Response(200, json=envelope(QUOTE_RESULT))
    )
    quote = client.get_quote(
        user_address="0x000000000000000000000000000000000000dEaD",
        origin_chain_id=ChainId.ETHEREUM,
        destination_chain_id=ChainId.OPTIMISM,
        input_token=NATIVE_TOKEN_ADDRESS,
        output_token="0x0b2c639c533813f4aa9d7837caf62653d097ff85",
        input_amount="10000000000000000",
    )
    assert route.called
    params = route.calls.last.request.url.params
    assert params["originChainId"] == "1"
    assert params["destinationChainId"] == "10"
    assert params["inputToken"] == NATIVE_TOKEN_ADDRESS
    # receiver defaults to user
    assert params["receiverAddress"].lower().endswith("dead")
    assert quote.auto_route is not None
    assert quote.auto_route.tx_data is not None
    assert quote.auto_route.output is not None
    assert quote.auto_route.output.amount == "17579590"


@respx.mock
def test_get_quote_enable_manual_sets_param(client: BungeeClient) -> None:
    payload = dict(QUOTE_RESULT)
    payload["manualRoutes"] = [MANUAL_ROUTE]
    route = respx.get(f"{BASE}/bungee/quote").mock(
        return_value=httpx.Response(200, json=envelope(payload))
    )
    quote = client.get_quote(
        user_address="0xdead",
        origin_chain_id=1,
        destination_chain_id=10,
        input_token=NATIVE_TOKEN_ADDRESS,
        output_token="0x0b",
        input_amount="10000000000000000",
        enable_manual=True,
    )
    assert route.calls.last.request.url.params["enableManual"] == "true"
    assert quote.manual_routes is not None
    assert quote.manual_routes[0].quote_id == "b2f044c1c406d497"


@respx.mock
def test_build_tx(client: BungeeClient) -> None:
    route = respx.get(f"{BASE}/bungee/build-tx").mock(
        return_value=httpx.Response(200, json=envelope(BUILD_TX_RESULT))
    )
    resp = client.build_tx("b2f044c1c406d497")
    assert route.calls.last.request.url.params["quoteId"] == "b2f044c1c406d497"
    assert resp.tx_data.to == "0x5e0f8e7337c8955d2124b8e85ca74af884b3e124"
    assert resp.approval_data is not None


@respx.mock
def test_get_status(client: BungeeClient) -> None:
    route = respx.get(f"{BASE}/bungee/status").mock(
        return_value=httpx.Response(200, json=envelope(status_result("COMPLETED", "COMPLETED")))
    )
    statuses = client.get_status("0xabc")
    assert route.calls.last.request.url.params["requestHash"] == "0xabc"
    assert statuses[0].overall_status() == "COMPLETED"


@respx.mock
def test_http_404_raises_api_error(client: BungeeClient) -> None:
    respx.get(f"{BASE}/bungee/status").mock(
        return_value=httpx.Response(
            404,
            json={"message": "Cannot GET /api/v1/x", "error": "Not Found", "statusCode": 404},
        )
    )
    with pytest.raises(BungeeAPIError) as exc:
        client.get_status("0xbad")
    assert exc.value.status_code == 404
    assert exc.value.error == "Not Found"


@respx.mock
def test_success_false_raises_api_error(client: BungeeClient) -> None:
    respx.get(f"{BASE}/bungee/quote").mock(
        return_value=httpx.Response(
            200,
            json={"success": False, "statusCode": 200, "result": None, "message": "no route"},
        )
    )
    with pytest.raises(BungeeAPIError) as exc:
        client.get_quote(
            user_address="0xdead",
            origin_chain_id=1,
            destination_chain_id=10,
            input_token="0xee",
            output_token="0x0b",
            input_amount="1",
        )
    assert exc.value.message == "no route"


@respx.mock
def test_rate_limit_raises_api_error(client: BungeeClient) -> None:
    respx.get(f"{BASE}/supported-chains").mock(
        return_value=httpx.Response(429, text="error code: 1015")
    )
    with pytest.raises(BungeeAPIError) as exc:
        client.get_supported_chains()
    assert exc.value.status_code == 429
    assert "1015" in exc.value.message


@respx.mock
def test_custom_base_url_is_used() -> None:
    custom = "https://my-proxy.example/api/v1"
    respx.get(f"{custom}/supported-chains").mock(
        return_value=httpx.Response(200, json=envelope(CHAINS_RESULT))
    )
    with BungeeClient(base_url=custom + "/") as c:  # trailing slash tolerated
        c.get_supported_chains()
    assert respx.calls.last.request.url.host == "my-proxy.example"


@respx.mock
def test_injected_client_not_closed() -> None:
    external = httpx.Client()
    c = BungeeClient(client=external)
    c.close()
    assert not external.is_closed
    external.close()


@respx.mock
def test_poll_status_returns_on_terminal(client: BungeeClient) -> None:
    # In-flight (code 1) then SETTLED (code 4) -> success terminal.
    respx.get(f"{BASE}/bungee/status").mock(
        side_effect=[
            httpx.Response(
                200, json=envelope(status_result("PENDING", "PENDING", bungee_status_code=1))
            ),
            httpx.Response(
                200, json=envelope(status_result("COMPLETED", "COMPLETED", bungee_status_code=4))
            ),
        ]
    )
    final = client.poll_status("0xabc", interval=0, timeout=5)
    assert final.is_terminal()
    assert final.is_success()


@respx.mock
def test_poll_status_returns_on_refund_terminal(client: BungeeClient) -> None:
    # The regression: a REFUNDED transfer keeps destinationData.status="PENDING"
    # forever. poll_status must return it as terminal, not raise TimeoutError.
    respx.get(f"{BASE}/bungee/status").mock(
        side_effect=[
            httpx.Response(
                200, json=envelope(status_result("PENDING", "PENDING", bungee_status_code=2))
            ),
            httpx.Response(
                200, json=envelope(status_result("PENDING", "PENDING", bungee_status_code=8))
            ),
        ]
    )
    final = client.poll_status("0xabc", interval=0, timeout=5)
    assert final.is_terminal()
    assert not final.is_success()
    assert final.bungee_status_code == 8


@respx.mock
def test_poll_status_times_out(client: BungeeClient) -> None:
    respx.get(f"{BASE}/bungee/status").mock(
        return_value=httpx.Response(200, json=envelope(status_result("PENDING", "PENDING")))
    )
    with pytest.raises(TimeoutError):
        client.poll_status("0xabc", interval=0, timeout=0)
