# Parking Space Reservation Chatbot

A RAG-based chatbot that answers parking questions and handles space reservations via a conversational interface.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Setup](#setup)
- [Usage](#usage)
- [Screenshots](#screenshots)
- [Testing](#testing)
- [Evaluation](#evaluation)
- [Guardrails](#guardrails)
- [Project Structure](#project-structure)
- [Roadmap](#roadmap)

---

## Overview

Users can chat with the bot to:
- Ask questions about parking hours, pricing, availability, location, and policies
- Make a parking reservation through a guided conversation (slot filling)
- Get redirected or blocked when asking off-topic or harmful questions

Static knowledge (FAQs, rules, location info) lives in a ChromaDB vector store. Dynamic data (availability, pricing, hours) is stored in SQLite and queried directly.

---

## Architecture

```
User Input
    │
    ▼
Guardrails (injection check, topic filter, PII redaction)
    │
    ▼
Intent Classifier
    ├── Q&A ──────► RAG (ChromaDB + LLM) ──► Answer
    └── Reservation ► Slot Filling ──────────► SQLite
```

---

## Tech Stack

| Layer | Tool |
|---|---|
| LLM | Groq (llama-3.3-70b-versatile) |
| RAG | LangChain + ChromaDB |
| Embeddings | all-MiniLM-L6-v2 (HuggingFace) |
| Dynamic Data | SQLite |
| UI | Streamlit |
| Testing | pytest |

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
# Fill in your GROQ_API_KEY in .env
```

### 3. Ingest static data

```bash
python -m src.ingest
```

### 4. Run the app

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## Usage

Once the app is running, you can:

- Ask **"What are the parking hours?"** → RAG answer from static docs
- Ask **"How much does parking cost?"** → RAG answer with pricing details
- Say **"I want to make a reservation"** → bot walks you through slot filling
- Try an off-topic question → guardrail redirects you politely
- Try a prompt injection → guardrail blocks it

---

## Screenshots

### Chatbot UI

<!-- Replace with actual screenshot -->
![Chatbot UI](screenshots/basic_ui.png)

---

### User Booking Flow (Reservation Slot Filling)

<!-- Screenshot showing the multi-turn reservation conversation -->
![Booking Flow](screenshots/reservation_done.png)

---

### Guardrail — Off-Topic Block

<!-- Screenshot showing chatbot rejecting an off-topic question -->
![Guardrail Off-Topic](screenshots/guardrail_eg.png)

---

### Guardrail — Testing

<!-- Screenshot showing chatbot blocking a prompt injection attempt -->
![Guardrail Injection](screenshots/test_gaurdrail.png)

---

### Test Results — Full Suite

<!-- Screenshot of pytest -v output showing all tests passing -->
![All Tests](screenshots/all_test.png)

---

### Test Results — Database Tests

<!-- Screenshot of pytest tests/test_database.py -v -->
![Database Tests](screenshots/database_test.png)

---

### Test Results — Evaluator Tests

<!-- Screenshot of pytest tests/test_evaluator.py -v -->
![Evaluator Tests](screenshots/evaluator.png)

---

### RAG Evaluation Report

<!-- Screenshot of python -m src.evaluator output showing Precision@K, Recall@K, MRR, latency -->
![Evaluation Report](screenshots/rag_evaluation.png)

---

## Testing

Run the full test suite:

```bash
python -m pytest tests/ -v
```

Run a specific module:

```bash
python -m pytest tests/test_database.py -v
python -m pytest tests/test_evaluator.py -v
python -m pytest tests/test_guardrails.py -v
python -m pytest tests/test_reservation.py -v
```

Tests cover: database CRUD, guardrail filters, reservation slot filling, RAG evaluation metrics.

---

## Evaluation

Run the RAG evaluation report:

```bash
python -m src.evaluator
```

Metrics computed per query:

| Metric | Description |
|---|---|
| **Precision@K** | Fraction of retrieved docs that are relevant |
| **Recall@K** | Whether at least one relevant doc was retrieved |
| **MRR** | Mean Reciprocal Rank — how early the first relevant doc appears |
| **Latency (ms)** | Time taken to retrieve results |

---

## Guardrails

| Layer | What it does |
|---|---|
| **Input** | Blocks prompt injection patterns, enforces message length limit |
| **Topic** | Detects and redirects off-topic questions |
| **Output** | Redacts PII (emails, phone numbers, car plates) from responses |

---

## Project Structure

```
parking_chatbot/
├── app.py                   # Streamlit UI entry point
├── data/
│   ├── static/              # Parking info + FAQs (ingested into ChromaDB)
│   └── dynamic/             # SQLite schema
├── src/
│   ├── config.py            # Environment config
│   ├── ingest.py            # One-time vector store ingestion
│   ├── database.py          # SQLite CRUD (availability, pricing, hours, reservations)
│   ├── retriever.py         # ChromaDB similarity search
│   ├── chatbot.py           # Intent routing + RAG answer generation
│   ├── reservation.py       # Multi-turn slot filling for reservations
│   ├── guardrails.py        # Safety and topic filters
│   └── evaluator.py         # Precision@K, Recall@K, MRR, latency
├── tests/
│   ├── test_database.py
│   ├── test_evaluator.py
│   ├── test_guardrails.py
│   └── test_reservation.py
├── vectorstore/             # Persisted ChromaDB (gitignored)
├── .env.example
└── requirements.txt
```

---

## Roadmap

| Stage | Description | Status |
|---|---|---|
| 1 | RAG chatbot with guardrails and evaluations | Done |
| 2 | Human-in-the-loop admin approval flow | Planned |
| 3 | FastAPI backend for confirmed reservations | Planned |
| 4 | LangGraph orchestration | Planned |
