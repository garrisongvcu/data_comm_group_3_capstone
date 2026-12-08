import json
import os
import uuid
from typing import Any, Dict
import httpx
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Campus Assistant Coordinator")

IT_MCP_URL = os.environ.get(
    "IT_MCP_URL",
    "https://it-helpdesk-mcp-960480986809.us-east4.run.app/mcp",
)


class AskRequest(BaseModel):
    question: str
    student_alias: str = "synthetic_student_01"


async def call_mcp_tool(client: httpx.AsyncClient, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    payload = {
        "jsonrpc": "2.0",
        "id": f"mcp-{uuid.uuid4().hex[:8]}",
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments,
        },
    }
    resp = await client.post(IT_MCP_URL, json=payload, timeout=15.0)
    resp.raise_for_status()
    body = resp.json()
    if "error" in body:
        return {"error": body["error"]}
    result = body.get("result", {})
    if isinstance(result, dict) and "structuredContent" in result:
        return result["structuredContent"]
    text = result.get("content", [{}])[0].get("text", "{}")
    try:
        return json.loads(text)
    except Exception:
        return {"raw": text}


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "phase": "2"}


@app.post("/ask")
async def ask(req: AskRequest) -> Dict[str, Any]:
    async with httpx.AsyncClient() as client:
        kb_data = await call_mcp_tool(
            client,
            "search_kb_solutions",
            {"query": req.question},
        )
        ticket_data = await call_mcp_tool(
            client,
            "create_support_ticket",
            {
                "student_alias": req.student_alias,
                "category": "IT Helpdesk",
                "summary": req.question,
            },
        )

    return {
        "question": req.question,
        "student_alias": req.student_alias,
        "it_solutions": kb_data,
        "draft_ticket": ticket_data,
    }
