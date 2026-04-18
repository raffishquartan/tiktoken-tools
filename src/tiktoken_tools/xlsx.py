# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import csv
import io
import sys

from .encoding import get_encoder, DEFAULT_MODEL


def sheet_to_text(ws) -> str:
    """Convert a worksheet to CSV-like text representation."""
    output = io.StringIO()
    writer = csv.writer(output)
    for row in ws.iter_rows(values_only=True):
        writer.writerow([str(cell) if cell is not None else "" for cell in row])
    return output.getvalue()


def count_xlsx_tokens(filepath: str, model: str = DEFAULT_MODEL) -> dict:
    """Count tokens in an xlsx file by converting sheets to CSV text."""
    from openpyxl import load_workbook
    enc = get_encoder(model)
    wb = load_workbook(filepath, read_only=True, data_only=True)
    sheets = []
    total_tokens = 0
    for ws in wb.worksheets:
        text = sheet_to_text(ws)
        tokens = len(enc.encode(text))
        rows = ws.max_row or 0
        cols = ws.max_column or 0
        sheets.append({
            "name": ws.title,
            "tokens": tokens,
            "chars": len(text),
            "rows": rows,
            "cols": cols,
        })
        total_tokens += tokens
    wb.close()
    return {"total_tokens": total_tokens, "sheets": sheets, "source": filepath}


def main():
    ap = argparse.ArgumentParser(description="Count tokens in an xlsx file.")
    ap.add_argument("--file", "-f", required=True, help="Path to xlsx file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    args = ap.parse_args()
    result = count_xlsx_tokens(args.file, args.model)
    print(f"File: {args.file}")
    print(f"Total tokens: {result['total_tokens']}")
    for s in result["sheets"]:
        print(f"  Sheet '{s['name']}': {s['tokens']} tokens "
              f"({s['rows']} rows x {s['cols']} cols)")


if __name__ == "__main__":
    main()
