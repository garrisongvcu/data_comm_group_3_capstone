# data_comm_group_3_capstone

## Setup
- Document GCP project setup, service identities, environment variables, and startup steps here.
- Use only fake student data (never real student records).

## Safety & Scope Rules
- Agents must not act on money, grades, or health data; they only read, suggest, or file tickets.
- Cite any outside code or docs used.

## Deliverables
- Architecture diagram and message-flow diagram (`docs/`)
- One-page A2A/MCP message log (`docs/message-log.md`)
- Final report (`docs/final-report.md`)


# Autonomous Multi-Agent Campus Assistant (`data_comm_group_3_capstone`)

**Team Members:** Gregory Garrison (`garrisongvcu`), Sam Lewis (`lewiss23-hub`)  
**Course:** VCU Data Communications Capstone  
**GCP Project ID:** `vcu-campus-multi-agent-group-3`  
**Region:** `us-east4` (Northern Virginia)  
**Coordinator Service URL:** `https://coordinator-960480986809.us-east4.run.app`

---

## 1. Why We Built This System for VCU Students

As Virginia Commonwealth University (VCU) students, answering a single everyday question—such as what classes to take next term, whether a required textbook is worth renting or buying, and how to fix a campus Wi-Fi issue—typically requires jumping across separate university portals (VCU Browse Classes, the VCU Knowledge Base, and the VCU Bookstore).

This project implements a distributed **Autonomous Multi-Agent Campus Assistant** on **Google Cloud Run** that unifies those workflows under one coordinated system tailored to VCU students, where specialized agents and **Model Context Protocol (MCP)** tool servers handle distinct campus domains while keeping recommendations practical, transparent, and strictly read-, suggest-, or draft-only:
- **Academic Advising Specialist** (`academic-advising-specialist`): Evaluates prerequisites and recommends Spring 2027 Information Systems courses and sections.
- **IT Helpdesk Specialist** (`it-helpdesk-specialist`): Searches staged public VCU IT Knowledge Base articles (`SafeNet Wireless`, `IT Support Center`, `Entra ID / DUO`) and creates draft-only support tickets via `it-helpdesk-mcp`.
- **Course Materials Specialist** (`course-materials-specialist`): Looks up required/recommended Spring 2027 VCU Bookstore materials and compares print rental, digital rental, and purchase pricing via `course-materials-mcp`.

---

## 2. Safety, Privacy, & Scope Rules

