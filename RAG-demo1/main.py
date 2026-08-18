"""Jeden start programu = zpracovani jednoho uzivatelskeho dotazu."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from rag_demo.pipeline import RagPipeline
from rag_demo.prompt_loader import load_prompt_bundle
from rag_demo.tracing import TracePrinter


# ---------------------------------------------------------------------------
# PRO DEMONSTRACI MENITE POUZE DEMO_MODE
# Moznosti DEMO_MODE: "vector", "rrf", "rerank", "graphrag"
# ---------------------------------------------------------------------------
DEMO_MODE = "graphrag"

USER_PROMPT_VECTOR = (
    "Jaké povinnosti má poskytovatel při ukončení smlouvy a předání služeb "
    "objednateli?"
)
USER_PROMPT_RRF = (
    "Najdi ustanovení o výpovědi, odstoupení, ukončení smlouvy a výpovědní "
    "době. Jaké způsoby ukončení a lhůty smlouvy obsahují?"
)
USER_PROMPT_RERANK = (
    "Porovnej nalezená ustanovení o předčasném ukončení smlouvy a vyber ta, "
    "která nejpřesněji určují důvody, formu, okamžik účinnosti a následky "
    "odstoupení nebo výpovědi."
)
USER_PROMPT_GRAPHRAG = (
    "U Smlouvy o poskytování služeb ServiceDesk propoj její smluvní strany, "
    "událost zahájení Paušálních služeb, událost ukončení po 24 měsících a "
    "povinnost doručit Report po skončení Vyhodnocovacího období. Vysvětli, "
    "jak spolu tyto entity souvisejí, a dolož každý vztah zdrojovým chunkem."
)

USER_PROMPTS = {
    "vector": USER_PROMPT_VECTOR,
    "rrf": USER_PROMPT_RRF,
    "rerank": USER_PROMPT_RERANK,
    "graphrag": USER_PROMPT_GRAPHRAG,
}
USER_PROMPT = USER_PROMPTS[DEMO_MODE]


PROJECT_DIR = Path(__file__).resolve().parent
PROMPT_DIRECTORIES = {
    "vector": PROJECT_DIR / "prompts" / "01-vector",
    "rrf": PROJECT_DIR / "prompts" / "02-rrf",
    "rerank": PROJECT_DIR / "prompts" / "03-reranking",
    "graphrag": PROJECT_DIR / "prompts" / "04-graphrag",
}


async def run() -> None:
    load_dotenv(PROJECT_DIR / ".env")
    if DEMO_MODE not in PROMPT_DIRECTORIES:
        raise ValueError(
            f"Neznámý DEMO_MODE={DEMO_MODE!r}; použijte vector, rrf, rerank "
            "nebo graphrag."
        )
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("V .env chybí OPENAI_API_KEY.")
    if not os.getenv("DATABASE_URL"):
        raise RuntimeError("V .env chybí DATABASE_URL.")

    trace = TracePrinter()
    bundle = load_prompt_bundle(PROMPT_DIRECTORIES[DEMO_MODE])
    pipeline = RagPipeline(bundle=bundle, trace=trace)
    await pipeline.run(USER_PROMPT)


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as error:
        TracePrinter().error(str(error))
        sys.exit(1)

