from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ModelConfig(BaseModel):
    planner: str
    embedding: str
    embedding_dimensions: int = Field(gt=0)
    generator: str
    reranker: str | None = None


class SearchConfig(BaseModel):
    vector_candidates: int | None = Field(default=None, gt=0)
    final_limit: int = Field(gt=0)
    min_vector_similarity: float | None = Field(default=None, ge=-1.0, le=1.0)
    ivfflat_probes: int | None = Field(default=None, gt=0)
    fts_candidates: int | None = Field(default=None, gt=0)
    fts_config: str | None = None
    rrf_k: int | None = Field(default=None, gt=0)
    vector_weight: float | None = Field(default=None, gt=0)
    fts_weight: float | None = Field(default=None, gt=0)


class RerankConfig(BaseModel):
    base_strategy: Literal["vector", "rrf"]
    final_limit: int = Field(gt=0)
    minimum_score: int = Field(ge=0, le=100)


class GraphConfig(BaseModel):
    fts_config: str
    seed_candidates: int = Field(gt=0)
    traversal_depth: int = Field(ge=1, le=3)
    traversal_node_limit: int = Field(gt=0)
    relation_limit: int = Field(gt=0)
    chunk_candidates: int = Field(gt=0)


class SkillConfig(BaseModel):
    name: str
    description: str
    strategy: Literal["vector", "rrf", "rerank", "graph"]
    models: ModelConfig
    search: SearchConfig
    rerank: RerankConfig | None = None
    graph: GraphConfig | None = None

    @model_validator(mode="after")
    def validate_strategy_parameters(self) -> "SkillConfig":
        if self.strategy != "graph":
            required_vector = {
                "vector_candidates": self.search.vector_candidates,
                "min_vector_similarity": self.search.min_vector_similarity,
                "ivfflat_probes": self.search.ivfflat_probes,
            }
            missing_vector = [
                name for name, value in required_vector.items() if value is None
            ]
            if missing_vector:
                raise ValueError(
                    f"Pro vektorové hledání chybí parametry: "
                    f"{', '.join(missing_vector)}"
                )
        needs_rrf = self.strategy == "rrf" or (
            self.strategy == "rerank"
            and self.rerank is not None
            and self.rerank.base_strategy == "rrf"
        )
        if needs_rrf:
            required = {
                "fts_candidates": self.search.fts_candidates,
                "fts_config": self.search.fts_config,
                "rrf_k": self.search.rrf_k,
                "vector_weight": self.search.vector_weight,
                "fts_weight": self.search.fts_weight,
            }
            missing = [name for name, value in required.items() if value is None]
            if missing:
                raise ValueError(f"Pro RRF chybí parametry: {', '.join(missing)}")
        if self.strategy == "rerank":
            if self.rerank is None or self.models.reranker is None:
                raise ValueError("Režim rerank vyžaduje rerank konfiguraci a model.")
        if self.strategy == "graph" and self.graph is None:
            raise ValueError("Režim graph vyžaduje graph konfiguraci.")
        return self


class QueryPlan(BaseModel):
    semantic_query: str = Field(min_length=1)
    lexical_query: str
    explanation: str = Field(
        description="Krátké uživatelsky zobrazitelné zdůvodnění úpravy dotazu."
    )


class RerankDecision(BaseModel):
    chunk_ref: str
    score: int = Field(ge=0, le=100)
    reason: str


class RerankResult(BaseModel):
    items: list[RerankDecision]


@dataclass(frozen=True)
class GraphNode:
    node_id: int
    node_type: str
    name: str
    score: float
    depth: int = 0


@dataclass(frozen=True)
class GraphEdge:
    from_node: str
    relation_type: str
    to_node: str


@dataclass
class Chunk:
    row_id: int
    chunk_ref: str
    file_name: str
    original_file: str
    text: str
    page_start: int | None
    page_end: int | None
    is_image: bool
    metadata: dict
    vector_score: float | None = None
    fts_score: float | None = None
    vector_rank: int | None = None
    fts_rank: int | None = None
    rrf_score: float | None = None
    graph_score: float | None = None
    graph_evidence: list[str] = field(default_factory=list)
    rerank_score: int | None = None
    rerank_reason: str | None = None
    sources: set[str] = field(default_factory=set)

