#!/bin/bash
# Gives Hermes the channel's skills, the approval lock and the schedule. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"
HERE="$PWD"
command -v hermes >/dev/null || { echo "STOP: Hermes is not installed yet. See START-HERE.md, step 2."; exit 1; }
DEST="${HERMES_HOME:-$HOME/.hermes}/skills/before-it-blew-up"
mkdir -p "$DEST"
for s in skills/*/; do
  n=$(basename "$s"); mkdir -p "$DEST/$n"
  sed "s|{{STUDIO}}|$HERE|g" "$s/SKILL.md" > "$DEST/$n/SKILL.md"
done
echo "Skills installed."
# The lock: Hermes itself must ask you before anything is published.
hermes config set approvals.tools '{"terminal(command=*publish*)": "ask", "execute_code": "ask"}' >/dev/null
code=0; hermes approvals test --tool terminal --args '{"command": "./studio.sh publish harold"}' >/dev/null 2>&1 || code=$?
[ "$code" = 2 ] || { echo "STOP: the approval lock is not working (code $code). No schedule was created."; exit 1; }
echo "Approval lock works."
have=$(hermes cron list --all 2>/dev/null || hermes cron list)
add() { # name, schedule, skill, prompt
  if grep -qF "$1" <<<"$have"; then echo "Already scheduled: $1"; else
    hermes cron create "$2" "$4" --name "$1" --skill "$3" --workdir "$HERE" --deliver telegram >/dev/null
    echo "Scheduled: $1"
  fi
}
add "bibu-daily-video" "0 8 * * *" bibu-make-episode "Prepare the next planned video that has no output yet. Finish with the approval report. Do not publish."
add "bibu-weekly-review" "0 9 * * 1" bibu-weekly-review "Write this week's review and suggest next week's topics. Do not publish."
echo "Done. Nothing goes out until you approve it."
