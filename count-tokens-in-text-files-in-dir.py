#!/usr/bin/env python3
import os
import sys
import csv
import tiktoken

MODEL = "gpt-4o-mini"  # Change if needed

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
    if len(sys.argv) != 2:
        print("Usage: python count-tokens-dir.py <directory>", file=sys.stderr)
        sys.exit(1)

    base_dir = sys.argv[1]
    if not os.path.isdir(base_dir):
        print(f"Error: {base_dir} is not a directory", file=sys.stderr)
        sys.exit(1)

    enc = get_encoder(MODEL)
    writer = csv.writer(sys.stdout)
    writer.writerow(["filepath", "token_count"])

    for root, _, files in os.walk(base_dir):
        for name in files:
            path = os.path.join(root, name)
            count = count_tokens_in_file(path, enc)
            if count is not None:
                writer.writerow([path, count])

if __name__ == "__main__":
    main()

