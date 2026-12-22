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
  sed -e "s|{{STUDIO}}|$HERE|g" -e "s|python3 meme.py|$PY meme.py|g" "$s/SKILL.md" > "$DEST/$n/SKILL.md"
done
echo "Skills installed: $(ls "$DEST" | wc -l | tr -d ' ')"
# The lock: Hermes itself must ask you before a meme is approved or packed.
hermes config set approvals.tools '{"terminal(command=*meme.py*approve*)": "ask", "terminal(command=*meme.py*pack*)": "ask", "execute_code": "ask"}' >/dev/null
for c in "$PY meme.py approve last-day --words x" "cd memes && $PY meme.py pack last-day"; do
  code=0; hermes approvals test --tool terminal --args "{\"command\": \"$c\"}" >/dev/null 2>&1 || code=$?
  [ "$code" = 2 ] || { echo "STOP: the approval lock is not working (code $code)."; exit 1; }
done
echo "Approval lock works. The nightly job is separate: memes/auto.py."
