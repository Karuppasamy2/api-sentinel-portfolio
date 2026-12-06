# backend/app/services/mock_responses.py
#
# Loads saved OpenAPI specs and HTTP response fixtures from backend/fixtures/
# so the portfolio demo runs passively without contacting live targets.

import json
from pathlib import Path
from typing import Any, Dict, List

FIXTURES_DIR = Path(__file__).resolve().parent.parent.parent / "fixtures"

DEMO_PRESETS: Dict[str, Dict[str, str]] = {
    "baseline": {
        "id": "baseline",
        "label": "CloudNotes API (Baseline Fixture)",
        "description": (
            "Demonstrates missing security headers, wildcard CORS, "
            "and incomplete Set-Cookie flags using saved mock responses."
        ),
        "spec_file": "demo_api_spec.json",
        "response_file": "demo_response_fixture.json",
    },
    "hardened": {
        "id": "hardened",
        "label": "CloudNotes API (Hardened Fixture)",
        "description": (
            "Demonstrates a hardened API profile with strict security headers, "
            "explicit auth schemes, and HttpOnly/Secure/SameSite cookies."
        ),
        "spec_file": "hardened_api_spec.json",
        "response_file": "hardened_response_fixture.json",
    },
}


def list_demo_presets() -> List[Dict[str, str]]:
    return [
        {
            "id": p["id"],
            "label": p["label"],
            "description": p["description"],
        }
        for p in DEMO_PRESETS.values()
    ]


def load_json_fixture(filename: str) -> Dict[str, Any]:
    path = FIXTURES_DIR / filename
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_preset_bundle(preset_id: str = "baseline") -> Dict[str, Any]:
    if preset_id not in DEMO_PRESETS:
        raise ValueError(f"Unknown demo preset: {preset_id!r}")

    preset = DEMO_PRESETS[preset_id]
    spec = load_json_fixture(preset["spec_file"])
    response_fixture = load_json_fixture(preset["response_file"])
    return {
        "preset": preset,
        "spec": spec,
        "response_fixture": response_fixture,
    }


def build_mock_fixture_for_spec(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build a deterministic mock response fixture for user-uploaded OpenAPI specs
    when no explicit response fixture file was supplied.
    """
    title = parsed_data.get("title", "Uploaded API")
    base_url = parsed_data.get("base_url", "https://api.example.invalid")
    endpoints = parsed_data.get("endpoints", [])

    responses = []
    for ep in endpoints[:5]:
        path = ep.get("path", "/")
        method = ep.get("method", "GET")
        headers: Dict[str, Any] = {
            "Content-Type": "application/json",
            "X-Content-Type-Options": "nosniff",
        }
        if "auth" in path.lower() or "login" in path.lower() or "session" in path.lower():
            headers["Set-Cookie"] = ["session_id=mock_demo_cookie; Path=/; HttpOnly"]
        if path == "/health":
            headers["Access-Control-Allow-Origin"] = "*"

        responses.append({
            "endpoint": path,
            "method": method,
            "status_code": 200,
            "latency_ms": 48.0,
            "headers": headers,
            "body_preview": {
                "mock": True,
                "endpoint": path,
                "note": "Synthesized mock response for passive portfolio review",
            },
        })

    if not responses:
        responses.append({
            "endpoint": "/",
            "method": "GET",
            "status_code": 200,
            "latency_ms": 35.0,
            "headers": {"Content-Type": "application/json"},
            "body_preview": {"mock": True},
        })

    return {
        "fixture_id": "synthesized-mock",
        "service": f"{title} (Mock Response Fixture)",
        "base_url": base_url,
        "captured_at": "mock-demo",
        "responses": responses,
    }
