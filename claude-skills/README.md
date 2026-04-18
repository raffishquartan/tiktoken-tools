<!--
Copyright (c) 2026 Chris Fogelberg. All rights reserved.
Licensed for personal use only.
-->

# tiktoken-tools Claude Code Skills

Four Claude Code skills for token counting, cost estimation, and context window management. These skills wrap the [tiktoken-tools](https://github.com/raffishquartan/tiktoken-tools) CLI suite.

## Skills overview

| Skill | Purpose | Trigger phrases |
|-------|---------|----------------|
| `count-tokens` | Count tokens in any file | "how many tokens", "count tokens in" |
| `estimate-session-tokens` | Estimate context usage in current session | "how many tokens have I used", "context left" |
| `estimate-api-cost` | Estimate API cost for sending a file | "how much would it cost", "API cost" |
| `token-budget` | Check if files fit in a context window | "will this fit", "token budget" |

## Prerequisites

tiktoken-tools must be installed and on your PATH:

```bash
pipx install git+https://github.com/raffishquartan/tiktoken-tools.git
```

Verify installation:
```bash
count-tokens --help
```

## Installing the skills into Claude Code

### Step 1: Copy skill directories into ~/.claude/skills/

Each skill is a directory containing a `SKILL.md` file with YAML frontmatter. Copy them to your Claude Code skills directory:

```bash
TIKTOKEN_TOOLS_DIR=~/repos/tiktoken  # adjust to your clone location
cp -r "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/count-tokens" ~/.claude/skills/
cp -r "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/estimate-session-tokens" ~/.claude/skills/
cp -r "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/estimate-api-cost" ~/.claude/skills/
cp -r "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/token-budget" ~/.claude/skills/
```

Alternatively, symlink them so updates to the repo are reflected automatically:

```bash
ln -s "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/count-tokens" ~/.claude/skills/count-tokens
ln -s "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/estimate-session-tokens" ~/.claude/skills/estimate-session-tokens
ln -s "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/estimate-api-cost" ~/.claude/skills/estimate-api-cost
ln -s "$TIKTOKEN_TOOLS_DIR/claude-skills/skill-definitions/token-budget" ~/.claude/skills/token-budget
```

### Step 2: Verify skills are available

Start a new Claude Code session. The skills should appear in the available skills list. You can verify by asking Claude "what skills do you have available?"

### Step 3: Update your ~/.claude/CLAUDE.md

Add this paragraph to your `~/.claude/CLAUDE.md` to instruct Claude to use these skills proactively:

```markdown
# Token awareness

Use the tiktoken-tools skills (count-tokens, estimate-session-tokens, estimate-api-cost, token-budget) proactively to monitor and manage token usage. Before reading large files, check their token count with /count-tokens. When the session has been running for a while, use /estimate-session-tokens to check context usage and warn if approaching limits. When the user is planning API calls or batch processing, use /estimate-api-cost and /token-budget to help them understand costs and capacity. Always present token counts concisely and suggest ways to reduce token usage when files are large (e.g. converting xlsx to CSV, using low-detail mode for images, extracting relevant pages from PDFs).
```

After editing CLAUDE.md, sync it to your claude-code-skills repository if you maintain one.

### Step 4: Test the skills

Start a new Claude Code session and try:
- "How many tokens is this README?"
- "How much context have I used so far?"
- "How much would it cost to send this file to Claude Sonnet?"

## Uninstalling

Remove the skill directories from `~/.claude/skills/`:

```bash
rm -rf ~/.claude/skills/count-tokens
rm -rf ~/.claude/skills/estimate-session-tokens
rm -rf ~/.claude/skills/estimate-api-cost
rm -rf ~/.claude/skills/token-budget
```

## Resources

- `resources/pricing-table.md` - LLM API pricing reference (used by estimate-api-cost skill)

## Relationship to tiktoken-tools

These skills are thin instruction layers that tell Claude Code how and when to use the tiktoken-tools CLI commands. The actual token counting is done by the tiktoken-tools package. If tiktoken-tools is not installed, the skills will detect this and offer to install it.
