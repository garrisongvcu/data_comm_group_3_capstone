import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from security import auth_headers_for

app = FastAPI(title="Course Materials Specialist")
AGENT_CARD = json.loads((Path(__file__).parent / "agent.json").read_text())
BOOKSTORE_MCP_URL = os.environ.get("BOOKSTORE_MCP_URL", "http://localhost:8080/mcp")


async def call_mcp(client: httpx.AsyncClient, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    headers = await auth_headers_for(BOOKSTORE_MCP_URL)
    resp = await client.post(
        BOOKSTORE_MCP_URL,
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
    return {"status": "ok", "agent": "course-materials-specialist"}


@app.get("/.well-known/agent.json")
@app.get("/agent.json")
def get_agent_card() -> Dict[str, Any]:
    return AGENT_CARD


@app.post("/a2a")
async def a2a_endpoint(raw_req: Request):
    raw_bytes = await raw_req.body()
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        return JSONResponse(
            status_code=400,
            content={
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            },
        )

    req_id = data.get("id") if isinstance(data, dict) else None
    if not isinstance(data, dict) or data.get("jsonrpc") != "2.0" or "method" not in data:
        return JSONResponse(
            status_code=400,
            content={
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32600, "message": "Invalid Request"},
            },
        )

    method = data.get("method")
    params = data.get("params") or {}
    if method != "lookup_course_materials":
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

    courses: List[str] = list(params.get("courses", []))
    async with httpx.AsyncClient() as client:
        books_resp = await call_mcp(client, "get_course_books", {"courses": courses})
        enriched = []
        for entry in books_resp.get("courses", []):
            course_books = []
            for b in entry.get("books", []):
                deals = await call_mcp(client, "get_price_history_and_deals", {"isbn": b["isbn"]})
                course_books.append({**b, "pricing": deals})
            enriched.append({
                "course": entry.get("course"),
                "status": entry.get("status", "listed"),
                "note": entry.get("note", ""),
                "books": course_books,
            })

    return {"jsonrpc": "2.0", "id": req_id, "result": {"materials": enriched}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
