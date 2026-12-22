#!/bin/bash
# Installs only the engines this assistant uses, from Hermes's own locked list. All free, no keys. Safe to run again.
set -euo pipefail
command -v hermes >/dev/null || { echo "STOP: Hermes is not installed."; exit 1; }
free=$(df -Pk "$HOME" | awk 'NR==2{print int($4/1048576)}')
[ "$free" -ge 10 ] || { echo "STOP: only ${free} GB free. At least 10 GB is needed."; exit 1; }
echo "Installing: Telegram, voice-to-text (Whisper), local voice (Piper), web search (DuckDuckGo)..."
hermes pm install --extra telegram --extra stt-whisper --extra piper --extra ddgs
set_() { hermes config set "$1" "$2" >/dev/null; }
set_ stt.provider local
set_ stt.local.model small          # about 500 MB, downloaded with the first voice message
set_ tts.provider piper             # the default would send text to Microsoft
set_ web.search_backend ddgs        # no account or key
hermes gateway status 2>/dev/null | grep -qi running && echo "Hermes is running. Restart it later with: hermes gateway restart"
bash "$(cd "$(dirname "$0")" && pwd)/check-engines.sh"
