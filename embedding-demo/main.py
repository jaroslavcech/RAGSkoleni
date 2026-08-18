"""CLI vstup pro demonstraci embeddingu a OpenAI Agents SDK."""

from __future__ import annotations

import argparse
import asyncio

from openai import OpenAIError
from rich.console import Console

from demo_data import DEFAULT_TEXT_A, DEFAULT_TEXT_B, LANGUAGE_SAMPLES
from embedding_service import EmbeddingService, calculate_cosine_similarity
from presentation import (
    show_embedding,
    show_language_matrix,
    show_pair_similarity,
)


console = Console()
error_console = Console(stderr=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Nazorna ukazka OpenAI embeddingu, podobnosti a jazykove nezavislosti."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Spustit pevne definovanou vyukovou ukazku")
    demo.add_argument("--text-a", default=DEFAULT_TEXT_A, help="Prvni porovnavany text")
    demo.add_argument("--text-b", default=DEFAULT_TEXT_B, help="Druhy porovnavany text")

    agent = subparsers.add_parser("agent", help="Polozit dotaz agentovi z Agents SDK")
    agent.add_argument(
        "question",
        nargs="?",
        default=(
            "Nazorne mi predved embedding jednoho textu, porovnej dva texty "
            "a nakonec srovnej stejny vyznam v ruznych jazycich."
        ),
    )
    return parser


def run_demo(text_a: str, text_b: str) -> None:
    service = EmbeddingService()
    texts = [text_a, text_b, *[sample.text for sample in LANGUAGE_SAMPLES]]
    vectors = service.embed_many(texts)

    vector_a, vector_b, *language_vectors = vectors
    show_embedding(text_a, vector_a, service.model)
    show_pair_similarity(
        text_a, text_b, calculate_cosine_similarity(vector_a, vector_b)
    )

    matrix = [
        [
            calculate_cosine_similarity(left, right).cosine_similarity
            for right in language_vectors
        ]
        for left in language_vectors
    ]
    show_language_matrix(LANGUAGE_SAMPLES, matrix)


async def run_agent(question: str) -> None:
    # Import az zde: prikaz `demo` nepotrebuje spoustet agentni cast.
    from agent import run_tutor

    answer = await run_tutor(question)
    console.print("\n[bold cyan]Odpoved agenta[/bold cyan]")
    console.print(answer)


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.command == "demo":
            run_demo(args.text_a, args.text_b)
        else:
            asyncio.run(run_agent(args.question))
    except (OpenAIError, ValueError) as error:
        error_console.print(f"[bold red]Chyba:[/bold red] {error}")
        error_console.print(
            "Zkontrolujte OPENAI_API_KEY v souboru .env a zvolene modely.",
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

