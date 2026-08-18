from __future__ import annotations

import json

from agents import Agent, Runner

from rag_demo.models import Chunk, QueryPlan, RerankResult
from rag_demo.prompt_loader import PromptBundle


async def rewrite_query(bundle: PromptBundle, user_prompt: str) -> QueryPlan:
    agent = Agent(
        name=f"Plánovač dotazu – {bundle.config.name}",
        model=bundle.config.models.planner,
        instructions=_instructions(bundle, "QUERY_REWRITE"),
        output_type=QueryPlan,
    )
    result = await Runner.run(
        agent,
        json.dumps(
            {
                "retrieval_strategy": bundle.config.strategy,
                "user_prompt": user_prompt,
            },
            ensure_ascii=False,
        ),
    )
    return result.final_output


async def rerank_chunks(
    bundle: PromptBundle, user_prompt: str, chunks: list[Chunk]
) -> list[Chunk]:
    agent = Agent(
        name="Reranker smluvních pasáží",
        model=bundle.config.models.reranker,
        instructions=_instructions(bundle, "RERANK"),
        output_type=RerankResult,
    )
    candidates = [
        {
            "chunk_ref": chunk.chunk_ref,
            "file_name": chunk.file_name,
            "pages": [chunk.page_start, chunk.page_end],
            "text": chunk.text,
        }
        for chunk in chunks
    ]
    result = await Runner.run(
        agent,
        json.dumps(
            {"user_prompt": user_prompt, "candidates": candidates},
            ensure_ascii=False,
        ),
    )

    decisions = {item.chunk_ref: item for item in result.final_output.items}
    expected = {chunk.chunk_ref for chunk in chunks}
    if set(decisions) != expected:
        missing = sorted(expected - set(decisions))
        unknown = sorted(set(decisions) - expected)
        raise ValueError(
            f"Reranker nevrátil přesně zadané kandidáty; chybí={missing}, cizí={unknown}."
        )

    for chunk in chunks:
        decision = decisions[chunk.chunk_ref]
        chunk.rerank_score = decision.score
        chunk.rerank_reason = decision.reason
    return sorted(chunks, key=lambda item: item.rerank_score or 0, reverse=True)


async def generate_answer(
    bundle: PromptBundle, user_prompt: str, chunks: list[Chunk]
) -> str:
    agent = Agent(
        name="Asistent pro české smlouvy",
        model=bundle.config.models.generator,
        instructions=_instructions(bundle, "ANSWER"),
    )
    context = [
        {
            "chunk_ref": chunk.chunk_ref,
            "file_name": chunk.file_name,
            "original_file": chunk.original_file,
            "page_start": chunk.page_start,
            "page_end": chunk.page_end,
            "metadata": chunk.metadata,
            "text": chunk.text,
        }
        for chunk in chunks
    ]
    result = await Runner.run(
        agent,
        json.dumps(
            {"user_prompt": user_prompt, "retrieved_context": context},
            ensure_ascii=False,
        ),
    )
    return str(result.final_output)


def _instructions(bundle: PromptBundle, section: str) -> str:
    return (
        f"# Aktivní aplikační skill\n\n{bundle.skill_markdown}\n\n"
        f"# Instrukce aktuální fáze\n\n{bundle.section(section)}"
    )

