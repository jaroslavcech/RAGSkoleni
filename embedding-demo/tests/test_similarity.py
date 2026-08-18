import math
import unittest

from embedding_service import calculate_cosine_similarity


class CosineSimilarityTests(unittest.TestCase):
    def test_identical_vectors_have_similarity_one(self) -> None:
        result = calculate_cosine_similarity([1.0, 2.0], [1.0, 2.0])
        self.assertAlmostEqual(result.cosine_similarity, 1.0)

    def test_orthogonal_vectors_have_similarity_zero(self) -> None:
        result = calculate_cosine_similarity([1.0, 0.0], [0.0, 1.0])
        self.assertAlmostEqual(result.cosine_similarity, 0.0)

    def test_opposite_vectors_have_similarity_minus_one(self) -> None:
        result = calculate_cosine_similarity([1.0, 0.0], [-1.0, 0.0])
        self.assertAlmostEqual(result.cosine_similarity, -1.0)

    def test_exposes_formula_parts(self) -> None:
        result = calculate_cosine_similarity([1.0, 2.0], [3.0, 4.0])
        self.assertAlmostEqual(result.dot_product, 11.0)
        self.assertAlmostEqual(result.norm_a, math.sqrt(5.0))
        self.assertAlmostEqual(result.norm_b, 5.0)

    def test_rejects_different_dimensions(self) -> None:
        with self.assertRaises(ValueError):
            calculate_cosine_similarity([1.0], [1.0, 2.0])


if __name__ == "__main__":
    unittest.main()

