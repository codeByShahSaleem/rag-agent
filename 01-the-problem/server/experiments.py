"""Reproducible experiments for 'The Problem: an assistant that makes things up'.

Run from the `01-the-problem` folder:
    uv run python server/experiments.py --mode before
    uv run python server/experiments.py --mode after
    uv run python server/experiments.py --mode thinking
    uv run python server/experiments.py --mode all
"""

import argparse
import time

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from agent import assistant, assistant_all_docs
from agent.prompt import SYSTEM_PROMPT
from people import EMPLOYEES
from settings import model

QUESTIONS = [
    "How many days of annual leave do I get?",
    "What is the salary range for G7?",
    "What is form HR-13?",
]

SHARES_QUESTION = "Does Zarqan Logistics offer employee shares or stock options?"


def collect_response(events) -> str:
    return "".join(event["text"] for event in events if event.get("type") == "token")


def run_before() -> None:
    sana = EMPLOYEES["sana"]
    print("=== EXPERIMENT 1: BEFORE (NO DOCUMENTS) — asking as Sana ===")
    for question in QUESTIONS:
        print(f"\nQ: {question}")
        start = time.perf_counter()
        reply = collect_response(assistant.answer(question, sana, []))
        elapsed = time.perf_counter() - start
        print(f"A ({elapsed:.2f}s): {reply}")


def run_after() -> None:
    sana = EMPLOYEES["sana"]
    print("\n=== EXPERIMENT 2: AFTER (ALL 25 MARKDOWN DOCS IN PROMPT) — asking as Sana ===")
    for question in QUESTIONS:
        print(f"\nQ: {question}")
        start = time.perf_counter()
        reply = collect_response(assistant_all_docs.answer(question, sana, []))
        elapsed = time.perf_counter() - start
        print(f"A ({elapsed:.2f}s): {reply}")


def run_thinking_comparison() -> None:
    print("\n=== EXPERIMENT 3: THINKING LEVEL COMPARISON (PRACTICE Q4) ===")
    prompt = f"{SYSTEM_PROMPT}\n\nThe company's documents:\n\n{assistant_all_docs.all_documents()}"
    messages = [SystemMessage(prompt), HumanMessage(SHARES_QUESTION)]

    print(f"\nQ: {SHARES_QUESTION}")
    print("\n--- With thinking_level='medium' (settings.model) ---")
    start = time.perf_counter()
    with_thinking = model.invoke(messages)
    elapsed = time.perf_counter() - start
    print(f"Time: {elapsed:.2f}s | Usage: {with_thinking.usage_metadata}")
    print(f"Answer: {with_thinking.text}")

    print("\n--- Without thinking_level (minimal / disabled thinking) ---")
    no_thinking_model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        thinking_level="minimal",
        timeout=60,
        max_retries=6,
    )
    start = time.perf_counter()
    without_thinking = no_thinking_model.invoke(messages)
    elapsed = time.perf_counter() - start
    print(f"Time: {elapsed:.2f}s | Usage: {without_thinking.usage_metadata}")
    print(f"Answer: {without_thinking.text}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=["before", "after", "thinking", "all"],
        default="all",
    )
    args = parser.parse_args()
    if args.mode in ("before", "all"):
        run_before()
    if args.mode in ("after", "all"):
        run_after()
    if args.mode in ("thinking", "all"):
        run_thinking_comparison()


if __name__ == "__main__":
    main()
