# backend/app/schemas/api_spec.py

from typing import Any, Dict, Optional
from pydantic import BaseModel


class APISpecUpload(BaseModel):
    spec: Dict[str, Any]
    name: str
    description: str = ""
    response_fixture: Optional[Dict[str, Any]] = None


class APISpecResponse(BaseModel):
    id: str
    name: str
    status: str
    endpoints_count: int


class DemoRunRequest(BaseModel):
    preset_id: str = "baseline"
