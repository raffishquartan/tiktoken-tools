#!/usr/bin/env python3
import argparse
import sys

import tiktoken

DEFAULT_MODEL = "gpt-4o-mini"

def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        # Fallback when model name isn't known to tiktoken
        return tiktoken.get_encoding("cl100k_base")

def main():
    ap = argparse.ArgumentParser(description="Count tokens in a text file.")
    ap.add_argument("--file", "-f", help="Path to text file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL, help="Model name for tokenization")
    args = ap.parse_args()

    enc = get_encoder(args.model)

    try:
        with open(args.file, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        print(f"Error: cannot read file '{args.file}': {e}", file=sys.stderr)
        sys.exit(1)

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

    print(f"File: {args.file}")
    print(f"Model (for tokenization): {args.model}")
    print(f"Characters: {char_count}")
    print(f"Words (whitespace split): {word_count}")
    print(f"Tokens: {token_count}")
    print(f"~Approx words from tokens (0.75×): {approx_words_from_tokens}")
    print(f"Tokens/word: {tokens_per_word:.3f}")
    print(f"Chars/token: {chars_per_token:.3f}")

if __name__ == "__main__":
    main()

