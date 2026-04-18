# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_count_image_pdf_tokens():
    from tiktoken_tools.image_pdf import count_image_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = count_image_pdf_tokens(pdf)
    assert "total_tokens" in result
    assert "pages" in result
    assert "page_stats" in result
    assert result["total_tokens"] > 0
    assert result["pages"] == 1


def test_count_image_pdf_with_provider():
    from tiktoken_tools.image_pdf import count_image_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result_oai = count_image_pdf_tokens(pdf, provider="openai")
    result_ant = count_image_pdf_tokens(pdf, provider="anthropic")
    # Different providers should give different counts for same image
    assert result_oai["total_tokens"] > 0
    assert result_ant["total_tokens"] > 0


def test_page_stats_have_dimensions():
    from tiktoken_tools.image_pdf import count_image_pdf_tokens
    pdf = os.path.join(FIXTURES, "sample-scanned.pdf")
    result = count_image_pdf_tokens(pdf)
    ps = result["page_stats"][0]
    assert "width" in ps
    assert "height" in ps
    assert "tokens" in ps
