---
name: count-file-tokens
description: |
  Count tokens in any file type (text, PDF, image, xlsx, csv, docx) using tiktoken-tools. Use when the user asks "how many tokens is this file", "count tokens in X", "token count for X", or before sending large files to an API. Also use proactively when the user is about to consume significant context with a large file.
---

<!--
Copyright (c) 2026 raffishquartan. All rights reserved.
Licensed for personal use only.
-->

# count-file-tokens

Count tokens in any supported file type using tiktoken-tools.

## Prerequisites

tiktoken-tools must be installed. Check with `which count-tokens`. If not found, install with:
```bash
pipx install git+https://github.com/raffishquartan/tiktoken-tools.git
```

## How to use

```bash
# Auto-detect file type (recommended)
count-tokens -f <path>

# Directory - recursively counts all files, outputs CSV to stdout
count-tokens -f <directory>
count-tokens -f <directory> > token-counts.csv

# Stdin
echo "hello world" | count-tokens -f -

# Type-specific commands for more options
count-text-tokens -f <path>           # text files, supports stdin via -f -
count-pdf-tokens -f <path>            # text PDFs with per-page stats
count-image-tokens -f <path>          # images (shows OpenAI + Anthropic counts)
count-image-pdf-tokens -f <path>      # scanned PDFs
count-xlsx-tokens -f <path>           # Excel spreadsheets
count-csv-tokens -f <path>            # CSV files
count-docx-tokens -f <path>           # Word documents (text + embedded images)
```

### Common flags

- `-m, --model` - tiktoken model for text tokenization (default: gpt-4o-mini)
- `-p, --provider` - image token provider: `openai` or `anthropic` (default: highest)
- `-d, --detail` - OpenAI image detail level: `low` or `high` (default: high)

## Output format

Present results concisely:

- **Text:** "readme.md: 1,230 tokens (5,432 chars, 892 words)"
- **Image:** "photo.png (1920x1080): 1,105 tokens (OpenAI) / 2,765 tokens (Anthropic). Using higher: 2,765."
- **PDF:** "report.pdf: 12,450 tokens across 23 pages. Largest page: p.7 (1,203 tokens)."
- **DOCX:** "proposal.docx: 8,340 tokens (6,120 text + 2,220 image from 3 embedded images)."
- **Directory:** Present the CSV output as a table. Summarise total tokens across all files.

## Related skills

estimate-session-tokens, estimate-api-cost, check-token-fit-for-session
