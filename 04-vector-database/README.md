# The Vector Database: Postgres with pgvector

**Official Lecture:** [The vector database: Postgres with pgvector](https://fde-program.edversity.ai/lessons/week-09/vector-database)  
**Course:** Edversity Forward Deployed Engineering (FDE) Program — Week 9

---

## Learning Objectives

By studying and running this stage, you will understand:

1. Why an in-memory vector store (`InMemoryVectorStore`) stops working for real applications and why we persist chunks, labels, and vectors in a **vector database**.
2. How **Docker** and **Docker Compose** (`../compose.yaml`) launch PostgreSQL 18 + **pgvector** cleanly on port `5433` (isolated from any existing Postgres on `5432`) with a persistent volume (`rag-data`).
3. How LangChain's `PGEngine` and `PGVectorStore` create a real SQL table (`hr_chunks`) storing `content`, `embedding` (`vector(768)`), 10 typed metadata columns, and a full-text `words` column (`tsvector`).
4. How `SQLRecordManager` + LangChain's `index(..., cleanup="full", key_encoder="sha256")` perform **incremental ingestion** — skipping unchanged chunks, re-embedding only changed chunks, and deleting removed files.
5. How `<=>` (cosine distance) finds the nearest chunks across all **32 documents (365 chunks)** in milliseconds, and why you should start **without** an approximate HNSW index at small scale.

---

## Problem Being Solved

In Stage 3 (`03-embeddings`), `try_search.py` re-loaded and re-chunked only 3 files in RAM every run, and lost everything when the script exited. Now we prepare **all 32 documents (25 `.md` + 7 `.pdf`) once**, store their 365 chunks + 768-dim vectors + metadata labels in Postgres, and search them fast on every question without duplicating records.

---

## Features Implemented

- Everything from Stages 1–3 (`documents.py`, `chunks.py`, `embeddings.py`, shared `../.embeddings/` cache)
- `server/rag/store.py`:
  - `TABLE = "hr_chunks"`
  - `COLUMNS` — 10 typed SQL metadata columns (`file`, `title`, `code`, `version`, `effective`, `status`, `access`, `site`, `heading`, `page`) with `nullable=False` on required columns so missing security labels fail loudly.
  - `WORDS = HybridSearchConfig(tsv_column="words", tsv_lang="english")` — prepares the keyword search column ahead of Lecture 7.
  - `create_table()` and `open_store()`.
- `server/ingest.py`:
  - `ingest(folder=DOCUMENTS, fresh=False)` — creates `hr_chunks` if missing, initializes `SQLRecordManager` (`upsertion_record` table), chunks all 32 documents, and runs incremental `index(..., cleanup="full", source_id_key="file", key_encoder="sha256")`.
  - Supports `--fresh` flag when `embeddings.py` changes.
- `server/rag/search.py`:
  - `LIMIT = 6`, `store = cache(open_store)`, `search(question, limit=6)` using vector-only similarity search (`hybrid_search_config=None`).
- `server/try_search.py` — updated to search Postgres instead of RAM and print `"{title} v{version}: {heading}"`.
- `tests/test_store_and_search.py` — 4 offline unit tests verifying schema constraints, `functools.cache`, and incremental `index()` arguments (bringing total offline suite to **22 tests**).

---

## Folder Structure

```text
04-vector-database/
├── index.html, package.json, package-lock.json, pyproject.toml, uv.lock, vite.config.js
├── src/                               # Unchanged chat frontend
├── server/
│   ├── main.py, people.py, settings.py
│   ├── show_chunks.py                 # Stage 2 inspector
│   ├── ingest.py                      # New: incremental Postgres ingestion script
│   ├── try_search.py                  # Updated: searches Postgres hr_chunks table
│   ├── agent/
│   │   ├── assistant.py
│   │   └── prompt.py
│   └── rag/
│       ├── __init__.py
│       ├── documents.py               # Stage 2
│       ├── chunks.py                  # Stage 2
│       ├── embeddings.py              # Stage 3
│       ├── store.py                   # New: PGEngine + PGVectorStore + hr_chunks schema
│       └── search.py                  # New: cached PGVectorStore similarity search
├── tests/
│   ├── test_documents.py              # 7 offline tests
│   ├── test_chunks.py                 # 6 offline tests
│   ├── test_embeddings.py             # 5 offline tests
│   └── test_store_and_search.py       # 4 offline tests (mocked DB/index)
├── README.md
├── EXPLANATION.md
├── EXERCISES.md
├── COMMANDS.md
└── TEST_RESULTS.md
```

Shared root resources reused (never duplicated):
- `../compose.yaml` — Postgres 18 + pgvector container (`rag-db` on `127.0.0.1:5433`)
- `../.env` — `GEMINI_API_KEY` and optional `DATABASE_URL`
- `../.embeddings/` — shared disk embedding cache
- `../documents/` — all 32 HR documents

---

## Required Dependencies

- **Docker Desktop** running (for `pgvector/pgvector:pg18`)
- Python packages (already installed in `../my-rag/.venv`):
  - `langchain-postgres` (`Column`, `PGEngine`, `PGVectorStore`, `HybridSearchConfig`)
  - `langchain-classic` (`SQLRecordManager`)
  - `langchain-core` (`indexing.index`)
  - `psycopg[binary]` & `sqlalchemy`

---

## Running & Testing Commands (Windows PowerShell)

```powershell
# 1. Start Postgres + pgvector from repository root
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent"
docker compose up -d

# 2. Ingest all 32 documents into Postgres (from 04-vector-database/)
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\04-vector-database"
$env:PYTHONPATH = "server"
..\my-rag\.venv\Scripts\python.exe server\ingest.py

# 3. Search Postgres
..\my-rag\.venv\Scripts\python.exe server\try_search.py "Can I keep my unused holidays?"

# 4. Run all 22 offline tests (0 API/DB calls)
..\my-rag\.venv\Scripts\python.exe -m pytest -v
```

---

## Expected Behaviour

- **First `ingest.py`:** Embeds all 365 chunks (~42 already cached from Stage 3; ~323 newly embedded into `../.embeddings/` across ~4 minutes due to free tier's 100 texts/min limit) and prints:
  `{'num_added': 365, 'num_updated': 0, 'num_skipped': 0, 'num_deleted': 0}`
- **Second `ingest.py`:** Completes in seconds with:
  `{'num_added': 0, 'num_updated': 0, 'num_skipped': 365, 'num_deleted': 0}`
- **`try_search.py "Can I keep my unused holidays?"`:** Returns `Leave Policy v3.1` (the **outdated** 2024 PDF!) right at the top alongside `Leave Policy v4.0` — intentionally left unfiltered so we see the problem before fixing it in Lecture 7!

---

## Common Errors and Solutions

| Error | Cause | Fix |
| --- | --- | --- |
| `failed to connect to the docker API` | Docker Desktop is closed | Launch Docker Desktop and wait until `docker info` succeeds |
| `connection refused` on port `5433` | `rag-db` container isn't running | Run `docker compose up -d` in `rag-agent/` and check `docker compose ps` |
| `port is already allocated` | Another service uses `5433` | Change host port in `compose.yaml` and update `DATABASE_URL` in `../.env` |
| `No module named 'psycopg2'` | `DATABASE_URL` started with `postgresql://` instead of `postgresql+psycopg://` | Always use `postgresql+psycopg://postgres:postgres@localhost:5433/rag` |
| `extension "vector" is not available` | Connected to plain Postgres (like local port 5432) instead of pgvector image | Confirm connection points to `localhost:5433` (`pgvector/pgvector:pg18`) |
| `429 RESOURCE_EXHAUSTED` during first ingest | Free tier 100 texts/min limit | `@patient` auto-retries after 20s; if stopped, re-run `ingest.py` — cached vectors in `../.embeddings/` resume automatically |
| `Psycopg cannot use the 'ProactorEventLoop'` | Windows Python defaults to `ProactorEventLoop`, which async `psycopg` rejects inside `PGEngine` | Already fixed in `server/rag/store.py` using `asyncio.SelectorEventLoop()` via `PGEngine.from_engine(...)` on Windows |
