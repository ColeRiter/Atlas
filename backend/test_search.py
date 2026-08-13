import os
import tempfile
import unittest
from pathlib import Path

from search import FileIndexer, RAGPipeline


class TestFileIndexer(unittest.TestCase):
    def test_indexer_discovers_supported_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            (temp_path / "resume.txt").write_text("I built a React app for Overwatch analytics.", encoding="utf-8")
            (temp_path / "notes.md").write_text("Machine learning notes about TensorFlow and MNIST.", encoding="utf-8")
            (temp_path / ".git").mkdir()
            (temp_path / ".git" / "config").write_text("secret", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])

            paths = {entry.path for entry in indexer.entries}
            self.assertIn(str(temp_path / "resume.txt"), paths)
            self.assertIn(str(temp_path / "notes.md"), paths)
            self.assertNotIn(str(temp_path / ".git" / "config"), paths)

    def test_search_matches_resume_query(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            (temp_path / "resume_2024.txt").write_text("Overwatch API project summary and backend design.", encoding="utf-8")
            (temp_path / "project.txt").write_text("This is unrelated to games.", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])
            results = indexer.search("resume overwatch api", top=5)

            self.assertTrue(results)
            self.assertEqual(results[0].name, "resume_2024.txt")

    def test_rag_pipeline_uses_context(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            file_path = temp_path / "project.md"
            file_path.write_text("The project uses Flask and a React frontend for the Overwatch API.", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])
            pipeline = RAGPipeline(indexer=indexer)
            response = pipeline.answer_question("Where did I write about the Overwatch API project?")

            self.assertIn("Overwatch", response["answer"])
            self.assertTrue(response["sources"])


if __name__ == "__main__":
    unittest.main()
