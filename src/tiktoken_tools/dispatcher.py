# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import csv
import os
import sys

from .encoding import DEFAULT_MODEL

EXTENSION_MAP = {
    ".txt": "text", ".md": "text", ".py": "text", ".js": "text",
    ".ts": "text", ".jsx": "text", ".tsx": "text", ".html": "text",
    ".css": "text", ".json": "text", ".yaml": "text", ".yml": "text",
    ".xml": "text", ".sql": "text", ".sh": "text", ".bash": "text",
    ".rb": "text", ".go": "text", ".rs": "text", ".java": "text",
    ".c": "text", ".cpp": "text", ".h": "text", ".hpp": "text",
    ".toml": "text", ".ini": "text", ".cfg": "text", ".conf": "text",
    ".log": "text", ".rst": "text",
    ".pdf": "pdf",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image",
    ".webp": "image", ".bmp": "image", ".tiff": "image", ".tif": "image",
    ".xlsx": "xlsx",
    ".csv": "csv",
    ".docx": "docx",
}


def detect_file_type(filepath: str) -> str:
    """Detect file type from extension."""
    ext = os.path.splitext(filepath)[1].lower()
    return EXTENSION_MAP.get(ext, "text")


def count_tokens(filepath: str, model: str = DEFAULT_MODEL,
                 provider: str = None, detail: str = "high") -> dict:
    """Count tokens in any supported file type."""
    file_type = detect_file_type(filepath)

    if file_type == "text":
        from .text import count_text_file_tokens
        return count_text_file_tokens(filepath, model)
    elif file_type == "pdf":
        from .pdf import count_mixed_pdf_tokens
        return count_mixed_pdf_tokens(filepath, model, provider=provider,
                                      detail=detail)
    elif file_type == "image":
        from .image import image_file_tokens
        return image_file_tokens(filepath, provider=provider, detail=detail)
    elif file_type == "xlsx":
        from .xlsx import count_xlsx_tokens
        return count_xlsx_tokens(filepath, model)
    elif file_type == "csv":
        from .csv_counter import count_csv_tokens
        return count_csv_tokens(filepath, model)
    elif file_type == "docx":
        from .docx import count_docx_tokens
        return count_docx_tokens(filepath, model, provider=provider,
                                 detail=detail)
    else:
        from .text import count_text_file_tokens
        return count_text_file_tokens(filepath, model)


def _extract_token_count(result: dict) -> int:
    """Extract the token count from a count_tokens result dict.

    Different file types use different keys: 'tokens' for text/csv/image,
    'total_tokens' for pdf/xlsx/docx.
    """
    if "total_tokens" in result:
        return result["total_tokens"]
    return result["tokens"]


def count_tokens_in_dir(directory: str, model: str = DEFAULT_MODEL,
                        provider: str = None, detail: str = "high") -> list:
    """Walk a directory tree and count tokens in each file.

    Returns a list of dicts with 'filepath' (relative to directory) and 'tokens'.
    Files that cannot be processed are silently skipped.
    """
    results = []
    for root, _, files in os.walk(directory):
        for name in sorted(files):
            path = os.path.join(root, name)
            rel = os.path.relpath(path, directory)
            try:
                result = count_tokens(path, model=model, provider=provider,
                                      detail=detail)
                tokens = _extract_token_count(result)
                results.append({"filepath": rel, "tokens": tokens})
            except Exception:
                pass
    return results


_DISPLAY_NAMES = {
    "tokens": "Tokens",
    "total_tokens": "Total tokens",
    "text_tokens": "Text tokens",
    "image_tokens": "Image tokens",
    "chars": "Characters",
    "total_chars": "Total characters",
    "words": "Words",
    "total_words": "Total words",
    "tokens_per_word": "Tokens/word",
    "chars_per_token": "Chars/token",
    "pages": "Pages",
    "text_pages": "Text pages",
    "image_pages": "Image pages",
    "rows": "Rows",
    "cols": "Columns",
    "image_count": "Images",
    "width": "Width",
    "height": "Height",
    "provider": "Provider",
    "openai_tokens": "OpenAI tokens",
    "anthropic_tokens": "Anthropic tokens",
}


def _print_result(result: dict):
    """Print a count_tokens result dict with human-readable key names."""
    for key, value in result.items():
        if key in ("source",):
            continue
        if isinstance(value, (list, dict)):
            continue
        label = _DISPLAY_NAMES.get(key, key)
        print(f"{label}: {value}")


def main():
    ap = argparse.ArgumentParser(
        description="Count tokens in any supported file type.")
    ap.add_argument("--file", "-f", required=True,
                    help="Path to file or directory (use '-' for stdin)")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model for text tokenization")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None, help="Image token provider")
    ap.add_argument("--detail", "-d", choices=["low", "high"],
                    default="high", help="OpenAI image detail level")
    args = ap.parse_args()

    # Handle stdin
    if args.file == "-":
        from .text import count_text_tokens
        text = sys.stdin.read()
        result = count_text_tokens(text, args.model)
        print(f"File: <stdin>")
        print(f"Type: text")
        _print_result(result)
        return

    if not os.path.exists(args.file):
        print(f"Error: '{args.file}' not found", file=sys.stderr)
        sys.exit(1)

    # Handle directory
    if os.path.isdir(args.file):
        results = count_tokens_in_dir(args.file, model=args.model,
                                      provider=args.provider,
                                      detail=args.detail)
        writer = csv.writer(sys.stdout)
        writer.writerow(["filepath", "tokens"])
        for entry in results:
            writer.writerow([entry["filepath"], entry["tokens"]])
        return

    # Handle single file
    result = count_tokens(args.file, model=args.model, provider=args.provider,
                          detail=args.detail)

    file_type = detect_file_type(args.file)
    print(f"File: {args.file}")
    print(f"Type: {file_type}")
    _print_result(result)


if __name__ == "__main__":
    main()
