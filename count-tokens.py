#!/usr/bin/env python3
import argparse
import pathlib
import sys

import tiktoken

DEFAULT_MODEL = "gpt-4o-mini"

def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")

def main():
    ap = argparse.ArgumentParser(description="Count tokens in a text file.")
    ap.add_argument("--file", "-f", default=None, help="Path to text file (use '-' for stdin)")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL, help="Model name for tokenization")
    args = ap.parse_args()

    enc = get_encoder(args.model)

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
        try:
            with open(file_path, "r", encoding="utf-8") as fh:
                text = fh.read()
        except OSError as e:
            print(f"Error: cannot read file '{file_path}': {e}", file=sys.stderr)
            sys.exit(1)
        source = str(args.file)

    tokens = enc.encode(text)
    token_count = len(tokens)

    # Basic sanity checks
    char_count = len(text)
    # Simple whitespace-based word count (good enough for a sanity check)
    word_count = len(text.split())

    # Approx words from tokens (very rough heuristic ~0.75 words/token for English prose)
    approx_words_from_tokens = round(token_count * 0.75)

    # Ratios to eyeball weird tokenizer results
    tokens_per_word = (token_count / word_count) if word_count else float("inf")
    chars_per_token = (char_count / token_count) if token_count else float("inf")

    print(f"File: {source}")
    print(f"Model (for tokenization): {args.model}")
    print(f"Characters: {char_count}")
    print(f"Words (whitespace split): {word_count}")
    print(f"Tokens: {token_count}")
    print(f"~Approx words from tokens (0.75×): {approx_words_from_tokens}")
    print(f"Tokens/word: {tokens_per_word:.3f}")
    print(f"Chars/token: {chars_per_token:.3f}")

if __name__ == "__main__":
    main()

