#!/usr/bin/env bash
# Copyright (c) 2026 raffishquartan. Licensed under the MIT License.

# Install tiktoken-tools and integrate it with Claude Code.
# Idempotent - safe to re-run.
#
# What this does:
#   1. Installs the tiktoken-tools CLI commands via uv
#   2. Symlinks the Claude Code skills into ~/.claude/skills/
#   3. Appends a "Token awareness" section to ~/.claude/CLAUDE.md
#
# Requirements: git, uv (https://docs.astral.sh/uv/getting-started/installation/)
#
# Usage:
#   git clone https://github.com/raffishquartan/tiktoken-tools.git
#   cd tiktoken-tools
#   ./install-everything.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$SCRIPT_DIR/claude-skills/skill-definitions"
SKILLS_DST="$HOME/.claude/skills"
CLAUDE_MD="$HOME/.claude/CLAUDE.md"

echo "=== tiktoken-tools: install everything ==="

# 1. Check uv is available
if ! command -v uv &>/dev/null; then
  echo "ERROR: uv is not installed."
  echo "Install it from: https://docs.astral.sh/uv/getting-started/installation/"
  exit 1
fi

# 2. Install CLI tools via uv
echo "--- Installing CLI via uv ---"
uv tool install "$SCRIPT_DIR" --force

# 3. Verify CLI is on PATH
if ! command -v count-tokens &>/dev/null; then
  echo ""
  echo "WARNING: count-tokens is not yet on your PATH."
  echo "Add uv's tool bin directory to your shell profile, then restart your shell:"
  echo "  uv tool update-shell"
  echo ""
fi

# 4. Symlink Claude Code skills
echo "--- Symlinking Claude Code skills into $SKILLS_DST ---"
mkdir -p "$SKILLS_DST"
for skill_dir in "$SKILLS_SRC"/*/; do
  [ -d "$skill_dir" ] || continue
  skill_name=$(basename "$skill_dir")
  ln -sfn "$skill_dir" "$SKILLS_DST/$skill_name"
  echo "  Linked: $skill_name"
done
echo "  Note: skills are symlinked, so pulling repo updates propagates automatically."

# 5. Add token awareness section to ~/.claude/CLAUDE.md
echo "--- Updating $CLAUDE_MD ---"
TOKEN_AWARENESS_MARKER="tiktoken-tools skills"

if [ -f "$CLAUDE_MD" ] && grep -q "$TOKEN_AWARENESS_MARKER" "$CLAUDE_MD"; then
  echo "  Token awareness section already present, skipping."
else
  mkdir -p "$(dirname "$CLAUDE_MD")"
  cat >> "$CLAUDE_MD" <<'CLAUDE_MD_BLOCK'

# Token awareness

Use the tiktoken-tools skills (count-file-tokens, estimate-session-tokens, estimate-api-cost,
check-token-fit-for-session) proactively to monitor and manage token usage. Before reading large
files, check their token count with /count-file-tokens. When the session has been running for a
while, use /estimate-session-tokens to check context usage and warn if approaching limits. When
the user is planning API calls or batch processing, use /estimate-api-cost and
/check-token-fit-for-session to help them understand costs and capacity. Always present token
counts concisely and suggest ways to reduce token usage when files are large (e.g. converting
xlsx to CSV, using low-detail mode for images, extracting relevant pages from PDFs).
CLAUDE_MD_BLOCK
  echo "  Added token awareness section to $CLAUDE_MD."
fi

echo ""
echo "=== Done ==="
echo "Verify with: count-tokens --help"
