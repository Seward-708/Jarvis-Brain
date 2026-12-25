#!/bin/bash
# Double-click once. It puts the app "Channel Studio" in your Applications folder. Free, everything stays on this Mac.
set -e
cd "$(dirname "$0")/memes"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
# An older copy of the studio on this Mac? Then take over its settings, clips and texts. The old copy stays as it is.
if [ -n "$OLD" ] && [ -d "$OLD/content-studio/memes" ] && [ ! -e config.local.json ] && [ ! -e work ]; then
  O="$OLD/content-studio/memes"
  for f in config.local.json negative.txt results.csv; do [ -f "$O/$f" ] && cp "$O/$f" .; done
  for d in queue work ready-to-post; do [ -d "$O/$d" ] && cp -R "$O/$d" .; done
  echo "Took over your settings and clips from $O"
fi
PY=$(python3 -c '
import json, os
c = json.load(open("config.json"))
if os.path.exists("config.local.json"): c.update(json.load(open("config.local.json")))
ltx = os.path.join(os.path.dirname(os.path.expanduser(c["ltx"])), "python")
print(os.path.expanduser(c["python"]) if c.get("python") else ltx if os.path.exists(ltx) else "python3")')
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "STOP: Python 3.10 or newer is needed. Tell Claude."; exit 1; }
[ -x .app-venv/bin/python ] || "$PY" -m venv .app-venv
.app-venv/bin/python -m pip install -q --disable-pip-version-check pywebview pillow
.app-venv/bin/python -c 'import app' || { echo "STOP: the app does not start. Send Claude the lines above."; exit 1; }
# After an update the server of the old program ends here, and the new one goes on with its line. What is finished stays.
.app-venv/bin/python -c 'import app; app.renew()' || true
.app-venv/bin/python make_app.py "${1:-$HOME/Applications}"
.app-venv/bin/python meme.py doctor || echo "The app is installed, but fix the lines that say FIX before you make videos."
# The assistant (Hermes) learns about this studio, and stays on so the app and Telegram can reach it.
if [ -z "$1" ] && command -v hermes >/dev/null; then
  (cd ../../assistant && bash setup.sh && hermes gateway install --start-now --start-on-login && { bash brain.sh || true; } && bash check.sh) || echo "The app works. The assistant needs the lines above that say FIX."
fi
[ -n "$1" ] || open "$HOME/Applications/Channel Studio.app"
