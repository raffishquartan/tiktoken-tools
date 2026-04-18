# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import csv
import sys

from .encoding import get_encoder, DEFAULT_MODEL
from .text import count_text_tokens


def count_csv_tokens(filepath: str, model: str = DEFAULT_MODEL) -> dict:
    """Count tokens in a CSV file with CSV-specific stats."""
    with open(filepath, "r", encoding="utf-8") as fh:
        text = fh.read()

    result = count_text_tokens(text, model)

    # CSV-specific stats
    rows = 0
    cols = 0
    with open(filepath, "r", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        for i, row in enumerate(reader):
            rows += 1
            if i == 0:
                cols = len(row)

    result["rows"] = rows
    result["cols"] = cols
    result["source"] = filepath
    return result


def main():
    ap = argparse.ArgumentParser(description="Count tokens in a CSV file.")
    ap.add_argument("--file", "-f", required=True, help="Path to CSV file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    args = ap.parse_args()
    result = count_csv_tokens(args.file, args.model)
    print(f"File: {args.file}")
    print(f"Tokens: {result['tokens']}")
    print(f"Rows: {result['rows']}")
    print(f"Columns: {result['cols']}")
    print(f"Characters: {result['chars']}")
    print(f"Words: {result['words']}")


if __name__ == "__main__":
    main()
