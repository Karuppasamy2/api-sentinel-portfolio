# backend/app/config.py
#
# Central configuration for API Sentinel (Portfolio Edition).

import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

logger = logging.getLogger(__name__)

GROQ_MODEL_PRIMARY = "llama-3.3-70b-versatile"
GROQ_MODEL_FALLBACK = "llama-3.1-8b-instant"
GROQ_MODEL = os.getenv("GROQ_MODEL", GROQ_MODEL_PRIMARY)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower().strip()

logger.info(f"[Config] LLM provider: {LLM_PROVIDER}")
