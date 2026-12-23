#!/bin/bash
# Gets everything ready for the first night. Free. Safe to run again. Posts nothing, starts no video.
#   bash tonight.sh --look   only looks, changes nothing
#   bash tonight.sh          looks, installs, loads the last files, tests
cd "$(dirname "$0")" || exit 1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
LOOK=""; [ "$1" = "--look" ] && LOOK=1
OLD="${OLD:-$HOME/MyAnime/meme_channel}"; H="${HERMES_HOME:-$HOME/.hermes}"; stop=0; todo=""
ok() { echo "OK    $1"; }
no() { echo "STOP  $1: $2"; stop=1; }
later() { echo "NOTE  $1: $2"; }
echo "1. What this Mac already has"
for t in git python3 ffmpeg ffprobe; do command -v $t >/dev/null && ok "$t" || no "$t" "missing. ffmpeg comes with: brew install ffmpeg"; done
C=memes/config.local.json; [ -f "$C" ] || C="$OLD/content-studio/memes/config.local.json"
{ read -r LTX; read -r MODEL; } < <(python3 - "$C" <<'PY'
import json, os, sys
c = json.load(open("memes/config.json"))
if os.path.exists(sys.argv[1]): c.update(json.load(open(sys.argv[1])))
print(os.path.expanduser(c["ltx"])); print(os.path.expanduser(c["model"]))
PY
)
[ -x "$LTX" ] && ok "Video maker (LTX)" || no "Video maker (LTX)" "not found at $LTX"
[ -e "$MODEL" ] && ok "Video model" || no "Video model" "not found at $MODEL"
command -v claude >/dev/null && ok "Claude Code" || no "Claude Code" "not found"
command -v hermes >/dev/null && ok "Hermes" || no "Hermes" "not found"
ls "$H"/models/Qwen*.gguf >/dev/null 2>&1 && ok "Free local brain (Qwen)" || later "Free local brain" "not here yet, it is loaded in step 2 (about 17 GB)"
[ -d memes/work ] && ok "Your clips are in this studio" || { [ -d "$OLD/content-studio/memes" ] && ok "Your older clips, they are copied from $OLD" || later "Older clips" "none found, starting fresh"; }
FREE=$(python3 -c 'import shutil; print(int(shutil.disk_usage(".").free/1e9))')
[ "$FREE" -ge 40 ] && ok "Free disk: $FREE GB" || no "Free disk: $FREE GB" "make at least 40 GB free"
if command -v pmset >/dev/null; then pmset -g batt | grep -q "AC Power" && ok "Plugged in" || later "Power" "plug the Mac in for the night"; fi
[ $stop = 0 ] || { echo; echo "Send Claude the STOP lines. Nothing was changed."; exit 1; }
[ -n "$LOOK" ] && { echo; echo "Everything needed is here. Now run it without --look."; exit 0; }

echo; echo "2. Install, with your old settings and clips"
OLD="$OLD" bash "Install Channel Studio.command" || { echo "STOP  The install did not finish. Send Claude the lines above."; exit 1; }

echo; echo "3. The free listener, it checks the spoken words"
cd memes || exit 1; P=.app-venv/bin/python; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
[ -x .hear/bin/python ] || $P story.py setup || todo="$todo listener"
if command -v say >/dev/null; then
  say -o "$T/v.aiff" "Why should I hire you" && $P - "$T/v.aiff" <<'PY' && ok "The listener understands speech" || { echo "FIX   The listener does not understand the test sentence"; todo="$todo listener"; }
import sys, story
w = " ".join(x["word"] for x in story.hear(sys.argv[1]) or []).lower()
print("      It heard:", w or "nothing"); sys.exit("hire" not in w)
PY
fi

echo; echo "4. The film maker: free voice, drawing, and the space channel"
{ [ -x .film/bin/python ] && $P film.py setup >/dev/null 2>&1; } || $P film.py setup || todo="$todo film-voice"
$P film.py start || todo="$todo space-channel"

echo; echo "5. Claude answers from this folder"
A=$(cd "$T" && python3 - <<'PY'
import subprocess
try:
    r = subprocess.run(["claude", "-p", "Answer with only the word READY.", "--no-session-persistence", "--strict-mcp-config", "--tools", ""], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120); print((r.stdout or r.stderr)[-300:])
except (subprocess.TimeoutExpired, OSError) as e: print(type(e).__name__)
PY
); grep -q READY <<<"$A" && ok "Claude answers" || { echo "FIX   Claude: $A. Open Terminal, run claude, and sign in."; todo="$todo Claude"; }
$P meme.py doctor >/dev/null || todo="$todo videos(meme.py-doctor)"
(cd ../../assistant && bash check.sh >"$T/check" 2>&1) || todo="$todo assistant"; grep ^FIX "$T/check"

echo
if [ -z "$todo" ]; then echo "READY. Your part now, in Channel Studio on the Company page: connect Buffer, choose the times, open the company."
else echo "NOT READY yet:$todo. Send Claude the FIX lines."; exit 1; fi
