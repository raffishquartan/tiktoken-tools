# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_count_tokens_in_dir_returns_list_of_dicts():
    """count_tokens_in_dir returns a list of dicts with filepath and tokens keys."""
    from tiktoken_tools.dispatcher import count_tokens_in_dir
    results = count_tokens_in_dir(FIXTURES)
    assert isinstance(results, list)
    assert len(results) > 0
    for entry in results:
        assert "filepath" in entry
        assert "tokens" in entry
        assert isinstance(entry["tokens"], int)
        assert entry["tokens"] > 0


def test_count_tokens_in_dir_paths_are_relative():
    """Filepaths should be relative to the directory passed in, not absolute."""
    from tiktoken_tools.dispatcher import count_tokens_in_dir
    results = count_tokens_in_dir(FIXTURES)
    for entry in results:
        assert not os.path.isabs(entry["filepath"]), (
            f"Expected relative path, got: {entry['filepath']}")
        # Should not start with the fixtures directory
        assert not entry["filepath"].startswith(FIXTURES)


def test_count_tokens_in_dir_includes_known_fixtures():
    """Known fixture files should appear in the results."""
    from tiktoken_tools.dispatcher import count_tokens_in_dir
    results = count_tokens_in_dir(FIXTURES)
    filepaths = {entry["filepath"] for entry in results}
    assert "sample.txt" in filepaths
    assert "sample.csv" in filepaths
    assert "sample.png" in filepaths
    assert "sample.pdf" in filepaths
    assert "sample.xlsx" in filepaths
    assert "sample.docx" in filepaths


def test_extract_token_count_prefers_total_tokens():
    """_extract_token_count should prefer total_tokens over tokens."""
    from tiktoken_tools.dispatcher import _extract_token_count
    assert _extract_token_count({"total_tokens": 100, "tokens": 50}) == 100


def test_extract_token_count_falls_back_to_tokens():
    """_extract_token_count should fall back to tokens if total_tokens absent."""
    from tiktoken_tools.dispatcher import _extract_token_count
    assert _extract_token_count({"tokens": 42}) == 42


def test_main_outputs_csv_for_directory(capsys, monkeypatch):
    """When --file points to a directory, main() should output CSV to stdout."""
    import csv
    import io
    from tiktoken_tools.dispatcher import main
    monkeypatch.setattr("sys.argv", ["count-tokens", "--file", FIXTURES])
    main()
    captured = capsys.readouterr()
    reader = csv.reader(io.StringIO(captured.out))
    rows = list(reader)
    # First row should be the header
    assert rows[0] == ["filepath", "tokens"]
    # Should have data rows
    assert len(rows) > 1
    # Each data row should have 2 columns, second should be a positive integer
    for row in rows[1:]:
        assert len(row) == 2
        assert int(row[1]) > 0


def test_main_csv_contains_known_files(capsys, monkeypatch):
    """CSV output from main() should include known fixture files."""
    import csv
    import io
    from tiktoken_tools.dispatcher import main
    monkeypatch.setattr("sys.argv", ["count-tokens", "--file", FIXTURES])
    main()
    captured = capsys.readouterr()
    reader = csv.reader(io.StringIO(captured.out))
    rows = list(reader)
    filepaths = {row[0] for row in rows[1:]}
    assert "sample.txt" in filepaths
    assert "sample.csv" in filepaths
    assert "sample.png" in filepaths


def test_count_tokens_in_dir_empty_directory(tmp_path):
    """An empty directory should return an empty list."""
    from tiktoken_tools.dispatcher import count_tokens_in_dir
    results = count_tokens_in_dir(str(tmp_path))
    assert results == []


def test_main_csv_empty_directory(capsys, monkeypatch, tmp_path):
    """CSV output for an empty directory should have header only."""
    import csv
    import io
    from tiktoken_tools.dispatcher import main
    monkeypatch.setattr("sys.argv", ["count-tokens", "--file", str(tmp_path)])
    main()
    captured = capsys.readouterr()
    reader = csv.reader(io.StringIO(captured.out))
    rows = list(reader)
    assert rows == [["filepath", "tokens"]]


