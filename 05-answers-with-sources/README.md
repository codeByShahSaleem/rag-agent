# Answers with Sources: The First Complete RAG

**Official Lecture:** [Answers with sources: the first complete RAG](https://fde-program.edversity.ai/lessons/week-09/answers-with-sources)  
**Course:** Edversity Forward Deployed Engineering (FDE) Program — Week 9

---

## Learning Objectives

By studying and running this stage, you will understand:

1. How the two halves of RAG — **Retrieval** (Stages 2–4) and **Generation** (Stage 1) — connect into your first complete end-to-end RAG assistant.
2. How **LangGraph** structures workflows with **State**, **Nodes**, **Edges**, **Context**, and `builder.compile()`.
3. How to build a grounded RAG prompt with 4 clear parts: **System Rules**, numbered `<source>` XML blocks (carrying metadata labels like `effective`, `status`, `site`), **Employee Details**, and the **Question**.
4. How verifiable **citations** work: the LLM only writes `[1]`, while our **server** streams the real database chunk text to the React frontend so the LLM can never forge a fake source.
5. Why teaching an AI to say *"I couldn't find that"* (`"Not mentioned" isn't "no"`) and defending against **indirect prompt injection** (`staff-suggestions-2026-q3.md` #5) are essential.
6. What problems **still remain on purpose** (confidential salary leaks to non-HR users, outdated v3.1 leave policy appearing in results, follow-up questions losing context) — motivating Lectures 6–8!

---

## Problem Being Solved

In Stage 4 (`04-vector-database`), we stored all 365 chunks in Postgres and retrieved the top 6 matches in milliseconds — but nothing yet handed those 6 chunks to Gemini or showed clickable citations in the browser.

Now, when Sana asks *"How many unused leave days can I carry over?"*:
- Instead of sending **25,850 tokens** (Stage 1 paste-everything), we send **~1,500–2,000 tokens** (just the 6 retrieved chunks + Sana's grade/site details).
- Every fact carries a clickable `[1]` button that opens the real policy text, heading, version, and PDF page number from Postgres!

---

## Features Implemented

- Everything from Stages 1–4 (`PolicyLoader`, `make_chunks`, `PolicyEmbeddings`, `.embeddings/` cache, `PGVectorStore`, `ingest.py`, `search.py`)
- `server/rag/search.py`: added `as_source(chunk)` turning a LangChain `Document` into a plain JSON-friendly dict (`id`, `text` without prepended title/heading via `body()`, plus all metadata).
- `server/agent/prompt.py`: full grounded HR `SYSTEM_PROMPT` covering document precedence (`site addendum > policy > handbook`), non-policy status handling, concise style, deadlines, `[n]` citations, `"Not mentioned" isn't "no"` + HR Helpdesk fallback (`hr@zarqan.example, extension 200`), language matching, and prompt-injection defense.
- `server/agent/assistant.py`: complete **LangGraph** graph (`START -> retrieve -> generate -> END`) with:
  - `State(MessagesState)` adding `sources: list[dict]`
  - `@dataclass(frozen=True) class Context` holding immutable `employee: Employee`
  - `retrieve()` and `generate()` nodes + `format_source()` XML builder
  - `graph.stream(..., stream_mode=["messages", "updates"])` emitting `"source"` and `"token"` events directly to FastAPI (`server/main.py`) and React (`src/App.jsx`) without changing a single line of `main.py` or `src/App.jsx`!
- `tests/test_rag_graph.py`: 4 offline tests (bringing total offline suite to **26 tests**) verifying `as_source`, `format_source`, LangGraph streaming, and FastAPI `/api/chat` NDJSON streaming with a fake model (0 API/DB calls).

---

## Folder Structure

```text
05-answers-with-sources/
├── index.html, package.json, package-lock.json, pyproject.toml, uv.lock, vite.config.js
├── src/                               # Unchanged React frontend (renders [1] citation buttons!)
├── server/
│   ├── main.py, people.py, settings.py
│   ├── show_chunks.py, try_search.py, ingest.py
│   ├── agent/
│   │   ├── prompt.py                  # Updated: full grounded RAG rules + safety
│   │   └── assistant.py               # Updated: LangGraph START -> retrieve -> generate -> END
│   └── rag/
│       ├── __init__.py
│       ├── documents.py
│       ├── chunks.py
│       ├── embeddings.py
│       ├── store.py
│       └── search.py                  # Updated: added as_source()
├── tests/
│   ├── test_documents.py              # 7 offline tests
│   ├── test_chunks.py                 # 6 offline tests
│   ├── test_embeddings.py             # 5 offline tests
│   ├── test_store_and_search.py       # 4 offline tests
│   └── test_rag_graph.py              # 4 offline tests (LangGraph + FastAPI TestClient)
├── README.md
├── EXPLANATION.md
├── EXERCISES.md
├── COMMANDS.md
└── TEST_RESULTS.md
```

---

## Required Dependencies

- **Docker Desktop** running with `rag-db` Postgres + pgvector (`docker compose up -d` in `rag-agent/`, already ingested with 365 chunks!)
- **Python 3.14+** (`langgraph`, `langchain-core`, `langchain-google-genai`, `langchain-postgres`, `fastapi[standard]`)
- **Node.js 22.12+** (`npm.cmd`) for the React UI

---

## Running & Testing Commands (Windows PowerShell)

```powershell
# 1. Ensure Postgres + pgvector is running (from rag-agent/)
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent"
docker compose ps

# 2. Run all 26 offline unit tests (from 05-answers-with-sources/, 0 DB/API calls)
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\05-answers-with-sources"
$env:PYTHONPATH = "server"
..\my-rag\.venv\Scripts\python.exe -m pytest -v

# 3. Start backend + frontend (if local .venv and node_modules installed here)
npm.cmd run dev

# Or start FastAPI backend using shared .venv:
..\my-rag\.venv\Scripts\python.exe -m fastapi dev server\main.py --port 8100 --reload-dir server
```

Open `http://localhost:5173`, select **Sana**, and ask:
1. `"How many unused leave days can I carry over?"` (click `[1]` to inspect the real policy text!)
2. `"What is form HR-13?"`
3. `"Does the company give us shares?"`

---

## Expected Behaviour

- Input tokens drop dramatically from **~25,850** (Stage 1) down to **~1,500–2,000** tokens!
- Answers are tailored to the selected employee (`Sana`, grade `G4`, `Lahore`, 2 years) and include clickable `[1]` citation buttons backed by real Postgres chunks.
- Unknown topics (`"Does the company give us shares?"`) politely admit the documents don't mention shares and refer the employee to the HR Helpdesk (`hr@zarqan.example`, extension 200).
- **Intentional bugs visible in Step 5** (not fixed until Lectures 6–8):
  - Sana (non-HR) can still retrieve and see `confidential-salary-bands-2026.md` because no SQL access filter exists yet.
  - Superseded `Leave Policy v3.1` (2024 PDF) still appears in search results.
  - Short follow-up questions like `"And in Faisalabad?"` search using only the last message and lose the previous topic (`"night shift"`).

---

## Common Errors and Solutions

| Error | Cause | Fix |
| --- | --- | --- |
| `Table hr_chunks does not exist` | Postgres database is empty | Run `ingest.py` first |
| Citation numbers `[1]` are plain text, not buttons | `answer()` didn't yield `{"type": "source", ...}` events | Check `elif "retrieve" in data:` branch in `assistant.py` |
| Answer contains no `[n]` numbers | Missing square-bracket rule in `prompt.py` | Verify `After each fact, put the number of its source in square brackets, like [2].` is in `SYSTEM_PROMPT` |
| `connection refused` on port `5433` | `rag-db` container stopped | Run `docker compose up -d` from `rag-agent/` |
