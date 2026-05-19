"""
Evaluation module: measures RAG retrieval quality and response accuracy.
Metrics: Precision@K, Recall@K, MRR, and latency.
"""

import time
from dataclasses import dataclass
from src.retriever import retrieve_with_scores
from src.chatbot import _rag_answer


@dataclass
class EvalResult:
    query: str
    precision_at_k: float
    recall_at_k: float
    mrr: float          # Mean Reciprocal Rank
    latency_ms: float
    retrieved_sources: list[str]


# Ground-truth dataset: (query, list of expected keywords that should appear in retrieved docs)
EVAL_DATASET = [
    {
        "query": "What are the parking hours on weekdays?",
        "relevant_keywords": ["06:00", "22:00", "weekday", "07:00", "21:00"],
    },
    {
        "query": "How much does it cost to park?",
        "relevant_keywords": ["2.50", "15.00", "120", "hourly", "daily", "monthly"],
    },
    {
        "query": "How do I make a reservation?",
        "relevant_keywords": ["reservation", "name", "surname", "car", "chatbot"],
    },
    {
        "query": "Are there EV charging stations?",
        "relevant_keywords": ["EV", "charging", "electric", "4", "lot_a"],
    },
    {
        "query": "What is the cancellation policy?",
        "relevant_keywords": ["cancel", "refund", "2 hours", "no-show"],
    },
    {
        "query": "Where is the parking lot located?",
        "relevant_keywords": ["Main Street", "Building 1", "north", "east"],
    },
]


def _doc_is_relevant(doc_content: str, keywords: list[str]) -> bool:
    content_lower = doc_content.lower()
    return any(kw.lower() in content_lower for kw in keywords)


def evaluate_retrieval(k: int = 4) -> list[EvalResult]:
    results = []

    for item in EVAL_DATASET:
        query = item["query"]
        keywords = item["relevant_keywords"]

        start = time.perf_counter()
        docs_with_scores = retrieve_with_scores(query, k=k)
        latency_ms = (time.perf_counter() - start) * 1000

        relevant_retrieved = 0
        first_relevant_rank = None

        for rank, (doc, _score) in enumerate(docs_with_scores, start=1):
            if _doc_is_relevant(doc.page_content, keywords):
                relevant_retrieved += 1
                if first_relevant_rank is None:
                    first_relevant_rank = rank

        precision = relevant_retrieved / k if k > 0 else 0.0
        # We treat total relevant as 1 per query (simplified for small dataset)
        recall = min(relevant_retrieved, 1)
        mrr = (1.0 / first_relevant_rank) if first_relevant_rank else 0.0

        results.append(EvalResult(
            query=query,
            precision_at_k=round(precision, 3),
            recall_at_k=round(recall, 3),
            mrr=round(mrr, 3),
            latency_ms=round(latency_ms, 1),
            retrieved_sources=[doc.metadata.get("source", "?") for doc, _ in docs_with_scores],
        ))

    return results


def evaluate_response_latency(queries: list[str] | None = None) -> list[dict]:
    if queries is None:
        queries = [item["query"] for item in EVAL_DATASET[:3]]

    results = []
    for query in queries:
        start = time.perf_counter()
        answer = _rag_answer(query)
        latency_ms = (time.perf_counter() - start) * 1000
        results.append({
            "query": query,
            "latency_ms": round(latency_ms, 1),
            "answer_length": len(answer),
        })
    return results


def print_report(retrieval_results: list[EvalResult]):
    print("\n=== RAG Evaluation Report ===\n")
    print(f"{'Query':<50} {'P@K':>6} {'R@K':>6} {'MRR':>6} {'ms':>8}")
    print("-" * 80)
    for r in retrieval_results:
        print(f"{r.query[:48]:<50} {r.precision_at_k:>6.2f} {r.recall_at_k:>6.2f} {r.mrr:>6.2f} {r.latency_ms:>8.1f}")

    avg_p = sum(r.precision_at_k for r in retrieval_results) / len(retrieval_results)
    avg_r = sum(r.recall_at_k for r in retrieval_results) / len(retrieval_results)
    avg_mrr = sum(r.mrr for r in retrieval_results) / len(retrieval_results)
    avg_lat = sum(r.latency_ms for r in retrieval_results) / len(retrieval_results)

    print("-" * 80)
    print(f"{'AVERAGE':<50} {avg_p:>6.2f} {avg_r:>6.2f} {avg_mrr:>6.2f} {avg_lat:>8.1f}")


if __name__ == "__main__":
    results = evaluate_retrieval()
    print_report(results)
