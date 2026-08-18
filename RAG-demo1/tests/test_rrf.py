import unittest

from rag_demo.models import Chunk, SearchConfig
from rag_demo.retrieval import reciprocal_rank_fusion


def chunk(row_id: int, vector_rank=None, fts_rank=None) -> Chunk:
    return Chunk(
        row_id=row_id,
        chunk_ref=str(row_id),
        file_name=f"smlouva-{row_id}.pdf",
        original_file=f"smlouva-{row_id}.pdf",
        text="test",
        page_start=1,
        page_end=1,
        is_image=False,
        metadata={},
        vector_rank=vector_rank,
        fts_rank=fts_rank,
        sources={"vector"} if vector_rank else {"fts"},
    )


class RrfTests(unittest.TestCase):
    def test_document_present_in_both_lists_wins(self) -> None:
        config = SearchConfig(
            vector_candidates=10,
            fts_candidates=10,
            final_limit=5,
            min_vector_similarity=0.0,
            ivfflat_probes=10,
            fts_config="czech",
            rrf_k=60,
            vector_weight=1.0,
            fts_weight=1.0,
        )
        vector = [chunk(1, vector_rank=1), chunk(2, vector_rank=2)]
        fts = [chunk(3, fts_rank=1), chunk(2, fts_rank=2)]

        result = reciprocal_rank_fusion(vector, fts, config)

        self.assertEqual(result[0].row_id, 2)
        self.assertEqual(result[0].sources, {"vector", "fts"})


if __name__ == "__main__":
    unittest.main()

