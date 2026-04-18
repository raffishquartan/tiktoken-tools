# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import subprocess
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import REPO_ROOT, PYTHON, FIXTURES


def test_pdf_corrupt_file_reports_warning():
    """A corrupt PDF should produce a warning about PyMuPDF failing, then try pypdf."""
    corrupt_path = "/tmp/corrupt_test.pdf"
    with open(corrupt_path, "w") as f:
        f.write("This is not a PDF file at all")
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens-in-pdf.py"),
         "-f", corrupt_path],
        capture_output=True, text=True
    )
    assert "warning" in result.stderr.lower() or "error" in result.stderr.lower()


def test_pdf_valid_file_no_warnings():
    """A valid PDF should produce no warnings on stderr."""
    pdf_path = os.path.join(FIXTURES, "sample.pdf")
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens-in-pdf.py"),
         "-f", pdf_path],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert result.stderr == ""


# --- Library module tests ---

def test_count_pdf_tokens_returns_expected_keys():
    from tiktoken_tools.pdf import count_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_pdf_tokens(pdf)
    assert "total_tokens" in result
    assert "total_chars" in result
    assert "total_words" in result
    assert "pages" in result
    assert "page_stats" in result


def test_count_pdf_tokens_nonzero():
    from tiktoken_tools.pdf import count_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_pdf_tokens(pdf)
    assert result["total_tokens"] > 0
    assert result["pages"] == 1


def test_count_pdf_per_page_stats():
    from tiktoken_tools.pdf import count_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_pdf_tokens(pdf)
    assert len(result["page_stats"]) == 1
    assert result["page_stats"][0]["page"] == 1
    assert result["page_stats"][0]["tokens"] > 0


def test_extract_text_reads_content():
    from tiktoken_tools.pdf import extract_text
    import pathlib
    pdf = pathlib.Path(os.path.join(FIXTURES, "sample.pdf"))
    pages = extract_text(pdf)
    assert len(pages) == 1
    assert "Hello" in pages[0]
