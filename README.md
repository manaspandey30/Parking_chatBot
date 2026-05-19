# Parking Space Reservation Chatbot

An intelligent multi-agent parking management system combining RAG-based Q&A with human-in-the-loop reservation approval. Built with LangChain, Groq, ChromaDB, and Streamlit.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Key Features](#key-features)
- [Setup](#setup)
- [Usage](#usage)
- [Screenshots](#screenshots)
- [Testing](#testing)
- [Evaluation](#evaluation)
- [Project Structure](#project-structure)

---

## Overview

This system consists of **two cooperating agents**:

| Agent | Role |
|---|---|
| **User Agent (Stage 1)** | RAG chatbot that answers parking questions and collects reservation details via slot-filling |
| **Admin Agent (Stage 2)** | LangChain tool-calling agent that lets administrators approve/reject reservations via natural language or dashboard buttons |

The two agents communicate through a shared SQLite database — the user agent writes pending reservations, and the admin agent reads, approves, or rejects them.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    STREAMLIT APP                         │
│                                                         │
│  ┌──────────────────┐       ┌────────────────────────┐  │
│  │  User Chatbot    │       │  Admin Portal          │  │
│  │  (pages/chatbot) │       │  (pages/admin)         │  │
│  └────────┬─────────┘       └──────────┬─────────────┘  │
│           │                            │                │
└───────────┼────────────────────────────┼────────────────┘
            │                            │
   ┌────────▼─────────┐        ┌────────▼──────────┐
   │  Stage 1 Agent   │        │  Stage 2 Agent    │
   │  RAG + Slot Fill │        │  LangChain Tools  │
   │                  │        │  (approve/reject) │
   └────────┬─────────┘        └────────┬──────────┘
            │                            │
            │       ┌──────────┐         │
            └──────►│  SQLite  │◄────────┘
                    │  (shared │
                    │   state) │
                    └────┬─────┘
                         │
              ┌──────────┼──────────┐
              │          │          │
        reservations  pricing  availability
        (pending →    (rates)   (spaces)
         approved/
         rejected)
```

**User flow:**
```
User Input → Guardrails → Intent Classifier
                            ├── Q&A → RAG (ChromaDB + LLM) → Answer
                            └── Reservation → Slot Filling → SQLite (status: pending)
                                                                 │
Admin Agent ← reads pending ─────────────────────────────────────┘
           → approves/rejects → SQLite (status: approved/rejected)
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Groq (llama-3.3-70b-versatile) |
| Agent Framework | LangChain 1.x (`create_agent` + tool calling) |
| RAG | LangChain + ChromaDB |
| Embeddings | all-MiniLM-L6-v2 (HuggingFace) |
| Database | SQLite |
| UI | Streamlit (multipage navigation) |
| Testing | pytest (61 tests) |

---

## Key Features

### Stage 1 — User Chatbot
- RAG-powered Q&A over parking info, FAQs, rules, and location data
- Multi-turn slot-filling for reservations (name, surname, car, lot, start, end)
- Input guardrails (prompt injection blocking, length limits)
- Topic guardrails (off-topic redirect)
- Output guardrails (PII redaction)
- RAG evaluation with Precision@K, Recall@K, MRR, latency metrics

### Stage 2 — Admin Agent (Human-in-the-Loop)
- **LangChain tool-calling agent** with 4 bound tools:
  - `list_pending_reservations` — show all pending requests
  - `get_reservation_details` — view full details by ID
  - `approve_reservation` — approve with optional notes
  - `reject_reservation` — reject with reason
- **Dashboard UI** with:
  - Real-time stats (pending/approved/rejected/total/revenue)
  - One-click Approve/Reject buttons
  - Revenue breakdown per vehicle and per lot
  - Lot occupancy overview with space type breakdown
  - Pricing table
- **Password-gated admin access**
- **Shared SQLite state** — admin decisions are instantly reflected in the user-facing sidebar

---

## Setup

### 1. Clone and install

```bash
git clone git@git.epam.com:manas_pandey/parking_chatbot.git
cd parking_chatbot
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your GROQ_API_KEY and ADMIN_PASSWORD in .env
```

### 3. Ingest static data into vector store

```bash
python -m src.ingest
```

### 4. Run the app

```bash
streamlit run app.py
```

Open **http://localhost:8501** — use the sidebar to switch between User Chatbot and Admin Portal.

---

## Usage

### User Chatbot
- Ask **"What are the parking hours?"** → RAG retrieves from static docs
- Ask **"How much does EV charging cost?"** → RAG with pricing context
- Say **"I want to reserve a spot"** → guided slot-filling conversation
- After submission → status shows as `pending` in sidebar

### Admin Portal
- Login with admin password (default: `admin123`)
- **Dashboard view**: see pending count, revenue, occupancy at a glance
- **One-click actions**: Approve or Reject any pending reservation
- **Agent chat**: type natural language commands like:
  - `"show pending"` → lists all pending reservations
  - `"approve 3"` → approves reservation #3
  - `"reject 2 reason: lot is full"` → rejects with reason
  - `"details of 5"` → shows full reservation info

---

## Screenshots

### User Chatbot — Main Interface

![Chatbot UI](screenshots/interface.png)

---

### User Booking Flow — Slot Filling

![Booking Flow](screenshots/user_details.png)

---

### Reservation Submitted — Pending Approval

![Pending Reservation](screenshots/pending_req.png)

---

### Admin Portal — Login

![Admin Login](screenshots/admin_portal.png)

---

### Admin Portal — Dashboard Overview

![Admin Dashboard](screenshots/overview.png)

---

### Admin Portal — Pending Requests with Approve/Reject

![Admin Pending](screenshots/approved_req.png)

---

### Admin Portal — Revenue Breakdown

![Admin Revenue](screenshots/revenue.png)

---

### Admin Portal — Lot Occupancy

![Admin Occupancy](screenshots/lot_occupancy.png)

---

### Admin Portal — Agent Chat (LangChain)

![Admin Agent Chat](screenshots/admin_agent_chat.png)

---

### Test Results — Full Suite (61 tests)

![All Tests](screenshots/test.png)

---

### RAG Evaluation Report

![Evaluation Report](screenshots/evaluator.png)

---

## Testing

Run the full test suite (61 tests):

```bash
python -m pytest tests/ -v
```

Run by module:

```bash
python -m pytest tests/test_database.py -v
python -m pytest tests/test_admin_agent.py -v
python -m pytest tests/test_evaluator.py -v
python -m pytest tests/test_guardrails.py -v
python -m pytest tests/test_reservation.py -v
python -m pytest tests/test_chatbot.py -v
```

| Module | Tests | What's covered |
|---|---|---|
| `test_database.py` | 6 | Table creation, seeding, reservation CRUD |
| `test_admin_agent.py` | 12 | Pending/approve/reject DB ops, agent mocking, chat history |
| `test_evaluator.py` | 10 | Precision, Recall, MRR ranges + acceptable thresholds |
| `test_guardrails.py` | 12 | Injection blocking, topic filter, PII redaction |
| `test_reservation.py` | 11 | Slot validation, lot mapping, full flow completion |
| `test_chatbot.py` | 6 | Intent routing, guardrail integration, RAG path |

---

## Evaluation

```bash
python -m src.evaluator
```

| Metric | Score |
|---|---|
| **Precision@4** | 0.71 |
| **Recall@4** | 1.00 |
| **MRR** | 1.00 |
| **Avg Latency** | ~7ms per query |

---

## Project Structure

```
parking_chatbot/
├── app.py                       # Navigation controller (multipage routing)
├── pages/
│   ├── chatbot.py               # User chatbot page (RAG + slot filling)
│   └── admin.py                 # Admin portal (dashboard + LangChain agent)
├── src/
│   ├── config.py                # Environment configuration
│   ├── chatbot.py               # Intent routing + RAG answer generation
│   ├── reservation.py           # Multi-turn slot filling state machine
│   ├── admin_agent.py           # LangChain agent with 4 tools (Stage 2)
│   ├── database.py              # SQLite CRUD (reservations, availability, pricing)
│   ├── retriever.py             # ChromaDB similarity search
│   ├── guardrails.py            # Input/output safety filters
│   ├── evaluator.py             # RAG evaluation metrics
│   └── ingest.py                # Vector store data ingestion
├── data/
│   ├── static/                  # Parking info + FAQs → ChromaDB
│   └── dynamic/                 # SQLite schema + migrations
├── tests/                       # 61 pytest tests (≥2 per module)
├── vectorstore/                 # Persisted ChromaDB (gitignored)
├── .env.example                 # Template environment variables
└── requirements.txt             # Python dependencies
```

---

## Agent Communication Flow

```
1. User submits reservation via chatbot
   └── save_reservation() → SQLite (status='pending')

2. Admin opens portal → sees pending request in dashboard
   └── Option A: clicks Approve/Reject button
   └── Option B: types "approve 3" in agent chat

3. Admin agent calls update_reservation_status()
   └── SQLite (status='approved' or 'rejected', reviewed_by, reviewed_at)

4. User sees updated status badge in chatbot sidebar (real-time)
```

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key for LLM | (required) |
| `LLM_MODEL` | Model identifier | `llama-3.3-70b-versatile` |
| `EMBEDDING_MODEL` | HuggingFace model for embeddings | `all-MiniLM-L6-v2` |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | `vectorstore/chroma_db` |
| `SQLITE_DB_PATH` | SQLite database path | `data/dynamic/parking.db` |
| `TOP_K_RESULTS` | Number of RAG retrieval results | `4` |
| `ADMIN_PASSWORD` | Admin portal login password | `admin123` |
