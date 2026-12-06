# backend/app/services/spec_parser.py
#
# Parses OpenAPI 3.x and Swagger 2.0 specifications into a normalized
# structure for passive review agents and persists scans in SQLite.

from typing import Any, Dict, Optional
from app.database import get_scan, save_scan


class SpecParser:

    @staticmethod
    def _extract_auth_summary(spec: Dict[str, Any]) -> Dict[str, Any]:
        """Extract declared authentication schemes from OpenAPI/Swagger."""
        schemes = {}
        if "components" in spec and isinstance(spec["components"], dict):
            schemes = spec["components"].get("securitySchemes", {}) or {}
        elif "securityDefinitions" in spec:
            schemes = spec.get("securityDefinitions", {}) or {}

        if not schemes:
            return {"type": "none", "schemes": []}

        scheme_names = list(schemes.keys())
        first = next(iter(schemes.values()), {})
        scheme_type = (first.get("scheme") or first.get("type") or "configured").lower()
        return {
            "type": scheme_type,
            "schemes": scheme_names,
        }

    def parse_spec(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """Parse an OpenAPI/Swagger dict and extract endpoints, auth, and metadata."""
        if not isinstance(spec, dict) or ("openapi" not in spec and "swagger" not in spec):
            raise ValueError("Invalid OpenAPI/Swagger specification")

        auth_info = self._extract_auth_summary(spec)
        global_security = spec.get("security", [])
        endpoints = []
        paths = spec.get("paths", {}) or {}

        for path, methods in paths.items():
            if not isinstance(methods, dict):
                continue
            is_id_based = "{" in path and "}" in path

            for method, details in methods.items():
                if method.upper() not in {"GET", "POST", "PUT", "DELETE", "PATCH"}:
                    continue
                if not isinstance(details, dict):
                    details = {}

                # Operation-level security overrides top-level security when present
                if "security" in details:
                    op_security = details.get("security") or []
                    has_operation_auth = len(op_security) > 0
                else:
                    has_operation_auth = len(global_security) > 0 or auth_info["type"] != "none"

                endpoints.append({
                    "path": path,
                    "method": method.upper(),
                    "summary": details.get("summary", ""),
                    "parameters": details.get("parameters", []),
                    "request_body": details.get("requestBody", {}),
                    "responses": list((details.get("responses") or {}).keys()),
                    "is_id_based": is_id_based,
                    "auth_required": has_operation_auth,
                })

        servers = spec.get("servers", [])
        base_url = ""
        if servers and isinstance(servers, list) and isinstance(servers[0], dict):
            base_url = servers[0].get("url", "")
        elif "host" in spec:
            scheme = "https" if "https" in spec.get("schemes", []) else "http"
            base_url = f"{scheme}://{spec['host']}{spec.get('basePath', '')}"

        data: Dict[str, Any] = {
            "endpoints": endpoints,
            "total_endpoints": len(endpoints),
            "title": spec.get("info", {}).get("title", "Unnamed API"),
            "version": spec.get("info", {}).get("version", "1.0.0"),
            "auth": auth_info,
        }
        if base_url:
            data["base_url"] = base_url.rstrip("/")
        return data

    def store_spec(
        self,
        name: str,
        spec: Dict[str, Any],
        parsed_data: Dict[str, Any],
        response_fixture: Optional[Dict[str, Any]] = None,
        owner_uid: str = "demo-user",
    ) -> str:
        return save_scan(
            name,
            spec,
            parsed_data,
            response_fixture=response_fixture,
            owner_uid=owner_uid,
        )

    def get_spec(
        self,
        spec_id: str,
        owner_uid: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        return get_scan(spec_id, owner_uid=owner_uid)
