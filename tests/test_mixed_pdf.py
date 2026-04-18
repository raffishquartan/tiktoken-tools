# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

"""Tests for per-page PDF classification and mixed PDF token counting."""
import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


@pytest.fixture(scope="module")
def mixed_pdf_path():
    """Create a mixed PDF with one text page and one blank/image page."""
    import fitz
    path = os.path.join(FIXTURES, "sample-mixed.pdf")
    doc = fitz.open()
    # Page 1: text page
    page1 = doc.new_page()
    page1.insert_text(
        (72, 72),
        "This is a text page with enough content to be classified as text. "
        "It has multiple sentences and paragraphs of meaningful content that "
        "should exceed the character threshold used by classify_pages.",
        fontsize=12,
    )
    # Page 2: blank/image page (no extractable text)
    page2 = doc.new_page()
    page2.draw_rect(
        fitz.Rect(100, 100, 400, 400),
        color=(0.5, 0.5, 0.5),
        fill=(0.9, 0.9, 0.9),
    )
    doc.save(path)
    doc.close()
    yield path
    # cleanup not needed - fixture dir is tracked


# --- classify_pages tests ---

def test_classify_pages_returns_list(mixed_pdf_path):
    """classify_pages should return a list of per-page classifications."""
    from tiktoken_tools.pdf import classify_pages
    result = classify_pages(mixed_pdf_path)
    assert isinstance(result, list)
    assert len(result) == 2


def test_classify_pages_text_page(mixed_pdf_path):
    """First page (text) should be classified as 'text'."""
    from tiktoken_tools.pdf import classify_pages
    result = classify_pages(mixed_pdf_path)
    assert result[0]["page"] == 1
    assert result[0]["method"] == "text"


def test_classify_pages_image_page(mixed_pdf_path):
    """Second page (blank/scanned) should be classified as 'image'."""
    from tiktoken_tools.pdf import classify_pages
    result = classify_pages(mixed_pdf_path)
    assert result[1]["page"] == 2
    assert result[1]["method"] == "image"


def test_classify_pages_all_text():
    """A text-only PDF should have all pages classified as 'text'."""
    from tiktoken_tools.pdf import classify_pages
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = classify_pages(pdf)
    assert len(result) >= 1
    for entry in result:
        assert entry["method"] == "text"


def test_classify_pages_all_image():
    """A scanned PDF should have all pages classified as 'image'."""
    from tiktoken_tools.pdf import classify_pages
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = classify_pages(pdf)
    assert len(result) >= 1
    for entry in result:
        assert entry["method"] == "image"


# --- count_mixed_pdf_tokens tests ---

def test_count_mixed_pdf_tokens_returns_expected_keys(mixed_pdf_path):
    """count_mixed_pdf_tokens should return dict with required keys."""
    from tiktoken_tools.pdf import count_mixed_pdf_tokens
    result = count_mixed_pdf_tokens(mixed_pdf_path)
    assert "total_tokens" in result
    assert "text_tokens" in result
    assert "image_tokens" in result
    assert "pages" in result
    assert "text_pages" in result
    assert "image_pages" in result
    assert "page_stats" in result
    assert "source" in result


def test_count_mixed_pdf_tokens_page_counts(mixed_pdf_path):
    """Mixed PDF should report 1 text page and 1 image page."""
    from tiktoken_tools.pdf import count_mixed_pdf_tokens
    result = count_mixed_pdf_tokens(mixed_pdf_path)
    assert result["pages"] == 2
    assert result["text_pages"] == 1
    assert result["image_pages"] == 1


def test_count_mixed_pdf_tokens_text_page_has_text_tokens(mixed_pdf_path):
    """Text page should have text token count > 0."""
    from tiktoken_tools.pdf import count_mixed_pdf_tokens
    result = count_mixed_pdf_tokens(mixed_pdf_path)
    text_stats = [ps for ps in result["page_stats"] if ps["method"] == "text"]
    assert len(text_stats) == 1
    assert text_stats[0]["tokens"] > 0
    assert "chars" in text_stats[0]
    assert "words" in text_stats[0]


def test_count_mixed_pdf_tokens_image_page_has_image_tokens(mixed_pdf_path):
    """Image page should have image token count > 0."""
    from tiktoken_tools.pdf import count_mixed_pdf_tokens
    result = count_mixed_pdf_tokens(mixed_pdf_path)
    image_stats = [ps for ps in result["page_stats"] if ps["method"] == "image"]
    assert len(image_stats) == 1
    assert image_stats[0]["tokens"] > 0
    assert "width" in image_stats[0]
    assert "height" in image_stats[0]
    assert "provider" in image_stats[0]


def test_count_mixed_pdf_tokens_totals(mixed_pdf_path):
    """Total tokens should equal text_tokens + image_tokens."""
    from tiktoken_tools.pdf import count_mixed_pdf_tokens
    result = count_mixed_pdf_tokens(mixed_pdf_path)
    assert result["total_tokens"] == result["text_tokens"] + result["image_tokens"]
    assert result["text_tokens"] > 0
    assert result["image_tokens"] > 0


def test_count_mixed_pdf_tokens_method_field(mixed_pdf_path):
    """Each page_stat entry should have a 'method' field."""
    from tiktoken_tools.pdf import count_mixed_pdf_tokens
    result = count_mixed_pdf_tokens(mixed_pdf_path)
    for ps in result["page_stats"]:
        assert ps["method"] in ("text", "image")


# --- dispatcher integration tests ---

def test_dispatcher_count_tokens_mixed_pdf(mixed_pdf_path):
    """count_tokens on a mixed PDF should return per-page results."""
    from tiktoken_tools.dispatcher import count_tokens
    result = count_tokens(mixed_pdf_path)
    assert "text_tokens" in result
    assert "image_tokens" in result
    assert "page_stats" in result
    assert result["text_pages"] == 1
    assert result["image_pages"] == 1


def test_dispatcher_count_tokens_text_pdf():
    """count_tokens on a text PDF should still work via mixed path."""
    from tiktoken_tools.dispatcher import count_tokens
    pdf = os.path.join(FIXTURES, "sample.pdf")
    result = count_tokens(pdf)
    assert "total_tokens" in result
    assert result["total_tokens"] > 0
    assert "page_stats" in result


def test_dispatcher_count_tokens_scanned_pdf():
    """count_tokens on a scanned PDF should still work via mixed path."""
    from tiktoken_tools.dispatcher import count_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = count_tokens(pdf)
    assert "total_tokens" in result
    assert result["total_tokens"] > 0
    assert "page_stats" in result
