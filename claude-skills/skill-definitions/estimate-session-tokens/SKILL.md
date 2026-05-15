---
name: estimate-session-tokens
description: |
  Estimate how many tokens have been consumed in the current Claude Code session. Use when the user asks "how many tokens have I used", "session token count", "how much context is left", "am I running low on context". Also use proactively when the conversation has been running long or context compression has been mentioned.
---

<!--
Copyright (c) 2026 raffishquartan. All rights reserved.
Licensed for personal use only.
-->

# estimate-session-tokens

Estimate context usage in the current Claude Code session.

## Prerequisites

tiktoken-tools must be installed. Check with `which count-text-tokens`. If not found:
```bash
pipx install git+https://github.com/raffishquartan/tiktoken-tools.git
```

## How to estimate

There is no direct API for Claude Code's internal token count. Use these methods and always caveat results as estimates.

### Method 1: Tokenize visible conversation (primary)

Pipe conversation text through:
```bash
echo "<conversation text>" | count-text-tokens -f -
```

This gives a lower bound - it misses system prompts, compressed tool results, and internal overhead.

### Method 2: Character heuristic (quick)

Count characters and divide by 4 (~4 chars/token for English). Fast but rough.

### Method 3: Compression signals

If the system mentions compressing prior messages, the session is at high context usage. Typical 200k windows start compressing around 150k-180k tokens.

## Context window sizes

| Model | Context window |
|-------|---------------|
| Claude Opus 4.6 (1M) | 1,000,000 tokens |
| Claude Sonnet 4.6 | 200,000 tokens |
| Claude Haiku 4.5 | 200,000 tokens |

## Output format

"**Estimated session usage:** ~45,000 tokens (visible conversation text).
Context window: 200,000 tokens. Estimated remaining: ~155,000 (77%).

Note: Actual usage includes system prompts, tool results, and overhead not visible in conversation. True usage is likely 20-40% higher."

## Limitations

- Estimates only - Anthropic's tokenizer differs from tiktoken
- System prompts, hook outputs, and compressed messages are not visible
- Tool call results may have been truncated

## Related skills

count-file-tokens, estimate-api-cost, check-token-fit-for-session
