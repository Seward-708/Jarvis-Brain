#!/bin/bash
# Is the whole assistant ready? Changes nothing. Shows no keys.
cd "$(dirname "$0")"; H="${HERMES_HOME:-$HOME/.hermes}"; bad=0
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
say() { if [ "$1" = 0 ]; then echo "OK    $2"; else echo "FIX   $2: $3"; bad=1; fi; }
opt() { if [ "$1" = 0 ]; then echo "OK    $2"; else echo "LATER $2: $3"; fi; }
command -v hermes >/dev/null; say $? "Hermes" "it is not installed"
[ -f "$H/plugins/ask-first/__init__.py" ] && cmp -s ask-first/__init__.py "$H/plugins/ask-first/__init__.py"; say $? "Asks before it does anything" "run: bash setup.sh"
python3 test_guard.py >/dev/null 2>&1; say $? "The lock on your private files" "run: python3 test_guard.py"
M=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["memes"])' "$H/assistant.json" 2>/dev/null); [ "$M" = "$(cd ../content-studio/memes && pwd)" ]; say $? "Knows this studio" "it points to another folder. Run: bash setup.sh"
python3 - "$H/.env" 2>/dev/null <<'PY'
import sys, urllib.request
k = next(l.split("=", 1)[1].strip() for l in open(sys.argv[1]) if l.startswith("API_SERVER_KEY="))
p = next((l.split("=", 1)[1].strip() for l in open(sys.argv[1]) if l.startswith("API_SERVER_PORT=")), "8642")
urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(f"http://127.0.0.1:{p}/v1/toolsets", headers={"Authorization": "Bearer "+k}), timeout=10).read()
PY
say $? "Is running, and the app can talk to it" "run: hermes gateway install --start-now --start-on-login" 2>/dev/null
echo "      Asking its brain one question..."
T=$(mktemp); python3 - >"$T" <<'PY'
import os, re, subprocess, sys
limit = int(os.environ.get("CHECK_WAIT") or 240)
clean = lambda t: re.sub(r"\x1b\[[0-9;]*m", "", t or "")
last = lambda t: re.sub(r"[\w+/=-]{24,}", "[hidden]", ([l.strip() for l in clean(t).splitlines() if l.strip()] or [""])[-1])[-200:].rstrip(". ")      # never a key
try: r = subprocess.run(["hermes", "-z", "Answer with only the word READY."], capture_output=True, text=True, timeout=limit)
except subprocess.TimeoutExpired: print("it needed more than 4 minutes"); sys.exit(1)
except OSError as e: print(f"Hermes did not start ({type(e).__name__})"); sys.exit(1)
if r.returncode: print(f"{last(r.stderr) or last(r.stdout) or 'it gave no reason'} (code {r.returncode})"); sys.exit(1)
if "ready" not in clean(r.stdout).lower(): print(f"it answered: {last(r.stdout)}" if last(r.stdout) else f"it gave an empty answer. {last(r.stderr)}".strip()); sys.exit(1)
PY
R=$?; WHY=$(cat "$T"); rm -f "$T"; say $R "Its brain answers" "the local AI model does not answer: $WHY. Run: bash $PWD/brain.sh"
claude auth status 2>/dev/null | grep -q '"loggedIn": *true'; say $? "Claude, who writes and checks" "it is signed out. Open Terminal, type claude and sign in"
grep -qE '^TELEGRAM_BOT_TOKEN=.+' "$H/.env" 2>/dev/null; opt $? "Telegram" "run: hermes gateway setup"
hermes cron list 2>/dev/null | grep -q assistant-morning; opt $? "Morning and evening message" "after Telegram, run: bash setup.sh --schedule"
grep -q '"mail": true' "$H/assistant.json" 2>/dev/null; opt $? "Reads mail and calendar" "run: bash setup.sh --mail"
[ -f "$HOME/.config/channel-studio/buffer.key" ]; opt $? "Uploads" "connect Buffer on the Company page of Channel Studio"
[ -f "$HOME/Library/LaunchAgents/local.meme-studio.company.plist" ]; opt $? "The company is open" "press Open the company in Channel Studio"
[ $bad = 0 ] && echo "The assistant is ready." || echo "Not ready. See the FIX lines."
exit $bad
