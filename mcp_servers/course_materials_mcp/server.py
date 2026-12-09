import json
import os
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="VCU Course Materials MCP Server")
BASE_DIR = Path(__file__).parent
BOOKSTORE_DATA = json.loads((BASE_DIR / "textbooks_and_prices.json").read_text())


def get_books_for_courses(courses: List[str]) -> Dict[str, Any]:
    results = []
    for query_course in courses:
        q_norm = query_course.strip().lower()
        matched = None
        for entry in BOOKSTORE_DATA.get("courses", []):
            c_norm = entry["course"].lower()
            short_code = c_norm.replace("information systems", "info")
            if q_norm == c_norm or q_norm == short_code or q_norm in c_norm:
                matched = entry
                break
        if matched:
            results.append(matched)
        else:
            results.append({
                "course": query_course,
                "status": "not_listed",
                "books": [],
                "note": "No bookstore listing found for this course; check VCU Barnes & Noble portal.",
            })
    return {
        "term": BOOKSTORE_DATA.get("term"),
        "source": BOOKSTORE_DATA.get("source"),
        "courses": results,
    }


def get_pricing_for_isbn(isbn: str) -> Dict[str, Any]:
    target = isbn.replace("-", "").strip()
    for entry in BOOKSTORE_DATA.get("courses", []):
        for book in entry.get("books", []):
            b_isbn = str(book.get("isbn", "")).replace("-", "").strip()
            if b_isbn == target:
                return {
                    "isbn": book["isbn"],
                    "title": book["title"],
                    "course": entry["course"],
                    "pricing_options": {
                        k: v for k, v in book.items()
                        if k.endswith("_usd") or k in ("print_rental_due", "bookstore_best_deal", "note")
                    },
                    "recommendation": f"{book.get('bookstore_best_deal', 'Compare rental vs. digital options')} (suggest/compare only; no purchase executed).",
                }
    return {
        "isbn": isbn,
        "recommendation": "ISBN not found in Spring 2027 staged catalog (suggest/compare only; no purchase executed).",
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "server": "course-materials-mcp", "courses": str(len(BOOKSTORE_DATA.get("courses", [])))}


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
                    {"name": "get_course_books", "description": "Look up required/recommended Spring 2027 VCU Bookstore materials"},
                    {"name": "get_price_history_and_deals", "description": "Compare print rental, digital rental, and purchase deals by ISBN"},
                ]
            },
        }

    if method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments") or {}
        if tool_name == "get_course_books":
            out = get_books_for_courses(list(args.get("courses", [])))
        elif tool_name == "get_price_history_and_deals":
            out = get_pricing_for_isbn(str(args.get("isbn", "")))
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
