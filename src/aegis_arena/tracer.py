from __future__ import annotations
import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict


class TraceLogger:
    """OpenTelemetry-style JSONL span logger for agent observability."""

    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.trace_id = uuid.uuid4().hex

    def log_span(
        self,
        name: str,
        attributes: Dict[str, Any],
        duration_ms: float = 0.0,
        status: str = "OK",
    ) -> None:
        span = {
            "trace_id": self.trace_id,
            "span_id": uuid.uuid4().hex[:16],
            "timestamp_ns": time.time_ns(),
            "name": name,
            "duration_ms": round(duration_ms, 2),
            "status": status,
            "attributes": attributes,
        }
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(span) + "\n")
