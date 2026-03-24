#!/usr/bin/env python3
import argparse
import os
import sys
import csv
import tiktoken

DEFAULT_MODEL = "gpt-4o-mini"

def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")

def count_tokens_in_file(path, enc):
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        return len(enc.encode(text))
    except Exception:
        return None  # Skip unreadable files

def main():
    ap = argparse.ArgumentParser(description="Count tokens in text files in a directory.")
    ap.add_argument("directory", help="Directory to walk")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    args = ap.parse_args()

    if not os.path.isdir(args.directory):
        print(f"Error: {args.directory} is not a directory", file=sys.stderr)
        sys.exit(1)

    enc = get_encoder(args.model)
    writer = csv.writer(sys.stdout)
    writer.writerow(["filepath", "token_count"])

    for root, _, files in os.walk(args.directory):
        for name in files:
            path = os.path.join(root, name)
            count = count_tokens_in_file(path, enc)
            if count is not None:
                writer.writerow([path, count])

if __name__ == "__main__":
    main()

