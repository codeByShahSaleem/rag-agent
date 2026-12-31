"""Offline unit tests for 'The Problem' using a fake stand-in model (0 API calls)."""

from types import SimpleNamespace

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from agent import assistant, assistant_all_docs
from people import EMPLOYEES


class FakeModel:
    """Stand-in chat model so tests never call Gemini or spend free-tier quota."""

    def __init__(self, chunks: list[tuple[str, int]]):
        self.chunks = chunks
        self.seen_messages = None

    def stream(self, messages):
        self.seen_messages = messages
        for text, input_tokens in self.chunks:
            yield SimpleNamespace(
                text=text,
                usage_metadata={"input_tokens": input_tokens},
            )


def test_to_messages_strips_citations_and_keeps_last_ten():
    history = [
        {"role": "user" if i % 2 == 0 else "agent", "text": f"Message {i} [1, 2]"}
        for i in range(14)
    ]
    result = assistant.to_messages(history)
    assert len(result) == assistant.KEEP_MESSAGES == 10
    assert isinstance(result[0], HumanMessage)
    assert isinstance(result[1], AIMessage)
    assert "[1, 2]" not in result[0].text
    assert result[0].text == "Message 4"
    assert result[-1].text == "Message 13"


def test_stream_model_yields_token_events_and_prints_input_tokens(monkeypatch, capsys):
    fake = FakeModel([("Hello ", 55), ("Sana!", 55)])
    monkeypatch.setattr(assistant, "model", fake)

    events = list(assistant.stream_model([HumanMessage("Hi")]))

    assert events == [
        {"type": "token", "text": "Hello "},
        {"type": "token", "text": "Sana!"},
    ]
    captured = capsys.readouterr()
    assert "[55 tokens in]" in captured.out


def test_starter_answer_sends_system_prompt_history_and_question(monkeypatch):
    fake = FakeModel([("Answer", 60)])
    monkeypatch.setattr(assistant, "model", fake)

    events = list(
        assistant.answer(
            "What is form HR-13?",
            EMPLOYEES["sana"],
            [{"role": "user", "text": "Hello"}, {"role": "agent", "text": "Hi [1]"}],
        )
    )

    assert len(events) == 1
    assert isinstance(fake.seen_messages[0], SystemMessage)
    assert "Zarqan Logistics" in fake.seen_messages[0].text
    assert "The company's documents:" not in fake.seen_messages[0].text
    assert fake.seen_messages[-1].text == "What is form HR-13?"


def test_all_documents_reads_only_markdown_files():
    text = assistant_all_docs.all_documents()
    # Includes Markdown policies, including confidential ones
    assert "# Leave Policy" in text
    assert "# Salary Bands 2026" in text
    assert "HR-13" in text
    # Skips PDF-only files (employee-handbook.pdf, leave-policy-2024.pdf, etc.)
    assert "version 3.1" in text  # mentioned in leave-policy.md frontmatter 'replaces'
    assert len(text) > 80_000


def test_all_docs_answer_includes_documents_in_system_message(monkeypatch):
    fake = FakeModel([("HR-13 adds family members.", 25851)])
    monkeypatch.setattr(assistant, "model", fake)

    events = list(assistant_all_docs.answer("What is form HR-13?", EMPLOYEES["sana"], []))

    assert events == [{"type": "token", "text": "HR-13 adds family members."}]
    assert isinstance(fake.seen_messages[0], SystemMessage)
    assert "The company's documents:" in fake.seen_messages[0].text
    assert "# HR Forms Index" in fake.seen_messages[0].text
