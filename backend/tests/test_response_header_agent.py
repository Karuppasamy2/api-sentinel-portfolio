import json
import unittest
from pathlib import Path

from app.agents.response_header_agent import ResponseHeaderReviewAgent

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


class TestResponseHeaderReviewAgent(unittest.TestCase):

    def test_baseline_fixture_identifies_missing_headers_and_cors(self):
        with open(FIXTURES_DIR / "demo_response_fixture.json", "r", encoding="utf-8") as f:
            fixture = json.load(f)

        result = ResponseHeaderReviewAgent().run(fixture)

        self.assertEqual(result["agent"], "response_header_review")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["responses_reviewed"], 3)
        self.assertEqual(result["security_score"], "1/6")
        self.assertIn("X-Content-Type-Options", result["security_headers"]["present"])
        self.assertIn("Strict-Transport-Security", result["security_headers"]["missing"])
        self.assertTrue(result["cors_misconfigured"])
        self.assertGreater(len(result["header_findings"]), 0)

    def test_hardened_fixture_scores_full_marks(self):
        with open(FIXTURES_DIR / "hardened_response_fixture.json", "r", encoding="utf-8") as f:
            fixture = json.load(f)

        result = ResponseHeaderReviewAgent().run(fixture)

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["security_score"], "6/6")
        self.assertEqual(result["security_headers"]["missing"], [])
        self.assertFalse(result["cors_misconfigured"])
        self.assertEqual(result["header_findings"], [])


if __name__ == "__main__":
    unittest.main()
