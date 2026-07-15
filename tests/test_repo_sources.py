import tempfile
import unittest
from pathlib import Path

from doc_loader import build_repo_tree, extract_repo_slug, iter_repo_documents


class RepoSourceTests(unittest.TestCase):
    def test_iter_repo_documents_from_custom_root(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            docs_dir = root / "docs"
            docs_dir.mkdir()
            (docs_dir / "readme.md").write_text("Hello from the repo", encoding="utf-8")

            documents = list(iter_repo_documents(root_path=root))

            self.assertTrue(any(doc["title"] == "readme.md" for doc in documents))
            self.assertTrue(any("Hello from the repo" in doc["text"] for doc in documents))

    def test_extract_repo_slug_from_github_url(self):
        self.assertEqual(extract_repo_slug("https://github.com/owner/repo"), "owner/repo")
        self.assertEqual(extract_repo_slug("https://github.com/owner/repo.git"), "owner/repo")
        self.assertEqual(extract_repo_slug("git@github.com:owner/repo.git"), "owner/repo")

    def test_build_repo_tree_uses_repository_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "src").mkdir()
            (root / "src" / "model.py").write_text("class BertClassifier: pass", encoding="utf-8")
            (root / "README.md").write_text("Sentiment analysis", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "ignored.js").write_text("ignored", encoding="utf-8")

            tree, file_count, truncated = build_repo_tree(root)

            self.assertFalse(truncated)
            self.assertEqual(file_count, 2)
            self.assertEqual([entry["name"] for entry in tree], ["src", "README.md"])
            self.assertEqual(tree[0]["children"][0]["name"], "model.py")


if __name__ == "__main__":
    unittest.main()
