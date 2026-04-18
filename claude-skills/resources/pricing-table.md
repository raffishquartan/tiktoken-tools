<!--
Copyright (c) 2026 Chris Fogelberg. All rights reserved.
Licensed for personal use only.
-->

# LLM API Pricing Table

Last updated: 2025-03. Verify current pricing at provider websites before quoting for production cost planning.

## Anthropic (Claude)

| Model | Input (per 1M tokens) | Output (per 1M tokens) | Context window |
|-------|----------------------|------------------------|---------------|
| Claude Opus 4 | $15.00 | $75.00 | 200k / 1M |
| Claude Sonnet 4 | $3.00 | $15.00 | 200k |
| Claude Haiku 3.5 | $0.80 | $4.00 | 200k |

## OpenAI

| Model | Input (per 1M tokens) | Output (per 1M tokens) | Context window |
|-------|----------------------|------------------------|---------------|
| GPT-4o | $2.50 | $10.00 | 128k |
| GPT-4o-mini | $0.15 | $0.60 | 128k |
| o1 | $15.00 | $60.00 | 200k |

## Notes

- Batch API pricing is typically 50% of standard pricing for both providers
- Prompt caching (Anthropic) and cached input (OpenAI) offer reduced rates for repeated prefixes
- Image tokens are priced the same as text tokens per provider
- Anthropic and OpenAI use different tokenizers, so token counts for the same text will differ slightly
