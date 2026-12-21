import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from skills import extract_skills  # noqa: E402


class TestExtract(unittest.TestCase):
    def test_basic(self):
        got = extract_skills("Experience with Python, PyTorch and Docker.")
        self.assertEqual(got, ["Docker", "PyTorch", "Python"])

    def test_no_partial_words(self):
        # NoSQL is not SQL, JavaScript is not Java
        self.assertEqual(extract_skills("NoSQL and JavaScript"), [])

    def test_cplusplus(self):
        self.assertIn("C++", extract_skills("Strong C++ skills"))

    def test_rag_needs_capitals_but_full_name_works(self):
        self.assertIn("RAG", extract_skills("Build RAG pipelines"))
        self.assertIn("RAG", extract_skills("Retrieval-Augmented Generation"))
        self.assertNotIn("RAG", extract_skills("a rag doll"))

    def test_telecom(self):
        got = extract_skills("5G and 6G wireless research with OFDM and MIMO")
        for s in ["5G", "6G", "Wireless", "OFDM", "MIMO", "Research"]:
            self.assertIn(s, got)

    def test_empty(self):
        self.assertEqual(extract_skills(""), [])
        self.assertEqual(extract_skills(None), [])


if __name__ == "__main__":
    unittest.main()
