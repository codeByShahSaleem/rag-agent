# Documents to Chunks: Read, Clean, Cut and Label

**Official Lecture:** [Documents to chunks: read, clean, cut and label](https://fde-program.edversity.ai/lessons/week-09/documents-to-chunks)  
**Course:** Edversity Forward Deployed Engineering (FDE) Program — Week 9

---

## Learning Objectives

By studying and running this stage, you will understand:

1. Why **data preparation** (reading, cleaning, splitting, labeling) has zero AI in it yet decides the ceiling of your entire RAG system (*"garbage in, garbage out"*).
2. LangChain's three foundational data-processing concepts: **`Document`**, **Loader (`BaseLoader`)**, and **Text Splitter (`RecursiveCharacterTextSplitter`)**.
3. How to build a custom loader (`PolicyLoader`) that parses YAML front matter from Markdown files **and** reconstructs headings, paragraphs, metadata boxes, and Markdown tables from messy PDFs using `pdfplumber`.
4. How to detect and remove repeated PDF page headers and footers (like `"Page 2 of 5"`).
5. Why **one section = one chunk** beats naive fixed-character cutting, and why long tables must be split **before** the text splitter so every piece keeps its header row.
6. How to inspect real chunks with `server/show_chunks.py` and verify every document with automated offline pytest tests (0 API calls).

---

## Problem Being Solved

In Stage 1 (`01-the-problem`), we saw that pasting all documents into a prompt fails on cost, skips PDFs, mixes old and new policies, and leaks confidential salary bands. To send only the **few pieces that matter**, we first have to turn 32 messy `.md` and `.pdf` files into clean, self-contained, richly labeled **chunks** that never break a table or lose their heading context.

---

## Features Implemented

- `server/rag/documents.py`:
  - `PolicyLoader(BaseLoader)` — reads both `.md` and `.pdf` files into `Document` sections with full metadata (`file`, `title`, `code`, `version`, `effective`, `status`, `access`, `site`, `heading`, `page`).
  - `read_markdown()` — extracts YAML front matter cleanly (UTF-8 safe on Windows).
  - `split_sections()` — splits by `#` / `##` / `###` headings and preserves full breadcrumb trails like `"2. Annual leave > 2.6 Carrying days over"`.
  - `read_pdf()`, `read_page()`, `table_to_markdown()`, `mask_numbers()`, `repeated_lines()` — converts raw positioned PDF characters and tables into clean Markdown lines without headers/footers.
  - `load_folder()` — loads all `.md` and `.pdf` files from `../documents/`.
- `server/rag/chunks.py`:
  - `make_chunks()` — splits long tables with repeated headers, runs `RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=300)`, and prepends `"{title}: {heading}\n\n"` to every chunk.
  - `body()` — returns chunk text without the prepended title/heading line.
  - `cut_long_tables()` and `split_table()` — keep every Markdown table row attached to its header.
- `server/show_chunks.py` — CLI inspector to read the exact chunks and metadata produced for any file.
- `tests/test_documents.py` & `tests/test_chunks.py` — 13 offline tests verifying all 32 files (0 API calls).

---

## Folder Structure

```text
02-documents-to-chunks/
├── index.html, package.json, package-lock.json, pyproject.toml, uv.lock, vite.config.js
├── src/                         # Unchanged chat frontend
├── server/
│   ├── main.py, people.py, settings.py
│   ├── show_chunks.py           # CLI tool to inspect chunks of any document
│   ├── agent/
│   │   ├── assistant.py         # Clean baseline (unchanged in this stage)
│   │   └── prompt.py
│   └── rag/
│       ├── __init__.py
│       ├── documents.py         # PolicyLoader, Markdown + PDF parsing, section splitting
│       └── chunks.py            # Table-aware splitting + RecursiveCharacterTextSplitter
├── tests/
│   ├── test_documents.py        # 7 tests checking MD/PDF metadata, tables, headers/footers
│   └── test_chunks.py           # 6 tests checking chunk size, table headers, zero text loss
├── README.md
├── EXPLANATION.md
├── EXERCISES.md
├── COMMANDS.md
└── TEST_RESULTS.md
```

---

## Required Dependencies

- Python packages (already in `pyproject.toml` and `../my-rag/.venv`):
  - `langchain-core` (`BaseLoader`, `Document`)
  - `langchain-text-splitters` (`RecursiveCharacterTextSplitter`)
  - `pdfplumber` (PDF characters, coordinates, table detection)
  - `pyyaml` (`yaml.safe_load` for front matter)
  - `pytest` (offline testing)

---

## Installation, Running & Testing Commands (Windows PowerShell)

```powershell
cd "C:\Users\Shah Saleem\Desktop\fde-course\Rag\rag-agent\02-documents-to-chunks"
$env:PYTHONPATH = "server"

# Inspect chunks of real PDFs
..\my-rag\.venv\Scripts\python.exe server\show_chunks.py leave-policy-2024.pdf
..\my-rag\.venv\Scripts\python.exe server\show_chunks.py health-insurance-guide.pdf

# Run all 13 offline tests (0 API calls)
..\my-rag\.venv\Scripts\python.exe -m pytest -v
```

*(If you run `uv sync` and `npm.cmd install` in this folder, you can also run `npm.cmd test`.)*

---

## Expected Behaviour

- Loads all **32 files** (25 Markdown + 7 PDF) from `../documents/`.
- Removes PDF page headers/footers (e.g., `"Page 2 of 5"` and `"(Pvt) Ltd HR-..."`).
- Preserves Markdown tables cleanly (including Plan A / Plan B / Plan C in `health-insurance-guide.pdf`) and repeats headers when splitting long tables (`hr-forms-index.md`).
- Produces ~365 clean chunks (see `TEST_RESULTS.md` for exact verified count) with **13 passed** pytest tests.

---

## Common Errors and Solutions

| Error | Cause | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'rag'` | `PYTHONPATH` does not include `server` | Run `$env:PYTHONPATH = "server"` from `02-documents-to-chunks/` |
| `UnicodeDecodeError` on Windows | Reading `.md` without UTF-8 encoding | `read_markdown()` explicitly uses `encoding="utf-8"` |
| `KeyError: 'version'` | A file without YAML front matter was placed in `documents/` | Keep only properly formatted policy files in `../documents/` |
| PDF returns no sections | Different font sizes than `HEADING_SIZES` (`24`, `15`, `12`) | Print `round(line["chars"][0]["size"])` on sample lines to inspect font sizes |
