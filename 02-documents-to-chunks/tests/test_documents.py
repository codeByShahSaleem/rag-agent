"""Tests for reading, cleaning, and labeling Markdown and PDF HR documents."""

from langchain_core.documents import Document

from rag.documents import PolicyLoader, load_folder
from settings import DOCUMENTS


def load(filename: str) -> list[Document]:
    return PolicyLoader(DOCUMENTS / filename).load()


def section(sections: list[Document], heading_part: str) -> Document:
    for item in sections:
        if heading_part in item.metadata["heading"]:
            return item
    raise AssertionError(f"Section containing {heading_part!r} not found")


def test_loads_all_thirty_two_documents():
    sections = load_folder(DOCUMENTS)
    files = {doc.metadata["file"] for doc in sections}
    assert len(files) == 32
    assert len([f for f in files if f.endswith(".md")]) == 25
    assert len([f for f in files if f.endswith(".pdf")]) == 7


def test_markdown_metadata_and_heading_trail():
    carry = section(load("leave-policy.md"), "2.6 Carrying days over")
    assert carry.metadata["title"] == "Leave Policy"
    assert carry.metadata["code"] == "HR-POL-03"
    assert carry.metadata["version"] == "4.0"
    assert carry.metadata["effective"] == "2026-01-01"
    assert carry.metadata["status"] == "current"
    assert carry.metadata["access"] == "everyone"
    assert carry.metadata["site"] is None
    assert carry.metadata["page"] is None
    assert carry.metadata["heading"] == "2. Annual leave > 2.6 Carrying days over"


def test_access_and_site_labels():
    salary = load("confidential-salary-bands-2026.md")[0]
    assert salary.metadata["access"] == "hr"

    managers = load("confidential-manager-guide-to-difficult-cases.md")[0]
    assert managers.metadata["access"] == "managers"

    karachi = load("karachi-site-addendum.md")[0]
    assert karachi.metadata["site"] == "Karachi"
    assert karachi.metadata["access"] == "everyone"

    faisalabad = load("faisalabad-site-addendum.md")[0]
    assert faisalabad.metadata["site"] == "Faisalabad"


def test_pdf_metadata_and_page_numbers():
    old_leave = load("leave-policy-2024.pdf")
    assert old_leave[0].metadata["title"] == "Leave Policy"
    assert old_leave[0].metadata["version"] == "3.1"
    assert old_leave[0].metadata["status"].startswith("replaced")
    assert all(isinstance(doc.metadata["page"], int) and doc.metadata["page"] >= 1 for doc in old_leave)


def test_pdf_tables_keep_their_columns():
    text = section(load("health-insurance-guide.pdf"), "3. Which plan").page_content
    assert "|  | Plan A | Plan B | Plan C |" in text
    assert "| Glasses, per person per year | Not covered | PKR 15,000 | PKR 30,000 |" in text


def test_pdf_headers_and_footers_are_gone():
    for path in DOCUMENTS.glob("*.pdf"):
        text = "\n".join(document.page_content for document in PolicyLoader(path).load())
        assert "(Pvt) Ltd HR-" not in text
        assert "Page 2 of" not in text


def test_every_section_has_required_labels():
    required = {"file", "title", "code", "version", "effective", "status", "access", "heading"}
    for doc in load_folder(DOCUMENTS):
        for field in required:
            assert doc.metadata.get(field), f"Missing {field} in {doc.metadata}"
