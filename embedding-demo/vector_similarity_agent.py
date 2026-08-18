"""Porovnání dvou vektorů pomocí OpenAI Agents SDK a deterministického toolu."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
from pathlib import Path
from typing import Any

from agents import Agent, Runner, function_tool
from dotenv import load_dotenv


ENV_FILE = Path(__file__).with_name(".env")


def parse_vector(value: str) -> list[float]:
    """Převede například '1, 2, 3' na [1.0, 2.0, 3.0]."""
    try:
        vector = [float(item.strip()) for item in value.split(",") if item.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Vektor musí obsahovat čísla oddělená čárkou.") from exc

    if not vector:
        raise argparse.ArgumentTypeError("Vektor nesmí být prázdný.")
    if not all(math.isfinite(item) for item in vector):
        raise argparse.ArgumentTypeError("Vektor smí obsahovat pouze konečná čísla.")
    return vector


def calculate_similarities(vector_a: list[float], vector_b: list[float]) -> dict[str, Any]:
    """Deterministicky vypočítá cosine, dot product a eukleidovskou L2 metriku."""
    if len(vector_a) != len(vector_b):
        raise ValueError("Vektory musí mít stejný počet prvků.")
    if not vector_a:
        raise ValueError("Vektory nesmí být prázdné.")

    dot_product = math.fsum(a * b for a, b in zip(vector_a, vector_b))
    norm_a = math.sqrt(math.fsum(a * a for a in vector_a))
    norm_b = math.sqrt(math.fsum(b * b for b in vector_b))
    l2_distance = math.sqrt(math.fsum((a - b) ** 2 for a, b in zip(vector_a, vector_b)))

    # Cosine není definována pro nulový vektor.
    cosine_similarity = None if norm_a == 0.0 or norm_b == 0.0 else dot_product / (norm_a * norm_b)

    # L2 je přirozeně vzdálenost: nižší hodnota znamená větší podobnost.
    # Následující převod poskytuje názorné similarity skóre v intervalu (0, 1].
    l2_similarity = 1.0 / (1.0 + l2_distance)

    return {
        "dimensions": len(vector_a),
        "cosine_similarity": cosine_similarity,
        "dot_product": dot_product,
        "euclidean_l2_distance": l2_distance,
        "derived_l2_similarity": l2_similarity,
        "interpretation": {
            "cosine_similarity": "Vyšší je podobnější; obvykle rozsah -1 až 1.",
            "dot_product": "Vyšší může znamenat podobnější, ale výsledek ovlivňuje i velikost vektorů.",
            "euclidean_l2_distance": "Nižší je podobnější; 0 znamená shodné vektory.",
            "derived_l2_similarity": "Odvozené 1/(1+d); vyšší je podobnější, rozsah (0, 1].",
        },
    }


@function_tool
def compare_vectors(vector_a: list[float], vector_b: list[float]) -> str:
    """Porovnej dva stejně dlouhé číselné vektory třemi metrikami podobnosti."""
    return json.dumps(calculate_similarities(vector_a, vector_b), ensure_ascii=False)


def build_agent(model: str) -> Agent:
    return Agent(
        name="Vector Similarity Tutor",
        model=model,
        instructions=(
            "Jsi technický lektor. Pro každý požadavek vždy přesně jednou zavolej tool "
            "compare_vectors a nepřepočítávej hodnoty sám. Potom česky stručně vysvětli: "
            "1) výsledek cosine similarity, 2) dot product, 3) eukleidovskou L2 distance, "
            "4) odvozenou L2 similarity. Upozorni, že L2 je přirozeně vzdálenost, takže "
            "nižší hodnota znamená větší podobnost. Výsledky zaokrouhli na šest desetinných míst."
        ),
        tools=[compare_vectors],
    )


def read_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Porovnání dvou vektorů pomocí OpenAI Agents SDK.")
    parser.add_argument("--vector-a", help="První vektor, například 1,2,3")
    parser.add_argument("--vector-b", help="Druhý vektor, například 2,1,0")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Vypočítá metriky bez volání OpenAI API; vhodné pro kontrolu matematiky.",
    )
    return parser.parse_args()


async def main() -> None:
    load_dotenv(ENV_FILE)
    args = read_arguments()

    raw_a = args.vector_a or os.getenv("VECTOR_A", "1,2,3")
    raw_b = args.vector_b or os.getenv("VECTOR_B", "2,1,0")
    vector_a = parse_vector(raw_a)
    vector_b = parse_vector(raw_b)

    if args.local_only:
        print(json.dumps(calculate_similarities(vector_a, vector_b), indent=2, ensure_ascii=False))
        return

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(f"V souboru {ENV_FILE} chybí OPENAI_API_KEY.")

    model = os.getenv("OPENAI_MODEL", "gpt-5.6")
    agent = build_agent(model)
    prompt = f"Porovnej vektor A={vector_a} s vektorem B={vector_b}."
    result = await Runner.run(agent, prompt)
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
