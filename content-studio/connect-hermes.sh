#!/bin/bash
# Optional: gives the meme team to Hermes as well. Safe to run again. Creates no schedule.
set -euo pipefail
cd "$(dirname "$0")"
HERE="$PWD"
command -v hermes >/dev/null || { echo "STOP: Hermes is not installed. You don't need it: the team also works in Claude Code."; exit 1; }
PY=$(python3 -c 'import json,os;p="memes/config.local.json";print(os.path.expanduser((json.load(open(p)) if os.path.exists(p) else {}).get("python","python3")))')
DEST="${HERMES_HOME:-$HOME/.hermes}/skills/meme-team"
for s in .claude/skills/meme-*/; do
  n=$(basename "$s"); mkdir -p "$DEST/$n"
  sed -e "s|{{STUDIO}}|$HERE|g" -e "s|python3 meme.py|$PY meme.py|g" -e "s|python3 channels.py|$PY channels.py|g" "$s/SKILL.md" > "$DEST/$n/SKILL.md"
done
echo "Skills installed: $(ls "$DEST" | wc -l | tr -d ' ')"
# The lock is the ask-first guard in ../assistant. It works on Hermes 1.0.8, which has no per-tool approval setting.
G="${HERMES_HOME:-$HOME/.hermes}/plugins/ask-first/__init__.py"
if [ -f "$G" ]; then echo "Ask-first guard is installed."; else echo "STOP: no guard yet. Run: bash ../assistant/setup.sh"; exit 1; fi
echo "No schedule was created."
