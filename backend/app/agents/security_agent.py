# backend/app/agents/security_agent.py
#
# Passive OpenAPI Specification Review Agent.
# Inspects parsed OpenAPI metadata for authorization, authentication,
# data exposure, and rate-limiting design gaps without sending requests.

import logging

logger = logging.getLogger(__name__)

USER_SCOPED_PARAMS = (
    "user", "account", "profile", "customer", "member",
    "order", "invoice", "payment", "cart", "note", "id",
)

RATE_LIMIT_KEYWORDS = (
    "login", "auth", "session", "token", "search", "password", "reset",
)

SENSITIVE_KEYWORDS = (
    "users", "accounts", "orders", "profiles", "payments",
    "invoices", "customers", "members", "notes",
)


class SecurityAgent:

    def run(self, parsed_data: dict, planner_result: dict = None) -> dict:
        endpoints = parsed_data.get("endpoints", [])
        auth_config = parsed_data.get("auth", {})
        auth_type = auth_config.get("type", "none")

        planner_high_risk = set()
        if planner_result:
            plan = planner_result.get("plan", {})
            for ep in plan.get("high_risk_endpoints", []):
                planner_high_risk.add(ep.get("path", ""))

        raw_findings = []

        for ep in endpoints:
            path = ep["path"]
            method = ep["method"]
            has_param = "{" in path and "}" in path
            has_auth = ep.get("auth_required", auth_type != "none")

            # OWASP API1: Object-Level Authorization Review
            if has_param:
                param_name = path.split("{")[1].split("}")[0].lower()
                user_scoped = any(kw in param_name for kw in USER_SCOPED_PARAMS)

                if has_auth:
                    confidence = "LOW"
                elif user_scoped:
                    confidence = "MEDIUM"
                else:
                    confidence = "LOW"

                if path in planner_high_risk and confidence == "LOW" and not has_auth:
                    confidence = "MEDIUM"

                raw_findings.append({
                    "endpoint": path,
                    "method": method,
                    "risk_type": "Object-Level Authorization Review (BOLA)",
                    "vulnerability": "Object-Level Authorization Review (BOLA)",
                    "owasp_category": "OWASP API1:2023",
                    "severity": "MEDIUM" if not has_auth else "LOW",
                    "confidence": confidence,
                    "detection_type": "STATIC",
                    "description": (
                        f"Endpoint accepts object identifier '{{{param_name}}}'. "
                        "Verify server-side ownership checks ensure callers can only access authorized records."
                    ),
                    "_dedup_key": (path, "BOLA"),
                })

            # OWASP API2: Authentication Scheme Coverage
            if method in ("POST", "PUT", "PATCH", "DELETE") and not has_auth:
                raw_findings.append({
                    "endpoint": path,
                    "method": method,
                    "risk_type": "Missing OpenAPI Security Requirement",
                    "vulnerability": "Missing OpenAPI Security Requirement",
                    "owasp_category": "OWASP API2:2023",
                    "severity": "MEDIUM",
                    "confidence": "MEDIUM",
                    "detection_type": "STATIC",
                    "description": (
                        f"{method} endpoint has no authentication scheme declared in the OpenAPI spec. "
                        "Declare and enforce authentication for state-changing operations."
                    ),
                    "_dedup_key": (path, method, "AUTH"),
                })

            # OWASP API3: Response Filtering / Data Exposure Review
            if method == "GET" and any(kw in path.lower() for kw in SENSITIVE_KEYWORDS):
                raw_findings.append({
                    "endpoint": path,
                    "method": method,
                    "risk_type": "Response Field Filtering Review",
                    "vulnerability": "Response Field Filtering Review",
                    "owasp_category": "OWASP API3:2023",
                    "severity": "LOW",
                    "confidence": "LOW",
                    "detection_type": "STATIC",
                    "description": (
                        "GET endpoint returns user or resource data. Ensure response schemas "
                        "exclude internal or sensitive attributes via explicit DTO allowlists."
                    ),
                    "_dedup_key": (path, "DATA_EXPOSURE"),
                })

            # OWASP API4: Rate Limiting Policy Review
            if any(kw in path.lower() for kw in RATE_LIMIT_KEYWORDS):
                raw_findings.append({
                    "endpoint": path,
                    "method": method,
                    "risk_type": "Rate-Limiting Policy Review",
                    "vulnerability": "Rate-Limiting Policy Review",
                    "owasp_category": "OWASP API4:2023",
                    "severity": "LOW",
                    "confidence": "LOW",
                    "detection_type": "STATIC",
                    "description": (
                        "Endpoint handles authentication, session, or search operations. "
                        "Confirm gateway or middleware rate-limiting and lockout policies are enforced."
                    ),
                    "_dedup_key": (path, method, "RATE_LIMIT"),
                })

        confidence_rank = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
        seen: dict = {}

        for f in raw_findings:
            key = f.pop("_dedup_key")
            existing = seen.get(key)
            if existing is None:
                seen[key] = f
            elif confidence_rank.get(f["confidence"], 0) > confidence_rank.get(existing["confidence"], 0):
                methods = existing.get("affected_methods", [existing["method"]])
                if f["method"] not in methods:
                    methods.append(f["method"])
                f["affected_methods"] = methods
                seen[key] = f
            else:
                methods = existing.setdefault("affected_methods", [existing["method"]])
                if f["method"] not in methods:
                    methods.append(f["method"])

        findings = list(seen.values())
        critical_count = len([f for f in findings if f.get("severity") == "CRITICAL"])
        high_count = len([f for f in findings if f.get("severity") == "HIGH"])
        medium_count = len([f for f in findings if f.get("severity") == "MEDIUM"])
        low_count = len([f for f in findings if f.get("severity") == "LOW"])

        logger.info(f"[SecurityAgent] Completed passive spec review: {len(findings)} findings")

        return {
            "agent": "security",
            "status": "completed",
            "total_findings": len(findings),
            "critical_count": critical_count,
            "high_count": high_count,
            "medium_count": medium_count,
            "low_count": low_count,
            "findings": findings,
        }
