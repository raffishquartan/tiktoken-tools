# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import io
import sys

from .encoding import get_encoder, DEFAULT_MODEL
from .image import image_tokens


def _extract_images(doc) -> list:
    """Extract images with their native pixel dimensions from a docx."""
    from PIL import Image
    images = []
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            blob = rel.target_part.blob
            img = Image.open(io.BytesIO(blob))
            images.append({"width": img.width, "height": img.height})
            img.close()
    return images


def _extract_text(doc) -> str:
    """Extract all text from paragraphs and tables."""
    texts = []
    for para in doc.paragraphs:
        texts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                texts.append(cell.text)
    return "\n".join(texts)


def count_docx_tokens(filepath: str, model: str = DEFAULT_MODEL,
                      provider: str = None, detail: str = "high") -> dict:
    """Count tokens in a docx file (text + images)."""
    from docx import Document
    doc = Document(filepath)
    text = _extract_text(doc)
    enc = get_encoder(model)
    text_tokens = len(enc.encode(text))

    images = _extract_images(doc)
    image_token_total = 0
    image_details = []
    for img_info in images:
        result = image_tokens(img_info["width"], img_info["height"],
                              provider=provider, detail=detail)
        image_details.append({
            "width": img_info["width"],
            "height": img_info["height"],
            "tokens": result["tokens"],
            "provider": result["provider"],
        })
        image_token_total += result["tokens"]

    return {
        "text_tokens": text_tokens,
        "image_tokens": image_token_total,
        "total_tokens": text_tokens + image_token_total,
        "image_count": len(images),
        "images": image_details,
        "chars": len(text),
        "words": len(text.split()),
        "source": filepath,
    }


def main():
    ap = argparse.ArgumentParser(description="Count tokens in a docx file.")
    ap.add_argument("--file", "-f", required=True, help="Path to docx file")
    ap.add_argument("--model", "-m", default=DEFAULT_MODEL,
                    help="Model name for tokenization")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None)
    ap.add_argument("--detail", "-d", choices=["low", "high"], default="high")
    args = ap.parse_args()

    result = count_docx_tokens(args.file, args.model, args.provider,
                               args.detail)
    print(f"File: {args.file}")
    print(f"Text tokens: {result['text_tokens']}")
    print(f"Image tokens: {result['image_tokens']} "
          f"({result['image_count']} images)")
    print(f"Total tokens: {result['total_tokens']}")
    for i, img in enumerate(result["images"], 1):
        print(f"  Image {i}: {img['width']}x{img['height']} -> "
              f"{img['tokens']} tokens ({img['provider']})")


if __name__ == "__main__":
    main()
