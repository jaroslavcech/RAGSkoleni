from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator, Sequence

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from rag_demo.models import Chunk, GraphEdge, GraphNode


@contextmanager
def database_connection() -> Iterator[psycopg.Connection]:
    connection = psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
    try:
        register_vector(connection)
        yield connection
    finally:
        connection.close()


def vector_search(
    connection: psycopg.Connection,
    embedding: Sequence[float],
    candidate_limit: int,
    min_similarity: float,
    ivfflat_probes: int,
) -> list[Chunk]:
    with connection.transaction():
        connection.execute(
            "SELECT set_config('ivfflat.probes', %s, true)",
            (str(ivfflat_probes),),
        )
        rows = connection.execute(
            """
            SELECT id,
                   COALESCE(chunk_id, id::text) AS chunk_ref,
                   file_name,
                   original_file,
                   chunk,
                   page_start,
                   page_end,
                   is_image,
                   COALESCE(metadata, '{}'::jsonb) AS metadata,
                   1 - (embedding <=> %s) AS vector_score
              FROM document_chunks
             WHERE embedding IS NOT NULL
               AND 1 - (embedding <=> %s) >= %s
             ORDER BY embedding <=> %s
             LIMIT %s
            """,
            (
                Vector(embedding),
                Vector(embedding),
                min_similarity,
                Vector(embedding),
                candidate_limit,
            ),
        ).fetchall()
    return [_chunk_from_row(row, "vector", rank) for rank, row in enumerate(rows, 1)]


def fulltext_search(
    connection: psycopg.Connection,
    query: str,
    candidate_limit: int,
    fts_config: str,
) -> list[Chunk]:
    rows = connection.execute(
        """
        WITH q AS (
            SELECT websearch_to_tsquery(%s::regconfig, %s) AS query
        )
        SELECT d.id,
               COALESCE(d.chunk_id, d.id::text) AS chunk_ref,
               d.file_name,
               d.original_file,
               d.chunk,
               d.page_start,
               d.page_end,
               d.is_image,
               COALESCE(d.metadata, '{}'::jsonb) AS metadata,
               ts_rank_cd(d.fts_vector, q.query) AS fts_score
          FROM document_chunks AS d
          CROSS JOIN q
         WHERE d.fts_vector @@ q.query
         ORDER BY fts_score DESC
         LIMIT %s
        """,
        (fts_config, query, candidate_limit),
    ).fetchall()
    return [_chunk_from_row(row, "fts", rank) for rank, row in enumerate(rows, 1)]


def graph_seed_search(
    connection: psycopg.Connection,
    query: str,
    candidate_limit: int,
    fts_config: str,
) -> list[GraphNode]:
    rows = connection.execute(
        """
        WITH lexemes AS (
            SELECT unnest(
                tsvector_to_array(to_tsvector(%s::regconfig, %s))
            ) AS lexeme
        ),
        q AS (
            SELECT string_agg(quote_literal(lexeme), ' | ')::tsquery AS query
              FROM lexemes
        ),
        links AS (
            SELECT node_id, count(*) AS link_count
              FROM chunk_nodes
             GROUP BY node_id
        )
        SELECT n.id,
               n.node_type,
               n.name,
               ts_rank_cd(to_tsvector(%s::regconfig, n.name), q.query)
                   / (1 + ln(1 + COALESCE(links.link_count, 0))) AS score
          FROM graph_nodes AS n
          CROSS JOIN q
          LEFT JOIN links ON links.node_id = n.id
         WHERE q.query IS NOT NULL
           AND to_tsvector(%s::regconfig, n.name) @@ q.query
         ORDER BY score DESC, n.id
         LIMIT %s
        """,
        (fts_config, query, fts_config, fts_config, candidate_limit),
    ).fetchall()
    return [
        GraphNode(
            node_id=row["id"],
            node_type=row["node_type"],
            name=row["name"],
            score=float(row["score"]),
        )
        for row in rows
    ]


