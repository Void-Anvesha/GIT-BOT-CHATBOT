import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rag_index


class RagIndexTests(unittest.TestCase):
    def test_build_and_query_lightweight_index(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            knowledge_base = root / "docs.json"
            knowledge_base.write_text(
                json.dumps(
                    [
                        {"id": "python", "title": "Python", "text": "FastAPI backend"},
                        {"id": "react", "title": "React", "text": "Vite frontend"},
                    ]
                ),
                encoding="utf-8",
            )

            def fake_embed(texts, task_type):
                if task_type == "RETRIEVAL_QUERY":
                    return [[1.0, 0.0]]
                return [[1.0, 0.0], [0.0, 1.0]]

            with (
                patch.object(rag_index, "INDEX_DIR", root / "index"),
                patch.object(rag_index, "INDEX_FILE", root / "index" / "embeddings.json"),
                patch.object(rag_index, "META_FILE", root / "index" / "metadata.json"),
                patch.object(rag_index, "_embed_texts", side_effect=fake_embed),
            ):
                self.assertEqual(rag_index.build_index(kb_path=knowledge_base), 2)
                results = rag_index.query("backend", top_k=1)

            self.assertEqual(results[0]["id"], "python")
            self.assertEqual(results[0]["score"], 1.0)


if __name__ == "__main__":
    unittest.main()
