
import os
import asyncio

from dotenv import load_dotenv
from cursor_sdk import LocalAgentOptions
from cursor_sdk.asyncio import AsyncClient

load_dotenv()

async def main():

    api_key = os.environ["CURSOR_API_KEY"]

    # Launch bridge (no API key argument here)
    async with await AsyncClient.launch_bridge(
        workspace=os.getcwd()
    ) as client:

        # Create agent and pass API key here
        async with await client.agents.create(
            model="gpt-6.3-astra",
            api_key=api_key,
            local=LocalAgentOptions(
                cwd=os.getcwd()
            )
        ) as agent:

            # Send prompt
            run = await agent.send(
                "Capital of China"
            )

            # Wait for completion
            result = await run.wait()

            print("\nModel response:")
            print(await run.text())


if __name__ == "__main__":
    asyncio.run(main())
