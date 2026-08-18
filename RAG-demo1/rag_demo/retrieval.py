from __future__ import annotations

from dataclasses import replace

from rag_demo.models import Chunk, SearchConfig


def reciprocal_rank_fusion(
    vector_chunks: list[Chunk], fts_chunks: list[Chunk], config: SearchConfig
) -> list[Chunk]:
    if config.rrf_k is None or config.vector_weight is None or config.fts_weight is None:
        raise ValueError("RRF parametry nejsou kompletní.")

    merged: dict[int, Chunk] = {}
    for chunk in vector_chunks:
        merged[chunk.row_id] = replace(chunk, sources=set(chunk.sources))
    for chunk in fts_chunks:
        if chunk.row_id not in merged:
            merged[chunk.row_id] = replace(chunk, sources=set(chunk.sources))
        else:
            current = merged[chunk.row_id]
            current.fts_rank = chunk.fts_rank
            current.fts_score = chunk.fts_score
            current.sources.update(chunk.sources)

    for chunk in merged.values():
        score = 0.0
        if chunk.vector_rank is not None:
            score += config.vector_weight / (config.rrf_k + chunk.vector_rank)
        if chunk.fts_rank is not None:
            score += config.fts_weight / (config.rrf_k + chunk.fts_rank)
        chunk.rrf_score = score

    return sorted(
        merged.values(),
        key=lambda item: (item.rrf_score or 0.0, item.vector_score or -1.0),
        reverse=True,
    )

