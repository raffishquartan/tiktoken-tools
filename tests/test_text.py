# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_count_text_tokens_returns_expected_keys():
    from tiktoken_tools.text import count_text_tokens
    result = count_text_tokens("Hello world")
    assert "tokens" in result
    assert "chars" in result
    assert "words" in result
    assert "tokens_per_word" in result
    assert "chars_per_token" in result


def test_count_text_tokens_counts_correctly():
    from tiktoken_tools.text import count_text_tokens
    import tiktoken
    text = "Hello world"
    enc = tiktoken.get_encoding("o200k_base")
    expected = len(enc.encode(text))
    result = count_text_tokens(text)
    assert result["tokens"] == expected
    assert result["chars"] == len(text)
    assert result["words"] == 2


def test_count_text_tokens_empty_string():
    from tiktoken_tools.text import count_text_tokens
    result = count_text_tokens("")
    assert result["tokens"] == 0
    assert result["chars"] == 0
    assert result["words"] == 0


def test_count_text_file():
    from tiktoken_tools.text import count_text_file_tokens
    filepath = os.path.join(FIXTURES, "sample.txt")
    result = count_text_file_tokens(filepath)
    assert result["tokens"] > 0
    assert result["source"] == filepath
