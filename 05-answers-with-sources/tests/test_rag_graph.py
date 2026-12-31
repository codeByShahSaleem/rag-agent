"""Offline tests for the LangGraph RAG pipeline and FastAPI streaming (0 DB/API calls)."""

import json

from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

import main as main_module
from agent import assistant
from people import EMPLOYEES
from rag.search import as_source


def sample_chunk(site=None) -> Document:
    return Document(
        id="chunk-1",
        page_content="Leave Policy: 2. Annual leave > 2.6 Carrying days over\n\nYou can carry up to 8 unused days into the next year.",
        metadata={
            "file": "leave-policy.md",
            "title": "Leave Policy",
            "code": "HR-POL-03",
            "version": "4.0",
            "effective": "2026-01-01",
            "status": "current",
            "access": "everyone",
            "site": site,
            "heading": "2. Annual leave > 2.6 Carrying days over",
            "page": None,
        },
    )


def test_as_source_strips_prepended_title_and_keeps_metadata():
    source = as_source(sample_chunk())
    assert source["id"] == "chunk-1"
    assert source["text"] == "You can carry up to 8 unused days into the next year."
    assert source["title"] == "Leave Policy"
    assert source["version"] == "4.0"


def test_format_source_includes_xml_tags_and_optional_site():
    global_xml = assistant.format_source(1, as_source(sample_chunk(site=None)))
    assert '<source number="1" document="Leave Policy"' in global_xml
    assert 'effective="2026-01-01" status="current">' in global_xml
    assert "site=" not in global_xml
    assert global_xml.endswith("\n</source>")

    site_xml = assistant.format_source(2, as_source(sample_chunk(site="Karachi")))
    assert 'site="Karachi only">' in site_xml


def test_rag_graph_streams_sources_and_tokens(monkeypatch):
    fake_model = GenericFakeChatModel(
        messages=iter([AIMessage(content="You can carry up to 8 unused days [1].")])
    )
    monkeypatch.setattr(assistant, "search", lambda q: [sample_chunk()])
    monkeypatch.setattr(assistant, "model", fake_model)

    events = list(assistant.answer("Can I carry over leave?", EMPLOYEES["sana"], []))

    source_events = [e for e in events if e["type"] == "source"]
    token_text = "".join(e["text"] for e in events if e["type"] == "token")

    assert len(source_events) == 1
    assert source_events[0]["number"] == 1
    assert source_events[0]["title"] == "Leave Policy"
    assert token_text == "You can carry up to 8 unused days [1]."


def test_fastapi_chat_endpoint_streams_ndjson_sources_and_tokens(monkeypatch):
    fake_model = GenericFakeChatModel(
        messages=iter([AIMessage(content="Carry up to 8 days [1].")])
    )
    monkeypatch.setattr(assistant, "search", lambda q: [sample_chunk()])
    monkeypatch.setattr(assistant, "model", fake_model)

    client = TestClient(main_module.app)
    res_emp = client.get("/api/employees")
    assert res_emp.status_code == 200
    assert any(p["id"] == "sana" for p in res_emp.json())

    res_chat = client.post(
        "/api/chat",
        json={"message": "How many days carry over?", "history": [], "employee": "sana"},
    )
    assert res_chat.status_code == 200
    lines = [json.loads(line) for line in res_chat.text.splitlines() if line.strip()]
    assert any(e["type"] == "source" and e["number"] == 1 for e in lines)
    joined = "".join(e["text"] for e in lines if e["type"] == "token")
    assert "8 days [1]" in joined
