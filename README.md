# API Sentinel (Portfolio Edition)

API Sentinel is a passive API security review platform built with a **React** dashboard and a **FastAPI + LangGraph** backend. It parses OpenAPI/Swagger specifications, evaluates saved mock HTTP responses for security header and cookie hygiene, and produces a structured defensive report—without generating exploits or sending live probes against target services.

---

## Project Overview

- **OpenAPI Specification Parsing**: Extracts endpoints, HTTP methods, path parameters, and declared security schemes from OpenAPI 3.x and Swagger 2.0 documents (`.json`, `.yaml`, `.yml`).
- **Passive Security Review**: Flags object-level authorization review candidates, missing OpenAPI security declarations, response filtering opportunities, and rate-limiting policy gaps.
- **Passive Header & Cookie Review**: Audits saved mock HTTP response snapshots for recommended security headers (`Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`), permissive CORS headers, version disclosure headers, and `Set-Cookie` attributes (`HttpOnly`, `Secure`, `SameSite`).
- **Mock-Response Demo Mode**: Ships with baseline and hardened fixture bundles in `backend/fixtures/` so the end-to-end demo runs locally offline with zero API keys or target services.
- **Structured Reporting & History**: Stores scans and reports in local SQLite (`backend/sentinel.db` at runtime) and supports JSON report export from the React UI.

---

## Architecture

### Defensive Multi-Agent Pipeline

```text
OpenAPI Spec + Saved Response Fixture
                 │
                 ▼
         [ planner ]                 (PlannerAgent: surface summary & review priorities)
                 │
                 ▼
         [ security ]                (SecurityAgent: passive OpenAPI design review)
                 │
                 ▼
   [ response_header_review ]        (ResponseHeaderReviewAgent: passive header & CORS audit)
                 │
                 ▼
      [ cookie_review ]              (CookieReviewAgent: passive Set-Cookie flag audit)
                 │
                 ▼
      [ llm_analysis ]               (Optional LLM summary; deterministic fallback offline)
                 │
                 ▼
          [ report ]                 (ReportGenerator: unified report + recommendations)
```

### Repository Structure

```text
api-sentinel-portfolio/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── fixtures/
│   │   ├── demo_api_spec.json
│   │   ├── demo_response_fixture.json
│   │   ├── hardened_api_spec.json
│   │   └── hardened_response_fixture.json
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_defensive_workflow.py
│   │   └── test_response_header_agent.py
│   └── app/
│       ├── config.py
│       ├── database.py
│       ├── main.py
│       ├── orchestrator.py
│       ├── agents/
│       │   ├── planner_agent.py
│       │   ├── security_agent.py
│       │   ├── response_header_agent.py
│       │   └── cookie_review_agent.py
│       ├── api/
│       │   ├── endpoints.py
│       │   └── streaming.py
│       ├── reporting/
│       │   └── report_generator.py
│       ├── schemas/
│       │   └── api_spec.py
│       └── services/
│           ├── llm_service.py
│           ├── mock_responses.py
│           └── spec_parser.py
└── frontend/
    ├── .env.example
    ├── .gitignore
    ├── package.json
    ├── public/
    └── src/
        ├── App.js
        ├── App.test.js
        ├── index.js
        └── setupTests.js
```

### Key API Routes

| Method & Path | Purpose |
| --- | --- |
| `GET /health` | Backend health check |
| `GET /api/demo/presets` | List available mock demo presets (`baseline`, `hardened`) |
| `POST /api/demo/run` | Run the defensive workflow on a saved OpenAPI spec + mock response fixture |
| `POST /api/specs/upload` | Upload OpenAPI JSON (with optional custom `response_fixture`) |
| `POST /api/specs/upload-file` | Upload an OpenAPI `.json`, `.yaml`, or `.yml` file |
| `POST /api/run/{spec_id}/stream` | Stream defensive workflow completion via SSE |
| `GET /api/scans` | List persisted review history |
| `GET /api/scans/{scan_id}/report` | Fetch a saved report |
| `DELETE /api/scans/{scan_id}` | Delete a saved review |

---

## Local Setup

### Prerequisites

- **Python** 3.11+ (verified with Python 3.12)
- **Node.js** 18+ and **npm**

### 1. Backend Setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -c "from app.database import init_db; init_db()"
```

*(Optional)* Copy `.env.example` to `.env` if you want to customize `ALLOWED_ORIGINS` or enable an optional LLM provider (`ollama`, `groq`, or `gemini`). By default (`LLM_PROVIDER=none`), the platform runs completely offline with deterministic summaries.

### 2. Frontend Setup

```powershell
cd frontend
npm install
```

*(Optional)* Copy `frontend/.env.example` to `frontend/.env.local` if you run the backend on a non-default port.

### 3. Start the Application

In Terminal 1 (Backend on port `8000`):

```powershell
cd backend
.\venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In Terminal 2 (Frontend on port `3000`):

```powershell
cd frontend
npm start
```

Open `http://localhost:3000` in your browser.

---

## Demo Steps

