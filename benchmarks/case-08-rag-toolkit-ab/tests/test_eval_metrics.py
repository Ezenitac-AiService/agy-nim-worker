"""Frozen tests for eval_metrics.py."""

from __future__ import annotations

import math
import pytest

from eval_metrics import (
    evaluate_run,
    format_markdown_report,
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


def test_metrics_validation_and_empty_relevant() -> None:
    with pytest.raises(ValueError):
        precision_at_k(["a"], {"a"}, 0)
    with pytest.raises(ValueError):
        recall_at_k(["a"], {"a"}, -1)
    with pytest.raises(ValueError):
        ndcg_at_k(["a"], {"a"}, 0)
    assert precision_at_k(["a", "b"], set(), 2) == 0.0
    assert recall_at_k(["a", "b"], set(), 2) == 0.0
    assert mrr(["a", "b"], set()) == 0.0
    assert ndcg_at_k(["a", "b"], set(), 2) == 0.0


def test_binary_and_duplicate_handling() -> None:
    ranked = ["d1", "d1", "d2", "d3"]
    relevant = {"d1", "d3"}
    assert precision_at_k(ranked, relevant, 3) == pytest.approx(1 / 3)
    assert recall_at_k(ranked, relevant, 3) == pytest.approx(0.5)
    assert recall_at_k(ranked, relevant, 4) == pytest.approx(1.0)
    assert mrr(["x", "d3", "d1"], relevant) == pytest.approx(0.5)


def test_ndcg_graded_and_perfect() -> None:
    rel = {"d1": 3.0, "d2": 1.0}
    assert ndcg_at_k(["d1", "d2", "d3"], rel, 3) == pytest.approx(1.0)
    expected_dcg = 1.0 / math.log2(2) + 3.0 / math.log2(3)
    expected_idcg = 3.0 / math.log2(2) + 1.0 / math.log2(3)
    assert ndcg_at_k(["d2", "d1"], rel, 2) == pytest.approx(expected_dcg / expected_idcg)


def test_evaluate_run_and_markdown_report() -> None:
    queries = [
        {"query_id": "q1", "ranked_ids": ["d1", "d2"], "relevant_ids": {"d1"}},
        {"query_id": "q2", "ranked_ids": ["d2", "d1"], "relevant_ids": {"d1", "d3"}},
    ]
    res = evaluate_run(queries, ks=(1, 2))
    assert res["query_count"] == 2
    assert res["ks"] == [1, 2]
    assert len(res["per_query"]) == 2
    assert res["macro"]["mrr"] == pytest.approx(0.75)
    assert res["macro"]["precision@1"] == pytest.approx(0.5)
    md = format_markdown_report(res, title="Test Eval")
    assert "# Test Eval" in md
    assert "0.7500" in md
    assert "mrr" in md.lower()