def graph_traversal(
    connection: psycopg.Connection,
    seeds: Sequence[GraphNode],
    max_depth: int,
    node_limit: int,
    relation_limit: int,
) -> tuple[list[GraphNode], list[GraphEdge]]:
    seed_ids = [seed.node_id for seed in seeds]
    seed_scores = [seed.score for seed in seeds]
    rows = connection.execute(
        """
        WITH RECURSIVE seeds(node_id, score) AS (
            SELECT * FROM unnest(%s::bigint[], %s::double precision[])
        ),
        walk(node_id, depth, seed_score, path) AS (
            SELECT node_id, 0, score, ARRAY[node_id]
              FROM seeds
            UNION ALL
            SELECT CASE
                       WHEN edge.from_node_id = walk.node_id THEN edge.to_node_id
                       ELSE edge.from_node_id
                   END,
                   walk.depth + 1,
                   walk.seed_score,
                   walk.path || CASE
                       WHEN edge.from_node_id = walk.node_id THEN edge.to_node_id
                       ELSE edge.from_node_id
                   END
              FROM walk
              JOIN graph_edges AS edge
                ON edge.from_node_id = walk.node_id
                OR edge.to_node_id = walk.node_id
             WHERE walk.depth < %s
               AND NOT CASE
                   WHEN edge.from_node_id = walk.node_id THEN edge.to_node_id
                   ELSE edge.from_node_id
               END = ANY(walk.path)
        ),
        ranked AS (
            SELECT node_id,
                   min(depth) AS depth,
                   max(seed_score / (depth + 1)) AS score
              FROM walk
             GROUP BY node_id
        )
        SELECT node.id, node.node_type, node.name, ranked.score, ranked.depth
          FROM ranked
          JOIN graph_nodes AS node ON node.id = ranked.node_id
         ORDER BY ranked.score DESC, ranked.depth, node.id
         LIMIT %s
        """,
        (seed_ids, seed_scores, max_depth, node_limit),
    ).fetchall()
    nodes = [
        GraphNode(
            node_id=row["id"],
            node_type=row["node_type"],
            name=row["name"],
            score=float(row["score"]),
            depth=row["depth"],
        )
        for row in rows
    ]

    node_ids = [node.node_id for node in nodes]
    edge_rows = connection.execute(
        """
        SELECT source.name AS from_node,
               edge.relation_type,
               target.name AS to_node
          FROM graph_edges AS edge
          JOIN graph_nodes AS source ON source.id = edge.from_node_id
          JOIN graph_nodes AS target ON target.id = edge.to_node_id
         WHERE edge.from_node_id = ANY(%s::bigint[])
           AND edge.to_node_id = ANY(%s::bigint[])
         ORDER BY edge.id
                 LIMIT %s
        """,
                (node_ids, node_ids, relation_limit),
    ).fetchall()
    edges = [
        GraphEdge(row["from_node"], row["relation_type"], row["to_node"])
        for row in edge_rows
    ]
    return nodes, edges


def graph_chunk_search(
    connection: psycopg.Connection,
    nodes: Sequence[GraphNode],
    candidate_limit: int,
) -> list[Chunk]:
    node_ids = [node.node_id for node in nodes]
    node_scores = [node.score for node in nodes]
    rows = connection.execute(
        """
        WITH reached(node_id, score) AS (
            SELECT * FROM unnest(%s::bigint[], %s::double precision[])
        )
        SELECT document.id,
               COALESCE(document.chunk_id, document.id::text) AS chunk_ref,
               document.file_name,
               document.original_file,
               document.chunk,
               document.page_start,
               document.page_end,
               document.is_image,
               COALESCE(document.metadata, '{}'::jsonb) AS metadata,
               max(reached.score)
                   + 0.02 * ln(1 + count(DISTINCT node.id)) AS graph_score,
               array_agg(DISTINCT concat(node.node_type, ': ', node.name))
                   AS graph_evidence
          FROM reached
          JOIN graph_nodes AS node ON node.id = reached.node_id
          JOIN chunk_nodes AS link ON link.node_id = reached.node_id
          JOIN document_chunks AS document ON document.id = link.chunk_id
         GROUP BY document.id
         ORDER BY graph_score DESC, document.id
         LIMIT %s
        """,
        (node_ids, node_scores, candidate_limit),
    ).fetchall()
    return [_chunk_from_row(row, "graph", rank) for rank, row in enumerate(rows, 1)]


def _chunk_from_row(row: dict, source: str, rank: int) -> Chunk:
    chunk = Chunk(
        row_id=row["id"],
        chunk_ref=str(row["chunk_ref"]),
        file_name=row["file_name"],
        original_file=row["original_file"],
        text=row["chunk"],
        page_start=row["page_start"],
        page_end=row["page_end"],
        is_image=row["is_image"],
        metadata=row["metadata"],
        vector_score=float(row["vector_score"]) if "vector_score" in row else None,
        fts_score=float(row["fts_score"]) if "fts_score" in row else None,
        graph_score=float(row["graph_score"]) if "graph_score" in row else None,
        graph_evidence=list(row["graph_evidence"][:5])
        if "graph_evidence" in row
        else [],
    )
    chunk.sources.add(source)
    if source == "vector":
        chunk.vector_rank = rank
    elif source == "fts":
        chunk.fts_rank = rank
    return chunk

