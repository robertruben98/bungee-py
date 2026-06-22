"""Live integration tests against the real, keyless Bungee API.

Marked ``integration`` and deselected by default (see pyproject ``addopts``).
The Bungee API needs no API key, so these run as-is. They are rate-limited
(~100 requests/minute per IP), so keep the suite small. Run explicitly with::

    pytest -m integration
"""

import pytest

from bungee import BungeeClient
from bungee.constants import NATIVE_TOKEN_ADDRESS, ChainId

pytestmark = pytest.mark.integration

# A burn address used purely to request quotes; no transaction is broadcast.
DEAD = "0x000000000000000000000000000000000000dEaD"
# USDC on Optimism.
USDC_OP = "0x0b2c639c533813f4aa9d7837caf62653d097ff85"


def test_live_supported_chains() -> None:
    with BungeeClient() as client:
        chains = client.get_supported_chains()
    names = {c.name for c in chains}
    assert "Ethereum" in names
    assert len(chains) >= 10
    eth = next(c for c in chains if c.chain_id == 1)
    assert eth.currency.symbol == "ETH"


def test_live_tokens_for_ethereum() -> None:
    with BungeeClient() as client:
        tokens = client.get_tokens(chain_id=ChainId.ETHEREUM)
    eth_tokens = tokens.for_chain(ChainId.ETHEREUM)
    assert len(eth_tokens) > 0
    symbols = {t.symbol for t in eth_tokens}
    assert "ETH" in symbols or "USDC" in symbols


def test_live_quote_eth_to_usdc_optimism() -> None:
    with BungeeClient() as client:
        quote = client.get_quote(
            user_address=DEAD,
            origin_chain_id=ChainId.ETHEREUM,
            destination_chain_id=ChainId.OPTIMISM,
            input_token=NATIVE_TOKEN_ADDRESS,
            output_token=USDC_OP,
            input_amount="10000000000000000",  # 0.01 ETH
        )
    route = quote.auto_route
    assert route is not None
    # The auto route is fully built: it carries a tx and a request hash.
    assert route.tx_data is not None
    assert route.tx_data.to
    assert route.request_hash and route.request_hash.startswith("0x")
    assert route.output is not None
    assert int(route.output.amount) > 0
