#!/usr/bin/env bash
# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

# Install tiktoken-tools: dev virtualenv + pipx CLI + Claude Code skills.
# Idempotent - safe to re-run.
#
# Usage: ./install.sh
# Run from the tiktoken-tools repo root.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$SCRIPT_DIR/claude-skills/skill-definitions"
SKILLS_DST="$HOME/.claude/skills"

echo "=== tiktoken-tools install ==="

# 1. Dev virtualenv
echo "--- Setting up dev virtualenv ---"
cd "$SCRIPT_DIR"
if [ ! -d venv ]; then
  virtualenv venv
fi
source venv/bin/activate
pip install -e ".[dev]"
deactivate

# 2. pipx install (global CLI)
echo "--- Installing CLI via pipx ---"
pipx install "$SCRIPT_DIR" --force

# 3. Verify CLI is on PATH
if ! command -v count-tokens &>/dev/null; then
  echo "WARNING: count-tokens not found on PATH after pipx install."
  echo "You may need to run: pipx ensurepath"
fi

# 4. Install Claude Code skills
echo "--- Installing Claude Code skills ---"
mkdir -p "$SKILLS_DST"
for skill_dir in "$SKILLS_SRC"/*/; do
  [ -d "$skill_dir" ] || continue
  skill_name=$(basename "$skill_dir")
  cp -r "$skill_dir" "$SKILLS_DST/$skill_name"
  echo "  Installed skill: $skill_name"
done

echo "=== Done ==="
echo "Verify with: count-tokens --help"
