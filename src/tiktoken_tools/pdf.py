# Copyright (c) 2025-2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import csv
import pathlib
import sys

from .encoding import get_encoder, DEFAULT_MODEL


def extract_text(path: pathlib.Path):
    """Extract text from PDF, trying PyMuPDF first then pypdf."""
    try:
        import fitz
    except ImportError:
        fitz = None

    if fitz is not None:
        try:
            text_pages = []
            with fitz.open(str(path)) as doc:
                for page in doc:
                    text_pages.append(page.get_text("text"))
            return text_pages
        except Exception as e:
            print(f"Warning: PyMuPDF failed on '{path}': {e}. Trying pypdf...",
                  file=sys.stderr)

    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return [p.extract_text() or "" for p in reader.pages]
    except ImportError:
        print("Error: neither PyMuPDF nor pypdf is installed", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: cannot extract text from '{path}': {e}", file=sys.stderr)
        sys.exit(1)


def count_pdf_tokens(filepath: str, model: str = DEFAULT_MODEL) -> dict:
    """Count tokens in a text-based PDF."""
    enc = get_encoder(model)
    pdf_path = pathlib.Path(filepath)
    pages = extract_text(pdf_path)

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
            "cumulative_tokens": total_tokens,
        })

    return {
        "total_tokens": total_tokens,
        "total_chars": total_chars,
        "total_words": total_words,
        "pages": len(pages),
        "page_stats": page_stats,
        "tokens_per_word": (total_tokens / total_words) if total_words else 0,
        "chars_per_token": (total_chars / total_tokens) if total_tokens else 0,
        "source": filepath,
    }


def classify_pages(filepath: str, chars_per_page_threshold: int = 50) -> list:
    """Classify each page as 'text' or 'image' based on extractable text."""
    pages = extract_text(pathlib.Path(filepath))
    if not pages:
        return []
    return [
        {"page": i + 1, "method": "text" if len(p) >= chars_per_page_threshold else "image"}
        for i, p in enumerate(pages)
    ]


def count_mixed_pdf_tokens(filepath: str, model: str = DEFAULT_MODEL,
                           provider: str = None, detail: str = "high",
                           chars_per_page_threshold: int = 50,
                           dpi: int = 150) -> dict:
    """Count tokens in a PDF with per-page text/image classification."""
    enc = get_encoder(model)
    text_pages = extract_text(pathlib.Path(filepath))
    if not text_pages:
        text_pages = []

    page_stats = []
    total_text_tokens = 0
    total_image_tokens = 0

    import fitz
    doc = fitz.open(filepath)

    for i, text in enumerate(text_pages):
        page_num = i + 1
        if len(text) >= chars_per_page_threshold:
            # Text page
            toks = enc.encode(text)
            n_tok = len(toks)
            total_text_tokens += n_tok
            page_stats.append({
                "page": page_num,
                "method": "text",
                "tokens": n_tok,
                "chars": len(text),
                "words": len(text.split()),
            })
        else:
            # Image page - render and count image tokens
            from .image import image_tokens
            page = doc[i]
            pix = page.get_pixmap(dpi=dpi)
            result = image_tokens(pix.width, pix.height, provider=provider,
                                  detail=detail)
            total_image_tokens += result["tokens"]
            page_stats.append({
                "page": page_num,
                "method": "image",
                "tokens": result["tokens"],
                "width": pix.width,
                "height": pix.height,
                "provider": result["provider"],
            })

    doc.close()
    total_tokens = total_text_tokens + total_image_tokens

    return {
        "total_tokens": total_tokens,
        "text_tokens": total_text_tokens,
        "image_tokens": total_image_tokens,
        "pages": len(page_stats),
        "text_pages": sum(1 for ps in page_stats if ps["method"] == "text"),
        "image_pages": sum(1 for ps in page_stats if ps["method"] == "image"),
        "page_stats": page_stats,
        "source": filepath,
    }


def main():
    ap = argparse.ArgumentParser(description="Count tokens in a PDF file.")
    ap.add_argument("--file", "-f", required=True, help="Path to PDF file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    ap.add_argument("--csv", help="Optional path to write per-page CSV")
    args = ap.parse_args()

    pdf_path = pathlib.Path(args.file)
    if not pdf_path.exists():
        print(f"Error: file '{pdf_path}' not found", file=sys.stderr)
        sys.exit(1)

    result = count_pdf_tokens(args.file, args.model)

    print(f"File: {args.file}")
    print(f"Model (for tokenization): {args.model}")
    print(f"Pages: {result['pages']}")
    print(f"Characters: {result['total_chars']}")
    print(f"Words (whitespace split): {result['total_words']}")
    print(f"Tokens: {result['total_tokens']}")
    print(f"Tokens/word: {result['tokens_per_word']:.3f}")
    print(f"Chars/token: {result['chars_per_token']:.3f}")

    largest = sorted(
        [(ps["page"], ps["tokens"]) for ps in result["page_stats"]],
        key=lambda x: x[1], reverse=True
    )[:10]
    print("Largest pages (page, tokens):", largest)

    if args.csv:
        out = pathlib.Path(args.csv)
        try:
            with out.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=[
                    "page", "tokens", "chars", "words", "cumulative_tokens"])
                w.writeheader()
                for ps in result["page_stats"]:
                    w.writerow(ps)
            print(f"Wrote per-page CSV: {out}")
        except OSError as e:
            print(f"Error: cannot write CSV '{out}': {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
