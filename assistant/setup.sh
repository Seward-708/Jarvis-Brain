#!/bin/bash
# Sets up the personal assistant in Hermes. Safe to run again. Undo: bash setup.sh --undo
#   bash setup.sh             guard, rules and tools
#   bash setup.sh --schedule  morning and evening messages (after Telegram works)
set -euo pipefail
cd "$(dirname "$0")"
command -v hermes >/dev/null || { echo "STOP: Hermes is not installed."; exit 1; }
H="${HERMES_HOME:-$HOME/.hermes}"
if [ "${1:-}" = "--undo" ]; then
  hermes plugins disable ask-first || true
  [ -f "$H/SOUL.md.before-assistant" ] && mv "$H/SOUL.md.before-assistant" "$H/SOUL.md"
  [ -f "$H/config.yaml.before-assistant" ] && mv "$H/config.yaml.before-assistant" "$H/config.yaml"
  echo "Undone. Restart Hermes: hermes gateway restart"; exit 0
fi
if [ "${1:-}" = "--schedule" ]; then
  have=$(hermes cron list --all 2>/dev/null || hermes cron list)
  add() { grep -qF "$1" <<<"$have" && echo "Already there: $1" || { hermes cron create "$2" "$3" --name "$1" --deliver telegram --catch-up off --no-wrap-response >/dev/null; echo "Added: $1"; }; }
  add "assistant-morning" "30 8 * * *" "Use my_day. Write my morning message in simple English, at most 8 short lines: today's to-dos, memes waiting for my OK, and one suggested first step. Only facts from the tool. If something could not be checked, say so."
  add "assistant-evening" "30 20 * * *" "Use my_day. Write my evening message in simple English, at most 6 short lines: what is still open on my to-do list, memes waiting for my OK, and one question about tomorrow. Only facts from the tool."
  exit 0
fi
mkdir -p "$H/plugins/ask-first"
[ -f "$H/config.yaml" ] && [ ! -f "$H/config.yaml.before-assistant" ] && cp -p "$H/config.yaml" "$H/config.yaml.before-assistant"
[ -f "$H/SOUL.md" ] && [ ! -f "$H/SOUL.md.before-assistant" ] && cp -p "$H/SOUL.md" "$H/SOUL.md.before-assistant"
cp ask-first/plugin.yaml ask-first/__init__.py "$H/plugins/ask-first/"
cp SOUL.md "$H/SOUL.md"
[ -f "$H/todo.md" ] || printf '# To do\n' > "$H/todo.md"
MEMES="$(cd ../content-studio/memes && pwd)"
python3 - "$H/assistant.json" "$MEMES" <<'PY'
import json, os, sys
f, memes = sys.argv[1:]
local = os.path.join(memes, "config.local.json")
py = json.load(open(local)).get("python", "python3") if os.path.exists(local) else "python3"
json.dump({"todo": os.path.join(os.path.dirname(f), "todo.md"), "memes": memes, "python": py}, open(f, "w"), indent=1)
PY
hermes plugins enable ask-first >/dev/null
# Tools it never needs are taken away completely. The guard asks about the rest.
T='["file","web","vision","skills","todo","clarify","session_search","terminal","cronjob","memory","assistant","no_mcp"]'
for p in telegram cli cron; do hermes config set "platform_toolsets.$p" "$T" >/dev/null; done
hermes config set approvals.mode manual >/dev/null
hermes config set approvals.cron_mode deny >/dev/null
echo "Assistant installed. Now test the guard: python3 test_guard.py"
