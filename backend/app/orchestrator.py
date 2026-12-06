# backend/app/orchestrator.py
#
# Defensive Multi-Agent LangGraph Orchestrator.
# Pipeline:
#   planner -> security -> response_header_review -> cookie_review -> llm_analysis -> report -> END

from __future__ import annotations

from typing import Any, Optional, TypedDict
from langgraph.graph import END, StateGraph

from app.agents.cookie_review_agent import CookieReviewAgent
from app.agents.planner_agent import PlannerAgent
from app.agents.response_header_agent import ResponseHeaderReviewAgent
from app.agents.security_agent import SecurityAgent
from app.reporting.report_generator import ReportGenerator
from app.services.llm_service import LLMError, call_llm
from app.services.mock_responses import build_mock_fixture_for_spec


class ScanState(TypedDict):
    parsed_data: dict[str, Any]
    response_fixture: dict[str, Any]
    planner_result: dict[str, Any]
    security_result: dict[str, Any]
    header_review_result: dict[str, Any]
    cookie_review_result: dict[str, Any]
    llm_analysis: str
    final_report: dict[str, Any]


def planner_node(state: ScanState) -> ScanState:
    result = PlannerAgent().run(state["parsed_data"])
    return {**state, "planner_result": result}


def security_node(state: ScanState) -> ScanState:
    result = SecurityAgent().run(
        state["parsed_data"],
        planner_result=state.get("planner_result", {}),
    )
    return {**state, "security_result": result}


def response_header_node(state: ScanState) -> ScanState:
    result = ResponseHeaderReviewAgent().run(state.get("response_fixture", {}))
    return {**state, "header_review_result": result}


def cookie_review_node(state: ScanState) -> ScanState:
    result = CookieReviewAgent().run(state.get("response_fixture", {}))
    return {**state, "cookie_review_result": result}


def llm_analysis_node(state: ScanState) -> ScanState:
    title = state["parsed_data"].get("title", "API Service")
    endpoints = state["parsed_data"].get("endpoints", [])
    sec_findings = state["security_result"].get("findings", [])
    header_res = state.get("header_review_result", {})
    cookie_res = state.get("cookie_review_result", {})

    prompt = (
        "You are a defensive API security reviewer. Summarize the passive review results "
        "in 3 concise sections (Executive Summary, Key Observations, Top Remediations).\n"
        f"API: {title}\n"
        f"Endpoints: {len(endpoints)}\n"
        f"Spec Findings: {len(sec_findings)}\n"
        f"Header Security Score: {header_res.get('security_score', 'N/A')}\n"
        f"Missing Headers: {header_res.get('security_headers', {}).get('missing', [])}\n"
        f"Cookie Issues: {len(cookie_res.get('cookie_findings', []))}\n"
    )

    try:
        analysis = call_llm([{"role": "user", "content": prompt}])
        return {**state, "llm_analysis": analysis}
    except LLMError:
        missing = header_res.get("security_headers", {}).get("missing", [])
        cookie_issues = len(cookie_res.get("cookie_findings", []))
        fallback = (
            f"### Executive Summary\n"
            f"Passive review of **{title}** analyzed {len(endpoints)} OpenAPI endpoint(s) and "
            f"{header_res.get('responses_reviewed', 0)} saved mock response(s). "
            f"The review identified {len(sec_findings)} OpenAPI design consideration(s), "
            f"a response header score of **{header_res.get('security_score', 'N/A')}**, "
            f"and {cookie_issues} cookie hardening item(s).\n\n"
            f"### Key Observations\n"
            f"1. OpenAPI specification review flagged {len(sec_findings)} item(s) across authorization, "
            f"authentication declarations, response filtering, and rate-limiting.\n"
            f"2. Missing security headers in the mock responses: "
            f"{', '.join(missing) if missing else 'None'}.\n"
            f"3. Passive cookie inspection audited {cookie_res.get('cookies_reviewed', 0)} cookie(s), "
            f"with {cookie_res.get('compliant_cookies', 0)} fully compliant."
        )
        return {**state, "llm_analysis": fallback}


def report_node(state: ScanState) -> ScanState:
    agent_output = {
        "parsed_data": state["parsed_data"],
        "response_fixture": state["response_fixture"],
        "security": state["security_result"],
        "response_header_review": state["header_review_result"],
        "cookie_review": state["cookie_review_result"],
    }
    report = ReportGenerator().generate(agent_output)
    report["llm_analysis"] = state.get("llm_analysis", "")
    report["planner_assessment"] = state.get("planner_result", {}).get("plan", {})
    report["fixture_metadata"] = {
        "fixture_id": state["response_fixture"].get("fixture_id", "mock"),
        "service": state["response_fixture"].get("service", ""),
        "captured_at": state["response_fixture"].get("captured_at", ""),
    }
    return {**state, "final_report": report}


def build_graph() -> Any:
    graph = StateGraph(ScanState)

    graph.add_node("planner", planner_node)
    graph.add_node("security", security_node)
    graph.add_node("response_header_review", response_header_node)
    graph.add_node("cookie_review", cookie_review_node)
    graph.add_node("llm_analysis", llm_analysis_node)
    graph.add_node("report", report_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "security")
    graph.add_edge("security", "response_header_review")
    graph.add_edge("response_header_review", "cookie_review")
    graph.add_edge("cookie_review", "llm_analysis")
    graph.add_edge("llm_analysis", "report")
    graph.add_edge("report", END)

    return graph.compile()


_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


class Orchestrator:

    def run_all(
        self,
        parsed_data: dict,
        response_fixture: Optional[dict] = None,
    ) -> dict:
        fixture = response_fixture or build_mock_fixture_for_spec(parsed_data)
        initial_state: ScanState = {
            "parsed_data": parsed_data,
            "response_fixture": fixture,
            "planner_result": {},
            "security_result": {},
            "header_review_result": {},
            "cookie_review_result": {},
            "llm_analysis": "",
            "final_report": {},
        }
        final_state = get_graph().invoke(initial_state)
        return final_state["final_report"]
