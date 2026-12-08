import asyncio
import json
import os
import time
import uuid
from typing import Any, Dict, List, Optional
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from security import auth_headers_for, redact_sensitive_data
from telemetry import HopTimer, log_structured, new_traceparent

app = FastAPI(title="Campus Assistant Coordinator (Phase 6)")

ADVISING_URL = os.environ.get("ADVISING_URL", "http://localhost:8081")
IT_AGENT_URL = os.environ.get("IT_AGENT_URL", "http://localhost:8082")
BOOKSTORE_AGENT_URL = os.environ.get("BOOKSTORE_AGENT_URL", "http://localhost:8083")
A2A_TIMEOUT_SEC = float(os.environ.get("A2A_TIMEOUT_SEC", "3.5"))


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


async def a2a_call_traced(
    client: httpx.AsyncClient,
    hop_name: str,
    base_url: str,
    method: str,
    params: Dict[str, Any],
    req_id: str,
    traceparent: str,
    timeout_sec: float = A2A_TIMEOUT_SEC,
) -> tuple[Dict[str, Any], Dict[str, Any]]:
    endpoint = f"{base_url.rstrip('/')}/a2a"
    payload = {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": method,
        "params": params,
    }
    timer = HopTimer(hop_name, endpoint, method, payload)
    headers = await auth_headers_for(endpoint)
    headers["traceparent"] = traceparent

    try:
        resp = await client.post(endpoint, json=payload, headers=headers, timeout=timeout_sec)
        status = resp.status_code
        resp.raise_for_status()
        body = resp.json()
        if "error" in body:
            hop_stat = timer.finish(body, status_code=status, error=str(body["error"]))
            return {"error": body["error"], "timed_out": False}, hop_stat
        result = body.get("result", {})
        hop_stat = timer.finish(body, status_code=status)
        return result, hop_stat
    except httpx.TimeoutException as exc:
        err_msg = f"A2A timeout after {timeout_sec}s ({type(exc).__name__})"
        hop_stat = timer.finish({"error": err_msg, "timed_out": True}, status_code=504, error=err_msg)
        log_structured("WARNING", "a2a_hop_timeout", {"hop": hop_name, "timeout_sec": timeout_sec, "error": err_msg})
        return {"error": err_msg, "timed_out": True}, hop_stat
    except Exception as exc:
        hop_stat = timer.finish({"error": str(exc)}, status_code=502, error=str(exc))
        return {"error": str(exc), "timed_out": False}, hop_stat


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "phase": "6", "a2a_timeout_sec": str(A2A_TIMEOUT_SEC)}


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
                r = await client.get(card_url, headers=headers, timeout=A2A_TIMEOUT_SEC)
                r.raise_for_status()
                cards[name] = r.json()
            except Exception as exc:
                cards[name] = {"error": str(exc), "url": url}
    return redact_sensitive_data({"agent_cards": cards})


@app.post("/ask")
async def ask(req: AskRequest, http_req: Request) -> Dict[str, Any]:
    req_start = time.perf_counter()
    incoming_tp = http_req.headers.get("traceparent")
    if incoming_tp:
        traceparent = incoming_tp
        trace_id = incoming_tp.split("-")[1] if len(incoming_tp.split("-")) >= 2 else uuid.uuid4().hex
    else:
        traceparent, trace_id = new_traceparent()

    clean_question = redact_sensitive_data(req.question)
    clean_alias = redact_sensitive_data(req.student_alias)
    intents = detect_intents(clean_question)
    hop_prefix = f"hop-{uuid.uuid4().hex[:6]}"

    it_result: Optional[Dict[str, Any]] = None
    advising_result: Optional[Dict[str, Any]] = None
    books_result: Optional[Dict[str, Any]] = None
    hops: List[Dict[str, Any]] = []

    async with httpx.AsyncClient() as client:
        parallel_coros = []
        task_keys = []

        if intents["it"]:
            task_keys.append("it")
            parallel_coros.append(
                a2a_call_traced(
                    client,
                    "coordinator->it_helpdesk",
                    IT_AGENT_URL,
                    "troubleshoot_it_issue",
                    {"query": clean_question, "student_alias": clean_alias},
                    f"{hop_prefix}-it",
                    traceparent,
                )
            )
        if intents["advising"]:
            task_keys.append("advising")
            parallel_coros.append(
                a2a_call_traced(
                    client,
                    "coordinator->academic_advising",
                    ADVISING_URL,
                    "plan_degree_sequence",
                    {
                        "student_profile": {"major": req.major},
                        "course_history": req.course_history,
                        "target_term": req.target_term,
                    },
                    f"{hop_prefix}-adv",
                    traceparent,
                )
            )

        if parallel_coros:
            gathered = await asyncio.gather(*parallel_coros)
            for key, (res_data, hop_stat) in zip(task_keys, gathered):
                hops.append(hop_stat)
                if key == "it":
                    it_result = res_data
                elif key == "advising":
                    advising_result = res_data

        if intents["books"]:
            courses = (advising_result or {}).get("recommended_courses") or ["Information Systems 610"]
            books_data, books_hop = await a2a_call_traced(
                client,
                "coordinator->course_materials",
                BOOKSTORE_AGENT_URL,
                "lookup_course_materials",
                {"courses": courses},
                f"{hop_prefix}-books",
                traceparent,
            )
            hops.append(books_hop)
            books_result = books_data

    total_latency_ms = round((time.perf_counter() - req_start) * 1000.0, 2)
    total_msg_bytes = sum(h["total_message_bytes"] for h in hops)

    telemetry_summary = {
        "trace_id": trace_id,
        "traceparent": traceparent,
        "a2a_timeout_sec": A2A_TIMEOUT_SEC,
        "hop_count": len(hops),
        "total_latency_ms": total_latency_ms,
        "total_hop_message_bytes": total_msg_bytes,
        "hops": hops,
    }

    log_structured(
        "INFO",
        "coordinator_ask_completed",
        redact_sensitive_data(
            {
                "trace_id": trace_id,
                "student_alias": clean_alias,
                "hop_count": len(hops),
                "total_latency_ms": total_latency_ms,
                "total_hop_message_bytes": total_msg_bytes,
                "hops": hops,
            }
        ),
    )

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
        "telemetry": telemetry_summary,
    }
    return redact_sensitive_data(response_payload)


@app.post("/ask/stream")
async def ask_stream(req: AskRequest) -> StreamingResponse:
    async def event_stream():
        stream_id = f"stream-{uuid.uuid4().hex[:6]}"
        traceparent, trace_id = new_traceparent()
        clean_q = redact_sensitive_data(req.question)
        yield f"event: coordinator_start\ndata: {json.dumps({'id': stream_id, 'trace_id': trace_id, 'question': clean_q})}\n\n"

        stream_url = f"{ADVISING_URL.rstrip('/')}/stream"
        headers = await auth_headers_for(stream_url)
        headers["traceparent"] = traceparent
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
                        yield f"{redact_sensitive_data(line)}\n"
                yield "\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
