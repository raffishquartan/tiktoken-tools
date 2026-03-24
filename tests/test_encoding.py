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
