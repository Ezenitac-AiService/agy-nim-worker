"""Frozen tests for chunker.py."""

from __future__ import annotations

import pytest

from chunker import Chunk, chunk_documents, chunk_text, summarize_chunks


def test_chunk_text_validation_and_empty() -> None:
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=0)
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=10, overlap=-1)
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=10, overlap=10)
    assert chunk_text("") == []
    assert chunk_text("   \n\t  ") == []


def test_chunk_text_basic_and_metadata_copy() -> None:
    meta = {"source": "notes.md", "tags": ["rag"]}
    text = "First sentence here. Second sentence follows. Third sentence ends."
    chunks = chunk_text(text, doc_id="d1", chunk_size=35, overlap=8, metadata=meta)
    assert len(chunks) >= 2
    assert all(isinstance(c, Chunk) for c in chunks)
    assert [c.index for c in chunks] == list(range(len(chunks)))
    assert chunks[0].chunk_id == "d1#c0"
    assert chunks[0].doc_id == "d1"
    for c in chunks:
        assert 0 <= c.start_char < c.end_char <= len(text)
        assert c.text == text[c.start_char : c.end_char]
    meta["source"] = "mutated.md"
    assert chunks[0].metadata["source"] == "notes.md"


def test_chunk_text_sentence_boundary_and_newlines() -> None:
    text = "Alpha beta gamma.\r\nDelta epsilon zeta!\rEta theta iota?"
    chunks = chunk_text(text, doc_id="s1", chunk_size=24, overlap=4, respect_sentences=True)
    assert len(chunks) >= 2
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    for c in chunks:
        assert c.text == normalized[c.start_char : c.end_char]
        assert "\r" not in c.text


def test_chunk_documents_and_summarize() -> None:
    docs = [
        {"id": "a", "text": "One two three four five six seven eight nine ten.", "metadata": {"k": 1}},
        {"id": "b", "text": "   "},
        {"id": "c", "text": "Short doc."},
    ]
    chunks = chunk_documents(docs, chunk_size=25, overlap=5)
    assert {c.doc_id for c in chunks} == {"a", "c"}
    summary = summarize_chunks(chunks)
    assert summary["count"] == len(chunks)
    assert summary["doc_count"] == 2
    assert summary["total_chars"] == sum(len(c.text) for c in chunks)
    assert summary["min_chars"] <= summary["avg_chars"] <= summary["max_chars"]

    empty_summary = summarize_chunks([])
    assert empty_summary == {
        "count": 0,
        "total_chars": 0,
        "avg_chars": 0.0,
        "min_chars": 0,
        "max_chars": 0,
        "doc_count": 0,
    }