def test_count_tokens_in_dir_walks_subdirectories(tmp_path):
    """Files in subdirectories should be included with relative paths."""
    from tiktoken_tools.dispatcher import count_tokens_in_dir
    sub = tmp_path / "sub"
    sub.mkdir()
    (tmp_path / "top.txt").write_text("hello world")
    (sub / "nested.txt").write_text("nested content here")
    results = count_tokens_in_dir(str(tmp_path))
    filepaths = {entry["filepath"] for entry in results}
    assert "top.txt" in filepaths
    assert os.path.join("sub", "nested.txt") in filepaths


def test_count_tokens_in_dir_skips_unreadable_files(tmp_path):
    """Files that cannot be processed should be silently skipped."""
    from tiktoken_tools.dispatcher import count_tokens_in_dir
    (tmp_path / "good.txt").write_text("hello world")
    # Write raw binary that will fail UTF-8 decode
    (tmp_path / "bad.bin").write_bytes(b"\x80\x81\x82\x83")
    results = count_tokens_in_dir(str(tmp_path))
    filepaths = {entry["filepath"] for entry in results}
    assert "good.txt" in filepaths
    # bad.bin may or may not appear depending on error handling,
    # but the function should not raise
    assert len(results) >= 1


def test_main_nonexistent_path_exits(monkeypatch):
    """main() should exit with error for a nonexistent path."""
    import pytest
    from tiktoken_tools.dispatcher import main
    monkeypatch.setattr("sys.argv", ["count-tokens", "--file", "/no/such/path"])
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 1


def test_main_still_works_for_single_file(capsys, monkeypatch):
    """Existing single-file behavior should be unchanged."""
    from tiktoken_tools.dispatcher import main
    txt = os.path.join(FIXTURES, "sample.txt")
    monkeypatch.setattr("sys.argv", ["count-tokens", "--file", txt])
    main()
    captured = capsys.readouterr()
    assert "File:" in captured.out
    assert "Type: text" in captured.out
    assert "tokens" in captured.out.lower()


def test_dir_counts_match_individual_file_counts():
    """Token counts from dir walker should match calling count_tokens on each file."""
    from tiktoken_tools.dispatcher import count_tokens, count_tokens_in_dir, _extract_token_count
    results = count_tokens_in_dir(FIXTURES)
    for entry in results:
        filepath = os.path.join(FIXTURES, entry["filepath"])
        individual = count_tokens(filepath)
        expected = _extract_token_count(individual)
        assert entry["tokens"] == expected, (
            f"Mismatch for {entry['filepath']}: dir={entry['tokens']} vs individual={expected}")


def test_cli_script_directory_e2e():
    """count-tokens.py should output CSV when given a directory via CLI."""
    import subprocess
    from conftest import REPO_ROOT, PYTHON
    script = os.path.join(REPO_ROOT, "count-tokens.py")
    result = subprocess.run(
        [PYTHON, script, "--file", FIXTURES],
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0
    lines = result.stdout.strip().split("\n")
    assert lines[0] == "filepath,tokens"
    assert len(lines) > 1
    # Check a known file appears
    filepaths = {line.split(",")[0] for line in lines[1:]}
    assert "sample.txt" in filepaths


def test_cli_script_single_file_still_works():
    """count-tokens.py should still work for a single file."""
    import subprocess
    from conftest import REPO_ROOT, PYTHON
    script = os.path.join(REPO_ROOT, "count-tokens.py")
    txt = os.path.join(FIXTURES, "sample.txt")
    result = subprocess.run(
        [PYTHON, script, "--file", txt],
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0
    assert "File:" in result.stdout
    assert "Type: text" in result.stdout
