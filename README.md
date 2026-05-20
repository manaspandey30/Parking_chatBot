# Parking Space Reservation Chatbot — Multi-Agent System

A production-ready, multi-agent parking management system orchestrated with **LangGraph**. Combines RAG-based Q&A, human-in-the-loop reservation approval, and a FastAPI MCP server — all unified in a single graph-based workflow. Built with LangChain, LangGraph, Groq, ChromaDB, FastAPI, and Streamlit.

---

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [LangGraph Workflow](#langgraph-workflow)
- [Tech Stack](#tech-stack)
- [Key Features by Stage](#key-features-by-stage)
- [Setup & Installation](#setup--installation)
- [Running the System](#running-the-system)
- [API Documentation](#api-documentation)
- [Screenshots](#screenshots)
- [Testing](#testing)
- [Security](#security)
- [Project Structure](#project-structure)

---

## Overview

This system consists of **three integrated components** orchestrated by a **LangGraph state machine**:

| Component | Role | Communication |
|---|---|---|
| **User Agent** | RAG chatbot — answers questions, collects reservations via slot-filling | Writes to SQLite |
| **Admin Agent** | LangChain tool-calling agent — approves/rejects reservations | Reads/writes SQLite |
| **MCP Server** | FastAPI microservice — writes confirmed reservations to persistent storage | Receives HTTP POST |

**LangGraph** unifies the pipeline into a directed graph where each node represents a stage, with conditional routing that determines whether approved reservations flow to the MCP server or rejected ones terminate early.

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         LANGGRAPH WORKFLOW                                │
│                                                                          │
│  ┌────────────────────┐     ┌────────────────────┐     ┌─────────────┐  │
│  │  user_interaction  │     │   admin_review     │     │  record_    │  │
│  │                    │     │                    │     │  confirm    │  │
│  │  • Guardrails      │     │  • Approve/Reject  │     │             │  │
│  │  • RAG Q&A         │     │  • Update SQLite   │────►│  POST to    │  │
│  │  • Slot filling    │     │  • Human decision  │     │  MCP Server │  │
│  └────────┬───────────┘     └──────────┬─────────┘     └──────┬──────┘  │
│           │                            │                       │         │
│           ▼                            │ if rejected           ▼         │
│          END                           ▼                      END        │
│                                       END                                │
└──────────────────────────────────────────────────────────────────────────┘
                    │                            │                │
                    ▼                            ▼                ▼
              ┌──────────┐              ┌──────────────┐  ┌────────────────┐
              │  SQLite  │              │   SQLite     │  │ confirmed_     │
              │ (pending)│              │  (approved/  │  │ reservations   │
              └──────────┘              │   rejected)  │  │ .txt           │
                                        └──────────────┘  └────────────────┘
```

---

## LangGraph Workflow

The workflow is defined in `src/workflow.py` using LangGraph's `StateGraph`:

### Nodes

| Node | Function | What it does |
|---|---|---|
| `user_interaction` | `user_interaction_node()` | Guardrails → intent detection → RAG answer or slot filling |
| `admin_review` | `admin_review_node()` | Takes admin decision, updates reservation status in DB |
| `record_confirmation` | `record_confirmation_node()` | POSTs approved reservation to MCP server |

### Conditional Routing

```python
def route_after_admin(state) -> "record_confirmation" | END:
    if state["reservation_status"] == "approved":
        return "record_confirmation"  # → write to file
    return END  # rejected → stop here
```

### State Schema

```python
class WorkflowState(TypedDict):
    user_message: str           # Input from user
    response: str               # Output to display
    reservation_id: int | None  # Which reservation is being processed
    reservation_status: str     # "none" | "pending" | "approved" | "rejected"
    admin_decision: str         # "approve" | "reject" | ""
    admin_notes: str            # Notes from admin
    admin_name: str             # Who approved/rejected
    mcp_recorded: bool          # Whether MCP server recorded it
    node_path: list[str]        # Audit trail of visited nodes
```

### Usage

```python
from src.workflow import run_user_query, run_admin_approval

# User asks a question
result = run_user_query("What are the parking hours?")
print(result["response"])

# Admin approves reservation #3
result = run_admin_approval(3, "approve", admin_name="Manas", notes="Space B-12")
print(result["mcp_recorded"])  # True if MCP server wrote the file
print(result["node_path"])     # ["admin_review", "record_confirmation"]
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Orchestration | LangGraph | Graph-based workflow state machine |
| LLM | Groq (llama-3.3-70b-versatile) | Natural language understanding |
| Agent Framework | LangChain 1.x | Tool-calling admin agent |
| RAG | LangChain + ChromaDB | Knowledge retrieval |
| Embeddings | all-MiniLM-L6-v2 | Sentence embeddings |
| Database | SQLite | Shared state between agents |
| MCP Server | FastAPI + Uvicorn | Reservation processing microservice |
| HTTP Client | httpx | Agent-to-server communication |
| UI | Streamlit (multipage) | User and admin interfaces |
| Testing | pytest (85 tests) | Full integration coverage |

---

## Key Features by Stage

### Stage 1 — User Chatbot (RAG)
- RAG-powered Q&A over parking info, FAQs, rules, and location
- Multi-turn slot-filling (6 fields: name, surname, car, lot, start, end)
- Input guardrails (prompt injection blocking, length limits)
- Topic guardrails (off-topic redirect)
- Output guardrails (PII redaction)
- RAG evaluation: Precision@4=0.71, Recall@4=1.00, MRR=1.00

### Stage 2 — Admin Agent (Human-in-the-Loop)
- LangChain tool-calling agent with 4 bound tools
- Admin dashboard: stats, revenue, occupancy, pricing table
- One-click Approve/Reject buttons
- Natural language commands: "approve 3", "reject 2 reason: lot full"
- Password-gated access

### Stage 3 — MCP Server (Confirmed Reservations)
- FastAPI microservice with API key authentication
- Pydantic input validation
- Writes approved reservations to persistent text file
- Graceful error handling — app continues if server is unreachable

### Stage 4 — LangGraph Orchestration
- Unified `StateGraph` workflow connecting all three stages
- Conditional routing: approved → MCP recording, rejected → end
- Full state tracking with `node_path` audit trail
- Convenience runners: `run_user_query()`, `run_admin_approval()`
- 11 integration tests covering the complete pipeline

---

## Setup & Installation

### Prerequisites
- Python 3.11+
- Git

### 1. Clone and install

```bash
git clone git@git.epam.com:manas_pandey/parking_chatbot.git
cd parking_chatbot
git checkout stage-4
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your GROQ_API_KEY, ADMIN_PASSWORD, MCP_API_KEY
```

### 3. Ingest static data

```bash
python -m src.ingest
```

---

## Running the System

```bash
# Terminal 1: Start the MCP Server
uvicorn src.mcp_server:app --port 8001

# Terminal 2: Start the Streamlit App
streamlit run app.py
```

Open:
- **User Chatbot** → http://localhost:8501
- **Admin Portal** → sidebar → "Admin Portal"
- **MCP Server Docs** → http://localhost:8001/docs
- **Health Check** → http://localhost:8001/health

---

## API Documentation

### MCP Server Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | None | Server health check |
| `POST` | `/reservations/approve` | API Key | Write confirmed reservation to file |
| `GET` | `/reservations/confirmed` | API Key | List all confirmed entries |

### Output File Format

```
Name Surname | Car Number | Start → End | Approved at <time> by <admin>
```

---

## Screenshots

### User Chatbot Interface

![Chatbot](screenshots/interface.png)

---

### Reservation Submitted

![Pending](screenshots/request_created.png)

---

### Admin Dashboard

![Dashboard](screenshots/dashboard.png)

---

### Admin Approval

![Approve](screenshots/pending_reqs.png)

---

### MCP Server Health

![Health](screenshots/health_sys.png)

---

### MCP Swagger Docs

![Docs](screenshots/swagger_docs.png)

---

### Confirmed Reservations File

![File](screenshots/confirmation.png)

---

### LangGraph Workflow Test Results

<!-- Screenshot: pytest tests/test_workflow.py -v showing all 11 tests passing -->
![Workflow Tests](screenshots/test_workflow.png)

---

### MCP Test Results

![Workflow Tests](screenshots/mcp_test_client.png)

![Workflow Tests](screenshots/mcp_test_server.png)



### Full Test Suite — 85 Tests

![All Tests](screenshots/all_test_cases.png)

---

### RAG Evaluation

![Evaluation](screenshots/rag_evaluator.png)

---

## Testing

Run the full test suite (85 tests):

```bash
python -m pytest tests/ -v
```

| Module | Tests | Coverage |
|---|---|---|
| `test_workflow.py` | 11 | LangGraph nodes, routing, full pipeline integration |
| `test_mcp_server.py` | 8 | Health, auth, validation, file write, format |
| `test_mcp_client.py` | 5 | Success, connection error, payload, headers |
| `test_admin_agent.py` | 12 | Approve/reject DB ops, agent mocking |
| `test_database.py` | 6 | Schema, seeding, CRUD |
| `test_evaluator.py` | 10 | RAG metrics thresholds |
| `test_guardrails.py` | 12 | Injection, topic, PII |
| `test_reservation.py` | 11 | Slot validation, full flow |
| `test_chatbot.py` | 6 | Intent routing, guardrails |

---

## Security

| Layer | Measure |
|---|---|
| MCP Server | API key authentication (`X-API-Key` header) |
| MCP Server | Pydantic input validation |
| Admin Portal | Password-gated access |
| User Chatbot | Prompt injection detection |
| User Chatbot | Message length limit (1000 chars) |
| User Chatbot | PII redaction on outputs |

---

## Project Structure

```
parking_chatbot/
├── app.py                       # Streamlit navigation controller
├── pages/
│   ├── chatbot.py               # User chatbot (RAG + slot filling)
│   └── admin.py                 # Admin portal (dashboard + agent)
├── src/
│   ├── workflow.py              # LangGraph orchestration (Stage 4)
│   ├── chatbot.py               # Intent routing + RAG generation
│   ├── reservation.py           # Slot-filling state machine
│   ├── admin_agent.py           # LangChain agent with 4 tools
│   ├── mcp_server.py            # FastAPI MCP server (Stage 3)
│   ├── mcp_client.py            # HTTP client for MCP server
│   ├── database.py              # SQLite CRUD layer
│   ├── retriever.py             # ChromaDB vector search
│   ├── guardrails.py            # Safety filters
│   ├── evaluator.py             # RAG evaluation metrics
│   ├── ingest.py                # Vector store ingestion
│   └── config.py                # Environment configuration
├── data/
│   ├── static/                  # Parking info + FAQs → ChromaDB
│   ├── dynamic/                 # SQLite schema
│   └── confirmed_reservations.txt  # MCP server output
├── tests/                       # 85 pytest tests
├── vectorstore/                 # ChromaDB (gitignored)
├── .env.example
└── requirements.txt
```

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key | (required) |
| `LLM_MODEL` | LLM model | `llama-3.3-70b-versatile` |
| `EMBEDDING_MODEL` | Embeddings model | `all-MiniLM-L6-v2` |
| `CHROMA_PERSIST_DIR` | ChromaDB path | `vectorstore/chroma_db` |
| `SQLITE_DB_PATH` | SQLite path | `data/dynamic/parking.db` |
| `TOP_K_RESULTS` | RAG retrieval count | `4` |
| `ADMIN_PASSWORD` | Admin portal password | `admin123` |
| `MCP_SERVER_URL` | MCP server URL | `http://localhost:8001` |
| `MCP_API_KEY` | MCP server API key | `parking-mcp-secret-key` |
| `CONFIRMED_RESERVATIONS_FILE` | Output file path | `data/confirmed_reservations.txt` |
