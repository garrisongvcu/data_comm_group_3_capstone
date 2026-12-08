import os
import re
from typing import Any
from urllib.parse import urlparse
import httpx

SENSITIVE_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    (re.compile(r"\bV\d{8}\b", re.IGNORECASE), "[REDACTED_STUDENT_ID]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD_OR_ACCT]"),
    (re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|ssn)\s*[:=]\s*\S+"), "[REDACTED_CREDENTIAL]"),
    (re.compile(r"(?i)\b(hipaa|diagnosis|prescription|medical\s+record)\b"), "[REDACTED_HEALTH_REF]"),
]


def redact_sensitive_data(obj: Any) -> Any:
    """Recursively redact sensitive/private data patterns before data leaves the system."""
    if isinstance(obj, str):
        redacted = obj
        for pattern, replacement in SENSITIVE_PATTERNS:
            redacted = pattern.sub(replacement, redacted)
        return redacted
    if isinstance(obj, list):
        return [redact_sensitive_data(item) for item in obj]
    if isinstance(obj, dict):
        return {k: redact_sensitive_data(v) for k, v in obj.items()}
    return obj


def _audience_for_url(target_url: str) -> str:
    parsed = urlparse(target_url)
    return f"{parsed.scheme}://{parsed.netloc}"


async def get_id_token(target_url: str) -> str | None:
    """Fetch an OIDC identity token from the Cloud Run metadata server."""
    if os.environ.get("DISABLE_OIDC_AUTH", "").lower() == "true":
        return None
    audience = _audience_for_url(target_url)
    metadata_url = (
        "http://metadata.google.internal/computeMetadata/v1/instance/"
        f"service-accounts/default/identity?audience={audience}&format=full"
    )
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                metadata_url,
                headers={"Metadata-Flavor": "Google"},
                timeout=3.0,
            )
            if resp.status_code == 200:
                return resp.text.strip()
    except Exception:
        pass
    return None


async def auth_headers_for(target_url: str) -> dict[str, str]:
    token = await get_id_token(target_url)
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}
