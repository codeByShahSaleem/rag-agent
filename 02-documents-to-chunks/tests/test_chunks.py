"""Tests for splitting HR document sections into clean, table-safe chunks."""

from rag.chunks import MAX_CHARS, body, make_chunks
from rag.documents import PolicyLoader, load_folder
from settings import DOCUMENTS


def test_short_section_stays_one_chunk():
    sections = PolicyLoader(DOCUMENTS / "leave-policy.md").load()
    carry_sections = [s for s in sections if "2.6 Carrying days over" in s.metadata["heading"]]
    chunks = make_chunks(carry_sections)
    assert len(chunks) == 1


def test_title_and_heading_are_prepended_and_body_strips_them():
    sections = PolicyLoader(DOCUMENTS / "leave-policy.md").load()
    carry_sections = [s for s in sections if "2.6 Carrying days over" in s.metadata["heading"]]
    chunk = make_chunks(carry_sections)[0]
    assert chunk.page_content.startswith(
        "Leave Policy: 2. Annual leave > 2.6 Carrying days over\n\n"
    )
    assert not body(chunk).startswith("Leave Policy:")
    assert "8 unused days" in body(chunk)


def test_a_long_table_repeats_its_header():
    sections = PolicyLoader(DOCUMENTS / "hr-forms-index.md").load()
    intro = [s for s in sections if s.metadata["heading"] == "Introduction"]
    chunks = make_chunks(intro)
    assert len(chunks) >= 2
    table_chunks = [c for c in chunks if "| HR-" in body(c)]
    assert len(table_chunks) >= 2
    for chunk in table_chunks:
        assert "| Form | Use it to | Send it to |" in body(chunk)


def test_no_text_is_lost():
    sections = load_folder(DOCUMENTS)
    chunks = "\n".join(chunk.page_content for chunk in make_chunks(sections))
    for section in sections:
        for line in section.page_content.splitlines():
            assert line.strip() in chunks


def test_chunks_keep_metadata():
    sections = PolicyLoader(DOCUMENTS / "karachi-site-addendum.md").load()
    chunks = make_chunks(sections)
    assert all(c.metadata["site"] == "Karachi" for c in chunks)
    assert all(c.metadata["file"] == "karachi-site-addendum.md" for c in chunks)


def test_body_size_stays_within_max_chars():
    sections = load_folder(DOCUMENTS)
    chunks = make_chunks(sections)
    for chunk in chunks:
        assert len(body(chunk)) <= MAX_CHARS
