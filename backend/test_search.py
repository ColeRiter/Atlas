import tempfile
import unittest
from pathlib import Path

try:
    from .search import FileIndexer, RAGPipeline
except ImportError:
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

    def test_search_matches_metadata_only_resume(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            (temp_path / "Kevin_Resume.pdf").write_bytes(b"%PDF-1.7 fake pdf content")
            (temp_path / "notes.txt").write_text("This text file does not mention the target.", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])
            results = indexer.search("resume", top=5)

            self.assertTrue(results)
            self.assertEqual(results[0].name, "Kevin_Resume.pdf")
            self.assertIn("Matched by filename or path", results[0].snippet)

    def test_refresh_skips_unchanged_files_and_updates_changed_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            notes = temp_path / "notes.md"
            notes.write_text("Initial notes about React.", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])
            first_signature = indexer._signature_cache[str(notes)]
            first_chunk_ids = list(indexer.store.path_to_chunks[str(notes)])

            indexer.refresh([temp_path])
            self.assertEqual(first_signature, indexer._signature_cache[str(notes)])
            self.assertEqual(first_chunk_ids, indexer.store.path_to_chunks[str(notes)])

            notes.write_text("Updated notes about TensorFlow and MNIST.", encoding="utf-8")
            indexer.refresh([temp_path])

            self.assertNotEqual(first_signature, indexer._signature_cache[str(notes)])
            self.assertTrue(indexer.search("TensorFlow MNIST"))

    def test_semantic_search_finds_related_machine_learning_terms(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            (temp_path / "experiment.md").write_text("CNN experiments using TensorFlow on MNIST digits.", encoding="utf-8")
            (temp_path / "recipe.md").write_text("Dinner notes and grocery ideas.", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])
            results = indexer.search("machine learning project", top=5)

            self.assertTrue(results)
            self.assertEqual(results[0].name, "experiment.md")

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

    def test_file_summary_uses_selected_file_context(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            file_path = temp_path / "app.py"
            file_path.write_text("class GradeFlow:\n    pass\n\n# Tracks student assignment scores.", encoding="utf-8")

            indexer = FileIndexer()
            indexer.refresh([temp_path])
            pipeline = RAGPipeline(indexer=indexer)
            response = pipeline.summarize_file(str(file_path))

            self.assertIn("GradeFlow", response["answer"])
            self.assertEqual(response["sources"][0]["path"], str(file_path))


if __name__ == "__main__":
    unittest.main()
