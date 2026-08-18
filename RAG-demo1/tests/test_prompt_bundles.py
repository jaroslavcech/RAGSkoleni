import unittest
from pathlib import Path

from rag_demo.prompt_loader import load_prompt_bundle


ROOT = Path(__file__).resolve().parents[1]


class PromptBundleTests(unittest.TestCase):
    def test_all_demo_bundles_are_valid(self) -> None:
        cases = {
            "01-vector": "vector",
            "02-rrf": "rrf",
            "03-reranking": "rerank",
            "04-graphrag": "graph",
        }
        for directory, strategy in cases.items():
            with self.subTest(directory=directory):
                bundle = load_prompt_bundle(ROOT / "prompts" / directory)
                self.assertEqual(bundle.config.name, directory)
                self.assertEqual(bundle.config.strategy, strategy)
                self.assertTrue(bundle.section("QUERY_REWRITE"))
                self.assertTrue(bundle.section("ANSWER"))


if __name__ == "__main__":
    unittest.main()

