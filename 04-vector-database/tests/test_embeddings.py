"""Offline tests for PolicyEmbeddings and CacheBackedEmbeddings (0 API calls)."""

import pytest
from langchain_classic.embeddings import CacheBackedEmbeddings
from langchain_classic.storage import LocalFileStore
from tenacity import wait_none

from rag import embeddings as emb_module


class FakeGeminiEmbeddings:
    """Stand-in embedding backend so tests never hit Gemini or use quota."""

    def __init__(self, fail_once: Exception | None = None):
        self.doc_calls: list[list[str]] = []
        self.query_calls: list[str] = []
        self.fail_once = fail_once

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.doc_calls.append(texts)
        if self.fail_once is not None:
            err, self.fail_once = self.fail_once, None
            raise err
        return [[float(len(t)), 1.0, 0.5] for t in texts]

    def embed_query(self, text: str) -> list[float]:
        self.query_calls.append(text)
        if self.fail_once is not None:
            err, self.fail_once = self.fail_once, None
            raise err
        return [float(len(text)), 1.0, 0.5]


def test_embed_documents_marks_title_and_text(monkeypatch):
    fake = FakeGeminiEmbeddings()
    monkeypatch.setattr(emb_module, "gemini", fake)

    vectors = emb_module.PolicyEmbeddings().embed_documents(
        ["Leave Policy: 2.6 Carrying days over\n\nUp to 8 unused days."]
    )

    assert len(vectors) == 1
    assert fake.doc_calls == [
        ["title: Leave Policy | text: 2.6 Carrying days over\n\nUp to 8 unused days."]
    ]


def test_embed_query_adds_search_task_prefix(monkeypatch):
    fake = FakeGeminiEmbeddings()
    monkeypatch.setattr(emb_module, "gemini", fake)

    vector = emb_module.PolicyEmbeddings().embed_query("Can I keep my unused holidays?")

    assert len(vector) == 3
    assert fake.query_calls == [
        "task: search result | query: Can I keep my unused holidays?"
    ]


def test_cache_reuses_saved_document_and_query_vectors(monkeypatch, tmp_path):
    fake = FakeGeminiEmbeddings()
    monkeypatch.setattr(emb_module, "gemini", fake)

    cached = CacheBackedEmbeddings.from_bytes_store(
        emb_module.PolicyEmbeddings(),
        LocalFileStore(tmp_path),
        namespace="test-v1-",
        query_embedding_cache=True,
        key_encoder="sha256",
    )

    doc = ["Leave Policy: 2.6 Carrying days over\n\nUp to 8 days."]
    first_docs = cached.embed_documents(doc)
    second_docs = cached.embed_documents(doc)
    assert first_docs == second_docs
    assert len(fake.doc_calls) == 1  # second call came from disk cache

    first_q = cached.embed_query("unused holidays")
    second_q = cached.embed_query("unused holidays")
    assert first_q == second_q
    assert len(fake.query_calls) == 1


def test_changing_namespace_misses_old_cache(monkeypatch, tmp_path):
    fake = FakeGeminiEmbeddings()
    monkeypatch.setattr(emb_module, "gemini", fake)
    store = LocalFileStore(tmp_path)

    v1 = CacheBackedEmbeddings.from_bytes_store(
        emb_module.PolicyEmbeddings(),
        store,
        namespace="v1-",
        query_embedding_cache=True,
        key_encoder="sha256",
    )
    v2 = CacheBackedEmbeddings.from_bytes_store(
        emb_module.PolicyEmbeddings(),
        store,
        namespace="v2-",
        query_embedding_cache=True,
        key_encoder="sha256",
    )

    v1.embed_query("unused holidays")
    v2.embed_query("unused holidays")
    assert len(fake.query_calls) == 2


def test_retries_per_minute_limit_but_stops_on_daily_limit(monkeypatch):
    # Remove the 20s sleep in unit tests while keeping the exact retry condition
    monkeypatch.setattr(emb_module.PolicyEmbeddings.embed_query.retry, "wait", wait_none())

    fake_rpm = FakeGeminiEmbeddings(fail_once=RuntimeError("429 quota exceeded per minute"))
    monkeypatch.setattr(emb_module, "gemini", fake_rpm)
    result = emb_module.PolicyEmbeddings().embed_query("retry me")
    assert len(result) == 3
    assert len(fake_rpm.query_calls) == 2

    fake_daily = FakeGeminiEmbeddings(fail_once=RuntimeError("429 quota exceeded per day"))
    monkeypatch.setattr(emb_module, "gemini", fake_daily)
    with pytest.raises(RuntimeError, match="per day"):
        emb_module.PolicyEmbeddings().embed_query("stop immediately")
    assert len(fake_daily.query_calls) == 1
