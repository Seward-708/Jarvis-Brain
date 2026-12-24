"""The own voice of a channel (VoxCPM2, on this Mac, free and allowed for channels that earn money).
Run by film.py: ownvoice.py < job.json ; job: {"ref": "voice.wav", "sound": "how it sounds", "say": "the first words", "seed": 1, "lines": [{"text": ..., "out": "x.wav", "seed": 1}]}
The voice is made once from the words that describe it. Every line is then spoken like that recording, so the voice stays the same in every video."""
import json, re, sys
from pathlib import Path
import mlx.core as mx, numpy as np, soundfile as sf
from mlx_audio.tts.utils import load
from scipy.signal import resample_poly
from timing import SR, level, times

MODEL = "mlx-community/VoxCPM2-bf16"


def speak(model, text, seed, **how):
    mx.random.seed(seed)
    parts = [np.array(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text, inference_timesteps=16, cfg_value=2.0, **how)]
    return level(np.concatenate(parts), model.sample_rate), model.sample_rate


if __name__ == "__main__":
    q = json.load(sys.stdin); model, ref = load(MODEL), Path(q["ref"])
    if not ref.exists():
        y, sr = speak(model, q["say"], q["seed"], instruct=q["sound"])
        ref.parent.mkdir(parents=True, exist_ok=True); part = ref.with_name("new-"+ref.name); sf.write(part, y, sr); part.replace(ref)
        print("voice", ref, flush=True)
    for x in q["lines"]:
        y, sr = speak(model, x["text"], x["seed"], ref_audio=str(ref))
        z = resample_poly(y, 1, sr//SR) if sr != SR else y                       # the times are found in a smaller copy, the film gets the full sound
        size = [max(1.0, len(re.sub(r"[^a-z]", "", w.lower()))*.8+3.2*len(re.sub(r"\D", "", w))+1) for w in x["text"].split()]
        sf.write(x["out"], y, sr)
        part = Path(x["out"]).with_suffix(".part"); part.write_text(json.dumps({"dur": len(y)/sr, "words": times(x["text"], z, size)}, ensure_ascii=False)); part.replace(part.with_suffix(".json"))      # complete or not there
        print("voice", x["out"], flush=True)
