# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_count_docx_tokens_text():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert result["text_tokens"] > 0


def test_count_docx_tokens_with_image():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert result["image_tokens"] > 0
    assert result["image_count"] == 1


def test_count_docx_total_is_sum():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert result["total_tokens"] == result["text_tokens"] + result["image_tokens"]


def test_count_docx_image_details():
    from tiktoken_tools.docx import count_docx_tokens
    docx_file = os.path.join(FIXTURES, "sample.docx")
    result = count_docx_tokens(docx_file)
    assert len(result["images"]) == 1
    img = result["images"][0]
    assert "width" in img
    assert "height" in img
    assert "tokens" in img
    assert img["width"] == 200
    assert img["height"] == 100
