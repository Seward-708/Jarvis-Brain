"""Lets the owner choose a voice by ear: the least brave man tells the same joke in each voice, with the number on the picture.
MEME_CHANNEL=history python3 film/voicetest.py [--free]      Writes work/voicetest/voices.mp4 with voices 1 to 6. --more: 7 to 12. --toon: 13 to 18, silly cartoon voices that say TAKE in one go (N_take.wav and .json must be there). --free uses the simple voice, only to test the picture.
The voices are made up from these words. No real person is copied."""
import json, subprocess, sys, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import film, meme

VOICES = ["A nervous British man in his thirties with a slightly high, funny voice. He boasts, but he is clearly afraid. Lively, quick, cartoon comedy",
          "A lazy American man with a deep, dry, sarcastic voice. He sounds bored by war. Deadpan comedy",
          "A cheerful working class London man with a rough, raspy voice, like a market seller telling a tall story in a pub",
          "An older British gentleman, a man with a deep, booming, posh voice. A pompous general who thinks he is a hero. Grand and funny",
          "A young American man with a thin, squeaky, panicky voice that almost breaks. Fast and very funny",
          "A warm older man with a gravelly storyteller voice and dry humour, close to the microphone, playful",
          "An American man in his late twenties, natural and relaxed, talks like he tells a friend a funny story. Warm, a smile in the voice, normal pace",
          "An American man in his forties with a deep, smooth, serious documentary narrator voice. Calm and completely straight faced",
          "A British man in his forties, natural and calm, with dry wit, like the host of a good history programme. Close to the microphone",
          "An Irish man in his thirties, a natural and charming storyteller with a soft Irish accent. Lively, friendly, amused",
          "An American man in his thirties, a stand-up comedian, natural and playful, quick, conversational, with good timing",
          "An Australian man in his thirties, laid back and amused, natural Australian accent, easy conversational tone"]
FREE = ["am_puck", "am_fenrir", "am_michael", "bm_george", "bm_lewis", "bm_daniel"]*2
FIRST = "Listen. I was there. I was very brave. I stood in the first row, the whole time. All right, the second row. Fine! I was behind the barrel. But I saw everything, I promise you."
SAY = ["I faced the whole enemy army. Alone.", "Well. From behind this barrel.", "Why did Rome never conquer Scotland? Ask me. I was there."]
TAKE = "I faced the whole enemy army! Alone! Well... from behind this barrel. Wait! Is that a goose? A goose! Run!"          # one take, so the timing of the joke is acted, not cut
PLACES = [("wall", "day"), ("hills", "mist"), ("camp", "dusk"), ("wall", "snow"), ("camp", "day"), ("hills", "day")]
CAST = [{"id": "me", "who": "hero", "x": .4, "hold": "spear", "face": "proud", "arm": "heart"}, {"id": "goose", "who": "goose", "x": 1.3, "look": "left"}]
COLORS = {"back": ["#17345a", "#0c1d36", "#060d1b"], "right": "#4d8f6a", "wrong": "#d8452e", "gold": "#b8821c"}


def speak(d, free, first=1):
    out = []
    for n, words in list(enumerate(VOICES, 1))[first-1:first+5]:
        print(f"Voice {n}.", flush=True); lines = [{"text": t, "out": str(d/f"{n}_{k}.wav"), "seed": 1} for k, t in enumerate(SAY)]
        if not all(Path(x["out"]).with_suffix(".json").exists() for x in lines):
            if free: cmd, job = [film.py(), str(film.KIT/"voice.py"), str(film.models()), FREE[n-1], "1"], lines
            elif not (film.OWN/"ready").exists(): sys.exit("The good voice is not installed. Run first: python3 film.py setup --own")
            else: cmd, job = [str(film.OWN/"bin/python"), str(film.KIT/"ownvoice.py")], {"ref": str(d/f"ref{n}.wav"), "sound": words, "say": FIRST, "seed": n, "lines": lines}
            r = subprocess.run(cmd, input=json.dumps(job), capture_output=True, text=True, timeout=3600)
            if r.returncode: sys.exit("The voice failed: "+r.stderr.strip()[-600:])
        out.append([(x["out"], json.loads(Path(x["out"]).with_suffix(".json").read_text())) for x in lines])
    return out


