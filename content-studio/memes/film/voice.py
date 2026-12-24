"""The free voice of the films (Kokoro, on this computer). Reads a list of lines, writes one sound file each and the time of every word.
Run by film.py: voice.py MODELS_FOLDER VOICE SPEED < lines.json ; lines: [{"text": ..., "out": "x.wav"}]"""
import json, re, sys
from pathlib import Path
import soundfile as sf
from kokoro_onnx import Kokoro
from timing import SR, level, times


if __name__ == "__main__":
    models, voice, speed = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3])
    k = Kokoro(str(models/"kokoro-v1.0.onnx"), str(models/"voices-v1.0.bin"))
    lang = "en-gb" if voice[0] == "b" else "en-us"
    for x in json.load(sys.stdin):
        y, _ = k.create(x["text"], voice=voice, speed=speed, lang=lang)
        y = level(y)
        size = [max(1.0, len(re.sub(r"[ˈˌː ]", "", k.tokenizer.phonemize(re.sub(r"[^\w'’.%-]", "", w) or "a", lang)))+.6) for w in x["text"].split()]
        sf.write(x["out"], y, SR)
        part = Path(x["out"]).with_suffix(".part"); part.write_text(json.dumps({"dur": len(y)/SR, "words": times(x["text"], y, size)}, ensure_ascii=False)); part.replace(part.with_suffix(".json"))      # complete or not there
        print("voice", x["out"], flush=True)
