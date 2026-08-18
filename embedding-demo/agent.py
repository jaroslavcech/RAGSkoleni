"""Vyukovy agent, ktery pouziva deterministicke embeddingove nastroje."""

from __future__ import annotations

import json
import os

from agents import Agent, Runner, function_tool

from demo_data import LANGUAGE_SAMPLES
from embedding_service import (
    EmbeddingService,
    calculate_cosine_similarity,
    vector_norm,
)


service = EmbeddingService()


@function_tool
def create_embedding(text: str) -> str:
    """Vytvor embedding textu a vrat jeho rozmery, normu a prvni souradnice."""
    vector = service.embed(text)
    return json.dumps(
        {
            "text": text,
            "model": service.model,
            "dimensions": len(vector),
            "l2_norm": round(vector_norm(vector), 6),
            "first_10_values": [round(value, 6) for value in vector[:10]],
        },
        ensure_ascii=False,
    )


@function_tool
def compare_two_texts(text_a: str, text_b: str) -> str:
    """Vytvor dva embeddingy a spocitej jejich kosinovou podobnost."""
    vector_a, vector_b = service.embed_many([text_a, text_b])
    result = calculate_cosine_similarity(vector_a, vector_b)
    return json.dumps(
        {
            "text_a": text_a,
            "text_b": text_b,
            "model": service.model,
            "dimensions": len(vector_a),
            "dot_product": round(result.dot_product, 6),
            "norm_a": round(result.norm_a, 6),
            "norm_b": round(result.norm_b, 6),
            "cosine_similarity": round(result.cosine_similarity, 6),
        },
        ensure_ascii=False,
    )


@function_tool
def compare_languages() -> str:
    """Porovnej stejnou myslenku v cestine, anglictine a nemcine s odlisnymi tematy."""
    vectors = service.embed_many([sample.text for sample in LANGUAGE_SAMPLES])
    matrix = [
        [
            round(calculate_cosine_similarity(left, right).cosine_similarity, 6)
            for right in vectors
        ]
        for left in vectors
    ]
    return json.dumps(
        {
            "model": service.model,
            "samples": [
                {
                    "code": sample.code,
                    "language": sample.language,
                    "text": sample.text,
                    "semantic_group": sample.semantic_group,
                }
                for sample in LANGUAGE_SAMPLES
            ],
            "similarity_matrix": matrix,
            "warning": "Similarity neni pravdepodobnost a nema univerzalni prah.",
        },
        ensure_ascii=False,
    )


embedding_tutor = Agent(
    name="Lektor embeddingu",
    model=os.getenv("AGENT_MODEL", "gpt-5.6"),
    instructions=(
        "Jsi cesky lektor RAG pro vyvojare. Vzdy pouzij vhodny dostupny nastroj, "
        "neodhaduj numericke hodnoty. Vysvetli kratce: co je embedding, jak se "
        "spocitala kosinova podobnost a co ukazuje mezijazykove srovnani. "
        "Zdůrazni, ze similarity neni pravdepodobnost ani univerzalni rozhodovaci prah."
    ),
    tools=[create_embedding, compare_two_texts, compare_languages],
)


async def run_tutor(question: str) -> str:
    result = await Runner.run(embedding_tutor, question)
    return str(result.final_output)

