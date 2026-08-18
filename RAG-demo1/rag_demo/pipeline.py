from __future__ import annotations

from openai import OpenAI

from rag_demo.agents_pipeline import generate_answer, rerank_chunks, rewrite_query
from rag_demo.database import (
    database_connection,
    fulltext_search,
    graph_chunk_search,
    graph_seed_search,
    graph_traversal,
    vector_search,
)
from rag_demo.models import Chunk
from rag_demo.prompt_loader import PromptBundle
from rag_demo.retrieval import reciprocal_rank_fusion
from rag_demo.tracing import TracePrinter


class RagPipeline:
    def __init__(self, bundle: PromptBundle, trace: TracePrinter) -> None:
        self.bundle = bundle
        self.trace = trace
        self.openai = OpenAI()

    async def run(self, user_prompt: str) -> None:
        config = self.bundle.config
        self.trace.input(config.strategy, user_prompt)
        self.trace.config(config, str(self.bundle.directory))

        plan = await rewrite_query(self.bundle, user_prompt)
        self.trace.query_plan(user_prompt, plan)

        if config.strategy == "graph":
            if config.graph is None:
                raise ValueError("Režim graph nemá graph konfiguraci.")
            if not plan.lexical_query:
                raise ValueError("GraphRAG vyžaduje lexical_query z plánovače.")
            with database_connection() as connection:
                seeds = graph_seed_search(
                    connection,
                    plan.lexical_query,
                    config.graph.seed_candidates,
                    config.graph.fts_config,
                )
                if not seeds:
                    raise RuntimeError("GraphRAG nenašel žádné počáteční uzly.")
                self.trace.graph_nodes("Výběr počátečních uzlů grafu", seeds)

                nodes, edges = graph_traversal(
                    connection,
                    seeds,
                    config.graph.traversal_depth,
                    config.graph.traversal_node_limit,
                    config.graph.relation_limit,
                )
                self.trace.graph_nodes("Průchod znalostním grafem", nodes)
                self.trace.graph_edges(edges, config.graph.relation_limit)

                graph_chunks = graph_chunk_search(
                    connection,
                    nodes,
                    config.graph.chunk_candidates,
                )
                self.trace.chunks("Mapování graph uzlů na chunky", graph_chunks)
                candidates = graph_chunks[: config.search.final_limit]
        else:
            response = self.openai.embeddings.create(
                model=config.models.embedding,
                input=plan.semantic_query,
                dimensions=config.models.embedding_dimensions,
                encoding_format="float",
            )
            query_embedding = response.data[0].embedding
            self.trace.embedding(config.models.embedding, query_embedding)

            with database_connection() as connection:
                vector_chunks = vector_search(
                    connection,
                    query_embedding,
                    config.search.vector_candidates,
                    config.search.min_vector_similarity,
                    config.search.ivfflat_probes,
                )
                self.trace.chunks("Vektorové vyhledávání", vector_chunks)

                needs_rrf = config.strategy == "rrf" or (
                    config.strategy == "rerank"
                    and config.rerank is not None
                    and config.rerank.base_strategy == "rrf"
                )
                if needs_rrf:
                    if not plan.lexical_query:
                        raise ValueError(
                            "RRF vyžaduje neprázdný lexical_query z plánovače."
                        )
                    fts_chunks = fulltext_search(
                        connection,
                        plan.lexical_query,
                        config.search.fts_candidates,
                        config.search.fts_config,
                    )
                    self.trace.chunks("České fulltextové vyhledávání", fts_chunks)
                    candidates = reciprocal_rank_fusion(
                        vector_chunks, fts_chunks, config.search
                    )[: config.search.final_limit]
                    self.trace.chunks("Reciprocal Rank Fusion", candidates)
                else:
                    candidates = vector_chunks[: config.search.final_limit]

        if not candidates:
            raise RuntimeError("Retrieval nevrátil žádné dokumentové chunky.")

        if config.strategy == "rerank":
            candidates = await rerank_chunks(self.bundle, user_prompt, candidates)
            self.trace.reranking(candidates)
            candidates = [
                chunk
                for chunk in candidates
                if chunk.rerank_score is not None
                and chunk.rerank_score >= config.rerank.minimum_score
            ][: config.rerank.final_limit]
            if not candidates:
                raise RuntimeError("Po aplikaci rerankingového prahu nezůstal žádný chunk.")

        self.trace.context(candidates)
        answer = await generate_answer(self.bundle, user_prompt, candidates)
        self.trace.answer(answer)

