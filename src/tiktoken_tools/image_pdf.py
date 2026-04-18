# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import sys

from .image import image_tokens


def count_image_pdf_tokens(filepath: str, provider: str = None,
                           detail: str = "high", dpi: int = 150) -> dict:
    """Count tokens for a scanned/image PDF by rendering pages as images."""
    import fitz
    doc = fitz.open(filepath)
    page_stats = []
    total_tokens = 0
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=dpi)
        result = image_tokens(pix.width, pix.height, provider=provider,
                              detail=detail)
        ps = {
            "page": i,
            "width": pix.width,
            "height": pix.height,
            "tokens": result["tokens"],
            "provider": result["provider"],
        }
        page_stats.append(ps)
        total_tokens += result["tokens"]
    doc.close()
    return {
        "total_tokens": total_tokens,
        "pages": len(page_stats),
        "page_stats": page_stats,
        "source": filepath,
    }


def main():
    ap = argparse.ArgumentParser(
        description="Count tokens for a scanned/image PDF.")
    ap.add_argument("--file", "-f", required=True, help="Path to PDF file")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None)
    ap.add_argument("--detail", "-d", choices=["low", "high"], default="high")
    ap.add_argument("--dpi", type=int, default=150,
                    help="DPI for rendering pages (default: 150)")
    args = ap.parse_args()

    result = count_image_pdf_tokens(args.file, provider=args.provider,
                                    detail=args.detail, dpi=args.dpi)
    print(f"File: {args.file}")
    print(f"Pages: {result['pages']}")
    print(f"Total tokens: {result['total_tokens']}")
    for ps in result["page_stats"]:
        print(f"  Page {ps['page']}: {ps['width']}x{ps['height']} -> "
              f"{ps['tokens']} tokens ({ps['provider']})")


if __name__ == "__main__":
    main()
