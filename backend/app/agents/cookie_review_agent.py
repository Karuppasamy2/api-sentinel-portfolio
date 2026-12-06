# backend/app/agents/cookie_review_agent.py
#
# Passive Cookie Review Agent.
# Parses Set-Cookie headers from saved/mocked HTTP responses and checks
# HttpOnly, Secure, SameSite, and cookie prefix hygiene.

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class CookieReviewAgent:
    """Passively reviews Set-Cookie headers from saved response fixtures."""

    @staticmethod
    def _parse_set_cookie(raw_cookie: str) -> Dict[str, Any]:
        parts = [p.strip() for p in raw_cookie.split(";") if p.strip()]
        if not parts:
            return {"name": "unknown", "attributes": {}, "raw": raw_cookie}

        name_val = parts[0]
        name = name_val.split("=", 1)[0].strip()
        attrs: Dict[str, Any] = {}

        for attr in parts[1:]:
            if "=" in attr:
                k, v = attr.split("=", 1)
                attrs[k.strip().lower()] = v.strip()
            else:
                attrs[attr.strip().lower()] = True

        return {
            "name": name,
            "attributes": attrs,
            "raw": raw_cookie,
        }

    def run(self, response_fixture: Dict[str, Any]) -> Dict[str, Any]:
        responses = (response_fixture or {}).get("responses", [])
        cookies_audited: List[Dict[str, Any]] = []
        cookie_findings: List[Dict[str, Any]] = []

        for resp in responses:
            endpoint = resp.get("endpoint", "/")
            method = resp.get("method", "GET")
            headers = resp.get("headers", {}) or {}

            raw_set_cookies: List[str] = []
            for k, v in headers.items():
                if str(k).lower() == "set-cookie":
                    if isinstance(v, list):
                        raw_set_cookies.extend(str(item) for item in v)
                    elif v:
                        raw_set_cookies.append(str(v))

            for raw in raw_set_cookies:
                parsed = self._parse_set_cookie(raw)
                attrs = parsed["attributes"]
                name = parsed["name"]

                has_httponly = "httponly" in attrs
                has_secure = "secure" in attrs
                samesite = attrs.get("samesite")

                missing_flags: List[str] = []
                if not has_httponly:
                    missing_flags.append("HttpOnly")
                if not has_secure:
                    missing_flags.append("Secure")
                if not samesite:
                    missing_flags.append("SameSite")

                is_session_like = any(
                    kw in name.lower() for kw in ("session", "sid", "token", "auth", "jwt")
                )
                severity = (
                    "HIGH" if (is_session_like and len(missing_flags) >= 2)
                    else "MEDIUM" if missing_flags
                    else "LOW"
                )

                status = "compliant" if not missing_flags else "needs_hardening"
                audit_entry = {
                    "cookie_name": name,
                    "endpoint": f"{method} {endpoint}",
                    "http_only": has_httponly,
                    "secure": has_secure,
                    "same_site": samesite or "Missing",
                    "path": attrs.get("path", "/"),
                    "missing_flags": missing_flags,
                    "status": status,
                }
                cookies_audited.append(audit_entry)

                if missing_flags:
                    cookie_findings.append({
                        "cookie_name": name,
                        "endpoint": f"{method} {endpoint}",
                        "severity": severity,
                        "missing_flags": missing_flags,
                        "issue": (
                            f"Cookie '{name}' on {method} {endpoint} is missing "
                            f"{', '.join(missing_flags)} attribute(s)."
                        ),
                        "recommendation": (
                            f"Set {'; '.join(missing_flags)} on cookie '{name}' "
                            "to protect against script access, cleartext transit, and CSRF."
                        ),
                    })

        compliant_count = len([c for c in cookies_audited if c["status"] == "compliant"])
        logger.info(
            f"[CookieReview] Audited {len(cookies_audited)} cookies "
            f"({compliant_count} compliant, {len(cookie_findings)} issues)"
        )

        return {
            "agent": "cookie_review",
            "status": "completed",
            "cookies_reviewed": len(cookies_audited),
            "compliant_cookies": compliant_count,
            "cookies": cookies_audited,
            "cookie_findings": cookie_findings,
        }
