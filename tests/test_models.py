"""Tests for the pydantic models, exercised against realistic payloads."""

from bungee.models import (
    BridgeStatus,
    BuildTxResponse,
    QuoteResponse,
    SupportedChain,
    TokenListResponse,
)
from tests.conftest import (
    BUILD_TX_RESULT,
    CHAINS_RESULT,
    MANUAL_ROUTE,
    QUOTE_RESULT,
    TOKENS_RESULT,
    status_result,
)


def test_token_list_response_for_chain() -> None:
    resp = TokenListResponse(tokens=TOKENS_RESULT)
    eth_tokens = resp.for_chain(1)
    assert len(eth_tokens) == 2
    assert eth_tokens[0].symbol == "ETH"
    assert eth_tokens[1].symbol == "USDC"
    # accepts int and returns [] for unknown chains
    assert resp.for_chain(999) == []


def test_supported_chain_parses_currency_and_aliases() -> None:
    chain = SupportedChain.model_validate(CHAINS_RESULT[0])
    assert chain.chain_id == 1
    assert chain.name == "Ethereum"
    assert chain.currency.symbol == "ETH"
    assert chain.currency.min_native_currency_for_gas == "15000000000000000"
    assert chain.is_auto_enabled is True
    assert "across" in chain.bridges


def test_quote_response_auto_route() -> None:
    quote = QuoteResponse.model_validate(QUOTE_RESULT)
    assert quote.origin_chain_id == 1
    assert quote.destination_chain_id == 10
    route = quote.auto_route
    assert route is not None
    assert route.request_hash and route.request_hash.startswith("0xdd81")
    assert route.request_type == "SINGLE_OUTPUT_REQUEST"
    assert route.output is not None
    assert route.output.amount == "17579590"
    assert route.output.min_amount_out == "17366209"
    assert route.tx_data is not None
    assert route.tx_data.to == "0x5e0f8e7337c8955d2124b8e85ca74af884b3e124"
    assert route.tx_data.value == "10000000000000000"
    assert route.gas_fee is not None
    assert route.gas_fee.fee_in_usd == 0.1225964698
    assert route.estimated_time == 10
    assert quote.manual_routes is None


def test_quote_response_with_manual_routes() -> None:
    payload = dict(QUOTE_RESULT)
    payload["manualRoutes"] = [MANUAL_ROUTE]
    quote = QuoteResponse.model_validate(payload)
    assert quote.manual_routes is not None
    manual = quote.manual_routes[0]
    assert manual.quote_id == "b2f044c1c406d497"
    # manual routes carry a quote_id but no tx_data (must be built separately)
    assert manual.tx_data is None
    assert manual.estimated_time == 60


def test_quote_response_with_approval_data() -> None:
    payload = dict(QUOTE_RESULT)
    auto = dict(QUOTE_RESULT["autoRoute"])
    auto["approvalData"] = {
        "spenderAddress": "0x000000000022D473030F116dDEE9F6B43aC78BA3",
        "amount": "20000000",
        "tokenAddress": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
        "userAddress": "0xdead",
    }
    payload["autoRoute"] = auto
    quote = QuoteResponse.model_validate(payload)
    assert quote.auto_route is not None
    approval = quote.auto_route.approval_data
    assert approval is not None
    assert approval.spender_address == "0x000000000022D473030F116dDEE9F6B43aC78BA3"
    assert approval.token_address == "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"


def test_build_tx_response() -> None:
    resp = BuildTxResponse.model_validate(BUILD_TX_RESULT)
    assert resp.tx_data.to == "0x5e0f8e7337c8955d2124b8e85ca74af884b3e124"
    assert resp.tx_data.data == "0x000001be"
    assert resp.approval_data is not None
    assert resp.approval_data.amount == "20000000"


def test_bridge_status_overall_status() -> None:
    # SETTLED (4): the destination string reports COMPLETED.
    item = status_result("COMPLETED", "COMPLETED", bungee_status_code=4)[0]
    status = BridgeStatus.model_validate(item)
    assert status.overall_status() == "COMPLETED"
    assert status.origin_data is not None
    assert status.origin_data.status == "COMPLETED"
    assert status.destination_data is not None
    assert status.destination_data.destination_chain_id == 10


def test_bridge_status_success_terminal() -> None:
    # FULFILLED (3) and SETTLED (4) are successful terminals.
    for code in (3, 4):
        status = BridgeStatus.model_validate(
            status_result("COMPLETED", "COMPLETED", bungee_status_code=code)[0]
        )
        assert status.is_terminal()
        assert status.is_success()


def test_bridge_status_pending_not_terminal() -> None:
    # Codes 0-2 are in-flight even though the string says PENDING.
    for code in (0, 1, 2):
        status = BridgeStatus.model_validate(
            status_result("PENDING", "PENDING", bungee_status_code=code)[0]
        )
        assert status.overall_status() == "PENDING"
        assert not status.is_terminal()
        assert not status.is_success()


def test_bridge_status_refund_is_terminal_despite_pending_string() -> None:
    # REFUNDED (8) while destinationData.status is still "PENDING" must be
    # treated as terminal (this is the bug poll_status used to hang on).
    status = BridgeStatus.model_validate(
        status_result("PENDING", "PENDING", bungee_status_code=8)[0]
    )
    assert status.overall_status() == "PENDING"  # string never advances
    assert status.is_terminal()
    assert not status.is_success()


def test_bridge_status_expired_and_cancelled_are_terminal_failures() -> None:
    for code in (5, 6, 7):  # EXPIRED, CANCELLED, REFUND_PENDING
        status = BridgeStatus.model_validate(
            status_result("PENDING", "PENDING", bungee_status_code=code)[0]
        )
        assert status.is_terminal()
        assert not status.is_success()


def test_bridge_status_populated_refund_object_is_terminal() -> None:
    # A populated refund object is terminal even if the code lags behind.
    status = BridgeStatus.model_validate(
        status_result("PENDING", "PENDING", bungee_status_code=0, refund={"txHash": "0xabc"})[0]
    )
    assert status.is_terminal()
    assert not status.is_success()


def test_models_allow_unknown_fields() -> None:
    # extra="allow" keeps forward-compat: new server fields don't break parsing.
    chain = SupportedChain.model_validate({**CHAINS_RESULT[0], "brandNewField": 123})
    assert chain.chain_id == 1
