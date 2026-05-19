import pytest
from src.evaluator import evaluate_retrieval, EvalResult, EVAL_DATASET


class TestEvaluatorMetrics:
    @pytest.fixture(scope="class")
    def results(self):
        return evaluate_retrieval(k=4)

    def test_returns_result_for_every_query(self, results):
        assert len(results) == len(EVAL_DATASET)

    def test_result_type(self, results):
        for r in results:
            assert isinstance(r, EvalResult)

    def test_precision_in_range(self, results):
        for r in results:
            assert 0.0 <= r.precision_at_k <= 1.0, f"Precision out of range for: {r.query}"

    def test_recall_in_range(self, results):
        for r in results:
            assert 0.0 <= r.recall_at_k <= 1.0, f"Recall out of range for: {r.query}"

    def test_mrr_in_range(self, results):
        for r in results:
            assert 0.0 <= r.mrr <= 1.0, f"MRR out of range for: {r.query}"

    def test_latency_is_positive(self, results):
        for r in results:
            assert r.latency_ms > 0, f"Invalid latency for: {r.query}"

    def test_retrieved_sources_count(self, results):
        for r in results:
            assert len(r.retrieved_sources) <= 4

    def test_average_precision_acceptable(self, results):
        avg_p = sum(r.precision_at_k for r in results) / len(results)
        assert avg_p >= 0.3, f"Average Precision@K too low: {avg_p:.2f}"

    def test_average_recall_acceptable(self, results):
        avg_r = sum(r.recall_at_k for r in results) / len(results)
        assert avg_r >= 0.5, f"Average Recall@K too low: {avg_r:.2f}"

    def test_average_mrr_acceptable(self, results):
        avg_mrr = sum(r.mrr for r in results) / len(results)
        assert avg_mrr >= 0.3, f"Average MRR too low: {avg_mrr:.2f}"
