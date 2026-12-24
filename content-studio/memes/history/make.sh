#!/bin/bash
# The history channel's moving test: the least brave man, his goose, and a run. Usage: make.sh PYTHON VOICE_MODELS_FOLDER
# Needs numpy, opencv-python-headless, pillow, soundfile, and ffmpeg. Writes history-test.mp4 into out/ here.
set -e
P=$1; V=$2; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$H/out/f"; cd "$H/out"; cp ../*.py ../soldier.png .; rm -f f/*.png
echo '[{"text":"I faced the enemy, without fear.","out":"brag.wav"}]' | "$P" "$H/../film/voice.py" "$V" bm_fable 1.12
echo '[{"text":"Aaah! Goose! Goose!","out":"goose.wav"}]' | "$P" "$H/../film/voice.py" "$V" bm_fable 1.35
"$P" parts.py; "$P" sound.py
for k in 0 1 2 3; do "$P" move.py all $k 4 & done; wait
ffmpeg -v error -y -framerate 30 -i f/%04d.png -i mix.wav -af loudnorm=I=-14:TP=-1.5,aresample=48000 -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart history-test.mp4
