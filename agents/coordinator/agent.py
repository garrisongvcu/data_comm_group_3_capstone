import asyncio
import json
import os
import uuid
from typing import Any, Dict, List, Optional
import httpx
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from security import auth_headers_for, redact_sensitive_data

app = FastAPI(title="Campus Assistant Coordinator (Phase 4)")

ADVISING_URL = os.environ.get("ADVISING_URL", "http://localhost:8081")
IT_AGENT_URL = os.environ.get("IT_AGENT_URL", "http://localhost:8082")
BOOKSTORE_AGENT_URL = os.environ.get("BOOKSTORE_AGENT_URL", "http://localhost:8083")


class AskRequest(BaseModel):
    question: str
    student_alias: str = "synthetic_student_01"
    major: str = "Information Systems"
    course_history: List[Dict[str, str]] = [
        {"subject": "Information Systems", "course_number": "520", "grade": "B"}
    ]
    target_term: str = "Spring 2027"


def detect_intents(question: str) -> Dict[str, bool]:
    q = question.lower()
    wants_it = any(k in q for k in ["wi-fi", "wifi", "password", "login", "canvas", "ticket", "it ", "laptop", "2fa", "duo"])
    wants_advising = any(k in q for k in ["take", "course", "class", "advising", "major", "prereq", "prerequisite", "term", "spring", "fall", "schedule"])
    wants_books = any(k in q for k in ["book", "textbook", "bookstore", "rent", "buy", "isbn", "materials"])

    if wants_books and not wants_advising:
        wants_advising = True
    if not (wants_it or wants_advising or wants_books):
        wants_it = wants_advising = wants_books = True

    return {"it": wants_it, "advising": wants_advising, "books": wants_books}


async def a2a_call(client: httpx.AsyncClient, base_url: str, method: str, params: Dict[str, Any], req_id: str) -> Dict[str, Any]:
    endpoint = f"{base_url.rstrip('/')}/a2a"
    headers = await auth_headers_for(endpoint)
    payload = {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": method,
        "params": params,
    }
    resp = await client.post(endpoint, json=payload, headers=headers, timeout=15.0)
    resp.raise_for_status()
    body = resp.json()
    if "error" in body:
        return {"error": body["error"]}
    return body.get("result", {})


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "phase": "4"}


@app.get("/cards")
async def discover_cards() -> Dict[str, Any]:
    targets = {
        "academic_advising": ADVISING_URL,
        "it_helpdesk": IT_AGENT_URL,
        "course_materials": BOOKSTORE_AGENT_URL,
    }
    cards: Dict[str, Any] = {}
    async with httpx.AsyncClient() as client:
        for name, url in targets.items():
            card_url = f"{url.rstrip('/')}/.well-known/agent.json"
            try:
                headers = await auth_headers_for(card_url)
                r = await client.get(card_url, headers=headers, timeout=5.0)
                r.raise_for_status()
                cards[name] = r.json()
            except Exception as exc:
                cards[name] = {"error": str(exc), "url": url}
    return redact_sensitive_data({"agent_cards": cards})


@app.post("/ask")
async def ask(req: AskRequest) -> Dict[str, Any]:
    clean_question = redact_sensitive_data(req.question)
    clean_alias = redact_sensitive_data(req.student_alias)
    intents = detect_intents(clean_question)
    hop_prefix = f"hop-{uuid.uuid4().hex[:6]}"

    it_result: Optional[Dict[str, Any]] = None
    advising_result: Optional[Dict[str, Any]] = None
    books_result: Optional[Dict[str, Any]] = None

    async with httpx.AsyncClient() as client:
        parallel_tasks = []
        task_keys = []

        if intents["it"]:
            task_keys.append("it")
            parallel_tasks.append(
                a2a_call(
                    client,
                    IT_AGENT_URL,
                    "troubleshoot_it_issue",
                    {"query": clean_question, "student_alias": clean_alias},
                    f"{hop_prefix}-it",
                )
            )
        if intents["advising"]:
            task_keys.append("advising")
            parallel_tasks.append(
                a2a_call(
                    client,
                    ADVISING_URL,
                    "plan_degree_sequence",
                    {
                        "student_profile": {"major": req.major},
                        "course_history": req.course_history,
                        "target_term": req.target_term,
                    },
                    f"{hop_prefix}-adv",
                )
            )

        if parallel_tasks:
            gathered = await asyncio.gather(*parallel_tasks, return_exceptions=True)
            for key, outcome in zip(task_keys, gathered):
                if isinstance(outcome, Exception):
                    err = {"error": str(outcome)}
                    if key == "it":
                        it_result = err
                    elif key == "advising":
                        advising_result = err
                else:
                    if key == "it":
                        it_result = outcome
                    elif key == "advising":
                        advising_result = outcome

        if intents["books"]:
            courses = (advising_result or {}).get("recommended_courses") or ["Information Systems 610"]
            try:
                books_result = await a2a_call(
                    client,
                    BOOKSTORE_AGENT_URL,
                    "lookup_course_materials",
                    {"courses": courses},
                    f"{hop_prefix}-books",
                )
            except Exception as exc:
                books_result = {"error": str(exc)}

    response_payload = {
        "question": clean_question,
        "student_alias": clean_alias,
        "execution_order": {
            "parallel_stage": [k for k in ["it", "advising"] if intents[k]],
            "sequential_stage": ["course_materials"] if intents["books"] else [],
        },
        "it_helpdesk": it_result,
        "academic_advising": advising_result,
        "course_materials": books_result,
    }
    return redact_sensitive_data(response_payload)


@app.post("/ask/stream")
async def ask_stream(req: AskRequest) -> StreamingResponse:
    async def event_stream():
        stream_id = f"stream-{uuid.uuid4().hex[:6]}"
        clean_q = redact_sensitive_data(req.question)
        yield f"event: coordinator_start\ndata: {json.dumps({'id': stream_id, 'question': clean_q})}\n\n"

        stream_url = f"{ADVISING_URL.rstrip('/')}/stream"
        headers = await auth_headers_for(stream_url)
        async with httpx.AsyncClient() as client:
            async with client.stream(
                "POST",
                stream_url,
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": stream_id,
                    "method": "plan_degree_sequence",
                    "params": {
                        "student_profile": {"major": req.major},
                        "course_history": req.course_history,
                        "target_term": req.target_term,
                    },
                },
                timeout=20.0,
            ) as resp:
                async for line in resp.aiter_lines():
                    if line:
                        redacted_line = redact_sensitive_data(line)
                        yield f"{redacted_line}\n"
                yield "\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
