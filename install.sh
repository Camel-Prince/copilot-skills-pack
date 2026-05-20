#!/usr/bin/env bash
# install.sh — Deploy Copilot Skills to ~/.claude/skills/
set -euo pipefail

SKILLS_SRC="$(cd "$(dirname "$0")" && pwd)/skills"
SKILLS_DEST="$HOME/.claude/skills"

echo ""
echo "═══════════════════════════════════════════════"
echo "  Copilot Skills Pack Installer"
echo "═══════════════════════════════════════════════"
echo ""

if [[ ! -d "$SKILLS_SRC" ]]; then
  echo "ERROR: skills/ directory not found."
  exit 1
fi

SKILL_COUNT=$(find "$SKILLS_SRC" -maxdepth 1 -type d ! -path "$SKILLS_SRC" | wc -l | tr -d ' ')
echo "Found $SKILL_COUNT skills to install."
echo ""
echo "Destination: $SKILLS_DEST"
echo ""

# Ask for confirmation
read -rp "Proceed with installation? [Y/n] " CONFIRM
CONFIRM="${CONFIRM:-Y}"
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
  echo "Aborted."
  exit 0
fi

# Create destination if needed
mkdir -p "$SKILLS_DEST"

# Copy each skill
INSTALLED=0
SKIPPED=0
for skill_dir in "$SKILLS_SRC"/*/; do
  skill_name="$(basename "$skill_dir")"
  if [[ -d "$SKILLS_DEST/$skill_name" ]]; then
    echo "  ⏭  $skill_name (already exists)"
    SKIPPED=$((SKIPPED + 1))
  else
    cp -r "$skill_dir" "$SKILLS_DEST/$skill_name"
    echo "  ✔  $skill_name"
    INSTALLED=$((INSTALLED + 1))
  fi
done

echo ""
echo "───────────────────────────────────────────────"
echo "  ✔ $INSTALLED installed, $SKIPPED skipped"
echo "═══════════════════════════════════════════════"
echo ""
echo "Skills are now available for Copilot."
