import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict
import httpx
from fastapi import FastAPI
from pydantic import BaseModel

from security import auth_headers_for

app = FastAPI(title="IT Helpdesk Specialist")
AGENT_CARD = json.loads((Path(__file__).parent / "agent.json").read_text())
IT_MCP_URL = os.environ.get(
    "IT_MCP_URL",
    "https://it-helpdesk-mcp-960480986809.us-east4.run.app/mcp",
)
FALLBACK_CONTACT = "IT Support Center at (804) 828-2227"


async def call_mcp(client: httpx.AsyncClient, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    headers = await auth_headers_for(IT_MCP_URL)
    resp = await client.post(
        IT_MCP_URL,
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": f"mcp-{uuid.uuid4().hex[:8]}",
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        },
        timeout=10.0,
    )
    resp.raise_for_status()
    body = resp.json()
    res = body.get("result", {})
    if isinstance(res, dict) and "structuredContent" in res:
        return res["structuredContent"]
    text = res.get("content", [{}])[0].get("text", "{}")
    return json.loads(text)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "agent": "it-helpdesk-specialist"}


@app.get("/.well-known/agent.json")
@app.get("/agent.json")
def get_agent_card() -> Dict[str, Any]:
    return AGENT_CARD


class A2ARequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Any = "req-1"
    method: str
    params: Dict[str, Any] = {}


@app.post("/a2a")
async def a2a_endpoint(req: A2ARequest) -> Dict[str, Any]:
    if req.jsonrpc != "2.0":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32600, "message": "Invalid JSON-RPC version"}}
    if req.method != "troubleshoot_it_issue":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": f"Method not found: {req.method}"}}

    query = str(req.params.get("query", ""))
    student_alias = str(req.params.get("student_alias", "synthetic_student_01"))

    try:
        async with httpx.AsyncClient() as client:
            kb = await call_mcp(client, "search_kb_solutions", {"query": query})
            ticket = await call_mcp(
                client,
                "create_support_ticket",
                {"student_alias": student_alias, "category": "IT Helpdesk", "summary": query},
            )
        return {"jsonrpc": "2.0", "id": req.id, "result": {"kb": kb, "draft_ticket": ticket, "fallback_used": False}}
    except Exception as exc:
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "kb": {"matches": []},
                "draft_ticket": None,
                "fallback_used": True,
                "message": f"Tool temporarily unavailable ({type(exc).__name__}); contact {FALLBACK_CONTACT}.",
            },
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
