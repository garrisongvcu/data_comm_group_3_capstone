import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

app = FastAPI(title="Academic Advising Specialist")
AGENT_CARD = json.loads((Path(__file__).parent / "agent.json").read_text())


def compute_advising_plan(student_profile: Dict[str, Any], course_history: List[Dict[str, Any]], target_term: str) -> Dict[str, Any]:
    completed = {
        f"{c.get('subject', '').strip()} {str(c.get('course_number', '')).strip()}".strip()
        for c in course_history
    }
    recommended = []
    notes = ["Advisory suggestion only; confirm degree audit with your advisor."]

    if "Information Systems 520" in completed and "Information Systems 610" not in completed:
        recommended.append("Information Systems 610")
        notes.append("Prerequisite Information Systems 520 satisfied for Information Systems 610.")
    if "Information Systems 610" in completed and "Information Systems 640" not in completed:
        recommended.append("Information Systems 640")
    if not recommended:
        recommended.append("Information Systems 610")

    return {
        "major": student_profile.get("major", "Information Systems"),
        "target_term": target_term,
        "recommended_courses": recommended,
        "notes": notes,
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "agent": "academic-advising-specialist"}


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
def a2a_endpoint(req: A2ARequest) -> Dict[str, Any]:
    if req.jsonrpc != "2.0":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32600, "message": "Invalid JSON-RPC version"}}
    if req.method != "plan_degree_sequence":
        return {"jsonrpc": "2.0", "id": req.id, "error": {"code": -32601, "message": f"Method not found: {req.method}"}}

    plan = compute_advising_plan(
        student_profile=req.params.get("student_profile", {}),
        course_history=req.params.get("course_history", []),
        target_term=str(req.params.get("target_term", "Spring 2027")),
    )
    return {"jsonrpc": "2.0", "id": req.id, "result": plan}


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
