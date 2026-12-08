import json
import secrets
import time
from typing import Any, Dict


def new_traceparent() -> tuple[str, str]:
    trace_id = secrets.token_hex(16)
    span_id = secrets.token_hex(8)
    return f"00-{trace_id}-{span_id}-01", trace_id


def log_structured(severity: str, event: str, payload: Dict[str, Any]) -> None:
    entry = {
        "severity": severity,
        "event": event,
        **payload,
    }
    print(json.dumps(entry, default=str), flush=True)


class HopTimer:
    def __init__(self, hop_name: str, target_url: str, method: str, req_payload: Any) -> None:
        self.hop_name = hop_name
        self.target_url = target_url
        self.method = method
        self.req_bytes = len(json.dumps(req_payload, default=str).encode("utf-8"))
        self.start = time.perf_counter()

    def finish(self, resp_payload: Any, status_code: int = 200, error: str | None = None) -> Dict[str, Any]:
        duration_ms = round((time.perf_counter() - self.start) * 1000.0, 2)
        resp_bytes = len(json.dumps(resp_payload, default=str).encode("utf-8"))
        return {
            "hop": self.hop_name,
            "target_url": self.target_url,
            "method": self.method,
            "status_code": status_code,
            "duration_ms": duration_ms,
            "request_bytes": self.req_bytes,
            "response_bytes": resp_bytes,
            "total_message_bytes": self.req_bytes + resp_bytes,
            "error": error,
        }
