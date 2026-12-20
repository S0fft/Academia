"""Модульні тести RAG-системи."""

import pytest

import config
import step5_generate as generate

from step2_chunk import load_jsonl, parse_document
from step4_retrieve import parse_query, best_similarity, is_relevant


def test_chunks_count():
    chunks = load_jsonl(config.CHUNKS_PATH)
    assert len(chunks) > 0
    assert len({c["metadata"]["doc"] for c in chunks}) == 9


def test_chunk_size():
    chunks = load_jsonl(config.CHUNKS_PATH)
    assert all(0 < len(c["text"]) <= config.CHUNK_SIZE for c in chunks)


def test_unique_ids():
    chunks = load_jsonl(config.CHUNKS_PATH)
    assert len({c["id"] for c in chunks}) == len(chunks)


def test_metadata():
    chunks = load_jsonl(config.CHUNKS_PATH)
    required = {"doc", "title", "section", "topic", "has_code", "url"}

    assert all(required <= c["metadata"].keys() for c in chunks)


def test_invalid_document():
    with pytest.raises(ValueError):
        parse_document("# Document without metadata")


def test_query_filter():
    docs = {"password-storage": "Password Storage Cheat Sheet"}
    query, selected = parse_query("@password-storage What is pepper?", docs)

    assert query == "What is pepper?"
    assert selected == ["password-storage"]


def test_best_similarity():
    hits = [{"similarity": 0.3}, {"similarity": 0.8}]
    assert best_similarity(hits) == 0.8


def test_relevance():
    assert is_relevant([{"similarity": 0.9}])
    assert not is_relevant([{"similarity": 0.1}])
    assert not is_relevant([])


def test_citations():
    assert generate.cited_numbers("[1, 2] [2] [3]") == [1, 2, 3]
    assert generate.cited_numbers("`array[5]` [1]") == [1]


def test_refusal(monkeypatch):
    def forbidden_llm(*args, **kwargs):
        pytest.fail("LLM не повинна викликатися")

    monkeypatch.setattr(generate, "llm", forbidden_llm)

    result = generate.answer("Стороннє запитання", None, hits=[{"similarity": 0.1}])

    assert result["answer"] == generate.NO_ANSWER
    assert result["sources"] == []


def test_invalid_citation(monkeypatch):
    monkeypatch.setattr(generate, "llm", lambda messages: "Відповідь [1, 99]")

    hit = {
        "id": "test:section:0",
        "text": "Test context",
        "similarity": 0.9,
        "metadata": {
            "doc": "test",
            "title": "Test document",
            "section": "Section",
            "url": "https://example.com",
        },
    }

    result = generate.answer("Test?", None, hits=[hit])

    assert len(result["sources"]) == 1
    assert result["sources"][0]["n"] == 1
    assert result["warnings"]
