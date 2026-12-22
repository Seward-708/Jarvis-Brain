#!/bin/bash
# Shows which engines are ready. Changes nothing.
set -uo pipefail
H="${HERMES_HOME:-$HOME/.hermes}"; bad=0
line() { if [ "$1" = 0 ]; then echo "OK    $2"; else echo "FIX   $2"; bad=1; fi; }
# Several old environments can exist; the newest one is the one in use.
PY=$(ls -td "$H"/installs/*/environments/*/venv/bin/python 2>/dev/null | head -1)
[ -n "$PY" ]; line $? "Hermes Python"
for p in "telegram:Telegram connector" "faster_whisper:Voice to text" "piper:Local voice" "ddgs:Web search"; do
  "$PY" -W ignore -c "import ${p%%:*}" >/dev/null 2>&1; line $? "${p#*:}"
done
for t in ffmpeg rg; do command -v $t >/dev/null || ls "$H"/tools/*/bin/$t "$H"/tools/*/$t >/dev/null 2>&1; line $? "$t"; done
ls "$H"/models/*.gguf >/dev/null 2>&1; line $? "Local AI model"
[ $bad = 0 ] && echo "All engines are ready." || echo "Something is missing. See the FIX lines."
exit $bad
