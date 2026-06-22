"""Quote a cross-chain swap with the synchronous Bungee client.

Run with::

    python examples/quickstart.py

The Bungee API is keyless, so this works out of the box. No transaction is
broadcast — it only requests a quote and prints the resulting route.
"""

from bungee import BungeeClient
from bungee.constants import NATIVE_TOKEN_ADDRESS, ChainId

# A burn address used only to request a quote.
USER = "0x000000000000000000000000000000000000dEaD"
USDC_OPTIMISM = "0x0b2c639c533813f4aa9d7837caf62653d097ff85"


def main() -> None:
    with BungeeClient() as client:
        chains = client.get_supported_chains()
        print(f"Bungee supports {len(chains)} chains")

        quote = client.get_quote(
            user_address=USER,
            origin_chain_id=ChainId.ETHEREUM,
            destination_chain_id=ChainId.OPTIMISM,
            input_token=NATIVE_TOKEN_ADDRESS,  # native ETH
            output_token=USDC_OPTIMISM,
            input_amount="10000000000000000",  # 0.01 ETH (wei)
        )

        route = quote.auto_route
        assert route is not None and route.output is not None and route.tx_data is not None
        print("Bridging 0.01 ETH (Ethereum) -> USDC (Optimism)")
        print(f"  expected out : {route.output.amount} (smallest unit)")
        print(f"  est. time    : {route.estimated_time}s")
        print(f"  tx target    : {route.tx_data.to}")
        print(f"  request hash : {route.request_hash}")
        # Sign & broadcast route.tx_data, then poll:
        #   final = client.poll_status(route.request_hash)
        #   print(final.is_success(), final.bungee_status_code)


if __name__ == "__main__":
    main()
