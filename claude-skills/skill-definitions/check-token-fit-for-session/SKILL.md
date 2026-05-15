---
name: check-token-fit-for-session
description: |
  Check whether files will fit in a context window and plan token budgets. Use when the user asks "will this fit in context", "can I send all these files", "token budget", "how much room do I have". Also use proactively when the user is about to read or process multiple large files.
---

<!--
Copyright (c) 2026 raffishquartan. All rights reserved.
Licensed for personal use only.
-->

# check-token-fit-for-session

Check file sizes against context window limits.

## Prerequisites

tiktoken-tools must be installed. Check with `which count-tokens`. If not found:
```bash
pipx install git+https://github.com/raffishquartan/tiktoken-tools.git
```

## How to use

Count tokens for each file:
```bash
count-tokens -f file1.pdf
count-tokens -f file2.xlsx
count-tokens -f file3.docx
```

Compare against context window (leave ~20% headroom for system prompts and output).

## Context windows and recommended max input

| Model | Window | Recommended max input |
|-------|--------|----------------------|
| Claude Opus 4.6 (1M) | 1,000,000 | ~800,000 |
| Claude Sonnet 4.6 | 200,000 | ~160,000 |
| GPT-4o | 128,000 | ~100,000 |
| GPT-4o-mini | 128,000 | ~100,000 |

## Output format

"**Token budget for 200k context (Claude Sonnet):**

| File | Tokens | Cumulative |
|------|--------|-----------|
| report.pdf | 12,450 | 12,450 |
| data.xlsx | 8,200 | 20,650 |
| diagram.png | 1,105 | 21,755 |

Total: 21,755 of 160,000 recommended max (14%). Fits comfortably."

## Tips when files don't fit

1. **Images:** `--detail low` (85 tokens vs hundreds/thousands)
2. **XLSX:** Convert to CSV first (drops formatting overhead)
3. **PDFs:** Extract only relevant pages
4. **Text:** Summarise or extract key sections
5. **Multiple files:** Process in batches

## Related skills

count-file-tokens, estimate-session-tokens, estimate-api-cost
