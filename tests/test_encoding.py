# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import subprocess
import os
import sys
import tiktoken

sys.path.insert(0, os.path.dirname(__file__))
from conftest import REPO_ROOT, PYTHON, FIXTURES

SAMPLE = os.path.join(FIXTURES, "sample.txt")


def _get_expected_token_count(encoding_name, filepath):
    enc = tiktoken.get_encoding(encoding_name)
    with open(filepath) as f:
        return len(enc.encode(f.read()))


def test_count_tokens_uses_o200k_base_for_unknown_model():
    """When given an unknown model, should fall back to o200k_base."""
    expected = _get_expected_token_count("o200k_base", SAMPLE)
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"),
         "-f", SAMPLE, "-m", "nonexistent-model-xyz"],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert f"Tokens: {expected}" in result.stdout


def test_count_tokens_no_input_shows_error():
    """Should error when no file and no piped stdin."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py")],
        capture_output=True, text=True,
        stdin=subprocess.DEVNULL
    )
    assert result.returncode != 0


def test_count_tokens_nonexistent_file_shows_not_found():
    """Should show 'not found' for nonexistent file."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"),
         "-f", "/tmp/nonexistent_file_abc123.txt"],
        capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "not found" in result.stderr.lower()


def test_count_tokens_reads_stdin():
    """Should read from stdin when --file is '-'."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"), "-f", "-"],
        input="Hello world this is a test",
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "Tokens:" in result.stdout
    assert "<stdin>" in result.stdout


def test_count_tokens_no_approx_words_line():
    """Output should NOT contain the ~Approx words heuristic."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens.py"),
         "-f", SAMPLE],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "Approx words" not in result.stdout
    assert "0.75" not in result.stdout


def test_dir_script_accepts_model_flag():
    """count-tokens-in-text-files-in-dir.py should accept --model flag."""
    result = subprocess.run(
        [PYTHON, os.path.join(REPO_ROOT, "count-tokens-in-text-files-in-dir.py"),
         os.path.join(REPO_ROOT, "tests", "fixtures"),
         "--model", "gpt-4o-mini"],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "filepath" in result.stdout.lower()  # CSV header


# --- Library module tests ---

def test_lib_get_encoder_known_model():
    """Known model should return its specific encoding."""
    from tiktoken_tools.encoding import get_encoder
    enc = get_encoder("gpt-4o-mini")
    assert enc.name == "o200k_base"


def test_lib_get_encoder_unknown_model():
    """Unknown model should fall back to o200k_base."""
    from tiktoken_tools.encoding import get_encoder
    enc = get_encoder("nonexistent-model-xyz")
    assert enc.name == "o200k_base"


def test_lib_get_encoder_default():
    """Default model should be gpt-4o-mini."""
    from tiktoken_tools.encoding import get_encoder, DEFAULT_MODEL
    assert DEFAULT_MODEL == "gpt-4o-mini"
    enc = get_encoder()
    assert enc is not None
