---
name: 03-reranking
description: RRF retrieval následovaný LLM rerankingem smluvních pasáží.
strategy: rerank
models:
  planner: gpt-5.6
  embedding: text-embedding-3-small
  embedding_dimensions: 1536
  reranker: gpt-5.6
  generator: gpt-5.6
search:
  vector_candidates: 30
  fts_candidates: 30
  final_limit: 15
  min_vector_similarity: 0.10
  ivfflat_probes: 20
  fts_config: czech_config
  rrf_k: 60
  vector_weight: 1.0
  fts_weight: 1.0
rerank:
  base_strategy: rrf
  final_limit: 6
  minimum_score: 35
---
# Skill: LLM reranking nad RRF kandidáty

Nejprve použij RRF nad pgvector a českým fulltextem. Poté musí LLM reranker
posoudit každý kandidátní chunk proti původnímu uživatelskému dotazu. Reranker
nesmí doplnit fakta, která v chunku nejsou. Finální odpověď smí použít pouze
chunky, které prošly nastaveným prahem a limitem.

