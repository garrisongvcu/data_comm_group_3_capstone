import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="VCU IT Helpdesk MCP Server")
BASE_DIR = Path(__file__).parent
KB_DATA = json.loads((BASE_DIR / "it_kb_and_tickets.json").read_text())


def search_kb(query: str) -> Dict[str, Any]:
    tokens = {t.strip("?.!,;:") for t in query.lower().split() if len(t.strip("?.!,;:")) > 1}
    matches: List[Dict[str, Any]] = []
    for article in KB_DATA.get("kb_articles", []):
        kws = {k.lower() for k in article.get("keywords", [])}
        title_words = set(article.get("title", "").lower().split())
        score = len(tokens & (kws | title_words))
        if score > 0:
            matches.append({"score": score, **article})
    matches.sort(key=lambda x: x["score"], reverse=True)
    if not matches:
        matches = KB_DATA.get("kb_articles", [])[:1]
    return {
        "source": KB_DATA.get("source"),
        "support_center": KB_DATA.get("support_center"),
        "matches": matches,
    }


def draft_ticket(student_alias: str, category: str, summary: str) -> Dict[str, Any]:
    return {
        "status": "drafted",
        "ticket_id": f"DRAFT-IT-{uuid.uuid4().hex[:6].upper()}",
        "student_alias": student_alias,
        "category": category or "IT Helpdesk",
        "summary": summary,
        "action_scope": "draft_only",
        "escalation_info": KB_DATA.get("support_center"),
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "server": "it-helpdesk-mcp", "articles": str(len(KB_DATA.get("kb_articles", [])))}


@app.post("/mcp")
async def mcp_endpoint(raw_req: Request):
    raw_bytes = await raw_req.body()
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
        )

    req_id = data.get("id")
    method = data.get("method")
    params = data.get("params") or {}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {"name": "search_kb_solutions", "description": "Search staged VCU IT Knowledge Base articles"},
                    {"name": "create_support_ticket", "description": "Create a draft-only IT support ticket"},
                ]
            },
        }

    if method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments") or {}
        if tool_name == "search_kb_solutions":
            out = search_kb(str(args.get("query", "")))
        elif tool_name == "create_support_ticket":
            out = draft_ticket(
                str(args.get("student_alias", "synthetic_student_01")),
                str(args.get("category", "IT Helpdesk")),
                str(args.get("summary", "")),
            )
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Tool not found: {tool_name}"}}

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(out)}],
                "structuredContent": out,
            },
        }

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
