# backend/app/agents/planner_agent.py
#
# Defensive OpenAPI Review Planner.
# Summarizes the API surface, declared authentication patterns, and
# prioritized endpoints for passive specification and response review.

import json
import logging

from app.services.llm_service import LLMError, call_llm, parse_llm_json

logger = logging.getLogger(__name__)


class PlannerAgent:

    @staticmethod
    def _build_fallback_plan(parsed_data: dict) -> dict:
        endpoints = parsed_data.get("endpoints", [])
        title = parsed_data.get("title", "Unknown API")
        auth = parsed_data.get("auth", {})
        auth_type = auth.get("type", "none")

        priority_endpoints = []
        for ep in endpoints:
            path = ep["path"]
            method = ep["method"]
            reasons = []
            recommended_reviews = []

            if "{" in path:
                reasons.append("Parameterized resource path requires object-level authorization review")
                recommended_reviews.append("Object-level authorization check")

            if method in ("POST", "PUT", "PATCH", "DELETE") and not ep.get("auth_required", False):
                reasons.append("State-changing operation has no authentication scheme declared")
                recommended_reviews.append("Authentication scheme enforcement")

            admin_kw = ("admin", "manage", "internal", "system", "debug")
            if any(kw in path.lower() for kw in admin_kw):
                reasons.append("Administrative route requires strict role-based access control")
                recommended_reviews.append("Role-based access control review")

            if any(kw in path.lower() for kw in ("auth", "login", "session", "token")):
                reasons.append("Session or credential route requires header, cookie, and rate-limit review")
                recommended_reviews.append("Set-Cookie & rate-limit policy review")

            if reasons:
                level = "HIGH" if len(reasons) >= 2 else "MEDIUM"
                priority_endpoints.append({
                    "path": path,
                    "method": method,
                    "risk_level": level,
                    "risk_reasons": reasons,
                    "recommended_reviews": recommended_reviews,
                })

        priorities = []
        for ep in endpoints[:5]:
            reason = "Baseline specification coverage"
            if "{" in ep["path"]:
                reason = "Parameterized path — verify ownership authorization"
            elif ep["method"] in ("POST", "PUT", "DELETE", "PATCH"):
                reason = "State-changing operation — verify auth and input schema"
            priorities.append({
                "path": ep["path"],
                "method": ep["method"],
                "reason": reason,
            })

        param_count = len([e for e in endpoints if "{" in e["path"]])
        mutating_count = len([e for e in endpoints if e["method"] in ("POST", "PUT", "PATCH", "DELETE")])
        auth_note = (
            "No OpenAPI security scheme declared."
            if auth_type == "none"
            else f"Declared auth scheme: {auth_type}."
        )
        risk_summary = (
            f"{title} defines {len(endpoints)} endpoints, including "
            f"{param_count} parameterized paths and {mutating_count} state-changing operations. "
            f"{auth_note}"
        )

        governance_notes = []
        if param_count > 0:
            governance_notes.append(
                f"{param_count} parameterized endpoint(s) should enforce caller-to-resource ownership checks."
            )
        if auth_type == "none":
            governance_notes.append(
                "Add components.securitySchemes in OpenAPI so authentication requirements are explicit."
            )
        if not governance_notes:
            governance_notes.append("OpenAPI specification declares explicit security metadata.")

        return {
            "title": title,
            "risk_summary": risk_summary,
            "auth_pattern_detected": auth_type,
            "high_risk_endpoints": priority_endpoints,
            "testing_priorities": priorities,
            "business_logic_risks": governance_notes,
        }

    def run(self, parsed_data: dict) -> dict:
        endpoints = parsed_data.get("endpoints", [])
        title = parsed_data.get("title", "Unknown API")
        version = parsed_data.get("version", "1.0.0")
        base_url = parsed_data.get("base_url", "")

        system_prompt = (
            "You are a defensive API security architect.\n"
            "Analyze the OpenAPI specification and produce a passive review plan.\n"
            "Respond ONLY in valid JSON. Do not generate exploit payloads."
        )
        user_prompt = (
            f"API Title: {title}\nVersion: {version}\nBase URL: {base_url}\n"
            f"Endpoints:\n{json.dumps(endpoints[:8], indent=2)}\n\n"
            "Return JSON with keys: risk_summary, auth_pattern_detected, "
            "high_risk_endpoints, testing_priorities, business_logic_risks."
        )

        try:
            raw = call_llm([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ])
            result = parse_llm_json(raw, fallback=None)
            if isinstance(result, dict) and "risk_summary" in result:
                result.setdefault("title", title)
                return {
                    "agent": "planner",
                    "status": "completed",
                    "llm_used": True,
                    "plan": result,
                }
        except LLMError as e:
            logger.debug(f"[PlannerAgent] Using deterministic plan ({e})")

        fallback_plan = self._build_fallback_plan(parsed_data)
        return {
            "agent": "planner",
            "status": "completed",
            "llm_used": False,
            "plan": fallback_plan,
        }
