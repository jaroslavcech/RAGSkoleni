import asyncio

from agents import Agent, Runner, trace
from dotenv import load_dotenv
from pathlib import Path

ROOT = Path(__file__).resolve().parent

load_dotenv(ROOT / ".env")
agent = Agent(
    name="Bank Policy Assistant",
    instructions=(
        "Odpovídej pouze podle schválených interních dokumentů. "
        "Každé důležité tvrzení opatři citací."
    ),
)


async def main() -> None:
    with trace("Bank policy RAG workflow"):
        result = await Runner.run(
            agent,
            "Mohu poslat klientský výpis na soukromý e-mail?",
        )

        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())