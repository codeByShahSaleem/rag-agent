# The Problem: An Assistant That Makes Things Up

**Official Lecture:** [The problem: an assistant that makes things up](https://fde-program.edversity.ai/lessons/week-09/the-problem)  
**Course:** Edversity Forward Deployed Engineering (FDE) Program — Week 9

---

## Learning Objectives

By studying and running this stage, you will understand:

1. How to initialize and call Gemini through **LangChain** (`ChatGoogleGenerativeAI`) instead of calling Google's raw SDK directly (like in Week 8).
2. How LangChain represents conversations as lists of message objects (`SystemMessage`, `HumanMessage`, `AIMessage`, `AnyMessage`).
3. The difference between `model.invoke()` (wait for the full answer) and `model.stream()` (send words live with Python `Iterator` and `yield`).
4. Why an LLM with **no company documents** confidently invents (hallucinates) fake company rules, salaries, and form names.
5. How pasting all 25 Markdown documents into the system prompt immediately improves accuracy — and why that simple fix breaks down on **cost, missing sources, old vs. new conflicts, and confidential data leaks**.
6. How to measure real input token counts (`usage_metadata["input_tokens"]`) and test the effect of `thinking_level`.

---

## Problem Being Solved

Zarqan Logistics has 640 employees across five sites and 32 HR policy documents. HR spends all day answering repeat questions like *"How many days of annual leave do I get?"* or *"What is form HR-13?"*.

This stage demonstrates two things:
- **Problem 1 (No Documents):** A plain AI assistant guesses answers confidently and sounds right even when it is completely wrong.
- **Problem 2 (Paste Everything):** Stuffing all Markdown files into the prompt fixes accuracy for simple questions, but sends ~25,800+ tokens on every single question, skips PDFs, shows no verifiable sources, and hands confidential HR salary data to the model on every prompt.

This proves why we need **RAG (Retrieval-Augmented Generation)** in the next stages.

---

## Features Implemented

- Starter HR Assistant chat UI (`src/App.jsx`) + FastAPI streaming server (`server/main.py`) with 5 simulated Zarqan Logistics employees (`server/people.py`).
- Clean baseline LangChain streaming assistant (`server/agent/assistant.py`) matching the end-of-lecture state instructed by the teacher (*"take `all_documents` out again, and put `answer` back as it was"*).
- Preserved Step 5 paste-everything experiment in a separate module (`server/agent/assistant_all_docs.py`) so you can compare both without losing the starter baseline.
- Reproducible experiment runner (`server/experiments.py`) for Before vs. After and `thinking_level` comparisons.
- Offline mock unit tests (`tests/test_assistant.py`) that test all logic with **0 API calls**.

---

## Folder Structure

```text
01-the-problem/
├── index.html                           # React page entry point
├── package.json                         # Frontend dependencies and npm.cmd scripts
├── package-lock.json                    # Locked Node dependency versions
├── pyproject.toml                       # Python dependencies and pytest config
├── uv.lock                              # Locked Python dependency versions
├── vite.config.js                       # Vite dev server (port 5173) proxying /api -> 8100
├── src/
│   ├── App.jsx                          # Complete chat UI (unchanged across all Week 9 lectures)
│   ├── index.css                        # Styling
│   └── main.jsx                         # React mount point
├── server/
│   ├── main.py                          # FastAPI server (/api/employees, /api/chat NDJSON stream)
│   ├── people.py                        # 5 sample employees (Sana, Bilal, Farah, Omar, Nadia)
│   ├── settings.py                      # Loads root .env, DOCUMENTS path, Gemini LangChain model
│   ├── experiments.py                   # CLI runner for before/after and thinking_level tests
│   └── agent/
│       ├── prompt.py                    # Basic starter system prompt
│       ├── assistant.py                 # Starter assistant (no documents — final lecture state)
│       └── assistant_all_docs.py        # Step 5 experiment (pastes all 25 .md files into prompt)
├── tests/
│   └── test_assistant.py                # Offline pytest suite using a FakeModel (0 API cost)
├── README.md                            # This file
├── EXPLANATION.md                       # Beginner-friendly deep dive, diagrams & viva Q&A
├── EXERCISES.md                         # All 5 official practice questions + real results
├── COMMANDS.md                          # PowerShell commands to run and test this stage
└── TEST_RESULTS.md                      # Actual recorded tests, token counts & API usage
```

Shared repository root resources reused (never duplicated):
- `../.env` — your `GEMINI_API_KEY`
- `../documents/` — all 32 Zarqan Logistics HR documents (25 `.md`, 7 `.pdf`)

---

## Required Dependencies

- **Python 3.14+** managed by `uv`
- **Node.js 22.12+** (use `npm.cmd` in Windows PowerShell)
- Key Python packages (declared in `pyproject.toml`):
  - `fastapi[standard]`
  - `langchain`, `langchain-google-genai`
  - `python-dotenv`
  - `pytest` (dev)
- Key Frontend packages (declared in `package.json`):
  - `react`, `react-dom`, `vite`, `@vitejs/plugin-react`, `concurrently`

---

## Installation Commands (Windows PowerShell)

If running this stage with its own local environment:

```powershell
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\01-the-problem"
uv sync
npm.cmd install
```

> **Disk-space tip:** Because `../my-rag/.venv` already has the exact same packages installed, you can also run Python commands here without duplicating `.venv` by invoking `..\my-rag\.venv\Scripts\python.exe` with `$env:PYTHONPATH = "server"`. See `COMMANDS.md` for details.

---

## Running Commands

Start both the FastAPI server (port `8100`) and Vite UI (port `5173`):

```powershell
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\01-the-problem"
npm.cmd run dev
```

Then open `http://localhost:5173` in your browser and select **Sana** at the top right.

To run the reproducible CLI experiments (Before / After / Thinking Level):

```powershell
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\01-the-problem"
$env:PYTHONPATH = "server"
..\my-rag\.venv\Scripts\python.exe server\experiments.py --mode before
..\my-rag\.venv\Scripts\python.exe server\experiments.py --mode after
..\my-rag\.venv\Scripts\python.exe server\experiments.py --mode thinking
```

---

## Testing Commands

Run the free offline test suite (uses a mock model, 0 Gemini API calls):

```powershell
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\01-the-problem"
$env:PYTHONPATH = "server"
..\my-rag\.venv\Scripts\python.exe -m pytest -v
```

Or via `npm.cmd` (when local `.venv` and `node_modules` are installed):

```powershell
npm.cmd test
```

---

## Expected Behaviour

- **Starter mode (`assistant.py`):** Sends ~55–65 input tokens. When Sana asks about annual leave, G7 salary, or form HR-13, Gemini has no company documents and invents plausible-sounding (but wrong) answers.
- **All-docs mode (`assistant_all_docs.py`):** Reads all 25 `.md` files from `../documents/`, sends ~25,800+ input tokens per question, answers accurately for Markdown policies, still has no clickable source citations, skips all 7 PDFs, and sends `confidential-salary-bands-2026.md` to the model on every request.

---

## Common Errors and Solutions

| Error | Cause | Fix |
| --- | --- | --- |
| `npm : File ... npm.ps1 cannot be loaded` | Windows PowerShell blocks `.ps1` scripts | Always use `npm.cmd` instead of `npm` |
| `UnicodeDecodeError: 'charmap' codec can't decode byte` | Windows defaults `Path.read_text()` to CP1252, while HR docs use UTF-8 symbols (`–`, `—`) | Always pass `encoding="utf-8"` to `read_text()` (already handled in `assistant_all_docs.py`) |
| `API key not valid` or missing key | `../.env` is missing or still has placeholder text | Confirm `GEMINI_API_KEY=...` in `rag-agent/.env` and restart the server |
| `Port 8100 / 5173 already in use` | Another lecture snapshot is still running | Stop the other server with `Ctrl+C` before starting this folder |
| `ModuleNotFoundError: No module named 'agent'` | Running Python directly without `server` on `PYTHONPATH` | Run `$env:PYTHONPATH = "server"` before calling Python, or use `uv run pytest` |
