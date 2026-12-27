import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from roles import normalize_title  # noqa: E402


class TestRoles(unittest.TestCase):
    def check(self, title, expected):
        self.assertEqual(normalize_title(title, "FALLBACK"), expected, title)

    def test_examples(self):
        self.check("Senior Machine Learning Engineer", "Machine Learning Engineer")
        self.check("Staff LLM Engineer (RAG)", "LLM / GenAI Engineer")
        self.check("Generative AI Developer", "LLM / GenAI Engineer")
        self.check("AI Agent Developer", "AI Agent Engineer")
        self.check("Data Scientist - Pricing", "Data Scientist")
        self.check("Research Scientist, Deep Learning", "AI Research Scientist")
        self.check("MLOps Engineer", "MLOps Engineer")
        self.check("Computer Vision Engineer", "Computer Vision Engineer")
        self.check("5G Wireless Systems Engineer", "Wireless Engineer")
        self.check("Wireless AI Research Engineer", "Telecom AI Engineer")
        self.check("Data Engineer (Spark)", "Data Engineer")
        self.check("Ingénieur IA", "AI Engineer")

    def test_fallback(self):
        self.check("Account Manager", "FALLBACK")
        self.check(None, "FALLBACK")

    def test_vision_not_inside_words(self):
        self.check("Supervision Officer", "FALLBACK")


    def test_unrelated_titles_have_no_role(self):
        from roles import match_role
        for t in ["Strategic Account Executive, London", "Acquisition Marketing Manager", "Technical Programme Manager"]:
            self.assertIsNone(match_role(t), t)

    def test_german_ai_title(self):
        self.check("KI-Workflow-Spezialist:in (m/w/d)", "AI Engineer")


if __name__ == "__main__":
    unittest.main()
