# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import csv
import os
import pathlib
import sys

from .encoding import get_encoder, DEFAULT_MODEL


def count_text_tokens(text: str, model: str = DEFAULT_MODEL) -> dict:
    enc = get_encoder(model)
    tokens = enc.encode(text)
    token_count = len(tokens)
    char_count = len(text)
    word_count = len(text.split())
    return {
        "tokens": token_count,
        "chars": char_count,
        "words": word_count,
        "tokens_per_word": (token_count / word_count) if word_count else 0,
        "chars_per_token": (char_count / token_count) if token_count else 0,
    }


def count_text_file_tokens(filepath: str, model: str = DEFAULT_MODEL) -> dict:
    with open(filepath, "r", encoding="utf-8") as fh:
        text = fh.read()
    result = count_text_tokens(text, model)
    result["source"] = filepath
    return result


def main():
    ap = argparse.ArgumentParser(description="Count tokens in a text file.")
    ap.add_argument("--file", "-f", default=None,
                    help="Path to text file (use '-' for stdin)")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    args = ap.parse_args()

    if args.file is None:
        ap.error("No input: provide --file or pipe text to stdin with -f -")
    elif args.file == "-":
        text = sys.stdin.read()
        source = "<stdin>"
    else:
        file_path = pathlib.Path(args.file)
        if not file_path.exists():
            print(f"Error: file '{file_path}' not found", file=sys.stderr)
            sys.exit(1)
        with open(file_path, "r", encoding="utf-8") as fh:
            text = fh.read()
        source = str(args.file)

    result = count_text_tokens(text, args.model)
    print(f"File: {source}")
    print(f"Model (for tokenization): {args.model}")
    print(f"Characters: {result['chars']}")
    print(f"Words (whitespace split): {result['words']}")
    print(f"Tokens: {result['tokens']}")
    print(f"Tokens/word: {result['tokens_per_word']:.3f}")
    print(f"Chars/token: {result['chars_per_token']:.3f}")


def dir_main():
    ap = argparse.ArgumentParser(
        description="Count tokens in text files in a directory.")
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
            try:
                with open(path, "r", encoding="utf-8") as f:
                    text = f.read()
                count = len(enc.encode(text))
                writer.writerow([path, count])
            except Exception:
                pass  # Skip unreadable files


if __name__ == "__main__":
    main()
