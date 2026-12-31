"""Offline tests for store schema, search caching, and ingest wiring (0 DB/API calls)."""

from langchain_core.documents import Document

import ingest as ingest_module
from rag import search as search_module
from rag import store as store_module


def test_store_columns_and_nullable_constraints():
    by_name = {col.name: col for col in store_module.COLUMNS}
    assert set(by_name) == {
        "file",
        "title",
        "code",
        "version",
        "effective",
        "status",
        "access",
        "site",
        "heading",
        "page",
    }
    # Required labels fail loudly if missing
    for required in ("file", "title", "code", "version", "effective", "status", "access", "heading"):
        assert by_name[required].nullable is False
    # Optional labels may be None (global docs have no site; markdown has no page)
    assert by_name["site"].nullable is True
    assert by_name["page"].nullable is True
    assert by_name["page"].data_type == "INTEGER"


def test_hybrid_search_config_uses_english_words_column():
    assert store_module.WORDS.tsv_column == "words"
    assert store_module.WORDS.tsv_lang == "english"
    assert store_module.TABLE == "hr_chunks"


def test_search_uses_cached_store_and_vector_only_mode(monkeypatch):
    calls: list[tuple] = []

    class FakeStore:
        def similarity_search(self, question, k, hybrid_search_config):
            calls.append((question, k, hybrid_search_config))
            return [Document(page_content="Carry 8 days", metadata={"title": "Leave Policy"})]

    opened = []

    def fake_open():
        opened.append(1)
        return FakeStore()

    search_module.store.cache_clear()
    monkeypatch.setattr(search_module, "open_store", fake_open)
    # Rebind cached wrapper to the monkeypatched open_store for this test
    monkeypatch.setattr(search_module, "store", search_module.cache(fake_open))

    res1 = search_module.search("unused holidays")
    res2 = search_module.search("sick leave", limit=3)

    assert len(opened) == 1  # opened once and cached
    assert len(res1) == 1 and len(res2) == 1
    assert calls == [
        ("unused holidays", 6, None),
        ("sick leave", 3, None),
    ]


def test_ingest_creates_table_if_missing_and_runs_incremental_index(monkeypatch, tmp_path):
    created = []
    recorded_args = {}

    class FakeInspector:
        def has_table(self, name):
            return False

    class FakeRecordManager:
        def __init__(self, namespace, db_url):
            self.namespace = namespace
            self.db_url = db_url
            self.schema_created = False

        def create_schema(self):
            self.schema_created = True

    def fake_index(chunks, records, vectorstore, **kwargs):
        recorded_args["chunks"] = chunks
        recorded_args["records"] = records
        recorded_args["vectorstore"] = vectorstore
        recorded_args["kwargs"] = kwargs
        return {"num_added": len(chunks), "num_updated": 0, "num_skipped": 0, "num_deleted": 0}

    monkeypatch.setattr(ingest_module, "create_engine", lambda url: object())
    monkeypatch.setattr(ingest_module, "inspect", lambda eng: FakeInspector())
    monkeypatch.setattr(ingest_module, "create_table", lambda: created.append(True))
    monkeypatch.setattr(ingest_module, "SQLRecordManager", FakeRecordManager)
    monkeypatch.setattr(ingest_module, "load_folder", lambda folder: [Document(page_content="A", metadata={"title": "T", "heading": "H", "file": "a.md"})])
    monkeypatch.setattr(ingest_module, "make_chunks", lambda secs: secs)
    monkeypatch.setattr(ingest_module, "open_store", lambda: "FAKE_STORE")
    monkeypatch.setattr(ingest_module, "index", fake_index)

    result = ingest_module.ingest(folder=tmp_path, fresh=False)

    assert created == [True]
    assert recorded_args["records"].schema_created is True
    assert recorded_args["kwargs"] == {
        "batch_size": 50,
        "cleanup": "full",
        "source_id_key": "file",
        "key_encoder": "sha256",
        "force_update": False,
    }
    assert result["num_added"] == 1
