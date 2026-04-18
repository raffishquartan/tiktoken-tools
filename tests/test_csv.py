# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_count_csv_tokens():
    from tiktoken_tools.csv_counter import count_csv_tokens
    csv_file = os.path.join(FIXTURES, "sample.csv")
    result = count_csv_tokens(csv_file)
    assert "tokens" in result
    assert "rows" in result
    assert "cols" in result
    assert result["tokens"] > 0
    assert result["rows"] == 3  # header + 2 data rows
    assert result["cols"] == 3


def test_csv_tokens_match_text_tokens():
    """CSV token count should equal text token count (it IS text)."""
    from tiktoken_tools.csv_counter import count_csv_tokens
    from tiktoken_tools.text import count_text_file_tokens
    csv_file = os.path.join(FIXTURES, "sample.csv")
    csv_result = count_csv_tokens(csv_file)
    text_result = count_text_file_tokens(csv_file)
    assert csv_result["tokens"] == text_result["tokens"]
