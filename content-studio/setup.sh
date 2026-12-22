#!/bin/bash
# Installs the video studio in this folder. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")"
fail() { echo; echo "STOP: $1"; exit 1; }
if ! command -v brew >/dev/null; then
  fail "Homebrew is missing. Install it from https://brew.sh, open a new Terminal window, then run this again."
fi
for t in ffmpeg uv; do
  command -v $t >/dev/null || { echo "Installing $t..."; brew install $t; }
done
[ -x .venv/bin/python ] || uv venv -q --python 3.12 .venv
uv pip install -q --python .venv/bin/python kokoro-onnx==0.6.1 soundfile pillow
mkdir -p models
get() { # name, checksum
  if [ ! -f "models/$1" ] || [ "$(shasum -a 256 "models/$1" | cut -d' ' -f1)" != "$2" ]; then
    echo "Downloading voice file $1..."
    curl -fL --progress-bar -o "models/$1.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$1"
    [ "$(shasum -a 256 "models/$1.part" | cut -d' ' -f1)" = "$2" ] || fail "$1 did not download correctly. Run this again."
    mv "models/$1.part" "models/$1"
  fi
}
get kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
get voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
echo; ./studio.sh doctor || true
echo; echo "Studio installed. Try: ./studio.sh render harold --short"
