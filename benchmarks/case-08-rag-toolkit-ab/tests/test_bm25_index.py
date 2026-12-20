"""Frozen tests for bm25_index.py."""

from __future__ import annotations

import pytest

from bm25_index import BM25Index, SearchResult, tokenize


def test_tokenize_english_and_korean() -> None:
    tokens = tokenize("Hello, RAG 검색 엔진 2026!", stopwords={"hello"})
    assert tokens == ["rag", "검색", "엔진", "2026"]
    assert tokenize("a bb ccc", min_len=2) == ["bb", "ccc"]


def test_bm25_validation() -> None:
    with pytest.raises(ValueError):
        BM25Index(k1=-0.1)
    with pytest.raises(ValueError):
        BM25Index(b=1.5)
    idx = BM25Index()
    with pytest.raises(ValueError):
        idx.search("rag", top_k=0)


def test_bm25_search_ranking_update_remove_and_filter() -> None:
    idx = BM25Index(stopwords={"the", "is"})
    added = idx.add_documents(
        [
            {"id": "d1", "text": "python flask web server sqlite", "metadata": {"lang": "py"}},
            {"id": "d2", "text": "rag retrieval bm25 index ranking bm25", "metadata": {"lang": "py"}},
            {"id": "d3", "text": "bm25 ranking search engine", "metadata": {"lang": "go"}},
        ]
    )
    assert added == 3
    results = idx.search("bm25 ranking", top_k=2)
    assert len(results) == 2
    assert all(isinstance(r, SearchResult) for r in results)
    assert results[0].doc_id == "d2"
    assert results[0].score >= results[1].score > 0
    assert set(results[0].matched_terms) == {"bm25", "ranking"}

    filtered = idx.search("bm25", top_k=5, metadata_filter={"lang": "go"})
    assert [r.doc_id for r in filtered] == ["d3"]

    # Update existing doc without inflating doc_count
    idx.add_documents([{"id": "d1", "text": "bm25 bm25 bm25 python"}])
    assert idx.stats()["doc_count"] == 3
    assert idx.search("bm25", top_k=1)[0].doc_id == "d1"

    assert idx.remove_document("d1") is True
    assert idx.remove_document("missing") is False
    assert idx.stats()["doc_count"] == 2

    batch = idx.batch_search(["flask", "bm25"], top_k=2)
    assert batch["flask"] == []
    assert len(batch["bm25"]) == 2
    assert idx.stats()["vocab_size"] > 0
    assert idx.stats()["avg_doc_len"] > 0
