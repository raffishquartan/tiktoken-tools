# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(__file__))
from conftest import FIXTURES


def test_openai_image_tokens_small():
    """100x200: fits in one 512x512 tile, no scaling needed."""
    from tiktoken_tools.image import openai_image_tokens
    # Both < 768 and < 2048, no scaling
    # tiles = ceil(100/512) * ceil(200/512) = 1 * 1 = 1
    # tokens = 1 * 170 + 85 = 255
    assert openai_image_tokens(100, 200) == 255


def test_openai_image_tokens_large():
    """4000x3000: requires both scaling steps."""
    from tiktoken_tools.image import openai_image_tokens
    # Step 1: longest=4000 > 2048, scale to 2048x1536
    # Step 2: shortest=1536 > 768, scale to 1024x768
    # tiles = ceil(1024/512) * ceil(768/512) = 2 * 2 = 4
    # tokens = 4 * 170 + 85 = 765
    assert openai_image_tokens(4000, 3000) == 765


def test_openai_image_tokens_no_upscale():
    """Small image should NOT be upscaled to 768 on short side."""
    from tiktoken_tools.image import openai_image_tokens
    assert openai_image_tokens(200, 100) == 255


def test_openai_low_detail():
    """Low detail mode: always 85 tokens."""
    from tiktoken_tools.image import openai_image_tokens
    assert openai_image_tokens(4000, 3000, detail="low") == 85
    assert openai_image_tokens(100, 100, detail="low") == 85


def test_anthropic_image_tokens_small():
    """100x200: no scaling needed."""
    from tiktoken_tools.image import anthropic_image_tokens
    import math
    # tokens = ceil(100 * 200 / 750) = ceil(26.667) = 27
    assert anthropic_image_tokens(100, 200) == 27


def test_anthropic_image_tokens_large():
    """4000x3000: needs scaling."""
    from tiktoken_tools.image import anthropic_image_tokens
    # Scale: longest=4000 > 1568, factor=1568/4000=0.392
    # New: 1568 x 1176
    # tokens = ceil(1568 * 1176 / 750) = ceil(2458.624) = 2459
    assert anthropic_image_tokens(4000, 3000) == 2459


def test_image_tokens_max_provider():
    """When no provider specified, should return the higher count."""
    from tiktoken_tools.image import image_tokens
    result = image_tokens(100, 200)
    assert result["tokens"] == max(255, 27)  # openai wins
    assert result["provider"] == "openai"
    assert result["openai_tokens"] == 255
    assert result["anthropic_tokens"] == 27


def test_image_tokens_specific_provider():
    """When provider specified, should use that provider's formula."""
    from tiktoken_tools.image import image_tokens
    result = image_tokens(100, 200, provider="anthropic")
    assert result["tokens"] == 27
    assert result["provider"] == "anthropic"


def test_image_file_tokens():
    """Should read image dimensions from file and calculate tokens."""
    from tiktoken_tools.image import image_file_tokens
    png = os.path.join(FIXTURES, "sample.png")
    result = image_file_tokens(png)
    # 100x200 PNG -> openai=255 wins
    assert result["tokens"] == 255
    assert result["width"] == 100
    assert result["height"] == 200
