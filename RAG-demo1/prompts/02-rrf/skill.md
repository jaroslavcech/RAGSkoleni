---
name: 02-rrf
description: Hybridní vyhledávání v českých smlouvách pomocí RRF.
strategy: rrf
models:
  planner: gpt-5.6
  embedding: text-embedding-3-small
  embedding_dimensions: 1536
  generator: gpt-5.6
search:
  vector_candidates: 20
  fts_candidates: 20
  final_limit: 8
  min_vector_similarity: 0.15
  ivfflat_probes: 15
  fts_config: czech_config
  rrf_k: 60
  vector_weight: 1.0
  fts_weight: 1.0
---
# Skill: Reciprocal Rank Fusion

Vytvoř jeden sémantický dotaz pro pgvector a jeden lexikální dotaz pro český
PostgreSQL fulltext. Kandidáty spoj metodou RRF. RRF pracuje s pořadím, nikoli
s přímým sčítáním neporovnatelných vector a FTS skóre. Odpověď musí vycházet jen
z chunků po fúzi.

