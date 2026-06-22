"""Quote a cross-chain swap with the asynchronous Bungee client.

Run with::

    python examples/async_quickstart.py
"""

import asyncio

from bungee import AsyncBungeeClient
from bungee.constants import NATIVE_TOKEN_ADDRESS, ChainId

USER = "0x000000000000000000000000000000000000dEaD"
USDC_OPTIMISM = "0x0b2c639c533813f4aa9d7837caf62653d097ff85"


async def main() -> None:
    async with AsyncBungeeClient() as client:
        quote = await client.get_quote(
            user_address=USER,
            origin_chain_id=ChainId.ETHEREUM,
            destination_chain_id=ChainId.OPTIMISM,
            input_token=NATIVE_TOKEN_ADDRESS,
            output_token=USDC_OPTIMISM,
            input_amount="10000000000000000",  # 0.01 ETH (wei)
        )

        route = quote.auto_route
        assert route is not None and route.output is not None
        print(f"Expected USDC out: {route.output.amount} (smallest unit)")
        print(f"Request hash: {route.request_hash}")


if __name__ == "__main__":
    asyncio.run(main())
