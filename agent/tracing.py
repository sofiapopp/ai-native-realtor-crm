"""JSONL tracing for CRM agent tool calls."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"
TRACE_FILE = LOGS_DIR / "trace.jsonl"


def reset_log() -> None:
    """Create the logs directory and clear the previous trace."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    TRACE_FILE.write_text("", encoding="utf-8")


def log_step(
    *,
    step: int,
    tool: str,
    arguments: dict[str, Any],
    result: Any = None,
    error: str | None = None,
    http_status: int | None = None,
    duration_ms: float | None = None,
) -> None:
    """Append one tool-call record to the JSONL trace."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(UTC).isoformat(),
        "step": step,
        "tool": tool,
        "arguments": arguments,
        "status": "error" if error else "success",
        "http_status": http_status,
        "duration_ms": duration_ms,
        "result": result,
        "error": error,
    }

    with TRACE_FILE.open("a", encoding="utf-8") as file:
        file.write(
            json.dumps(
                record,
                ensure_ascii=False,
                default=str,
            )
        )
        file.write("\n")