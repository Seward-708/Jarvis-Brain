#!/bin/bash
# Double-click to open the page that shows your channels. Close this window to stop it.
cd "$(dirname "$0")/memes" || exit 1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
PY=$(python3 -c 'import json,os;p="config.local.json";print(os.path.expanduser((json.load(open(p)) if os.path.exists(p) else {}).get("python","python3")))')
exec "$PY" watch.py
