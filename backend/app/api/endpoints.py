# backend/app/api/endpoints.py
#
# Passive Portfolio API endpoints:
#  - Demo presets powered by saved mock response fixtures
#  - OpenAPI JSON/YAML upload & parsing
#  - Synchronous defensive workflow execution
#  - SQLite-backed scan history & report retrieval

import json
import yaml
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.database import delete_scan, get_scan, list_scans, save_report
from app.orchestrator import Orchestrator
from app.schemas.api_spec import APISpecResponse, APISpecUpload, DemoRunRequest
from app.services.mock_responses import (
    build_mock_fixture_for_spec,
    list_demo_presets,
    load_preset_bundle,
)
from app.services.spec_parser import SpecParser

router = APIRouter()
spec_parser = SpecParser()
orchestrator = Orchestrator()


@router.get("/api/demo/presets")
def get_demo_presets():
    return {"presets": list_demo_presets()}


@router.post("/api/demo/run")
def run_demo_preset(body: DemoRunRequest = DemoRunRequest()):
    try:
        bundle = load_preset_bundle(body.preset_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    spec = bundle["spec"]
    response_fixture = bundle["response_fixture"]
    parsed_data = spec_parser.parse_spec(spec)
    spec_id = spec_parser.store_spec(
        bundle["preset"]["label"],
        spec,
        parsed_data,
        response_fixture=response_fixture,
    )
    report = orchestrator.run_all(parsed_data, response_fixture=response_fixture)
    save_report(spec_id, report)

    return {
        "status": "completed",
        "spec_id": spec_id,
        "preset": bundle["preset"],
        "result": report,
    }


@router.get("/api/scans")
def get_scan_history():
    return list_scans(limit=100)


@router.get("/api/scans/{scan_id}/report")
def get_scan_report(scan_id: str):
    scan = get_scan(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    if not scan.get("report"):
        raise HTTPException(status_code=404, detail="Report not yet generated")
    return scan["report"]


@router.delete("/api/scans/{scan_id}")
def remove_scan(scan_id: str):
    deleted = delete_scan(scan_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Scan not found")
    return {"status": "deleted", "id": scan_id}


@router.post("/api/specs/upload", response_model=APISpecResponse)
def upload_api_spec(upload: APISpecUpload):
    try:
        parsed_data = spec_parser.parse_spec(upload.spec)
        fixture = upload.response_fixture or build_mock_fixture_for_spec(parsed_data)
        spec_id = spec_parser.store_spec(
            upload.name,
            upload.spec,
            parsed_data,
            response_fixture=fixture,
        )
        return APISpecResponse(
            id=spec_id,
            name=upload.name,
            status="parsed",
            endpoints_count=parsed_data["total_endpoints"],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing spec: {e}")


@router.post("/api/specs/upload-file")
async def upload_spec_file(file: UploadFile = File(...)):
    if not file.filename.endswith((".json", ".yaml", ".yml")):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file format '{file.filename}'. "
                "Only .json, .yaml, and .yml are accepted."
            ),
        )

    content = await file.read()
    try:
        if file.filename.endswith(".json"):
            spec = json.loads(content)
        else:
            spec = yaml.safe_load(content)

        parsed_data = spec_parser.parse_spec(spec)
        fixture = build_mock_fixture_for_spec(parsed_data)
        spec_id = spec_parser.store_spec(
            file.filename,
            spec,
            parsed_data,
            response_fixture=fixture,
        )
        return {
            "id": spec_id,
            "name": file.filename,
            "status": "parsed",
            "endpoints": parsed_data["total_endpoints"],
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/specs/{spec_id}")
def get_spec(spec_id: str):
    scan = get_scan(spec_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Spec not found")
    return scan["parsed_data"]


@router.post("/api/run/{spec_id}")
def run_agents(spec_id: str):
    scan = get_scan(spec_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Spec not found")

    parsed_data = scan["parsed_data"]
    fixture = scan.get("response_fixture") or build_mock_fixture_for_spec(parsed_data)
    result = orchestrator.run_all(parsed_data, response_fixture=fixture)
    save_report(spec_id, result)
    return {"status": "completed", "result": result}
