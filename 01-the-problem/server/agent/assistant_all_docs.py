"""Temporary experiment from Step 5 of 'The Problem': paste every Markdown
document into the system prompt.

Preserved separately so `assistant.py` stays clean for the next lecture while
letting you reproduce the before-and-after comparison at any time.
"""

from collections.abc import Iterator

from langchain_core.messages import HumanMessage, SystemMessage

from agent.assistant import stream_model, to_messages
from agent.prompt import SYSTEM_PROMPT
from people import Employee
from settings import DOCUMENTS


# Every Markdown document, one after another, in one long text.
# Note: this intentionally skips the 7 PDF files (including leave-policy-2024.pdf),
# matching the instructor's Step 5 experiment.
def all_documents() -> str:
    paths = sorted(DOCUMENTS.glob("*.md"))
    return "\n\n".join(path.read_text(encoding="utf-8") for path in paths)


def answer(question: str, employee: Employee, history: list[dict]) -> Iterator[dict]:
    prompt = f"{SYSTEM_PROMPT}\n\nThe company's documents:\n\n{all_documents()}"
    return stream_model(
        [SystemMessage(prompt), *to_messages(history), HumanMessage(question)]
    )
