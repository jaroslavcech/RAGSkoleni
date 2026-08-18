---
name: 04-graphrag
description: GraphRAG nad entitami a vztahy z českých smluv.
strategy: graph
models:
  planner: gpt-5.6
  embedding: text-embedding-3-small
  embedding_dimensions: 1536
  generator: gpt-5.6
search:
  final_limit: 8
graph:
  fts_config: czech_config
  seed_candidates: 6
  traversal_depth: 1
  traversal_node_limit: 40
  relation_limit: 40
  chunk_candidates: 15
---
# Skill: GraphRAG nad smluvním znalostním grafem

Nejprve najdi konkrétní smluvní entity odpovídající dotazu. Z nich projdi vztahy
ve znalostním grafu a přes vazby `chunk_nodes` vyber dokumentové pasáže, které
nalezené entity a vztahy dokládají. Obecné uzly s velkým počtem vazeb mají nižší
váhu než specifické entity. Odpověď musí vycházet pouze z vrácených chunků;
samotný vztah v grafu není náhradou za citaci zdrojové pasáže.
