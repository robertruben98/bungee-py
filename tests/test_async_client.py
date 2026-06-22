"""Tests for the asynchronous AsyncBungeeClient using respx (no real network)."""

import httpx
import pytest
import respx

from bungee import AsyncBungeeClient, BungeeAPIError
from bungee.constants import NATIVE_TOKEN_ADDRESS, ChainId
from tests.conftest import (
    BASE,
    BUILD_TX_RESULT,
    CHAINS_RESULT,
    QUOTE_RESULT,
    TOKENS_RESULT,
    envelope,
    status_result,
)


@respx.mock
async def test_get_tokens() -> None:
    route = respx.get(f"{BASE}/tokens/list").mock(
        return_value=httpx.Response(200, json=envelope(TOKENS_RESULT))
    )
    async with AsyncBungeeClient() as client:
        resp = await client.get_tokens(chain_id=ChainId.ETHEREUM)
    assert route.calls.last.request.url.params["chainId"] == "1"
    assert resp.for_chain(1)[0].symbol == "ETH"


@respx.mock
async def test_get_supported_chains() -> None:
    respx.get(f"{BASE}/supported-chains").mock(
        return_value=httpx.Response(200, json=envelope(CHAINS_RESULT))
    )
    async with AsyncBungeeClient() as client:
        chains = await client.get_supported_chains()
    assert {c.name for c in chains} == {"Ethereum", "Optimism"}


@respx.mock
async def test_get_quote() -> None:
    respx.get(f"{BASE}/bungee/quote").mock(
        return_value=httpx.Response(200, json=envelope(QUOTE_RESULT))
    )
    async with AsyncBungeeClient() as client:
        quote = await client.get_quote(
            user_address="0xdead",
            origin_chain_id=ChainId.ETHEREUM,
            destination_chain_id=ChainId.OPTIMISM,
            input_token=NATIVE_TOKEN_ADDRESS,
            output_token="0x0b",
            input_amount="10000000000000000",
        )
    assert quote.auto_route is not None
    assert quote.auto_route.output is not None
    assert quote.auto_route.output.amount == "17579590"


@respx.mock
async def test_build_tx() -> None:
    respx.get(f"{BASE}/bungee/build-tx").mock(
        return_value=httpx.Response(200, json=envelope(BUILD_TX_RESULT))
    )
    async with AsyncBungeeClient() as client:
        resp = await client.build_tx("b2f044c1c406d497")
    assert resp.tx_data.to == "0x5e0f8e7337c8955d2124b8e85ca74af884b3e124"


@respx.mock
async def test_get_status() -> None:
    respx.get(f"{BASE}/bungee/status").mock(
        return_value=httpx.Response(200, json=envelope(status_result("COMPLETED", "COMPLETED")))
    )
    async with AsyncBungeeClient() as client:
        statuses = await client.get_status("0xabc")
    assert statuses[0].overall_status() == "COMPLETED"


@respx.mock
async def test_rate_limit_raises_api_error() -> None:
    respx.get(f"{BASE}/supported-chains").mock(
        return_value=httpx.Response(429, text="error code: 1015")
    )
    async with AsyncBungeeClient() as client:
        with pytest.raises(BungeeAPIError) as exc:
            await client.get_supported_chains()
    assert exc.value.status_code == 429


@respx.mock
async def test_poll_status_returns_on_terminal() -> None:
    respx.get(f"{BASE}/bungee/status").mock(
        side_effect=[
            httpx.Response(
                200, json=envelope(status_result("PENDING", "PENDING", bungee_status_code=2))
            ),
            httpx.Response(
                200, json=envelope(status_result("COMPLETED", "COMPLETED", bungee_status_code=4))
            ),
        ]
    )
    async with AsyncBungeeClient() as client:
        final = await client.poll_status("0xabc", interval=0, timeout=5)
    assert final.is_terminal()
    assert final.is_success()


@respx.mock
async def test_poll_status_returns_on_refund_terminal() -> None:
    # REFUNDED while the destination string stays PENDING must be terminal.
    respx.get(f"{BASE}/bungee/status").mock(
        return_value=httpx.Response(
            200, json=envelope(status_result("PENDING", "PENDING", bungee_status_code=8))
        )
    )
    async with AsyncBungeeClient() as client:
        final = await client.poll_status("0xabc", interval=0, timeout=5)
    assert final.is_terminal()
    assert not final.is_success()


@respx.mock
async def test_poll_status_times_out() -> None:
    respx.get(f"{BASE}/bungee/status").mock(
        return_value=httpx.Response(200, json=envelope(status_result("PENDING", "PENDING")))
    )
    async with AsyncBungeeClient() as client:
        with pytest.raises(TimeoutError):
            await client.poll_status("0xabc", interval=0, timeout=0)


@respx.mock
async def test_injected_client_not_closed() -> None:
    external = httpx.AsyncClient()
    client = AsyncBungeeClient(client=external)
    await client.aclose()
    assert not external.is_closed
    await external.aclose()
