import json
import os
import tempfile
import unittest
from pathlib import Path

# Use an isolated temporary SQLite database during automated tests
_TEST_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TEST_DB.close()
os.environ["SENTINEL_DB_PATH"] = _TEST_DB.name
os.environ["LLM_PROVIDER"] = "none"

from fastapi.testclient import TestClient

from app.agents.cookie_review_agent import CookieReviewAgent
from app.main import app
from app.orchestrator import Orchestrator
from app.services.spec_parser import SpecParser

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


class TestDefensiveWorkflow(unittest.TestCase):

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(_TEST_DB.name)
        except OSError:
            pass

    def test_cookie_review_agent_flags_missing_attributes(self):
        with open(FIXTURES_DIR / "demo_response_fixture.json", "r", encoding="utf-8") as f:
            fixture = json.load(f)

        result = CookieReviewAgent().run(fixture)
        self.assertEqual(result["agent"], "cookie_review")
        self.assertEqual(result["cookies_reviewed"], 2)
        self.assertEqual(result["compliant_cookies"], 0)
        self.assertEqual(len(result["cookie_findings"]), 2)

    def test_orchestrator_runs_full_passive_pipeline(self):
        with open(FIXTURES_DIR / "demo_api_spec.json", "r", encoding="utf-8") as f:
            spec = json.load(f)
        with open(FIXTURES_DIR / "demo_response_fixture.json", "r", encoding="utf-8") as f:
            fixture = json.load(f)

        parsed = SpecParser().parse_spec(spec)
        report = Orchestrator().run_all(parsed, response_fixture=fixture)

        self.assertEqual(report["summary"]["mode"], "passive_mock_review")
        self.assertEqual(report["summary"]["endpoints_reviewed"], 6)
        self.assertEqual(report["summary"]["responses_reviewed"], 3)
        self.assertEqual(report["summary"]["cookies_reviewed"], 2)
        self.assertIn("header_review", report)
        self.assertIn("cookie_review", report)
        self.assertIn("recommendations", report)

    def test_fastapi_demo_and_upload_endpoints(self):
        with TestClient(app) as client:
            health = client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "healthy")

            presets = client.get("/api/demo/presets")
            self.assertEqual(presets.status_code, 200)
            self.assertEqual(len(presets.json()["presets"]), 2)

            demo_res = client.post("/api/demo/run", json={"preset_id": "baseline"})
            self.assertEqual(demo_res.status_code, 200)
            payload = demo_res.json()
            self.assertEqual(payload["status"], "completed")
            spec_id = payload["spec_id"]

            scans = client.get("/api/scans")
            self.assertEqual(scans.status_code, 200)
            self.assertTrue(any(s["id"] == spec_id for s in scans.json()))

            stream_res = client.post(f"/api/run/{spec_id}/stream")
            self.assertEqual(stream_res.status_code, 200)
            self.assertIn("scan_started", stream_res.text)
            self.assertIn("[DONE]", stream_res.text)


if __name__ == "__main__":
    unittest.main()
