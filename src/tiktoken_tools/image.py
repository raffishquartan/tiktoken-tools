# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import argparse
import math
import sys


def openai_image_tokens(width: int, height: int, detail: str = "high") -> int:
    """Calculate OpenAI image token cost."""
    if detail == "low":
        return 85

    w, h = width, height

    # Step 1: scale longest side to <= 2048 (downscale only)
    if max(w, h) > 2048:
        scale = 2048 / max(w, h)
        w = int(w * scale)
        h = int(h * scale)

    # Step 2: scale shortest side to <= 768 (downscale only, never upscale)
    if min(w, h) > 768:
        scale = 768 / min(w, h)
        w = int(w * scale)
        h = int(h * scale)

    tiles = math.ceil(w / 512) * math.ceil(h / 512)
    return tiles * 170 + 85


def anthropic_image_tokens(width: int, height: int) -> int:
    """Calculate Anthropic/Claude image token cost."""
    w, h = width, height

    # Scale so neither dimension exceeds 1568 (downscale only)
    if max(w, h) > 1568:
        scale = 1568 / max(w, h)
        w = int(w * scale)
        h = int(h * scale)

    return math.ceil((w * h) / 750)


def image_tokens(width: int, height: int, provider: str = None,
                 detail: str = "high") -> dict:
    """Calculate image tokens. If provider is None, return the higher of the two."""
    openai = openai_image_tokens(width, height, detail=detail)
    anthropic = anthropic_image_tokens(width, height)

    if provider == "openai":
        tokens = openai
        chosen = "openai"
    elif provider == "anthropic":
        tokens = anthropic
        chosen = "anthropic"
    else:
        chosen = "openai" if openai >= anthropic else "anthropic"
        tokens = max(openai, anthropic)

    return {
        "tokens": tokens,
        "provider": chosen,
        "openai_tokens": openai,
        "anthropic_tokens": anthropic,
        "width": width,
        "height": height,
    }


def image_file_tokens(filepath: str, provider: str = None,
                      detail: str = "high") -> dict:
    """Read image file dimensions and calculate tokens."""
    from PIL import Image
    with Image.open(filepath) as img:
        width, height = img.size
    result = image_tokens(width, height, provider=provider, detail=detail)
    result["source"] = filepath
    return result


def main():
    ap = argparse.ArgumentParser(description="Count tokens for an image file.")
    ap.add_argument("--file", "-f", required=True, help="Path to image file")
    ap.add_argument("--provider", "-p", choices=["openai", "anthropic"],
                    default=None, help="Token counting provider (default: highest)")
    ap.add_argument("--detail", "-d", choices=["low", "high"], default="high",
                    help="OpenAI detail level (default: high)")
    args = ap.parse_args()

    result = image_file_tokens(args.file, provider=args.provider, detail=args.detail)
    print(f"File: {args.file}")
    print(f"Dimensions: {result['width']}x{result['height']}")
    print(f"Provider: {result['provider']}")
    print(f"Tokens: {result['tokens']}")
    print(f"  OpenAI ({args.detail} detail): {result['openai_tokens']}")
    print(f"  Anthropic: {result['anthropic_tokens']}")


if __name__ == "__main__":
    main()
