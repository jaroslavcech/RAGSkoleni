"""Deterministicka vrstva pro ziskani a porovnavani embeddingu."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Sequence

from dotenv import load_dotenv
from openai import OpenAI


@dataclass(frozen=True)
class SimilarityCalculation:
    """Mezivysledky vzorce pro kosinovou podobnost."""

    dot_product: float
    norm_a: float
    norm_b: float
    cosine_similarity: float


class EmbeddingService:
    """Mala obalka nad OpenAI Embeddings API vhodna pro vyukovou ukazku."""

    def __init__(
        self,
        model: str | None = None,
        dimensions: int | None = None,
        client: OpenAI | None = None,
    ) -> None:
        load_dotenv()
        self.model = model or os.getenv(
            "EMBEDDING_MODEL", "text-embedding-3-small"
        )
        self.dimensions = dimensions or _dimensions_from_env()
        self._client = client

    @property
    def client(self) -> OpenAI:
        """Klient se vytvori az pri prvnim skutecnem API volani."""
        if self._client is None:
            self._client = OpenAI()
        return self._client

    def embed(self, text: str) -> list[float]:
        """Vytvori jeden embedding."""
        return self.embed_many([text])[0]

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        """Vytvori embeddingy davkove v jednom API pozadavku."""
        cleaned = [text.strip().replace("\n", " ") for text in texts]
        if not cleaned or any(not text for text in cleaned):
            raise ValueError("Text pro embedding nesmi byt prazdny.")

        request: dict[str, object] = {
            "model": self.model,
            "input": cleaned,
            "encoding_format": "float",
        }
        if self.dimensions is not None:
            request["dimensions"] = self.dimensions

        response = self.client.embeddings.create(**request)
        ordered = sorted(response.data, key=lambda item: item.index)
        return [item.embedding for item in ordered]


def calculate_cosine_similarity(
    vector_a: Sequence[float], vector_b: Sequence[float]
) -> SimilarityCalculation:
    """Spocita cos(a,b) = (a . b) / (||a|| * ||b||) bez NumPy."""
    if len(vector_a) != len(vector_b):
        raise ValueError("Vektory musi mit stejny pocet rozmeru.")
    if not vector_a:
        raise ValueError("Vektory nesmi byt prazdne.")

    dot_product = math.fsum(a * b for a, b in zip(vector_a, vector_b))
    norm_a = math.sqrt(math.fsum(value * value for value in vector_a))
    norm_b = math.sqrt(math.fsum(value * value for value in vector_b))
    if norm_a == 0.0 or norm_b == 0.0:
        raise ValueError("Kosinovou podobnost nelze pocitat pro nulovy vektor.")

    similarity = dot_product / (norm_a * norm_b)
    # Ochrana proti nepatrne numericke odchylce mimo interval <-1, 1>.
    similarity = max(-1.0, min(1.0, similarity))
    return SimilarityCalculation(dot_product, norm_a, norm_b, similarity)


def vector_norm(vector: Sequence[float]) -> float:
    return math.sqrt(math.fsum(value * value for value in vector))


def _dimensions_from_env() -> int | None:
    raw = os.getenv("EMBEDDING_DIMENSIONS", "").strip()
    if not raw:
        return None
    dimensions = int(raw)
    if dimensions <= 0:
        raise ValueError("EMBEDDING_DIMENSIONS musi byt kladne cele cislo.")
    return dimensions

