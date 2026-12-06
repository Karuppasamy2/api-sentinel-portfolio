# backend/app/reporting/report_generator.py
#
# Assembles the structured defensive API review report from the
# LangGraph agent outputs (OpenAPI spec review, passive header review,
# passive cookie review, and mock response snapshots).

from typing import Any, Dict, List


class ReportGenerator:

    def generate(self, agent_output: Dict[str, Any]) -> Dict[str, Any]:
        security = agent_output.get("security", {})
        header_review = agent_output.get("response_header_review", {})
        cookie_review = agent_output.get("cookie_review", {})
        parsed_data = agent_output.get("parsed_data", {})
        response_fixture = agent_output.get("response_fixture", {})

        spec_findings: List[Dict[str, Any]] = security.get("findings", [])
        header_findings: List[Dict[str, Any]] = header_review.get("header_findings", [])
        cookie_findings: List[Dict[str, Any]] = cookie_review.get("cookie_findings", [])

        # Combine severities for high-level dashboard summary
        all_severities = (
            [f.get("severity", "LOW") for f in spec_findings]
            + [f.get("severity", "LOW") for f in header_findings]
            + [f.get("severity", "LOW") for f in cookie_findings]
        )

        critical_count = len([s for s in all_severities if s == "CRITICAL"])
        high_count = len([s for s in all_severities if s == "HIGH"])
        medium_count = len([s for s in all_severities if s == "MEDIUM"])
        low_count = len([s for s in all_severities if s == "LOW"])

        recommendations = self._build_recommendations(
            spec_findings, header_review, cookie_review
        )

        return {
            "summary": {
                "critical_risks": critical_count,
                "high_risks": high_count,
                "medium_risks": medium_count,
                "low_risks": low_count,
                "total_security_findings": len(spec_findings),
                "endpoints_reviewed": parsed_data.get("total_endpoints", 0),
                "responses_reviewed": header_review.get("responses_reviewed", 0),
                "cookies_reviewed": cookie_review.get("cookies_reviewed", 0),
                "header_security_score": header_review.get("security_score", "N/A"),
                "header_checks_ran": header_review.get("status") == "completed",
                "mode": "passive_mock_review",
            },
            "security_findings": spec_findings,
            "header_review": header_review,
            "cookie_review": cookie_review,
            "mock_responses": response_fixture.get("responses", []),
            "recommendations": recommendations,
        }

    @staticmethod
    def _build_recommendations(
        spec_findings: List[Dict[str, Any]],
        header_review: Dict[str, Any],
        cookie_review: Dict[str, Any],
    ) -> List[str]:
        recs_ordered: List[str] = []
        recs_seen = set()

        def add_rec(text: str) -> None:
            if text and text not in recs_seen:
                recs_seen.add(text)
                recs_ordered.append(text)

        rec_map = {
            "bola": "Enforce object-level authorization checks on every parameterized endpoint.",
            "object-level": "Enforce object-level authorization checks on every parameterized endpoint.",
            "security requirement": "Declare explicit authentication schemes in OpenAPI components.securitySchemes.",
            "filtering": "Use explicit response DTO allowlists to avoid exposing internal fields.",
            "rate-limiting": "Apply gateway or middleware rate limiting on authentication and lookup endpoints.",
        }

        for f in spec_findings:
            vuln = (f.get("vulnerability") or f.get("risk_type") or "").lower()
            for key, rec in rec_map.items():
                if key in vuln:
                    add_rec(rec)

        if header_review.get("cors_misconfigured"):
            add_rec("Restrict Access-Control-Allow-Origin to trusted origins instead of wildcard (*).")

        missing_headers = header_review.get("security_headers", {}).get("missing", [])
        if missing_headers:
            add_rec(
                f"Configure missing HTTP security headers: {', '.join(missing_headers)}."
            )

        for cf in cookie_review.get("cookie_findings", []):
            add_rec(cf.get("recommendation", ""))

        if not recs_ordered:
            add_rec("All passive OpenAPI, header, and cookie checks look healthy. Continue periodic reviews.")

        return recs_ordered
