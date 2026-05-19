# Parking Space Reservation Chatbot — Multi-Agent System

A production-ready, multi-agent parking management system with RAG-based Q&A, human-in-the-loop reservation approval, and a FastAPI MCP server for processing confirmed bookings. Built with LangChain, Groq, ChromaDB, FastAPI, and Streamlit.

---

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Tech Stack](#tech-stack)
- [Key Features by Stage](#key-features-by-stage)
- [Setup & Installation](#setup--installation)
- [Running the System](#running-the-system)
- [API Documentation](#api-documentation)
- [Usage Guide](#usage-guide)
- [Screenshots](#screenshots)
- [Testing](#testing)
- [Security](#security)
- [Project Structure](#project-structure)

---

## Overview

This system consists of **three integrated components** working together:

| Component | Role | Communication |
|---|---|---|
| **User Agent** | RAG chatbot — answers questions, collects reservations via slot-filling | Writes to SQLite |
| **Admin Agent** | LangChain tool-calling agent — approves/rejects reservations | Reads/writes SQLite |
| **MCP Server** | FastAPI microservice — writes confirmed reservations to persistent storage | Receives HTTP POST from Admin Agent |

The agents communicate through a shared SQLite database and the MCP server, forming a complete reservation pipeline from user request to confirmed file record.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         STREAMLIT APP (:8501)                        │
│                                                                     │
│   ┌──────────────────────┐         ┌─────────────────────────────┐  │
│   │   User Chatbot       │         │   Admin Portal              │  │
│   │   (RAG + Slot Fill)  │         │   (Dashboard + Agent Chat)  │  │
│   └──────────┬───────────┘         └──────────────┬──────────────┘  │
│              │                                    │                  │
└──────────────┼────────────────────────────────────┼──────────────────┘
               │                                    │
               │         ┌──────────────┐           │
               └────────►│   SQLite DB  │◄──────────┘
                         │  (shared)    │      │
                         └──────────────┘      │ On approval:
                                               │ POST /reservations/approve
                                               ▼
                         ┌──────────────────────────────────────┐
                         │      FastAPI MCP Server (:8001)      │
                         │                                      │
                         │  Auth: X-API-Key header validation   │
                         │  Input: Pydantic model validation    │
                         │  Output: confirmed_reservations.txt  │
                         └──────────────────────────────────────┘
```

**End-to-end flow:**
```
1. User → "I want to reserve a spot"
2. Chatbot → collects name, surname, car, lot, start, end (slot filling)
3. Chatbot → save_reservation() → SQLite (status: 'pending')
4. Admin → opens portal, sees pending request
5. Admin → clicks "Approve" OR types "approve 3" in agent chat
6. System → update_reservation_status() → SQLite (status: 'approved')
7. System → POST to MCP server with full reservation data
8. MCP Server → validates → appends to confirmed_reservations.txt
9. File entry: "Name | Car Number | Period | Approved at <time> by <admin>"
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| LLM | Groq (llama-3.3-70b-versatile) | Natural language understanding |
| Agent Framework | LangChain 1.x | Tool-calling admin agent |
| RAG | LangChain + ChromaDB | Knowledge retrieval |
| Embeddings | all-MiniLM-L6-v2 | Sentence embeddings |
| Database | SQLite | Shared state between agents |
| MCP Server | FastAPI + Uvicorn | Reservation processing microservice |
| HTTP Client | httpx | Agent-to-server communication |
| UI | Streamlit (multipage) | User and admin interfaces |
| Testing | pytest (74 tests) | Full coverage |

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
- Real-time status sync between user and admin views

### Stage 3 — MCP Server (Confirmed Reservations)
- FastAPI microservice with 3 endpoints
- API key authentication on all write endpoints
- Pydantic input validation (rejects malformed payloads)
- Writes approved reservations to persistent text file
- Graceful error handling — app continues if server is unreachable
- Both approval paths (button + agent) trigger the server

---

## Setup & Installation

### Prerequisites
- Python 3.11+
- Git

### 1. Clone and install

```bash
git clone git@git.epam.com:manas_pandey/parking_chatbot.git
cd parking_chatbot
git checkout stage-3
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your values:
```
GROQ_API_KEY=your_groq_api_key_here
LLM_MODEL=llama-3.3-70b-versatile
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHROMA_PERSIST_DIR=vectorstore/chroma_db
SQLITE_DB_PATH=data/dynamic/parking.db
TOP_K_RESULTS=4
ADMIN_PASSWORD=admin123
MCP_SERVER_URL=http://localhost:8001
MCP_API_KEY=parking-mcp-secret-key
CONFIRMED_RESERVATIONS_FILE=data/confirmed_reservations.txt
```

### 3. Ingest static data

```bash
python -m src.ingest
```

---

## Running the System

You need **two terminals** to run the complete system:

```bash
# Terminal 1: Start the MCP Server
uvicorn src.mcp_server:app --port 8001
```

```bash
# Terminal 2: Start the Streamlit App
streamlit run app.py
```

Open:
- **User Chatbot** → http://localhost:8501
- **Admin Portal** → click "Admin Portal" in sidebar
- **MCP Server Docs** → http://localhost:8001/docs (Swagger UI)
- **Health Check** → http://localhost:8001/health

---

## API Documentation

### MCP Server Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | None | Server health check |
| `POST` | `/reservations/approve` | API Key | Write confirmed reservation to file |
| `GET` | `/reservations/confirmed` | API Key | List all confirmed reservations |

### POST /reservations/approve

**Headers:**
```
X-API-Key: parking-mcp-secret-key
Content-Type: application/json
```

**Request body:**
```json
{
  "reservation_id": 1,
  "name": "John",
  "surname": "Doe",
  "car_number": "ABC-123",
  "lot_id": "lot_a",
  "space_type": "standard",
  "start_datetime": "2026-06-01 09:00",
  "end_datetime": "2026-06-01 17:00",
  "reviewed_by": "Admin",
  "reviewed_at": "2026-06-01 08:50:00"
}
```

**Response (200):**
```json
{
  "status": "recorded",
  "reservation_id": 1,
  "entry": "John Doe | ABC-123 | 2026-06-01 09:00 → 2026-06-01 17:00 | Approved at 2026-06-01 08:50:00 by Admin"
}
```

**Error responses:**
- `403` — Invalid or missing API key
- `422` — Validation error (missing/invalid fields)

### Output File Format

Each approved reservation is appended as one line to `data/confirmed_reservations.txt`:

```
Name Surname | Car Number | Start DateTime → End DateTime | Approved at <timestamp> by <admin_name>
```

Example:
```
Asad Khan | OD90PL0002 | 2026-05-22 10:00 → 2026-05-22 11:00 | Approved at 2026-05-19 13:12:27 by Manas Pandey
```

---

## Usage Guide

### Making a Reservation (User)
1. Open http://localhost:8501
2. Type "I want to reserve a spot"
3. Follow the prompts: name → surname → car number → lot → start time → end time
4. See confirmation with status "pending admin approval"

### Approving Reservations (Admin)
1. Click "Admin Portal" in sidebar
2. Login (password: `admin123`)
3. **Option A**: Click ✅ Approve button on any pending request
4. **Option B**: Go to "Agent Chat" tab, type `"approve 3"`
5. Reservation is written to the MCP server file

### Checking Confirmed Reservations
```bash
# Via file
cat data/confirmed_reservations.txt

# Via API
curl -H "X-API-Key: parking-mcp-secret-key" http://localhost:8001/reservations/confirmed
```

---

## Screenshots

### User Chatbot — Main Interface

![Chatbot UI](screenshots/interface.png)

---

### Reservation Submitted — Pending Approval

![Pending](screenshots/pending_req.png)

---

### Admin Portal — Dashboard with Stats

![Dashboard](screenshots/overview.png)

---

### Admin Portal — Approve/Reject Buttons

![Approve](screenshots/admin_pending.png)

---

### Admin Portal — Agent Chat Approving

![Agent Chat](screenshots/admin_agent_chat.png)

---

### MCP Server — Health Check

<!-- Screenshot: browser showing http://localhost:8001/health JSON response -->
![Health Check](screenshots/mcp_health.png)

---

### MCP Server — Swagger Docs

<!-- Screenshot: browser showing http://localhost:8001/docs -->
![Swagger Docs](screenshots/mcp_swagger.png)

---

### Confirmed Reservations File Output

<!-- Screenshot: terminal showing cat data/confirmed_reservations.txt -->
![File Output](screenshots/confirmed_file.png)

---

### MCP Server — Unauthorized Request Blocked (403)

<!-- Screenshot: curl without API key getting 403 -->
![Auth Blocked](screenshots/mcp_auth_blocked.png)

---

### Full Test Suite — 74 Tests Passing

![Tests](screenshots/test.png)

---

### RAG Evaluation Report

![Evaluation](screenshots/evaluator.png)

---

## Testing

Run the full test suite (74 tests):

```bash
python -m pytest tests/ -v
```

Run by module:

```bash
python -m pytest tests/test_mcp_server.py -v    # FastAPI server (8 tests)
python -m pytest tests/test_mcp_client.py -v    # HTTP client (5 tests)
python -m pytest tests/test_admin_agent.py -v   # Admin agent + DB (12 tests)
python -m pytest tests/test_database.py -v      # Database CRUD (6 tests)
python -m pytest tests/test_evaluator.py -v     # RAG metrics (10 tests)
python -m pytest tests/test_guardrails.py -v    # Safety filters (12 tests)
python -m pytest tests/test_reservation.py -v   # Slot filling (11 tests)
python -m pytest tests/test_chatbot.py -v       # Intent routing (6 tests)
```

| Module | Tests | Coverage |
|---|---|---|
| `test_mcp_server.py` | 8 | Health, auth, validation, file write, format, GET confirmed |
| `test_mcp_client.py` | 5 | Success, connection error, bad status, payload, headers |
| `test_admin_agent.py` | 12 | Approve/reject DB ops, agent mocking, history |
| `test_database.py` | 6 | Schema creation, seeding, CRUD |
| `test_evaluator.py` | 10 | Precision, Recall, MRR, latency thresholds |
| `test_guardrails.py` | 12 | Injection, topic, PII redaction |
| `test_reservation.py` | 11 | Slot validation, mapping, full flow |
| `test_chatbot.py` | 6 | Intent routing, guardrail integration |

---

## Security

| Layer | Measure |
|---|---|
| MCP Server | API key authentication (`X-API-Key` header) |
| MCP Server | Pydantic input validation — rejects malformed data |
| MCP Server | No sensitive data in error responses |
| Admin Portal | Password-gated access |
| User Chatbot | Prompt injection detection (8 regex patterns) |
| User Chatbot | Message length limit (1000 chars) |
| User Chatbot | PII redaction on LLM outputs |
| File Storage | Append-only writes, configurable path |

---

## Project Structure

```
parking_chatbot/
├── app.py                       # Streamlit navigation controller
├── pages/
│   ├── chatbot.py               # User chatbot (RAG + slot filling)
│   └── admin.py                 # Admin portal (dashboard + agent chat)
├── src/
│   ├── config.py                # Environment configuration
│   ├── chatbot.py               # Intent routing + RAG generation
│   ├── reservation.py           # Slot-filling state machine
│   ├── admin_agent.py           # LangChain agent with 4 tools
│   ├── mcp_server.py            # FastAPI MCP server (Stage 3)
│   ├── mcp_client.py            # HTTP client for MCP server
│   ├── database.py              # SQLite CRUD layer
│   ├── retriever.py             # ChromaDB vector search
│   ├── guardrails.py            # Input/output safety filters
│   ├── evaluator.py             # RAG evaluation metrics
│   └── ingest.py                # Vector store ingestion
├── data/
│   ├── static/                  # Parking info + FAQs → ChromaDB
│   ├── dynamic/                 # SQLite schema
│   └── confirmed_reservations.txt  # MCP server output (gitignored)
├── tests/                       # 74 pytest tests
├── vectorstore/                 # ChromaDB persistence (gitignored)
├── .env.example                 # Environment template
└── requirements.txt             # Python dependencies
```

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key for LLM | (required) |
| `LLM_MODEL` | LLM model identifier | `llama-3.3-70b-versatile` |
| `EMBEDDING_MODEL` | HuggingFace embeddings model | `all-MiniLM-L6-v2` |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | `vectorstore/chroma_db` |
| `SQLITE_DB_PATH` | SQLite database path | `data/dynamic/parking.db` |
| `TOP_K_RESULTS` | RAG retrieval count | `4` |
| `ADMIN_PASSWORD` | Admin portal password | `admin123` |
| `MCP_SERVER_URL` | FastAPI MCP server URL | `http://localhost:8001` |
| `MCP_API_KEY` | API key for MCP server auth | `parking-mcp-secret-key` |
| `CONFIRMED_RESERVATIONS_FILE` | Output file for confirmed reservations | `data/confirmed_reservations.txt` |
