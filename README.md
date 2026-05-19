# Parking Space Reservation Chatbot — Stage 1

A RAG-based chatbot that answers parking questions and collects reservation details.

## Architecture

```
User → Guardrails → Intent Classifier
                        ├── Q&A → RAG (ChromaDB + Claude) → Response
                        └── Reservation → Slot Filling → SQLite
```

**Static data** (general info, FAQs, rules, location) → ChromaDB vector store  
**Dynamic data** (availability, pricing, hours) → SQLite database

## Tech Stack

| Layer | Tool |
|---|---|
| LLM | Claude (claude-sonnet-4-6) via Anthropic SDK |
| RAG | LangChain + ChromaDB |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 |
| Dynamic data | SQLite (built-in) |
| UI | Streamlit |
| Testing | pytest |

## Setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd parking-chatbot
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 3. Ingest static data into vector DB

```bash
python -m src.ingest
```

### 4. Run the chatbot

```bash
streamlit run app.py
```

## Project Structure

```
parking-chatbot/
├── app.py                   # Streamlit UI entry point
├── data/
│   ├── static/              # Parking info + FAQs (ingested into ChromaDB)
│   └── dynamic/             # SQLite schema + DB (availability, pricing, hours)
├── src/
│   ├── config.py            # Environment config
│   ├── ingest.py            # One-time data ingestion into ChromaDB
│   ├── database.py          # SQLite CRUD for dynamic data
│   ├── retriever.py         # Vector similarity search
│   ├── chatbot.py           # Main RAG chatbot logic + intent routing
│   ├── reservation.py       # Multi-turn slot filling for reservations
│   ├── guardrails.py        # Safety filters (injection blocking, PII redaction)
│   └── evaluator.py         # Recall@K, Precision@K, MRR, latency metrics
├── tests/                   # pytest test suite (2+ tests per module)
└── vectorstore/             # Persisted ChromaDB (auto-created, gitignored)
```

## Running Tests

```bash
pytest tests/ -v
```

## Evaluation

```bash
python -m src.evaluator
```

Outputs a table with Precision@K, Recall@K, MRR, and latency per query.

## Guardrails

- **Input**: blocks prompt injection patterns, enforces message length limit
- **Topic**: redirects off-topic questions politely
- **Output**: redacts PII (emails, phone numbers, car plates) from LLM responses

## Limitations (Stage 1)

- Availability data is seeded/static — Stage 3 will replace with live API
- Reservations are stored locally — Stage 2 adds admin approval flow
- No user authentication — handled in later stages

## Roadmap

| Stage | Description |
|---|---|
| **1** | RAG chatbot (this stage) |
| 2 | Human-in-the-loop admin approval |
| 3 | FastAPI server for confirmed reservations |
| 4 | LangGraph orchestration of all components |
