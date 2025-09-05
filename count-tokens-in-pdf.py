#!/usr/bin/env python3
# To run and use this:
# - pip install tiktoken pymupdf pypdf
# - python count_pdf_tokens.py --file mydoc.pdf --model gpt-5 --csv mydoc_tokens.csv
import argparse
import sys
import pathlib
import csv

import tiktoken

DEFAULT_MODEL = "gpt-4o-mini"

def get_encoder(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        # Prefer larger vocab fallback first, then general fallback
        try:
            return tiktoken.get_encoding("o200k_base")
        except KeyError:
            return tiktoken.get_encoding("cl100k_base")

def extract_text(path: pathlib.Path):
    # Prefer PyMuPDF; fall back to pypdf
    try:
        import fitz  # PyMuPDF
        text_pages = []
        with fitz.open(str(path)) as doc:
            for page in doc:
                text_pages.append(page.get_text("text"))
        return text_pages
    except Exception:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            return [p.extract_text() or "" for p in reader.pages]
        except Exception as e:
            print(f"Error: cannot extract text from '{path}': {e}", file=sys.stderr)
            sys.exit(1)

def main():
    ap = argparse.ArgumentParser(description="Count tokens in a PDF file.")
    ap.add_argument("--file", "-f", required=True, help="Path to PDF file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL, help="Model name for tokenization")
    ap.add_argument("--csv", help="Optional path to write per-page CSV")
    args = ap.parse_args()

    enc = get_encoder(args.model)

    pdf_path = pathlib.Path(args.file)
    if not pdf_path.exists():
        print(f"Error: file '{pdf_path}' not found", file=sys.stderr)
        sys.exit(1)

    pages = extract_text(pdf_path)

    # Per-page stats
    page_stats = []
    total_tokens = 0
    total_chars = 0
    total_words = 0
    for i, p in enumerate(pages, start=1):
        text = p or ""
        toks = enc.encode(text)
        n_tok = len(toks)
        n_char = len(text)
        n_word = len(text.split())
        total_tokens += n_tok
        total_chars += n_char
        total_words += n_word
        page_stats.append({
            "page": i,
            "tokens": n_tok,
            "chars": n_char,
            "words": n_word,
            "cumulative_tokens": total_tokens
        })

    # Overall ratios
    approx_words_from_tokens = round(total_tokens * 0.75)
    tokens_per_word = (total_tokens / total_words) if total_words else float("inf")
    chars_per_token = (total_chars / total_tokens) if total_tokens else float("inf")

    print(f"File: {args.file}")
    print(f"Model (for tokenization): {args.model}")
    print(f"Pages: {len(pages)}")
    print(f"Characters: {total_chars}")
    print(f"Words (whitespace split): {total_words}")
    print(f"Tokens: {total_tokens}")
    print(f"~Approx words from tokens (0.75×): {approx_words_from_tokens}")
    print(f"Tokens/word: {tokens_per_word:.3f}")
    print(f"Chars/token: {chars_per_token:.3f}")

    # Largest pages preview
    largest = sorted(
        [(ps["page"], ps["tokens"]) for ps in page_stats],
        key=lambda x: x[1],
        reverse=True
    )[:10]
    print("Largest pages (page, tokens):", largest)

    # Optional CSV
    if args.csv:
        out = pathlib.Path(args.csv)
        try:
            with out.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=["page","tokens","chars","words","cumulative_tokens"])
                w.writeheader()
                for ps in page_stats:
                    w.writerow(ps)
            print(f"Wrote per-page CSV: {out}")
        except OSError as e:
            print(f"Error: cannot write CSV '{out}': {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()

