#!/bin/bash
# Repairs "Its brain answers". Free, everything stays on this Mac. Safe to run again.
#   bash brain.sh          only when Hermes does not answer
#   bash brain.sh --test   only asks, changes nothing
cd "$(dirname "$0")"; H="${HERMES_HOME:-$HOME/.hermes}"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
answers() {
  python3 - <<'PY'
import subprocess, sys
try:
    r = subprocess.run(["hermes", "-z", "Answer with only the word READY."], capture_output=True, text=True, timeout=300)
except (subprocess.TimeoutExpired, OSError) as e:
    print("     ", type(e).__name__); sys.exit(1)
if r.returncode == 0 and "ready" in r.stdout.lower(): sys.exit(0)
print("     ", (r.stderr or r.stdout).strip()[-300:]); sys.exit(1)
PY
}
echo "Asking Hermes one question. The first answer can take a few minutes..."
answers && { echo "OK    Its brain answers"; exit 0; }
[ "$1" = "--test" ] && { echo "FIX   Its brain does not answer. Run: bash brain.sh"; exit 1; }
SRC="${HERMES_SRC:-$H/hermes-agent}"; PY=""
for p in $HERMES_PY $(ls -td "$H"/installs/*/environments/*/venv/bin/python "$SRC"/venv/bin/python "$SRC"/.venv/bin/python 2>/dev/null); do
  (cd "$SRC" 2>/dev/null && PYTHONPATH="$SRC" "$p" -c 'import fastapi, hermes_cli.web_routers.local_models' 2>/dev/null) && { PY="$p"; break; }
done
[ -n "$PY" ] || { echo "STOP: Hermes's own Python was not found. Do it by hand: run  hermes model  and choose Local models, then Qwen3.8 27B."; exit 1; }
HERE="$PWD"; (cd "$SRC" && PYTHONPATH="$SRC" "$PY" "$HERE/brain_setup.py") || exit 1
hermes gateway restart >/dev/null 2>&1                     # a running Hermes keeps the old brain until it restarts
answers && { echo "OK    Its brain answers"; exit 0; }
echo "FIX   Set up, but still no answer. Look here: hermes logs"; exit 1