- **100% Synthetic Student Profiles:** All testing and demonstrations use fake/synthetic student aliases (`fake_student_101`, `synthetic_student_01`) and never access or store real student records.
- **Read / Suggest / Draft Only:** Agents strictly read staged reference catalogs, suggest options, or draft support tickets (`action_scope: "draft_only"`). They never execute financial transactions, modify grades, or handle health data.
- **Data Loss Prevention (DLP) Filter:** A recursive redaction filter in the Coordinator masks sensitive identifiers (`[REDACTED_SSN]`, `[REDACTED_STUDENT_ID]`, credentials, and long numeric account/card sequences) before payloads leave the Coordinator.
- **Citations & Attribution:** Built with Python 3.12, FastAPI, `httpx`, and `google-auth` following the open [Agent-to-Agent (A2A) Protocol](https://a2a-protocol.org/) and [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) JSON-RPC 2.0 specifications.

---

## 3. Repository Structure

```text
data_comm_group_3_capstone/
├── agents/
│   ├── coordinator/                 # Central router, DLP filter, OIDC auth, traceparent telemetry
│   └── specialists/
│       ├── academic_advising/       # Agent Card + Spring 2027 INFO catalog & SSE stream
│       ├── it_helpdesk/             # Agent Card + A2A endpoint calling it-helpdesk-mcp
│       └── course_materials/        # Agent Card + A2A endpoint calling course-materials-mcp
├── mcp_servers/
│   ├── it_helpdesk_mcp/             # MCP tools: search_kb_solutions, create_support_ticket
│   └── course_materials_mcp/        # MCP tools: get_course_books, get_price_history_and_deals
├── data/
│   ├── courses_and_prereqs.json     # Staged public VCU Spring 2027 INFO schedule & prerequisites
│   ├── it_kb_and_tickets.json       # Staged public VCU Knowledge Base (SafeNet & ITSC)
│   ├── textbooks_and_prices.json    # Staged Spring 2027 VCU Bookstore materials & pricing
│   └── synthetic_students.json      # Synthetic student test profiles
├── docs/                            # Diagrams, one-page A2A/MCP message log, and final report
├── infra/                           # Cloud Run and IAM reference configs
└── README.md

# Autonomous Multi-Agent Campus Assistant (`data_comm_group_3_capstone`)

**Team Members:** Gregory Garrison (`garrisongvcu`), Sam Lewis (`lewiss23-hub`)  
**Course:** VCU Data Communications Capstone  
**GCP Project ID:** `vcu-campus-multi-agent-group-3`  
**Region:** `us-east4` (Northern Virginia)  
**Coordinator Service URL:** `https://coordinator-960480986809.us-east4.run.app`

---

## 1. Why We Built This System for VCU Students

As Virginia Commonwealth University (VCU) students, answering a single everyday question—such as what classes to take next term, whether a required textbook is worth renting or buying, and how to fix a campus Wi-Fi issue—typically requires jumping across separate university portals (VCU Browse Classes, the VCU Knowledge Base, and the VCU Bookstore)[span_0](start_span)[span_0](end_span).

This project implements a distributed **Autonomous Multi-Agent Campus Assistant** on **Google Cloud Run** that unifies those workflows under one coordinated system tailored to VCU students, where specialized agents and **Model Context Protocol (MCP)** tool servers handle distinct campus domains while keeping recommendations practical, transparent, and strictly read-, suggest-, or draft-only[span_1](start_span)[span_1](end_span)[span_2](start_span)[span_2](end_span)[span_3](start_span)[span_3](end_span)[span_4](start_span)[span_4](end_span):
- **Academic Advising Specialist** (`academic-advising-specialist`): Evaluates prerequisites and recommends Spring 2027 Information Systems courses and sections[span_5](start_span)[span_5](end_span)[span_6](start_span)[span_6](end_span).
- **IT Helpdesk Specialist** (`it-helpdesk-specialist`): Searches staged public VCU IT Knowledge Base articles (`SafeNet Wireless`, `IT Support Center`, `Entra ID / DUO`) and creates draft-only support tickets via `it-helpdesk-mcp`[span_7](start_span)[span_7](end_span)[span_8](start_span)[span_8](end_span).
- **Course Materials Specialist** (`course-materials-specialist`): Looks up required/recommended Spring 2027 VCU Bookstore materials and compares print rental, digital rental, and purchase pricing via `course-materials-mcp`[span_9](start_span)[span_9](end_span)[span_10](start_span)[span_10](end_span).

---

## 2. Safety, Privacy, & Scope Rules

- **100% Synthetic Student Profiles:** All testing and demonstrations use fake/synthetic student aliases (`fake_student_101`, `synthetic_student_01`) and never access or store real student records[span_11](start_span)[span_11](end_span)[span_12](start_span)[span_12](end_span).
- **Read / Suggest / Draft Only:** Agents strictly read staged reference catalogs, suggest options, or draft support tickets (`action_scope: "draft_only"`). They never execute financial transactions, modify grades, or handle health data[span_13](start_span)[span_13](end_span)[span_14](start_span)[span_14](end_span).
- **Data Loss Prevention (DLP) Filter:** A recursive redaction filter in the Coordinator masks sensitive identifiers (`[REDACTED_SSN]`, `[REDACTED_STUDENT_ID]`, credentials, and long numeric account/card sequences) before payloads leave the Coordinator[span_15](start_span)[span_15](end_span)[span_16](start_span)[span_16](end_span).
- **Citations & Attribution:** Built with Python 3.12, FastAPI, `httpx`, and `google-auth` following the open [Agent-to-Agent (A2A) Protocol](https://a2a-protocol.org/) and [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) JSON-RPC 2.0 specifications[span_17](start_span)[span_17](end_span)[span_18](start_span)[span_18](end_span).

---

## 3. Repository Structure

```text
data_comm_group_3_capstone/
├── agents/
│   ├── coordinator/                 # Central router, DLP filter, OIDC auth, traceparent telemetry
│   └── specialists/
│       ├── academic_advising/       # Agent Card + Spring 2027 INFO catalog & SSE stream
│       ├── it_helpdesk/             # Agent Card + A2A endpoint calling it-helpdesk-mcp
│       └── course_materials/        # Agent Card + A2A endpoint calling course-materials-mcp
├── mcp_servers/
│   ├── it_helpdesk_mcp/             # MCP tools: search_kb_solutions, create_support_ticket
│   └── course_materials_mcp/        # MCP tools: get_course_books, get_price_history_and_deals
├── data/
│   ├── courses_and_prereqs.json     # Staged public VCU Spring 2027 INFO schedule & prerequisites
│   ├── it_kb_and_tickets.json       # Staged public VCU Knowledge Base (SafeNet & ITSC)
│   ├── textbooks_and_prices.json    # Staged Spring 2027 VCU Bookstore materials & pricing
│   └── synthetic_students.json      # Synthetic student test profiles
├── docs/                            # Diagrams, one-page A2A/MCP message log, and final report
├── infra/                           # Cloud Run and IAM reference configs
└── README.md
```


## 4. End-to-End Build & Implementation Summary (Phases 1–7)

### Phase 1: Plan & GCP Setup
- Configured GCP project `vcu-campus-multi-agent-group-3` in `us-east4` with billing budgets/alerts and enabled APIs: Cloud Run (`run.googleapis.com`), Cloud Logging (`logging.googleapis.com`), Cloud Trace (`cloudtrace.googleapis.com`), IAM (`iam.googleapis.com`), Artifact Registry (`artifactregistry.googleapis.com`), and Cloud Build (`cloudbuild.googleapis.com`).
- Provisioned dedicated least-privilege service accounts (`sa-coordinator`, `sa-advising`, `sa-it-helpdesk`, `sa-course-materials`, and `sa-mcp-servers`) and granted project collaboration access to `lewiss23@vcu.edu` (`roles/editor`, `roles/run.admin`, `roles/iam.serviceAccountUser`).

### Phase 2: One Agent & One Tool (`it-helpdesk-mcp` + Minimal Coordinator)
- Built and deployed `it-helpdesk-mcp` exposing JSON-RPC 2.0 `tools/list` and `tools/call` over HTTPS (`POST /mcp`), paired with the initial `coordinator` service (`POST /ask`, `GET /health`).

### Phase 3: Helper Agents with A2A & Streaming
- Published standardized Agent Cards at `/.well-known/agent.json` on all three specialist services.
- Implemented hybrid orchestration in the Coordinator: IT Helpdesk and Academic Advising execute concurrently (parallel fan-out/fan-in), followed sequentially by Course Materials using the recommended courses returned by Academic Advising.
- Added Server-Sent Events (`text/event-stream`) streaming on `POST /ask/stream` (`coordinator_start`, `checking_prerequisites`, `term_ready`, `done`).

### Phase 4: Transport Security, OIDC Auth, `403` Lockdown, & DLP Filter
- Enforced TLS (`https://*.run.app`) across every service hop.
- Locked down specialist agents and MCP servers by removing public unauthenticated access (`allUsers`) so direct external requests return **HTTP 403 Forbidden**, while authorized callers attach Google OIDC identity tokens (`roles/run.invoker`).
- Integrated recursive DLP redaction in the Coordinator to sanitize sensitive patterns before downstream dispatch and response serialization.

### Phase 5: Observability & 20-Request Network Benchmark
- Propagated W3C `traceparent` headers across hops and emitted structured JSON logs (`coordinator_ask_completed`) to Cloud Logging and Cloud Trace.
- Executed 20 benchmark requests (32 total hops, 1.60 hops/request average, 0 hop errors):

| Communication Hop / Metric | Calls | Avg Latency (ms) | Slowest (ms) | Avg Size (B) | Max Size (B) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| End-to-End (`POST /ask`) | 20 | 253.1 ms | 658.2 ms | — | — |
| Coordinator -> Academic Advising | 16 | 58.0 ms | 94.3 ms | 592 B | 592 B |
| Coordinator -> IT Helpdesk | 12 | 162.5 ms | 331.6 ms | 938 B | 1,105 B |
| Coordinator -> Course Materials | 4 | 204.2 ms | 257.1 ms | 602 B | 602 B |

### Phase 6: Failure Testing & Recovery
- **Slow Agent (>3.5s Timeout):** Outbound A2A calls enforce a 3.5s timeout (`httpx.TimeoutException` -> HTTP 504 hop error), allowing the Coordinator to return partial results without hanging.
- **Dead Tool Fallback:** When an MCP server is unreachable or returns an error, specialists catch the failure and return a structured fallback (`"fallback_used": true`) directing students to the VCU IT Support Center at `(804) 828-2227`.
- **Bad Message (-32700 Parse Error):** Malformed JSON sent to `/a2a` or `/mcp` returns HTTP 400 with a standard JSON-RPC 2.0 error (`"code": -32700`, `Parse error`).

### Phase 7: Staged VCU Reference Data & Final Deliverables
- Staged public Spring 2027 VCU Information Systems course sections/prerequisites, public VCU Knowledge Base articles (SafeNet Wireless & IT Support Center), and Spring 2027 VCU Bookstore pricing into `data/*.json`.
- Completed architecture and message-flow diagrams, one-page live A2A/MCP message log, 2–3 page final report, and live demo script (`docs/`).
