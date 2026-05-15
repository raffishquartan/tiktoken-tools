---
name: estimate-api-cost
description: |
  Estimate the API cost of sending a file to an LLM. Counts tokens via tiktoken-tools and applies per-million-token input/output pricing for Anthropic (Opus, Sonnet, Haiku) and OpenAI (GPT-4o, GPT-4o-mini) models, producing a comparison table. Use when the user asks "how much would it cost to send this", "estimate cost", "API cost for this file", or when comparing costs between providers. Also use proactively when the user is about to send very large files or plan batch processing.
---

<!--
Copyright (c) 2026 raffishquartan. All rights reserved.
Licensed for personal use only.
-->

# estimate-api-cost

Estimate API cost for sending files to LLMs.

## Prerequisites

tiktoken-tools must be installed. Check with `which count-tokens`. If not found:
```bash
pipx install git+https://github.com/raffishquartan/tiktoken-tools.git
```

## How to use

### Step 1: Count tokens

```bash
count-tokens -f <path>
```

### Step 2: Apply pricing

- **Input cost** = input_tokens * (price_per_million / 1,000,000)
- **Output cost** = expected_output_tokens * (output_price_per_million / 1,000,000)

If output length not specified, estimate: summarisation ~10-20% of input, translation ~1:1, analysis ~5-10%.

## Pricing (as of 2025-03 - verify for production)

### Anthropic

| Model | Input / 1M tokens | Output / 1M tokens |
|-------|-------------------|---------------------|
| Claude Opus 4 | $15.00 | $75.00 |
| Claude Sonnet 4 | $3.00 | $15.00 |
| Claude Haiku 3.5 | $0.80 | $4.00 |

### OpenAI

| Model | Input / 1M tokens | Output / 1M tokens |
|-------|-------------------|---------------------|
| GPT-4o | $2.50 | $10.00 |
| GPT-4o-mini | $0.15 | $0.60 |

## Output format

"**Cost estimate for report.pdf (12,450 input tokens):**

| Model | Input | Output (est. 2k tokens) | Total |
|-------|-------|------------------------|-------|
| Claude Sonnet 4 | $0.037 | $0.030 | $0.067 |
| GPT-4o-mini | $0.002 | $0.001 | $0.003 |

Batch API pricing is ~50% cheaper. Prompt caching reduces repeated prefix costs."

## Related skills

count-file-tokens, estimate-session-tokens, check-token-fit-for-session
