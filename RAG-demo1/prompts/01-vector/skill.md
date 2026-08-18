---
name: 01-vector
description: Čistě vektorové vyhledávání v českých smlouvách.
strategy: vector
models:
  planner: gpt-5.6
  embedding: text-embedding-3-small
  embedding_dimensions: 1536
  generator: gpt-5.6
search:
  vector_candidates: 12
  final_limit: 6
  min_vector_similarity: 0.20
  ivfflat_probes: 10
---
# Skill: čistě vektorové vyhledávání

Vyhledávání smí používat pouze cosine similarity embeddingu dotazu a sloupce
`document_chunks.embedding`. Nesmí přimíchávat fulltextové skóre. Zachovej právní
význam dotazu a českou terminologii. Odpověď musí vycházet jen z vrácených chunků.

