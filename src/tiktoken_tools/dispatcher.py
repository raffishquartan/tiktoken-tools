import argparse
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


def classify_pdf(filepath: str, chars_per_page_threshold: int = 50) -> str:
    """Determine if a PDF is text-extractable or image-based."""
    from .pdf import extract_text
    import pathlib
    pages = extract_text(pathlib.Path(filepath))
    if not pages:
        return "image"
    total_chars = sum(len(p) for p in pages)
    avg_chars = total_chars / len(pages) if pages else 0
    return "text" if avg_chars >= chars_per_page_threshold else "image"


def count_tokens(filepath: str, model: str = DEFAULT_MODEL,
                 provider: str = None, detail: str = "high") -> dict:
    """Count tokens in any supported file type."""
    file_type = detect_file_type(filepath)

    if file_type == "text":
        from .text import count_text_file_tokens
        return count_text_file_tokens(filepath, model)
    elif file_type == "pdf":
        pdf_type = classify_pdf(filepath)
        if pdf_type == "text":
            from .pdf import count_pdf_tokens
            return count_pdf_tokens(filepath, model)
        else:
            from .image_pdf import count_image_pdf_tokens
            return count_image_pdf_tokens(filepath, provider=provider,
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


def main():
    ap = argparse.ArgumentParser(
        description="Count tokens in any supported file type.")
    ap.add_argument("--file", "-f", required=True, help="Path to file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model for text tokenization")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None, help="Image token provider")
    ap.add_argument("--detail", "-d", choices=["low", "high"],
                    default="high", help="OpenAI image detail level")
    args = ap.parse_args()

    if not os.path.exists(args.file):
        print(f"Error: file '{args.file}' not found", file=sys.stderr)
        sys.exit(1)

    result = count_tokens(args.file, model=args.model, provider=args.provider,
                          detail=args.detail)

    file_type = detect_file_type(args.file)
    print(f"File: {args.file}")
    print(f"Type: {file_type}")
    for key, value in result.items():
        if key in ("source",):
            continue
        if isinstance(value, (list, dict)):
            continue
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
