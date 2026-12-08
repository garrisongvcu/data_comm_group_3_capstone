import os
from typing import Any, Dict, List
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="course-materials-mcp")

# Synthetic textbook catalog & 6-month price history (no real records or purchases)
BOOKS_BY_COURSE: Dict[str, List[Dict[str, Any]]] = {
    "Information Systems 610": [
        {
            "isbn": "978-0130000610",
            "title": "Enterprise Systems & Architecture (Practice Edition)",
            "required": True,
        }
    ],
    "Information Systems 640": [
        {
            "isbn": "978-0130000640",
            "title": "Data Communications & Distributed Systems (Practice Edition)",
            "required": True,
        }
    ],
}

PRICE_HISTORY: Dict[str, Dict[str, Any]] = {
    "978-0130000610": {
        "six_month_low_usd": 42.00,
        "six_month_high_usd": 128.00,
        "current_buy_usd": 115.00,
        "current_rent_term_usd": 44.00,
        "recommendation": "Rent for the term (suggest/compare only; no purchase executed).",
    },
    "978-0130000640": {
        "six_month_low_usd": 38.00,
        "six_month_high_usd": 119.00,
        "current_buy_usd": 108.00,
        "current_rent_term_usd": 39.00,
        "recommendation": "Rent for the term (suggest/compare only; no purchase executed).",
    },
}


def get_course_books(courses: List[str]) -> Dict[str, Any]:
    items = []
    for course in courses:
        books = BOOKS_BY_COURSE.get(
            course,
            [
                {
                    "isbn": "978-0130000000",
                    "title": f"General Course Reader for {course} (Practice)",
                    "required": False,
                }
            ],
        )
        items.append({"course": course, "books": books})
    return {"courses": items}


def get_price_history_and_deals(isbn: str) -> Dict[str, Any]:
    pricing = PRICE_HISTORY.get(
        isbn,
        {
            "six_month_low_usd": 35.00,
            "six_month_high_usd": 95.00,
            "current_buy_usd": 85.00,
            "current_rent_term_usd": 35.00,
            "recommendation": "Compare rental vs. used copy before deciding.",
        },
    )
    return {"isbn": isbn, **pricing}


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Any = 1
    method: str
    params: Dict[str, Any] = {}


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "course-materials-mcp"}


@app.post("/mcp")
def mcp_endpoint(req: JsonRpcRequest) -> Dict[str, Any]:
    if req.method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "course-materials-mcp", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }
    if req.method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "tools": [
                    {"name": "get_course_books", "description": "Look up textbooks and ISBNs for courses."},
                    {"name": "get_price_history_and_deals", "description": "Compare 6-month buy vs. rent prices."},
                ]
            },
        }
    if req.method == "tools/call":
        tool_name = req.params.get("name")
        args = req.params.get("arguments", {})
        if tool_name == "get_course_books":
            data = get_course_books(courses=list(args.get("courses", [])))
        elif tool_name == "get_price_history_and_deals":
            data = get_price_history_and_deals(isbn=str(args.get("isbn", "")))
        else:
            return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"}}
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {"content": [{"type": "text", "text": str(data)}], "structuredContent": data},
        }
    return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": f"Method not found: {req.method}"}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
