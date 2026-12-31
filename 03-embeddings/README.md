# Embeddings: Search by Meaning

**Official Lecture:** [Embeddings: search by meaning](https://fde-program.edversity.ai/lessons/week-09/embeddings)  
**Course:** Edversity Forward Deployed Engineering (FDE) Program — Week 9

---

## Learning Objectives

By studying and running this stage, you will understand:

1. What an **embedding** is: turning text into a list of 768 numbers (**vector**) that captures its meaning.
2. Why keyword search (`Ctrl+F`) misses *"Can I keep my unused holidays?"* when the policy says *"Carrying days over"*, and how embeddings solve it.
3. How **cosine similarity** measures how close two meanings are (using simple 2D/3D numerical examples).
4. Why document embeddings and query embeddings need separate task prefixes (`title: ... | text: ...` vs. `task: search result | query: ...`) for `gemini-embedding-2`.
5. How to protect your Gemini Free Tier (100 texts/minute, 1,000 texts/day) using `tenacity` retries and LangChain's `CacheBackedEmbeddings` + `LocalFileStore` in the shared `../.embeddings/` folder.
6. What embeddings **cannot** do (truth/currency, exact codes like `HR-13`, counting/math) and why similarity scores are for **ranking**, not hard cutoffs.

---

## Problem Being Solved

In Stage 2 (`02-documents-to-chunks`), we turned 32 HR files into 365 clean, labeled chunks. Now we need a way to find which chunks match an employee's question — even when the employee uses completely different words (like *"holidays"* instead of *"days"*, typos, or even Urdu).

---

## Features Implemented

- Everything from `02-documents-to-chunks` (`PolicyLoader`, `make_chunks`, `show_chunks.py`, 13 document/chunk tests)
- `server/rag/embeddings.py`:
  - `DIMENSIONS = 768`
  - `gemini = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2", output_dimensionality=768)`
  - `patient` — `tenacity` retry decorator that waits 20s only on per-minute (`per minute`) rate-limit errors, stopping immediately on daily quota errors.
  - `PolicyEmbeddings(Embeddings)` — adds `title: ... | text: ...` for documents and `task: search result | query: ...` for queries.
  - `embeddings` — `CacheBackedEmbeddings.from_bytes_store(...)` saving vectors in shared `../.embeddings/` keyed by SHA-256 and namespace `gemini-embedding-2-768-v1-`.
- `server/try_search.py` — small in-memory semantic search (`InMemoryVectorStore`) over 3 policies (`leave-policy.md`, `remote-working-policy.md`, `equipment-policy.md`).
- `tests/test_embeddings.py` — 5 offline tests using a stand-in `FakeGeminiEmbeddings` (0 API calls), bringing the suite to **18 tests**.

---

## Folder Structure

```text
03-embeddings/
├── index.html, package.json, package-lock.json, pyproject.toml, uv.lock, vite.config.js
├── src/                         # Unchanged chat frontend
├── server/
│   ├── main.py, people.py, settings.py
│   ├── show_chunks.py           # From Stage 2
│   ├── try_search.py            # New: in-memory semantic search over 3 policies
│   ├── agent/
│   │   ├── assistant.py
│   │   └── prompt.py
│   └── rag/
│       ├── __init__.py
│       ├── documents.py         # From Stage 2
│       ├── chunks.py            # From Stage 2
│       └── embeddings.py        # New: PolicyEmbeddings + tenacity retry + LocalFileStore cache
├── tests/
│   ├── test_documents.py        # 7 offline tests (Stage 2)
│   ├── test_chunks.py           # 6 offline tests (Stage 2)
│   └── test_embeddings.py       # 5 offline tests (Stage 3 — 0 API calls)
├── README.md
├── EXPLANATION.md
├── EXERCISES.md
├── COMMANDS.md
└── TEST_RESULTS.md
```

Shared root folder created/used automatically (ignored by Git):
- `../.embeddings/` — caches every vector so you never pay or spend free-tier quota twice for the same text across `03-embeddings/`, `04-vector-database/`, `05-answers-with-sources/`, or `my-rag/`.

---

## Required Dependencies

- Python packages (already installed in `../my-rag/.venv`):
  - `langchain-google-genai` (`GoogleGenerativeAIEmbeddings`)
  - `langchain-classic` (`CacheBackedEmbeddings`, `LocalFileStore`)
  - `langchain-core` (`Embeddings`, `InMemoryVectorStore`)
  - `tenacity` (`retry`, `retry_if_exception_message`, `wait_fixed`, `stop_after_attempt`)

---

## Running & Testing Commands (Windows PowerShell)

```powershell
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\03-embeddings"
$env:PYTHONPATH = "server"

# Run all 18 offline unit tests (0 API calls)
..\my-rag\.venv\Scripts\python.exe -m pytest -v

# Run live in-memory semantic search over 3 policies
..\my-rag\.venv\Scripts\python.exe server\try_search.py "Can I keep my unused holidays?"
..\my-rag\.venv\Scripts\python.exe server\try_search.py "What's the capital of France?"
```

---

## Expected Behaviour

- `pytest -v` reports **18 passed** with 0 Gemini API calls.
- First run of `try_search.py` embeds the 3 policy files (~40 chunks) and caches their 768-dim vectors in `../.embeddings/`.
- `"Can I keep my unused holidays?"` ranks **`Leave Policy: 2. Annual leave > 2.6 Carrying days over`** at #1 (score ~`0.75`).
- Second run is near-instant for the documents because vectors come straight from disk cache!
- An unrelated query (`"What's the capital of France?"`) still returns 5 nearest chunks, proving vector search always returns the closest matches even when nothing fits.

---

## Common Errors and Solutions

| Error | Cause | Fix |
| --- | --- | --- |
| `429 RESOURCE_EXHAUSTED ... per minute` | Free tier allows 100 embedding texts/minute | `patient` decorator waits 20s and retries automatically |
| `429 RESOURCE_EXHAUSTED ... per day` | Free tier allows 1,000 embedding texts/day | Stops immediately (`patient` does not loop on daily limits); wait until next day or rely on `../.embeddings/` cache |
| `ValueError: not enough values to unpack` | Text passed to `embed_documents` does not start with `"Title: ..."` | Always pass chunks produced by `make_chunks()` (which prepends `"{title}: {heading}\n\n"`) |
| Old vectors returned after editing `embeddings.py` | Cache only hashes the input text, not your code | Bump `namespace` (e.g., `v1-` → `v2-`) whenever you change model, dimensions, or text prefixes |
