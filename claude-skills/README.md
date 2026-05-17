<!--
Copyright (c) 2026 raffishquartan. Licensed under the MIT License.
-->

# tiktoken-tools Claude Code Skills

Four Claude Code skills for token counting, cost estimation, and context window management. These skills wrap the [tiktoken-tools](https://github.com/raffishquartan/tiktoken-tools) CLI suite.

## Skills

| Skill | Purpose | Example trigger phrases |
|-------|---------|------------------------|
| `count-file-tokens` | Count tokens in any file before reading it into context | "how many tokens is this file", "count tokens in X" |
| `estimate-session-tokens` | Estimate how many tokens the current session has consumed | "how many tokens have I used", "how much context is left" |
| `estimate-api-cost` | Estimate the API cost for sending a file or set of files | "how much would it cost to send this", "API cost for X" |
| `check-token-fit-for-session` | Check whether a set of files fits in the remaining context budget | "will this fit in context", "can I read all these files" |

## Installation

The easiest way to install the skills is with `install-everything.sh` from the repo root — it handles the CLI install, skill symlinking, and CLAUDE.md update in one step. See the [main README](../README.md) for details.

### Manual install

If you prefer to install just the skills without the full installer:

```bash
git clone https://github.com/raffishquartan/tiktoken-tools.git
TIKTOKEN_TOOLS_DIR="$PWD/tiktoken-tools"

# Symlink skills into ~/.claude/skills/ (symlinks mean git pull updates propagate automatically)
mkdir -p ~/.claude/skills
ln -sfn "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/count-file-tokens"          ~/.claude/skills/count-file-tokens
ln -sfn "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/estimate-session-tokens"    ~/.claude/skills/estimate-session-tokens
ln -sfn "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/estimate-api-cost"          ~/.claude/skills/estimate-api-cost
ln -sfn "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/check-token-fit-for-session" ~/.claude/skills/check-token-fit-for-session
```

Then add this to your `~/.claude/CLAUDE.md`:

```markdown
# Token awareness

Use the tiktoken-tools skills (count-file-tokens, estimate-session-tokens, estimate-api-cost,
check-token-fit-for-session) proactively to monitor and manage token usage. Before reading large
files, check their token count with /count-file-tokens. When the session has been running for a
while, use /estimate-session-tokens to check context usage and warn if approaching limits. When
the user is planning API calls or batch processing, use /estimate-api-cost and
/check-token-fit-for-session to help them understand costs and capacity. Always present token
counts concisely and suggest ways to reduce token usage when files are large (e.g. converting
xlsx to CSV, using low-detail mode for images, extracting relevant pages from PDFs).
```

### Prerequisites

The tiktoken-tools CLI must be installed and on your PATH before the skills will work:

```bash
uv tool install git+https://github.com/raffishquartan/tiktoken-tools.git
```

Verify with:
```bash
count-tokens --help
```

## Uninstalling

```bash
unlink ~/.claude/skills/count-file-tokens
unlink ~/.claude/skills/estimate-session-tokens
unlink ~/.claude/skills/estimate-api-cost
unlink ~/.claude/skills/check-token-fit-for-session
```

## Resources

- `resources/pricing-table.md` - LLM API pricing reference used by the `estimate-api-cost` skill
