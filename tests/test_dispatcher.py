# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_dispatch_text_file():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("readme.txt") == "text"
    assert detect_file_type("script.py") == "text"
    assert detect_file_type("notes.md") == "text"


def test_dispatch_image_file():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("photo.png") == "image"
    assert detect_file_type("photo.jpg") == "image"
    assert detect_file_type("photo.jpeg") == "image"
    assert detect_file_type("photo.gif") == "image"
    assert detect_file_type("photo.webp") == "image"


def test_dispatch_pdf():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("doc.pdf") == "pdf"


def test_dispatch_xlsx():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("data.xlsx") == "xlsx"


def test_dispatch_csv():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("data.csv") == "csv"


def test_dispatch_docx():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("report.docx") == "docx"


def test_dispatch_unknown():
    from tiktoken_tools.dispatcher import detect_file_type
    assert detect_file_type("data.xyz") == "text"


def test_count_tokens_text():
    from tiktoken_tools.dispatcher import count_tokens
    txt = os.path.join(FIXTURES, "sample.txt")
    result = count_tokens(txt)
    assert "tokens" in result
    assert result["tokens"] > 0


def test_count_tokens_image():
    from tiktoken_tools.dispatcher import count_tokens
    png = os.path.join(FIXTURES, "sample.png")
    result = count_tokens(png)
    assert "tokens" in result
    assert result["tokens"] > 0


def test_count_tokens_csv():
    from tiktoken_tools.dispatcher import count_tokens
    csv_file = os.path.join(FIXTURES, "sample.csv")
    result = count_tokens(csv_file)
    assert "tokens" in result


def test_pdf_classify_pages_text():
    """Text PDF should have all pages classified as 'text'."""
    from tiktoken_tools.pdf import classify_pages
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = classify_pages(pdf)
    assert len(result) >= 1
    for entry in result:
        assert entry["method"] == "text"


def test_pdf_classify_pages_scanned():
    """Scanned PDF should have all pages classified as 'image'."""
    from tiktoken_tools.pdf import classify_pages
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = classify_pages(pdf)
    assert len(result) >= 1
    for entry in result:
        assert entry["method"] == "image"
