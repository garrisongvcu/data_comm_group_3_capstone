import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

app = FastAPI(title="Academic Advising Specialist")
BASE_DIR = Path(__file__).parent
AGENT_CARD = json.loads((BASE_DIR / "agent.json").read_text())
CATALOG_DATA = json.loads((BASE_DIR / "courses_and_prereqs.json").read_text())
SIMULATE_DELAY_SEC = float(os.environ.get("SIMULATE_DELAY_SEC", "0"))


def _lookup_catalog_course(full_name: str) -> Dict[str, Any] | None:
    for c in CATALOG_DATA.get("courses", []):
        label = f"{c['subject']} {c['course_number']}"
        if label.lower() == full_name.lower():
            return c
    return None


def compute_advising_plan(student_profile: Dict[str, Any], course_history: List[Dict[str, Any]], target_term: str) -> Dict[str, Any]:
    completed = {
        f"{c.get('subject', '').strip()} {str(c.get('course_number', '')).strip()}".strip()
        for c in course_history
    }
    recommended: List[str] = []
    notes = ["Advisory suggestion only; confirm degree audit with your advisor."]

    if "Information Systems 520" in completed and "Information Systems 610" not in completed:
        recommended.append("Information Systems 610")
        notes.append("Prerequisite Information Systems 520 satisfied for Information Systems 610.")
    if "Information Systems 610" in completed and "Information Systems 640" not in completed:
        recommended.append("Information Systems 640")
    if "Information Systems 544" in completed and "Information Systems 636" not in completed:
        recommended.append("Information Systems 636")
    if not recommended:
        recommended.append("Information Systems 610")

    section_details = []
    for course_name in recommended:
        entry = _lookup_catalog_course(course_name)
        if entry:
            sections = entry.get("sections", [])
            open_sections = [s for s in sections if s.get("seats_available", 0) > 0]
            if not open_sections and sections:
                notes.append(f"{course_name} ({entry['title']}) currently has 0 open seats in {target_term}; consider open electives such as Information Systems 602 or 617.")
            section_details.append({
                "course": course_name,
                "title": entry["title"],
                "credits": entry["credits"],
                "sections": sections,
            })

    return {
        "major": student_profile.get("major", "Information Systems"),
        "target_term": target_term,
        "recommended_courses": recommended,
        "catalog_sections": section_details,
        "notes": notes,
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "agent": "academic-advising-specialist", "catalog_courses": str(len(CATALOG_DATA.get("courses", [])))}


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

    if SIMULATE_DELAY_SEC > 0:
        await asyncio.sleep(SIMULATE_DELAY_SEC)

    method = data.get("method")
    params = data.get("params") or {}
    if method != "plan_degree_sequence":
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

    plan = compute_advising_plan(
        student_profile=params.get("student_profile", {}),
        course_history=params.get("course_history", []),
        target_term=str(params.get("target_term", "Spring 2027")),
    )
    return {"jsonrpc": "2.0", "id": req_id, "result": plan}


@app.post("/stream")
async def stream_advising(req: A2ARequest) -> StreamingResponse:
    async def event_generator():
        profile = req.params.get("student_profile", {})
        history = req.params.get("course_history", [])
        target_term = str(req.params.get("target_term", "Spring 2027"))

        yield f"event: status\ndata: {json.dumps({'id': req.id, 'stage': 'checking_prerequisites', 'term': target_term})}\n\n"
        await asyncio.sleep(0.15)

        plan = compute_advising_plan(profile, history, target_term)
        yield f"event: term_plan\ndata: {json.dumps({'id': req.id, 'stage': 'term_ready', 'plan': plan})}\n\n"
        await asyncio.sleep(0.1)

        yield f"event: done\ndata: {json.dumps({'id': req.id, 'jsonrpc': '2.0', 'result': plan})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