def shots(voices, first=1):
    out = []
    for n, (three, (place, sky)) in enumerate(zip(voices, PLACES), first):
        t, words, at = .45, [], []
        for f, x in three: at.append((t, f, x["dur"])); words += [[w, a+t, b+t] for w, a, b in x["words"]]; t += x["dur"]+.4
        me = lambda s, **k: {"who": "me", "at": s, **k}; dur = round((t+.5)*film.FPS)/film.FPS
        acts = [me(at[0][0]+at[0][2]*.55, arm="out", face="happy"), me(at[1][0]-.1, face="scared", arm="rest"), me(at[1][0]+.5, arm="point"), me(at[2][0]-.1, face="proud", arm="heart"), {"who": "goose", "at": at[2][0]-.7, "do": "walk", "to": .9, "for": 1.2}, me(t-.1, face="scared", arm="rest")]
        out.append(shot(n, dur, out, at, words, acts, place, sky))
    return out


def takes(d):
    """The cartoon voices: he boasts, sees the goose and runs. Every move hangs on a word."""
    out = []
    for n, (place, sky) in enumerate(PLACES, 13):
        f = d/f"{n}_take.wav"; x = json.loads(f.with_suffix(".json").read_text()); t = .3; w = [[a, b+t, c+t] for a, b, c in x["words"]]; w = [[a, b, c] for a, b, c in w]
        on = lambda word, k=0: [b for a, b, _ in w if a.strip(".,!?").lower() == word][k]; me = lambda s, **k: {"who": "me", "at": round(s, 3), **k}; end = on("run")
        acts = [me(on("alone"), arm="out", face="happy"), me(on("well"), face="scared", arm="rest"), me(on("behind"), arm="point"), {"who": "goose", "at": max(.1, on("wait")-.9), "do": "walk", "to": .93, "for": 1.0},
                me(on("wait"), face="calm", arm="rest"), me(on("goose"), face="scared"), me(on("goose", 1), face="scream", arm="up"), me(end+.1, do="flee"), {"who": "goose", "at": end+.75, "do": "honk"}]
        dur = round((max(t+x["dur"], end+2.0)+.2)*film.FPS)/film.FPS; out.append(shot(n, dur, out, [(t, str(f), x["dur"])], w, sorted(acts, key=lambda a: a["at"]), place, sky))
    return out


def shot(n, dur, out, at, words, acts, place, sky):
    return ({"n": n, "dur": dur, "at": sum(s["dur"] for s in out), "sounds": at, "words": words, "heads": [{"text": f"Voice {n}", "at": .05}], "note": "", "chapter": "", "first": False, "last": False, "colors": COLORS,
             "show": {"type": "stage", "place": place, "sky": sky, "cast": CAST, "props": [{"id": "b", "what": "barrel", "x": .64, "size": 1.4}], "acts": acts}})


if __name__ == "__main__":
    free, first = "--free" in sys.argv, 7 if "--more" in sys.argv else 1
    if meme.CHANNEL != "history": sys.exit("Run it with MEME_CHANNEL=history.")
    d = meme.WORK/"voicetest"/("free" if free else "own"); d.mkdir(parents=True, exist_ok=True); s = takes(d) if "--toon" in sys.argv else shots(speak(d, free, first), first); print("Drawing him.", flush=True)
    film.draw("voicetest", s, film.TALL, d/"pictures.mp4", lambda t: None)
    total, out = sum(x["dur"] for x in s), d.parent/"voices.mp4"; track = bytearray(round(total*48000)*2)
    for x in s:
        for t, f, _ in x["sounds"]:                # every voice is made equally loud, so that only the voice decides
            b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout; a = round((x["at"]+t)*48000)*2; b = b[:len(track)-a]; track[a:a+len(b)] = b
    with wave.open(str(d/"sound.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(bytes(track))
    if max(abs(v) for v in memoryview(bytes(track)).cast("h")[::7]) < 3000: sys.exit("The video would be silent. Nothing was written.")
    meme.ff("-i", d/"pictures.mp4", "-i", d/"sound.wav", "-map", "0:v", "-map", "1:a", "-vf", "scale=720:-2", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out)
    print(f"Ready: {out}")
