"""Agent configuration."""

from __future__ import annotations

import os

from dotenv import load_dotenv
load_dotenv()


OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]
OPENROUTER_MODEL = os.environ["OPENROUTER_MODEL"]
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

CRM_API_URL = os.getenv(
    "CRM_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

CRM_API_EMAIL = os.environ["CRM_API_EMAIL"]
CRM_API_PASSWORD = os.environ["CRM_API_PASSWORD"]