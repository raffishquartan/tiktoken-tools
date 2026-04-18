# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_count_xlsx_tokens():
    from tiktoken_tools.xlsx import count_xlsx_tokens
    xlsx = os.path.join(FIXTURES, "sample.xlsx")
    result = count_xlsx_tokens(xlsx)
    assert "total_tokens" in result
    assert "sheets" in result
    assert result["total_tokens"] > 0


def test_xlsx_per_sheet_stats():
    from tiktoken_tools.xlsx import count_xlsx_tokens
    xlsx = os.path.join(FIXTURES, "sample.xlsx")
    result = count_xlsx_tokens(xlsx)
    assert len(result["sheets"]) == 1
    sheet = result["sheets"][0]
    assert sheet["name"] == "Sheet1"
    assert sheet["rows"] == 3
    assert sheet["cols"] == 3
    assert sheet["tokens"] > 0


def test_xlsx_csv_representation():
    """The text representation should contain the cell data."""
    from tiktoken_tools.xlsx import sheet_to_text
    from openpyxl import load_workbook
    xlsx = os.path.join(FIXTURES, "sample.xlsx")
    wb = load_workbook(xlsx, read_only=True, data_only=True)
    ws = wb.active
    text = sheet_to_text(ws)
    assert "Name" in text
    assert "Alice" in text
    assert "30" in text
    wb.close()
