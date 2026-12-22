#!/bin/bash
# Double-click once. It puts the app "Channel Studio" in your Applications folder. Free, everything stays on this Mac.
set -e
cd "$(dirname "$0")/memes"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
PY=$(python3 -c 'import json,os;p="config.local.json";print(os.path.expanduser((json.load(open(p)) if os.path.exists(p) else {}).get("python","python3")))')
[ -x .app-venv/bin/python ] || "$PY" -m venv .app-venv
.app-venv/bin/python -m pip install -q --disable-pip-version-check pywebview pillow
.app-venv/bin/python make_app.py "${1:-$HOME/Applications}"
[ -n "$1" ] || open "$HOME/Applications/Channel Studio.app"
