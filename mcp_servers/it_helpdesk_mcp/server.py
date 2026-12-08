import os
import uuid
from typing import Any, Dict, List
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="it-helpdesk-mcp")

KB_ARTICLES: List[Dict[str, Any]] = [
    {
        "id": "KB-101",
        "topic": "wifi",
        "keywords": ["wifi", "wi-fi", "safenet", "eduroam", "wireless", "connect"],
        "title": "Connecting to Campus SafeNet Wireless",
        "solution": (
            "Forget the guest wireless network, select the campus Wi-Fi network, "
            "sign in with your synthetic test ID, and verify automatic date/time sync."
        ),
    },
    {
        "id": "KB-102",
        "topic": "password",
        "keywords": ["password", "login", "locked", "reset", "mfa", "2fa"],
        "title": "Password Reset and Multi-Factor Troubleshooting",
        "solution": (
            "Use the self-service password reset flow or contact the IT Support Center "
            "at (804) 828-2227 if locked out."
        ),
    },
    {
        "id": "KB-103",
        "topic": "lms",
        "keywords": ["canvas", "lms", "course", "browser", "cookies"],
        "title": "Resolving Course Portal Login Issues",
        "solution": (
            "Clear site cookies, disable conflicting VPN or ad-blocker extensions, "
            "and retry in a fresh browser window."
        ),
    },
]


def search_kb_solutions(query: str) -> Dict[str, Any]:
    q = query.lower()
    matches = [
        article for article in KB_ARTICLES
        if any(kw in q for kw in article["keywords"])
    ]
    if not matches:
        matches = [KB_ARTICLES[0]]
    return {"matches": matches}


def create_support_ticket(student_alias: str, category: str, summary: str) -> Dict[str, Any]:
    ticket_id = f"DRAFT-IT-{uuid.uuid4().hex[:6].upper()}"
    return {
        "status": "drafted",
        "ticket_id": ticket_id,
        "student_alias": student_alias,
        "category": category,
        "summary": summary,
        "action_scope": "draft_only",
    }


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Any = 1
    method: str
    params: Dict[str, Any] = {}


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "it-helpdesk-mcp"}


@app.post("/mcp")
def mcp_endpoint(req: JsonRpcRequest) -> Dict[str, Any]:
    if req.method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "it-helpdesk-mcp", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }
    if req.method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "tools": [
                    {
                        "name": "search_kb_solutions",
                        "description": "Find troubleshooting articles for an IT issue.",
                    },
                    {
                        "name": "create_support_ticket",
                        "description": "Draft a support ticket using a synthetic student alias.",
                    },
                ]
            },
        }
    if req.method == "tools/call":
        tool_name = req.params.get("name")
        args = req.params.get("arguments", {})
        if tool_name == "search_kb_solutions":
            data = search_kb_solutions(query=str(args.get("query", "")))
        elif tool_name == "create_support_ticket":
            data = create_support_ticket(
                student_alias=str(args.get("student_alias", "synthetic_student_01")),
                category=str(args.get("category", "IT Helpdesk")),
                summary=str(args.get("summary", "")),
            )
        else:
            return {
                "jsonrpc": "2.0",
                "id": req.id,
                "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "content": [{"type": "text", "text": str(data)}],
                "structuredContent": data,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": req.id,
        "error": {"code": -32601, "message": f"Method not found: {req.method}"},
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
