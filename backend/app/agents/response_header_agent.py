# backend/app/agents/response_header_agent.py
#
# Passive Response Header Review Agent.
# Reviews saved or mocked HTTP response snapshots without sending live requests
# or executing active probes.

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

RECOMMENDED_SECURITY_HEADERS = [
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Content-Type-Options",
    "X-Frame-Options",
    "Referrer-Policy",
    "Permissions-Policy",
]


class ResponseHeaderReviewAgent:
    """
    Passive defensive agent that inspects saved HTTP response headers.

    Input:
        response_fixture: dict with shape:
            {
                "service": "...",
                "base_url": "https://...",
                "responses": [
                    {
                        "endpoint": "/health",
                        "method": "GET",
                        "status_code": 200,
                        "latency_ms": 42.5,
                        "headers": {"Content-Type": "application/json", ...}
                    }
                ]
            }

    Output:
        dict containing security_score ("X/6"), present/missing header lists,
        CORS/server-disclosure observations, latency stats, and structured findings.
    """

    def run(self, response_fixture: Dict[str, Any]) -> Dict[str, Any]:
        responses: List[Dict[str, Any]] = (response_fixture or {}).get("responses", [])
        if not responses:
            return {
                "agent": "response_header_review",
                "status": "skipped",
                "responses_reviewed": 0,
                "security_score": "0/6",
                "avg_latency_ms": None,
                "security_headers": {
                    "present": [],
                    "missing": list(RECOMMENDED_SECURITY_HEADERS),
                },
                "cors_misconfigured": False,
                "header_findings": [],
            }

        # Normalize header maps (case-insensitive lookup per saved response)
        normalized_responses = []
        latencies = []
        for resp in responses:
            raw_headers = resp.get("headers", {}) or {}
            lower_map = {str(k).lower(): v for k, v in raw_headers.items()}
            normalized_responses.append((resp, lower_map))
            if isinstance(resp.get("latency_ms"), (int, float)):
                latencies.append(float(resp["latency_ms"]))

        present_headers: List[str] = []
        missing_headers: List[str] = []
        header_findings: List[Dict[str, Any]] = []

        # 1. Core security headers (checked across captured responses)
        for header in RECOMMENDED_SECURITY_HEADERS:
            key = header.lower()
            found_values = [
                lower_map[key]
                for _, lower_map in normalized_responses
                if key in lower_map and str(lower_map[key]).strip()
            ]
            if found_values:
                present_headers.append(header)
                if key == "x-content-type-options" and str(found_values[0]).lower() != "nosniff":
                    header_findings.append({
                        "check": "header_value:X-Content-Type-Options",
                        "severity": "LOW",
                        "endpoint": "*",
                        "issue": (
                            f"X-Content-Type-Options is set to '{found_values[0]}' "
                            "instead of 'nosniff'."
                        ),
                    })
            else:
                missing_headers.append(header)
                header_findings.append({
                    "check": f"security_header:{header}",
                    "severity": "MEDIUM" if header in ("Strict-Transport-Security", "Content-Security-Policy") else "LOW",
                    "endpoint": "*",
                    "issue": f"Missing {header} response header in saved response fixture.",
                })

        # 2. Passive CORS header inspection
        cors_misconfigured = False
        for resp, lower_map in normalized_responses:
            acao = str(lower_map.get("access-control-allow-origin", "")).strip()
            if acao == "*":
                cors_misconfigured = True
                header_findings.append({
                    "check": "cors",
                    "severity": "MEDIUM",
                    "endpoint": resp.get("endpoint", "/"),
                    "issue": (
                        f"Wildcard Access-Control-Allow-Origin (*) observed on "
                        f"{resp.get('method', 'GET')} {resp.get('endpoint', '/')}."
                    ),
                })

        # 3. Passive server technology disclosure inspection
        for resp, lower_map in normalized_responses:
            for leak_hdr in ("server", "x-powered-by"):
                val = lower_map.get(leak_hdr)
                if val and any(ch.isdigit() for ch in str(val)):
                    header_findings.append({
                        "check": f"header_disclosure:{leak_hdr}",
                        "severity": "LOW",
                        "endpoint": resp.get("endpoint", "/"),
                        "issue": (
                            f"Header '{leak_hdr}: {val}' discloses runtime version "
                            f"on {resp.get('endpoint', '/')}."
                        ),
                    })

        score = len(present_headers)
        avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else None

        logger.info(
            f"[ResponseHeaderReview] Reviewed {len(responses)} mock responses — "
            f"score={score}/6, findings={len(header_findings)}"
        )

        return {
            "agent": "response_header_review",
            "status": "completed",
            "service": response_fixture.get("service", "API Service"),
            "responses_reviewed": len(responses),
            "avg_latency_ms": avg_latency,
            "security_score": f"{score}/{len(RECOMMENDED_SECURITY_HEADERS)}",
            "security_headers": {
                "present": present_headers,
                "missing": missing_headers,
            },
            "cors_misconfigured": cors_misconfigured,
            "header_findings": header_findings,
        }
