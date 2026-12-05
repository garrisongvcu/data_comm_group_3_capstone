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


## Autonomous Multi-Agent Campus Assistant for VCU covering:
- **Academic Advising**
- **IT Helpdesk**
- **Course Materials (Bookstore)**

## Phase 1: GCP Setup
- **Project ID:** `vcu-campus-mas-group3` (update if using a class-provided project ID)
- **Region:** `us-east4`
- **Billing Alert:** Configured in Cloud Billing Budgets & alerts before deploying workloads.
- **Enabled APIs:** Cloud Run (`run.googleapis.com`), Cloud Logging (`logging.googleapis.com`), Cloud Trace (`cloudtrace.googleapis.com`), Vertex AI / Gemini (`aiplatform.googleapis.com`), IAM (`iam.googleapis.com`), Artifact Registry (`artifactregistry.googleapis.com`).

## Safety & Data Rules
- **Synthetic Data Only:** Use only fake student profiles, course histories, and test records. Never store real student data or V-Numbers.
- **Read / Suggest / Draft Only:** Agents never process payments, change grades, or access health records.
- **Git Workflow:** Work on feature branches and open pull requests for partner review; never push directly to `main`.
EOF
