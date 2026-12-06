# backend/app/api/streaming.py
#
# Server-Sent Events (SSE) streaming endpoint for running the defensive pipeline.

import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.database import save_report
from app.orchestrator import Orchestrator
from app.services.mock_responses import build_mock_fixture_for_spec
from app.services.spec_parser import SpecParser

stream_router = APIRouter()
spec_parser = SpecParser()
orchestrator = Orchestrator()


def _sse(agent: str, status: str, data: dict = None) -> str:
    payload = {"agent": agent, "status": status}
    if data:
        payload["data"] = data
    return f"data: {json.dumps(payload)}\n\n"


@stream_router.post("/api/run/{spec_id}/stream")
async def run_agents_stream(spec_id: str):
    scan = spec_parser.get_spec(spec_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Spec not found")

    parsed_data = scan["parsed_data"]
    fixture = scan.get("response_fixture") or build_mock_fixture_for_spec(parsed_data)

    async def generate():
        loop = asyncio.get_event_loop()
        try:
            yield _sse("scan", "scan_started", {
                "spec_id": spec_id,
                "message": "Defensive OpenAPI and passive fixture review started.",
            })

            result = await loop.run_in_executor(
                None,
                lambda: orchestrator.run_all(parsed_data, response_fixture=fixture),
            )
            save_report(spec_id, result)
            yield _sse("report", "completed", {"report": result})
        except Exception as e:
            yield _sse("error", "error", {"message": str(e)})
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
