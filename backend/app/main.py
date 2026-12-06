# backend/app/main.py

import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv(os.path.join(os.path.dirname(__file__), "../../.env"))

from app.api.endpoints import router
from app.api.streaming import stream_router
from app.database import init_db

app = FastAPI(
    title="API Sentinel (Portfolio Edition)",
    description="Passive OpenAPI specification, response header, and cookie review platform.",
    version="1.0.0",
)

ALLOWED_ORIGINS_ENV = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").strip()
if ALLOWED_ORIGINS_ENV == "*":
    ALLOWED_ORIGINS = ["*"]
    ALLOW_CREDENTIALS = False
else:
    ALLOWED_ORIGINS = [o.strip() for o in ALLOWED_ORIGINS_ENV.split(",") if o.strip()]
    ALLOW_CREDENTIALS = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=ALLOW_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(stream_router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def root():
    return {
        "message": "API Sentinel (Portfolio Edition)",
        "version": "1.0.0",
        "mode": "passive_mock_review",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