1. Start both the FastAPI backend (`http://127.0.0.1:8000`) and React dashboard (`http://localhost:3000`).
2. Click **▶ Baseline Mock Demo** in the **Defensive API Review Console**.
   - Loads `backend/fixtures/demo_api_spec.json` and `backend/fixtures/demo_response_fixture.json`.
   - Inspect the **Headers & Cookies** tab: note the `1/6` header score, missing headers (`Strict-Transport-Security`, `Content-Security-Policy`, etc.), wildcard CORS on `/health`, and the two `Set-Cookie` findings (`session_id` missing `Secure` and `SameSite`; `ui_theme` missing `HttpOnly` and `Secure`).
   - Switch to **OpenAPI Findings** to review static BOLA, missing auth, response filtering, and rate-limiting observations.
   - Switch to **Mock Responses** to view the exact saved response headers inspected by the passive agents.
3. Click **✓ Hardened Mock Demo**.
   - Loads `backend/fixtures/hardened_api_spec.json` and `backend/fixtures/hardened_response_fixture.json`.
   - Confirm the header score rises to `6/6` and the `__Host-session_id` cookie reports **Compliant**.
4. *(Optional)* Click **↑ Upload OpenAPI File** or **{ } Paste OpenAPI JSON** to parse your own OpenAPI spec and review it with synthesized mock responses, then click **↓ Export JSON** to download the report.

---

## How to Add an Agent

This walkthrough uses the passive **Response Header Review Agent** (`ResponseHeaderReviewAgent`) as the reference pattern for extending API Sentinel's defensive pipeline.

### 1. Where the Agent File Goes

Place each agent class in its own module under `backend/app/agents/`:

```text
backend/app/agents/response_header_agent.py
```

### 2. Input and Output Contract

Each agent exposes a synchronous `run(...)` method that accepts plain dictionaries and returns a JSON-serializable summary dict.

**Input (`response_fixture: dict`)** — matches `backend/fixtures/demo_response_fixture.json`:

```json
{
  "fixture_id": "cloudnotes-baseline",
  "service": "CloudNotes API (Mock Baseline Fixture)",
  "base_url": "https://api.cloudnotes.example",
  "responses": [
    {
      "endpoint": "/health",
      "method": "GET",
      "status_code": 200,
      "latency_ms": 42.5,
      "headers": {
        "Content-Type": "application/json",
        "X-Content-Type-Options": "nosniff",
        "Access-Control-Allow-Origin": "*"
      }
    }
  ]
}
```

**Output (`dict`)**:

```json
{
  "agent": "response_header_review",
  "status": "completed",
  "service": "CloudNotes API (Mock Baseline Fixture)",
  "responses_reviewed": 3,
  "avg_latency_ms": 74.57,
  "security_score": "1/6",
  "security_headers": {
    "present": ["X-Content-Type-Options"],
    "missing": [
      "Strict-Transport-Security",
      "Content-Security-Policy",
      "X-Frame-Options",
      "Referrer-Policy",
      "Permissions-Policy"
    ]
  },
  "cors_misconfigured": true,
  "header_findings": [
    {
      "check": "security_header:Strict-Transport-Security",
      "severity": "MEDIUM",
      "endpoint": "*",
      "issue": "Missing Strict-Transport-Security response header in saved response fixture."
    }
  ]
}
```

### 3. Register the Agent in the Defensive Workflow

1. **Add a state field and node** in `backend/app/orchestrator.py`:

   ```python
   from app.agents.response_header_agent import ResponseHeaderReviewAgent

   class ScanState(TypedDict):
       parsed_data: dict[str, Any]
       response_fixture: dict[str, Any]
       planner_result: dict[str, Any]
       security_result: dict[str, Any]
       header_review_result: dict[str, Any]
       cookie_review_result: dict[str, Any]
       llm_analysis: str
       final_report: dict[str, Any]

   def response_header_node(state: ScanState) -> ScanState:
       result = ResponseHeaderReviewAgent().run(state.get("response_fixture", {}))
       return {**state, "header_review_result": result}
   ```

2. **Wire the node into `build_graph()`** in `backend/app/orchestrator.py`:

   ```python
   graph.add_node("response_header_review", response_header_node)
   graph.add_edge("security", "response_header_review")
   graph.add_edge("response_header_review", "cookie_review")
   ```

3. **Surface the output in `report_node()` and `ReportGenerator`** (`backend/app/reporting/report_generator.py`) so the findings and recommendations appear in the `/api/demo/run` and `/api/run/{spec_id}/stream` payloads and in the React dashboard.

### 4. Test the Agent with a Saved Response Fixture

`backend/tests/test_response_header_agent.py` loads `backend/fixtures/demo_response_fixture.json` and `backend/fixtures/hardened_response_fixture.json` directly—no running server or network access required.

Run the agent unit tests from `backend/`:

```powershell
cd backend
python -m unittest tests.test_response_header_agent -v
```

Run the full backend test suite (agent tests + LangGraph orchestrator + FastAPI endpoints):

```powershell
cd backend
python -m unittest discover -s tests -v
```
