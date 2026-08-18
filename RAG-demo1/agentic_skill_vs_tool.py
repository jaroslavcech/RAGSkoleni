"""Dva krátké běhy OpenAI Agents SDK: skill vs. function tool.

Instalace:
    pip install -U openai-agents python-dotenv

Soubor .env ve stejném adresáři:
    OPENAI_API_KEY=...
    OPENAI_MODEL=gpt-5.6
    PRODUCT_NAME=RAG školení
    PRODUCT_UNIT_PRICE_CZK=12500
    CURRENCY=CZK
"""

from __future__ import annotations

import asyncio
import base64
import io
import os
import zipfile
from pathlib import Path

from agents import (
    Agent,
    Runner,
    ShellTool,
    ShellToolInlineSkill,
    function_tool,
)
from dotenv import load_dotenv


ENV_PATH = Path(__file__).with_name(".env")
PROMPTS_PATH = Path(__file__).parent / "prompts" / "agentic_skill_vs_tool"
load_dotenv(ENV_PATH)


def load_prompt(relative_path: str) -> str:
    return (PROMPTS_PATH / relative_path).read_text(encoding="utf-8").strip()


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"V souboru {ENV_PATH.name} chybí {name}.")
    return value


MODEL = require_env("OPENAI_MODEL")
PRODUCT_NAME = require_env("PRODUCT_NAME")
PRODUCT_UNIT_PRICE_CZK = require_env("PRODUCT_UNIT_PRICE_CZK")
CURRENCY = require_env("CURRENCY")

# SDK načte OPENAI_API_KEY automaticky z prostředí. Kontrola zabrání nejasné chybě.
require_env("OPENAI_API_KEY")


def create_summary_skill() -> ShellToolInlineSkill:
    """Zabalí malý SKILL.md do inline ZIPu pro hosted shell."""

    skill_md = load_prompt("executive-summary/SKILL.md")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("executive-summary/SKILL.md", skill_md)

    return {
        "type": "inline",
        "name": "executive-summary",
        "description": (
            "Převádí neuspořádané projektové poznámky "
            "na stručné manažerské shrnutí."
        ),
        "source": {
            "type": "base64",
            "media_type": "application/zip",
            "data": base64.b64encode(buffer.getvalue()).decode("ascii"),
        },
    }


@function_tool
def get_product_price(product_name: str, quantity: int) -> dict[str, str | int]:
    """Return the configured unit and total price for a known product.

    Use this tool when the user asks for the price of PRODUCT_NAME.
    Do not estimate prices for unknown products.
    """

    if quantity < 1:
        return {"error": "Quantity must be at least 1."}

    if product_name.casefold() != PRODUCT_NAME.casefold():
        return {"error": f"Unknown product: {product_name}"}

    unit_price = int(PRODUCT_UNIT_PRICE_CZK)
    return {
        "product": PRODUCT_NAME,
        "quantity": quantity,
        "unit_price": unit_price,
        "total_price": unit_price * quantity,
        "currency": CURRENCY,
    }


async def demonstrate_skill() -> None:
    """Prompt 1: model zvolí a použije opakovatelný postup ze skillu."""

    skill_agent = Agent(
        name="Skill demo",
        model=MODEL,
        instructions=load_prompt("skill-agent-instructions.md"),
        tools=[
            ShellTool(
                environment={
                    "type": "container_auto",
                    "network_policy": {"type": "disabled"},
                    "skills": [create_summary_skill()],
                }
            )
        ],
    )

    prompt = load_prompt("skill-user-prompt.md")

    result = await Runner.run(skill_agent, prompt)
    print("\n=== PROMPT 1: SKILL ===")
    print(result.final_output)


async def demonstrate_tool() -> None:
    """Prompt 2: model zavolá Python funkci pro konkrétní data a výpočet."""

    tool_agent = Agent(
        name="Tool demo",
        model=MODEL,
        instructions=load_prompt("tool-agent-instructions.md"),
        tools=[get_product_price],
    )

    prompt = load_prompt("tool-user-prompt.md").format(product_name=PRODUCT_NAME)

    result = await Runner.run(tool_agent, prompt)
    print("\n=== PROMPT 2: TOOL ===")
    print(result.final_output)


async def main() -> None:
    await demonstrate_skill()
    await demonstrate_tool()


if __name__ == "__main__":
    asyncio.run(main())