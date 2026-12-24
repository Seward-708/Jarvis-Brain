#!/usr/bin/env python3
"""Makes one long film: a true story with sources, a free voice, moving 3D drawings, music and sounds. All on this computer.

  film.py setup              installs the free voice (about 350 MB) and checks the browser that draws
  film.py start              opens the channel "space" with the first film in it
  film.py check ID           is the script complete, and can every picture be drawn?
  film.py look ID [SHOT ..]  one picture sheet: three moments of every shot, before anything is rendered
  film.py setup --own        installs VoxCPM2 for own voices (about 5 GB, Mac with an Apple chip)
  film.py samples            the free voice and the own voice of a channel, to compare
  film.py make ID            voice, pictures, sound, checks, short, thumbnail and texts
  film.py part ID A B        only shots A to B, as a test film
  film.py pictures ID        loads the real photos that the script names (NASA and Wikimedia only)

A film is queue/ID.json with "kind": "film". film/WRITE.md says how it is written. Add --channel NAME for another channel.
It never approves or posts anything.
"""
import argparse, collections, copy, hashlib, http.server, json, os, re, secrets, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request
from pathlib import Path
import brands, meme

KIT, VENV, FPS, BIG, TALL = meme.HERE/"film", meme.HERE/".film", 30, (1920, 1080), (1080, 1920)
VOICE_FILES = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5", "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
VOICE_FROM = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
PHOTO_HOSTS = ("images-assets.nasa.gov", "images-api.nasa.gov", "science.nasa.gov", "www.nasa.gov", "assets.science.nasa.gov", "upload.wikimedia.org", "ntrs.nasa.gov")
CUES = ("at", "until", "cut", "lit", "mark", "aside", "bendAt", "textAt")
SHAPES = {"group": (), "box": ("size",), "ball": ("r",), "cyl": ("r", "h"), "ring": ("r", "w"), "lathe": ("profile",), "dish": ("r", "depth", "thick"), "lens": ("r", "thick"), "tube": ("pts", "r"), "spring": ("r", "h", "w", "turns")}
MATS = "steel brass silver mirror gold copper black dark white grey glass orange concrete rock wood water earth moon skin cloth paper right wrong light".split()
NEEDS = {"scene": ("parts", "camera"), "photo": ("img",), "share": ("n", "whole", "big", "small", "cut", "lit"), "stripes": ("disks",), "sizes": ("title", "items"), "graph": ("title", "x", "y", "lines"),
         "time": ("title", "from", "to", "events"), "list": ("title", "items"), "number": ("value", "text", "at"), "quote": ("text", "who"), "stage": ("place", "cast"), "map": ("view",)}
MOVES = {"pos", "by", "turn", "spin", "circle", "scale", "fade", "size", "r", "r2", "h", "w", "hole", "depth", "thick", "sag"}


TOON = ("cartoon.js", "cartoon/parts.json", "cartoon/land.json")      # the cartoon stage


# what the cartoon can draw; the same names as in cartoon.js
STAGE = {"place": "wall hills camp sea shore ice farm forest room palace city venice desert mountains blank".split(), "sky": "day rain dusk night snow mist".split(), "who": "hero man woman goose sheep".split(),
         "wear": "roman tunic viking clerk venetian builder peasant soldier emperor king chief scholar sailor modern".split(), "face": "calm proud happy scared scream shocked sad angry sneaky tired thinking".split(),
         "arm": "rest heart out up hip think shrug point carry cover salute wave".split(), "hold": "spear torch flag".split(),
         "what": "crate barrel sack scroll letter fire tent socks pants coins coin stone pebble block shield sword shovel bucket crown quill bread chest table throne sign tree ship cart house bell bone cat tulip vase wall".split(),
         "do": "walk run sneak flee jump hop shake faint stand leave enter honk peck chase".split(), "prop_do": "drop pop move fall build fade rise shake".split()}


def is_film(m):
    return isinstance(m, dict) and m.get("kind") == "film"


def shots(m):
    return [(c, s) for c in m["chapters"] for s in c["shots"]]


def flat(t):
    return re.sub(r"[^\w ]", "", str(t).lower().replace("-", " ")).split()


def cue_words(v):
    """'metal rod +0.5' is half a second after the voice begins to say 'metal rod'."""
    g = re.fullmatch(r"(.*?)\s*([+-]\d+(?:\.\d+)?)?", v.strip())
    return g[1], float(g[2] or 0)


def each_cue(x):
    """Every place in a picture that waits for a word."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k in CUES and isinstance(v, (str, int, float)) and not isinstance(v, bool): yield x, k
            else: yield from each_cue(v)
    elif isinstance(x, list):
        for v in x: yield from each_cue(v)


# --- the script ---
def check(m):
    """What is missing or impossible. An incomplete film never reaches the owner or the renderer."""
    bad = [f"no {k}" for k in ("caption", "title", "description", "logline") if not isinstance(m.get(k), str) or len(m[k].strip()) < 3]
    if "chapters" not in m: return bad                    # an idea that the owner chose; the script comes later
    if len(str(m.get("title"))) > 100: bad.append("the title is longer than 100 letters")
    ch = m.get("chapters")
    if not isinstance(ch, list) or not ch or any(not isinstance(c, dict) or not c.get("title") or not isinstance(c.get("shots"), list) or not c["shots"] for c in ch):
        return bad+["every chapter needs a title and shots"]
    src = m.get("sources")
    if not isinstance(src, list) or not src or any(not isinstance(s, dict) or not s.get("title") or not str(s.get("url", "")).startswith("https://") for s in src):
        return bad+["the film has no list of sources with links"]
    if m.get("open"): bad.append("facts still to check: "+"; ".join(map(str, m["open"]))[:300])
    if sum("slip" in s for _, s in shots(m)) > 1: bad.append("the picture may slip only once in a film, at the moment of the mistake")
    row, was = 0, ""
    for n, (_, s) in enumerate(shots(m), 1):
        try: bad += [f"shot {n}: {b}" for b in check_shot(m, s, len(src))]
        except (TypeError, KeyError, ValueError, AttributeError, IndexError) as e: bad.append(f"shot {n} is not written correctly ({type(e).__name__}: {e})")
        kind = s.get("show", {}).get("type") if isinstance(s.get("show"), dict) else ""
        row = row+1 if kind == was and kind not in ("scene", "stage") else 1; was = kind
        if row == 4: bad.append(f"shots {n-3} to {n} are all '{kind}'; change the kind of picture")
    if brand().get("cartoon"):                             # the owner: one man tells every story of this channel
        every = [s["show"] for _, s in shots(m) if isinstance(s.get("show"), dict)]; him = sum(any(c.get("who") == "hero" for c in q.get("cast") or [] if isinstance(c, dict)) or bool(q.get("walker")) for q in every)
        if {q.get("type") for q in every}-{"stage", "map"}: bad.append("this channel shows only stage and map pictures")
        if him < len(every)*.8: bad.append(f"the man of this channel is in only {him} of {len(every)} pictures; he belongs in almost every one")
    p = m.get("short")
    if p and not (isinstance(p.get("shots"), list) and len(p["shots"]) == 2 and 1 <= p["shots"][0] <= p["shots"][1] <= len(shots(m)) and p.get("title") and p.get("description")): bad.append("the short needs shots [first, last], a title and a description")
    p = m.get("thumb")
    if p and not (1 <= p.get("shot", 0) <= len(shots(m)) and p.get("words") and len(p["words"].split()) <= 5): bad.append("the thumbnail needs a shot and at most 5 words")
    return bad


def check_shot(m, s, n_src):
    say, q, bad = s.get("say"), s.get("show"), []
    if not isinstance(say, str) or len(say) < 3: return ["no spoken words"]
    if len(say.split()) > 48: bad.append("more than 48 spoken words; cut it into two pictures")
    if re.search(r"[\[\]*#<>\"“”]", say): bad.append("the spoken words may not have brackets, quote marks or signs")
    if not isinstance(s.get("src"), list): bad.append("it names no source. Write an empty list only when it claims nothing")
    for k in s.get("src") or []:
        if not isinstance(k, int) or not 1 <= k <= n_src: bad.append(f"source {k} is not in the list")
    if re.search(r"\d", say) and not s.get("src"): bad.append("it says a number but names no source")
    if not isinstance(q, dict) or q.get("type") not in NEEDS: return bad+[f"the kind of picture must be one of: {', '.join(NEEDS)}"]
    bad += [f"{q['type']} needs {k}" for k in NEEDS[q["type"]] if q.get(k) in (None, "", [])]
    if bad: return bad
    text = " ".join(flat(say))
    for x, k in each_cue([q, s.get("heads") or [], [{"at": s["slip"]}] if "slip" in s else []]):
        if isinstance(x[k], str) and f" {' '.join(flat(cue_words(x[k])[0]))} " not in f" {text} ": bad.append(f"it waits for the words '{x[k]}', but the voice never says them")
    if q["type"] == "stage": bad += check_stage(q)
    if q["type"] == "map": bad += check_map(q)
    if q["type"] == "scene":
        seen = set()
        for p in q["parts"]:
            if p.get("shape") not in SHAPES: bad.append(f"part {p.get('id')} has an unknown shape {p.get('shape')}"); continue
            bad += [f"part {p.get('id')} needs {k}" for k in SHAPES[p["shape"]] if k not in p]
            if p["shape"] != "group" and p.get("mat") not in MATS: bad.append(f"part {p.get('id')} has an unknown material {p.get('mat')}")
            if not p.get("id") or p["id"] in seen: bad.append(f"part names must be there and different: {p.get('id')}")
            if p.get("in") and p["in"] not in seen: bad.append(f"part {p['id']} is in {p['in']}, which must come before it")
            seen.add(p.get("id"))
        for v in q.get("moves") or []:
            if v.get("part") not in seen or "at" not in v or not MOVES & set(v): bad.append(f"a move needs a known part, a time and a change: {json.dumps(v)[:90]}")
        for x in (q.get("labels") or []): bad += [] if place_ok(x.get("on"), seen) and x.get("text") and "at" in x else [f"a label needs on, text and at: {json.dumps(x)[:90]}"]
        for x in (q.get("dims") or []): bad += [] if place_ok(x.get("a"), seen) and place_ok(x.get("b"), seen) and x.get("text") and "at" in x else [f"a measure needs a, b, text and at: {json.dumps(x)[:90]}"]
        for x in (q.get("rays") or []): bad += [] if isinstance(x.get("pts"), list) and len(x["pts"]) > 1 and all(len(p) == 3 for p in x["pts"]) and "at" in x and x.get("in", None) in seen | {None} else [f"a ray needs pts and at: {json.dumps(x)[:90]}"]
        if not all(len(c.get("eye", [])) == 3 and len(c.get("look", [])) == 3 for c in q["camera"]) or any("at" not in c for c in q["camera"][1:]): bad.append("the camera needs eye and look, and later places need at")
        if not (q.get("moves") or q.get("rays") or len(q["camera"]) > 1): bad.append("nothing happens in this scene: move a part, send light, or move the camera to something")
    if q["type"] == "photo":
        for k in ("img", "then"):
            if q.get(k) and q[k] not in (m.get("pictures") or {}): bad.append(f"picture {q[k]} is not in the list of pictures")
        if q.get("then") and not (q.get("wipe") or {}).get("at"): bad.append("two pictures need a wipe with a time")
        if not (q.get("moves") or q.get("marks") or q.get("then") or q.get("blur")): bad.append("a still photo is not enough: point at something, go closer, or change it")
    for k, need in (("items", ("at",)), ("events", ("at", "when", "label", "text")), ("disks", ("at", "bend", "name", "says")), ("lines", ("at", "pts", "name"))):
        for x in q.get(k) or [] if q["type"] in ("sizes", "list", "time", "stripes", "graph") else []:
            bad += [f"one of the {k} has no {z}" for z in need if z not in x]
    return bad


def check_stage(q):
    """Only what the cartoon can draw, so that no picture stays empty."""
    bad, ids = [], {}
    for k in ("place", "sky"):
        if q.get(k, STAGE[k][0]) not in STAGE[k]: bad.append(f"{k} must be one of: {', '.join(STAGE[k])}")
    for kind, keys in (("cast", ("who", "wear", "face", "arm", "hold")), ("props", ("what",))):
        for c in q.get(kind) or []:
            if not c.get("id") or c["id"] in ids: bad.append(f"names in cast and props must be there and different: {c.get('id')}")
            ids[c.get("id")] = kind
            if keys[0] not in c: bad.append(f"{c.get('id')} needs {keys[0]}")
            for k in keys:
                if c.get(k) and c[k] not in STAGE[k]: bad.append(f"{c.get('id')}: {k} must be one of: {', '.join(STAGE[k])}")
            if not -.6 <= c.get("x", .5) <= 1.6: bad.append(f"{c.get('id')} stands outside: x goes from 0 (left) to 1 (right)")
            if c.get("carry") and c["carry"] not in STAGE["what"]: bad.append(f"{c['id']} cannot carry {c['carry']}")
    for a in q.get("acts") or []:
        if a.get("who") not in ids or "at" not in a: bad.append(f"an act needs a known who and at: {json.dumps(a)[:90]}"); continue
        if not set(a) & {"do", "face", "arm", "look", "hold", "carry"}: bad.append(f"an act changes something: {json.dumps(a)[:90]}")
        do = STAGE["do" if ids[a["who"]] == "cast" else "prop_do"]
        if a.get("do") and a["do"] not in do: bad.append(f"{a['who']} cannot {a['do']}; it can: {', '.join(do)}")
        if a.get("do") == "chase" and ids[a["who"]] == "cast" and next(c for c in q["cast"] if c.get("id") == a["who"]).get("who") != "goose": bad.append(f"{a['who']} cannot chase; only the goose does")
        if a.get("do") in ("walk", "run", "sneak", "move") and "to" not in a and "y" not in a: bad.append(f"{a['who']}: {a['do']} needs to")
        for k in ("face", "arm"):
            if a.get(k) and a[k] not in STAGE[k]: bad.append(f"{a['who']}: {k} must be one of: {', '.join(STAGE[k])}")
    for x in (q.get("labels") or []): bad += [] if (x.get("on") in ids if isinstance(x.get("on"), str) else isinstance(x.get("on"), list) and len(x["on"]) == 2) and x.get("text") and "at" in x else [f"a label needs on, text and at: {json.dumps(x)[:90]}"]
    for x in (q.get("bubbles") or []):
        if x.get("who") not in ids or not x.get("text") or "at" not in x: bad.append(f"a bubble needs who, text and at: {json.dumps(x)[:90]}")
        elif len(x["text"].split()) > 7: bad.append("a bubble has at most 7 words")
    if not (q.get("acts") or len(q.get("camera") or []) > 1): bad.append("nothing happens on this stage: somebody acts, or the camera goes to something")
    return bad


def check_map(q):
    bad = [] if all(isinstance(q["view"].get(k), (int, float)) for k in ("lon", "lat", "span")) else ["the view needs lon, lat and span in degrees"]
    dot = lambda p: isinstance(p, list) and len(p) == 2 and -180 <= p[0] <= 180 and -85 <= p[1] <= 85
    for k in ("lines", "areas"):
        for x in q.get(k) or []:
            if not (isinstance(x.get("pts"), list) and len(x["pts"]) > 1 and all(map(dot, x["pts"])) and "at" in x): bad.append(f"one of the {k} needs pts as [longitude, latitude] and at: {json.dumps(x)[:90]}")
    for x in q.get("spots") or []:
        if not ({"lon", "lat", "at"} <= set(x) and dot([x["lon"], x["lat"]])): bad.append(f"a spot needs lon, lat and at: {json.dumps(x)[:90]}")
    if q.get("walker") and not all(map(dot, q["walker"].get("pts") or [None])): bad.append("the walker needs pts as [longitude, latitude]")
    import math
    if not bad:                                            # the wide and the tall video show different parts; both must show what matters
        views, v = [dict(q["view"])], dict(q["view"])
        for x in q.get("moves") or []: v = {**v, **{k: x[k] for k in ("lon", "lat", "span") if k in x}}; views.append(v)
        for x in q.get("spots") or []:
            if not any(abs(x["lon"]-v["lon"]) < v["span"]*.46 and abs(x["lat"]-v["lat"]) < v["span"]*.42*math.cos(math.radians(v["lat"])) for v in views): bad.append(f"the spot {x.get('text', '')} lies outside the view; make span larger or move the view")
    if not any(q.get(k) for k in ("lines", "areas", "spots", "moves", "walker")): bad.append("nothing happens on this map")
    return bad


def place_ok(on, seen):
    return isinstance(on, list) and len(on) == 3 or isinstance(on, dict) and on.get("part") in seen


# --- voice ---
def py():
    return meme.path(meme.config().get("film_python") or str(VENV/"bin/python"))


def models():
    return Path(meme.path(meme.config().get("film_models") or str(VENV/"models")))


def voice(i, m, say=print):
    """One sound file for each shot, made once for the same words and voice."""
    own, sp, d = brand().get("voice") == "own" and not m.get("voice_wish"), float(m.get("speed") or 1), meme.WORK/i/"voice"
    if own: return own_voice(i, m, say)
    v = m.get("voice") or brand().get("voice") or "am_michael"; v = FREE if v == "own" else v
    d.mkdir(parents=True, exist_ok=True)
    f = lambda s: d/(hashlib.sha256(f"{v}|{sp}|{s['spoken'] if s.get('spoken') else s['say']}|3".encode()).hexdigest()[:16]+".wav")
    out = [f(s) for _, s in shots(m)]
    todo = {str(o): (s.get("spoken") or s["say"]) for o, (_, s) in zip(out, shots(m)) if not o.with_suffix(".json").exists()}
    if todo:
        if not os.access(py(), os.X_OK): raise RuntimeError("the free voice is not installed. Run: python3 film.py setup")
        say(f"Recording the voice: {len(todo)} pieces.")
        r = subprocess.run([py(), str(KIT/"voice.py"), str(models()), v, str(sp)], input=json.dumps([{"text": t, "out": o} for o, t in todo.items()]), capture_output=True, text=True, timeout=1800)
        if r.returncode: raise RuntimeError("the voice failed: "+r.stderr.strip()[-300:])
    return [(o, json.loads(o.with_suffix(".json").read_text())) for o in out]


FREE, OWN, SPOKEN = "am_michael", meme.HERE/".ownvoice", meme.HERE/"work/voices"
FIRST = "Something small went wrong, and nobody noticed. The numbers looked right. The drawings looked right. So how did it happen? Let us go back to the beginning, and look closely."


def listener():
    return os.access(meme.path(meme.config().get("hear_python") or str(meme.HERE/".hear/bin/python")), os.X_OK)


def own_ready():
    """The listener belongs to it: a made voice can say a word wrong, and the listener finds the exact time of every word."""
    return os.access(OWN/"bin/python", os.X_OK) and (OWN/"ready").exists() and listener()


def own_ref(again=False):
    """The recording that defines the voice. New words for how it sounds, or "another one", make a new voice. The one before is put aside, never deleted.
    A voice the owner chose has "locked" in its note: then only the owner's own "another one" changes it, never a changed text."""
    ref = SPOKEN/f"{meme.CHANNEL}.wav"; note, sound = ref.with_suffix(".json"), brand().get("sound") or "A calm narrator with a clear, warm voice"
    old = json.loads(note.read_text()) if note.exists() else {}
    if again or old.get("sound") != sound and not (old.get("locked") and ref.exists()):
        SPOKEN.mkdir(parents=True, exist_ok=True)
        if ref.exists(): ref.replace(next(f for n in range(1, 10**6) if not (f := SPOKEN/f"{meme.CHANNEL}-before-{n}.wav").exists()))
        old = {"seed": old.get("seed", 0)+1, "sound": sound}; note.write_text(json.dumps(old))
    return ref, old


def own_job(lines, say=print):
    """Speaks lines with the own voice of this channel. The voice itself is made the first time."""
    if not own_ready(): raise RuntimeError("the own voice is not installed. Open the channel, press Edit, and install it there")
    ref, note = own_ref()
    if not ref.exists(): say("Making the own voice of this channel.")
    p = subprocess.run([str(OWN/"bin/python"), str(KIT/"ownvoice.py")], input=json.dumps({"ref": str(ref), "sound": note["sound"], "say": FIRST, "seed": note["seed"], "lines": lines}), capture_output=True, text=True, timeout=7200)
    if p.returncode: raise RuntimeError("the own voice failed: "+p.stderr.strip()[-300:])
    return ref


def match(said, words, spoken):
    """The listener knows when each word was heard. Words it did not understand keep their place between the others."""
    import difflib
    a = [("".join(flat(w)), n) for n, (w, _, _) in enumerate(words)]; b = [("".join(flat(x["word"])), x) for x in spoken]
    hit = {}
    for t, x, y, n in ((o.a, o.b, 0, o.size) for o in difflib.SequenceMatcher(None, [w for w, _ in a], [w for w, _ in b], False).get_matching_blocks()):
        for k in range(n): hit[a[t+k][1]] = b[x+k][1]
    if len(hit) < len(words)*.6: return words
    out, end = [], words[-1][2]; known = sorted(hit)
    for n, (w, s, e) in enumerate(words):
        if n in hit: out.append([w, round(hit[n]["from"], 3), round(max(hit[n]["to"], hit[n]["from"]+.05), 3)]); continue
        p, q = max((k for k in known if k < n), default=None), min((k for k in known if k > n), default=None)
        t0, t1 = hit[p]["to"] if p is not None else 0.0, hit[q]["from"] if q is not None else end
        lo, hi = -1 if p is None else p, len(words) if q is None else q; z = max(0.0, t1-t0)/(hi-lo-1)
        out.append([w, round(t0+z*(n-lo-1), 3), round(t0+z*(n-lo), 3)])
    for x, y in zip(out, out[1:]): y[1] = max(y[1], x[1]); y[2] = max(y[2], y[1])
    return out


def likeness(want, got):
    import difflib
    return difflib.SequenceMatcher(None, "".join(flat(want)), "".join(flat(got)), False).ratio()


def own_voice(i, m, say=print):
    """A made voice sometimes says a word wrong. Every line is listened to, and a wrong one is spoken again, at most three times."""
    import story
    d, (ref, _) = meme.WORK/i/"voice", own_ref(); d.mkdir(parents=True, exist_ok=True)
    if not ref.exists(): ref = own_job([], say)
    key = hashlib.sha256(ref.read_bytes()).hexdigest(); every = [s for _, s in shots(m)]; text = lambda s: s.get("spoken") or s["say"]
    out = [d/(hashlib.sha256(f"{key}|{text(s)}|1".encode()).hexdigest()[:16]+".wav") for s in every]
    todo = {o: text(s) for o, s in zip(out, every) if not o.with_suffix(".json").exists() or not o.with_suffix(".good").exists()}
    if todo: say(f"Recording the voice: {len(todo)} pieces.")
    best = {}
    for turn in range(3):
        if not todo: break
        if turn: say(f"Recording the voice again: {len(todo)} pieces were not clear.")
        tries = {o: o.with_name(f"{o.stem}-{turn}.wav") for o in todo}
        own_job([{"text": t, "out": str(tries[o]), "seed": 11+turn} for o, t in todo.items()], say)
        for o, t in list(todo.items()):
            f = tries[o]; w = story.hear(f); q = json.loads(f.with_suffix(".json").read_text()); said = " ".join(x["word"] for x in w or [])
            mark = 1.0 if w is None or re.search(r"\d", said+t) and len(said) > len(t)*.4 else likeness(t, said)
            if o not in best or mark > best[o][0]:
                best[o] = (mark, f)
                f.replace(o); f.with_suffix(".json").unlink(); q["words"] = match(t, q["words"], w) if w else q["words"]
                o.with_suffix(".json").write_text(json.dumps(q, ensure_ascii=False))
                if w is not None: o.with_suffix(".heard").write_text(said)
            else: f.unlink(); f.with_suffix(".json").unlink()
            if mark >= .93: todo.pop(o)
    for o in out: o.with_suffix(".good").touch()              # what is still unclear after three times is stopped by the listening check of the whole film
    return [(o, json.loads(o.with_suffix(".json").read_text())) for o in out]


def samples(again=False, say=print):
    """The same words in the free voice and in the own voice of this channel, to compare by ear."""
    b = brand(); SPOKEN.mkdir(parents=True, exist_ok=True); t = f"{b.get('name', 'This channel')}. {b.get('line', '')}. "+FIRST
    free = b.get("voice") if b.get("voice") != "own" else next((k["voice"] for k in brands.built() if k["id"] == meme.CHANNEL and k["voice"] != "own"), FREE); wav = SPOKEN/f"new-{meme.CHANNEL}-free.wav"
    say("Speaking with the free voice.")
    r = subprocess.run([py(), str(KIT/"voice.py"), str(models()), free, "1"], input=json.dumps([{"text": t, "out": str(wav)}]), capture_output=True, text=True, timeout=300)
    if r.returncode: raise RuntimeError("the free voice failed: "+r.stderr.strip()[-300:])
    todo = [(wav, "free")]
    if own_ready():
        if again: own_ref(True)
        say("Speaking with the own voice."); wav = SPOKEN/f"new-{meme.CHANNEL}-own.wav"; own_job([{"text": t, "out": str(wav), "seed": 11}], say); todo.append((wav, "own"))
    for f, n in todo:
        meme.ff("-i", f, "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", f.with_suffix(".m4a")); f.with_suffix(".m4a").replace(SPOKEN/f"{meme.CHANNEL}-{n}.m4a"); f.unlink(); f.with_suffix(".json").unlink(missing_ok=True)
    say("The samples are ready. Listen to them.")


def setup_own(say=print):
    """VoxCPM2 for Apple chips. About 5 GB, once."""
    import platform
    if sys.platform != "darwin" or platform.machine() != "arm64": raise RuntimeError("the own voice needs a Mac with an Apple chip")
    if shutil.disk_usage(meme.HERE).free < 15e9: raise RuntimeError("the own voice needs 15 GB of free space")
    if not os.access(OWN/"bin/python", os.X_OK): say("Installing the own voice."); subprocess.run([sys.executable, "-m", "venv", str(OWN)], check=True)
    subprocess.run([str(OWN/"bin/pip"), "install", "-q", "--disable-pip-version-check", "mlx-audio==0.6.13", "soundfile", "scipy"], check=True)
    say("Loading the voice, about 5 GB. This takes a while."); r = subprocess.run([str(OWN/"bin/python"), "-c", "from mlx_audio.tts.utils import load; load('mlx-community/VoxCPM2-bf16')"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("the own voice did not load: "+r.stderr.strip()[-300:])
    if not listener(): say("Installing the listener."); subprocess.run([sys.executable, str(meme.HERE/"story.py"), "setup"], check=True)
    (OWN/"ready").touch(); say("The own voice is installed.")


def when(v, words, total):
    if not isinstance(v, str): return float(v)
    t, plus = cue_words(v); want, have = flat(t), [(w, k) for k, x in enumerate(words) for w in flat(x[0])]
    for n in range(len(have)-len(want)+1):
        if [w for w, _ in have[n:n+len(want)]] == want: return max(0.0, words[have[n][1]][1]+plus)
    raise RuntimeError(f"the voice never says '{t}'")


def after_him(q):
    """When he runs from a goose, the goose runs after him. Nobody has to write that."""
    acts = q.get("acts") or []
    for c in q.get("cast") or []:
        mine = sorted((a for a in acts if a["who"] == c["id"]), key=lambda a: a["at"]); f = next((a for a in mine if a.get("do") == "flee"), None)
        if c["who"] == "goose" or not f: continue
        x, d = c.get("x", .5), -1 if c.get("look") == "left" else 1
        for a in mine[:mine.index(f)]:
            if a.get("look"): d = -1 if a["look"] == "left" else 1
            if a.get("do") in ("walk", "run", "sneak") and "to" in a: d, x = (1 if a["to"] > x else -1 if a["to"] < x else d), a["to"]
        for g in q["cast"]:
            hers = [a for a in acts if a["who"] == g["id"]]
            if g["who"] == "goose" and any(a.get("do") == "honk" and a["at"] <= f["at"] for a in hers) and all(a["at"] <= f["at"] for a in hers): acts.append({"who": g["id"], "at": round(f["at"]+.79, 3), "do": "chase", "to": f.get("to", -.35 if d > 0 else 1.35)})


FOR = {"moves": 1.4, "rays": 1.6, "camera": 2.5, "blur": 1.0, "wipe": .9}


def plan(i, m, say=print):
    """The exact time of everything, from the recorded words."""
    out, t = [], 0.0
    rec, every = voice(i, m, say), shots(m)
    for n, ((c, s), (wav, v)) in enumerate(zip(every, rec)):
        lead = .45 if n == 0 else .3
        words = [[w, a+lead, b+lead] for w, a, b in v["words"]]
        dur = round((lead+v["dur"]+float(s.get("pause", .45))+(.9 if n == len(every)-1 else 0))*FPS)/FPS
        q, heads = copy.deepcopy(s["show"]), copy.deepcopy(s.get("heads") or [])
        for x, k in each_cue([q, heads]): x[k] = round(when(x[k], words, dur), 3)
        for k, d in FOR.items():
            for x in ([q[k]] if isinstance(q.get(k), dict) else q.get(k) or []): x.setdefault("for", d)
        for x in heads: x.setdefault("at", .3)
        if q["type"] == "stage":
            after_him(q)
            if n == len(every)-1: dur = max([dur]+[round((a["at"]+2.4)*FPS)/FPS for a in q.get("acts") or [] if a.get("do") == "flee"])      # the last joke may end: he is gone, the goose behind him, and the spear falls
        slip = {"slip": round(when(s["slip"], words, dur), 3)} if s.get("slip") is not None else {}
        if q["type"] == "quote":
            a, w = flat(q["text"]), [(z, x[1]) for x in words for z in flat(x[0])]; q["words"] = [next((b for z, b in w[k:] if z == y), .3+k*.25) for k, y in enumerate(a)] if len(a) == len(q["text"].split()) else []
        note = s.get("note") or ("Drawing, not to scale" if q["type"] == "scene" else "Image: "+m["pictures"][q["img"]]["credit"] if q["type"] == "photo" else "")
        out.append({"n": n+1, "at": round(t, 4), "dur": dur, "say": s["say"], "words": words, "wav": str(wav), "lead": lead, "show": q, "heads": heads, "note": note, "first": n == 0, "last": n == len(every)-1,
                    "chapter": c["title"] if s is c["shots"][0] and n else "", "mood": c.get("mood", "calm"), **slip})
        t += dur
    return paint(out)


def paint(plan_):
    b = brand()
    if b.get("sign", "ring") != "ring" or b.get("colors") and b["colors"] != next((k["colors"] for k in brands.built() if k["sign"] == "ring"), None):      # the first channel uses the colours that the drawings were made in
        for x in plan_: x["colors"] = b["colors"]
    return plan_


def brand():
    """The name, colours, voice and sign of the current channel. A film channel without a kit has no opening."""
    return next((k for k in brands.kits() if k["id"] == meme.CHANNEL), {})


OPEN = {"spring": (5.0, [(.1, "wind", 1.3), (1.75, "boing", 1), (2.35, "label", 1)]), "stone": (5.0, [(.05, "creak", 1.5), (1.6, "stone", 1), (2.3, "hit", 1), (2.56, "hit", 1)]),
        "depth": (5.4, [(.05, "deep", 2.0), (2.0, "bell", 3), (2.55, "good", 1)]), "coins": (5.2, [(.1, "coins", 1.6), (1.95, "crash", 1.2), (2.6, "bad", 1)]),
        "goose": (5.6, [(.9, "feet", .9), (2.0, "honk", .6), (2.08, "spring", .4), (2.95, "bongo", .5), (3.45, "wipe", .7), (3.74, "feet", .9), (5.0, "clatter", .5)])}      # the same moments as SIGN in kit.js, the goose in cartoon.js


def dress(m, plan_):
    """Our own opening after the first chapter, when the viewer already wants the answer, and our closing with room for the next film."""
    b = brand()
    if not b.get("name") or len(m["chapters"]) < 2: return plan_
    own = lambda kind, dur, mood, **q: {"n": kind, "at": 0, "dur": dur, "say": "", "words": [], "wav": "", "lead": 0, "show": {"type": kind, "name": b["name"], **q}, "heads": [], "note": "", "chapter": "", "mood": mood, "first": False, "last": False}
    k = len(m["chapters"][0]["shots"])
    return shift(paint(plan_[:k]+[own("opening", OPEN.get(b.get("sign"), (5.4,))[0], plan_[k-1]["mood"], line=b.get("line", ""), sign=b.get("sign", "ring"))]+plan_[k:]+[own("ending", 14.0, plan_[-1]["mood"], sign=b.get("sign", "ring"), next=m["next"] if len(str(m.get("next") or "")) in range(1, 71) else "")]))


def subs(sh, most=4):
    """Big words for the short, a few at a time."""
    out, row = [], []
    for w in sh["words"]:
        row.append(w)
        if len(row) == most or re.search(r"[.,!?;:]$", w[0]): out.append(row); row = []
    if row: out.append(row)
    return [{"a": r[0][1]-.05, "b": out[k+1][0][1]-.05 if k+1 < len(out) else sh["dur"], "text": " ".join(w[0] for w in r)} for k, r in enumerate(out)]


# --- pictures ---
def browser():
    c = meme.config().get("browser")
    home = Path.home()
    tries = [c and meme.path(c), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/opt/pw-browsers/chromium",
             *sorted(map(str, home.glob("Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*"))), shutil.which("google-chrome"), shutil.which("chromium")]
    f = next((x for x in tries if x and os.path.isfile(x) and os.access(x, os.X_OK)), None)
    if not f: raise RuntimeError("no browser for drawing. Install Google Chrome, it is free")
    return f


class Studio:
    """A small server on this computer. The browser asks for work, draws the frames and sends them back; ffmpeg packs them."""
    def __init__(self, pics, jobs, sink, say):
        self.jobs, self.sink, self.say, self.open, self.bad, self.done, self.warn, self.L, self.key = collections.deque(jobs), sink, say, {}, [], 0, set(), threading.Lock(), secrets.token_urlsafe(12)
        self.all, me = len(jobs), self

        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            log_message = lambda *a: None

            def out(self, code, b=b"", kind="text/plain"):
                self.send_response(code); self.send_header("Content-Length", str(len(b))); self.send_header("Content-Type", kind); self.end_headers(); self.wfile.write(b)

            def path_(self):
                u = urllib.parse.urlsplit(self.path); p = u.path.split("/")
                return (None, {}) if p[1:2] != [me.key] else ("/".join(p[2:]), dict(urllib.parse.parse_qsl(u.query)))

            def do_GET(self):
                p, _ = self.path_()
                if p == "next":
                    with me.L: j = me.jobs.popleft() if me.jobs and not me.bad else None
                    if not j: return self.out(204)
                    with me.L: me.open[j["id"]] = [j, me.sink(j)]
                    return self.out(200, json.dumps(j).encode(), "application/json")
                f = {"": KIT/"page.html", "kit.js": KIT/"kit.js", "three.js": KIT/"three.js", "font.css": meme.HERE/"app/font.css", **{f: KIT/f for f in TOON}}.get(p) or (pics/p[4:] if p and re.fullmatch(r"pic/[\w-]+", p) else None)
                if not f or not f.exists(): return self.out(404)
                self.out(200, f.read_bytes(), {".js": "text/javascript", ".json": "application/json", ".css": "text/css", ".html": "text/html; charset=utf-8"}.get(f.suffix, "image/jpeg"))

            def do_POST(self):
                b = self.rfile.read(int(self.headers.get("Content-Length") or 0)); p, q = self.path_(); j = me.open.get(q.get("job"))
                if p == "bad":
                    me.bad.append(f"shot {j[0]['shot']['n'] if j else '?'}: {b.decode(errors='replace')}"); return self.out(200)
                if not p or not j: return self.out(404)
                try:
                    if p == "frame": j[1](int(q["f"]), b)
                    elif p == "done":
                        j[1](None, None); me.warn.update((j[0]["shot"]["n"], x) for x in json.loads(b or b"[]"))
                        with me.L: me.open.pop(q["job"]); me.done += 1
                        me.say(f"Drawing: {me.done} of {me.all} pieces.") if me.done % max(1, me.all//50) == 0 else None
                    self.out(200)
                except (OSError, RuntimeError, ValueError) as e:
                    me.bad.append(str(e)); self.out(500)

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); self.srv.daemon_threads = True

    def run(self, workers):
        if not self.jobs: return
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        homes, ps = [tempfile.mkdtemp(prefix="draw-") for _ in range(min(workers, len(self.jobs)))], []
        mac = sys.platform == "darwin"
        try:
            for k, h in enumerate(homes):
                ps.append(subprocess.Popen([browser(), "--headless=new", f"--user-data-dir={h}", "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--mute-audio", "--disable-extensions", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-component-update", "--disable-sync",
                                            "--no-proxy-server", *(["--use-angle=metal"] if mac else ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]), f"http://127.0.0.1:{self.srv.server_port}/{self.key}/?me={k}", "--remote-debugging-port=0"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))
            seen, at = -1, time.time()
            while self.done < self.all and not self.bad:
                time.sleep(.2)
                now = (self.done, sum(len(x[0].get("got", [])) for x in list(self.open.values())))
                if now != seen: seen, at = now, time.time()
                if time.time()-at > 240: raise RuntimeError("the drawing stopped moving")
                if all(p.poll() is not None for p in ps) and self.done < self.all: raise RuntimeError("the browser closed by itself")
        finally:
            for p in ps:
                try: os.killpg(p.pid, 9); p.wait(10)
                except (OSError, subprocess.TimeoutExpired): pass
            self.srv.shutdown(); self.srv.server_close()
            for h in homes: shutil.rmtree(h, ignore_errors=True)
        if self.bad: raise RuntimeError("a picture could not be drawn: "+self.bad[0][:600])


def workers():
    return int(meme.config().get("film_workers") or max(1, min(6, (os.cpu_count() or 4)//2)))


def look_of(sh):
    """Only what changes the picture. The same picture is never drawn twice."""
    keep = {k: sh[k] for k in ("dur", "show", "heads", "note", "first", "last", "chapter", "subs", "thumb", "thumbTone", "slip", "colors") if k in sh}
    return json.dumps(keep, sort_keys=True, ensure_ascii=False)


def stamp():
    return hashlib.sha256(b"".join((KIT/f).read_bytes() for f in ("kit.js", "three.js", *TOON))).hexdigest()


def pics(i):
    return meme.WORK/i/"pictures"


def stills(i, want, size=BIG, say=lambda t: None):
    """want: [(shot, second, file)]. Single pictures, for looking before rendering."""
    by = collections.defaultdict(list)
    for sh, t, f in want: by[id(sh)].append((sh, t, f))
    jobs = []
    for k, x in enumerate(by.values()):
        sh = x[0][0]; fr = {min(round(t*FPS), round(sh["dur"]*FPS)-1): f for _, t, f in x}
        jobs.append({"id": f"s{k}", "shot": sh, "frames": sorted(fr), "fps": FPS, "w": size[0], "h": size[1], "to": {str(a): str(b) for a, b in fr.items()}})
    def sink(j):
        j["got"] = []
        def put(f, b):
            if f is not None: Path(j["to"][str(f)]).write_bytes(b); j["got"].append(f)
        return put
    s = Studio(pics(i), jobs, sink, say); s.run(workers())
    return [f"shot {n}: {x}" for n, x in sorted(s.warn)]


def draw(i, plan_, size, out, say=print):
    """All frames, in pieces of 4 seconds that are kept. A changed shot costs only its own time."""
    seg, kit, jobs, files = meme.WORK/i/"pieces", stamp(), [], []
    seg.mkdir(parents=True, exist_ok=True)
    for sh in plan_:
        n, look = round(sh["dur"]*FPS), look_of(sh)
        photo = "".join(hashlib.sha256((pics(i)/sh["show"][k]).read_bytes()).hexdigest() for k in ("img", "then") if sh["show"].get(k)) if sh["show"]["type"] == "photo" else ""
        for a in range(0, n, 120):
            fr = [a, min(n, a+120)]
            f = seg/(hashlib.sha256(f"{kit}|{size}|{look}|{photo}|{fr}".encode()).hexdigest()[:20]+".mp4"); files.append(f)
            if not f.exists() and not any(j["file"] == str(f) for j in jobs): jobs.append({"id": f"j{len(jobs)}", "shot": sh, "frames": list(range(*fr)), "fps": FPS, "w": size[0], "h": size[1], "file": str(f)})
    def sink(j):
        f = Path(j["file"]); part = f.with_suffix(f".{os.getpid()}.part.mp4"); j["got"] = []
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-g", "60",
                              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-video_track_timescale", "30000", str(part)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        def put(n, b):
            if n is not None: p.stdin.write(b); j["got"].append(n); return
            p.stdin.close(); err = p.stderr.read().decode()
            if p.wait() or len(j["got"]) != len(j["frames"]): raise RuntimeError("packing the pictures failed: "+err[-300:])
            part.rename(f)
        return put
    if jobs:
        say(f"Drawing {sum(len(j['frames']) for j in jobs)} pictures.")
        try: Studio(pics(i), jobs, sink, say).run(workers())
        finally:
            for f in seg.glob(f"*.{os.getpid()}.part.mp4"): f.unlink()      # another run may be drawing too
    lst = out.with_suffix(".txt"); lst.write_text("".join(f"file '{f}'\n" for f in files))
    meme.ff("-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", out); lst.unlink()
    return files


# --- sound ---
def cues(plan_):
    """What one sees, one hears. Read from the pictures, so a sound can never be at the wrong place."""
    out = []
    for k, sh in enumerate(plan_):
        q, t, add = sh["show"], sh["at"], lambda a, kind, d=.5: out.append([round(sh["at"]+a, 3), kind, d])
        if k: add(0, "push")
        if "slip" in sh: add(sh["slip"], "slip")
        if q.get("sign") in OPEN and q["type"] == "opening": [add(*x) for x in OPEN[q["sign"]][1]]
        elif q["type"] == "opening": add(.05, "closer", 1.25); add(1.3, "clack"); add(1.36, "almost", 3.4); add(3.0, "slip")      # the same moments as in kit.js
        if q.get("sign") in OPEN and q["type"] == "ending":
            add(1.5, "good")
            if q["sign"] == "goose": add(5.2, "feet", 1.6); add(8, "honk", .35); add(8.08, "spring", .4)
        elif q["type"] == "ending": add(.1, "almost", 1.5); add(1.5, "fit", 7)
        if q["type"] == "stage":
            goose = {c["id"] for c in q["cast"] if c["who"] == "goose"}; things = {p["id"]: p for p in q.get("props") or []}
            for a in q.get("acts") or []:
                do, long = a.get("do"), a.get("for")
                if a["who"] in things: add(a["at"]+(.42 if do == "drop" else 0), {"drop": "hit", "pop": "pop", "move": "move", "fall": "clatter", "build": "stones", "rise": "ray", "shake": "clatter"}.get(do, "label"), long or {"build": 3, "move": 1.4}.get(do, .6))
                elif do == "honk": add(a["at"], "honk", .35 if a.get("small") else .6)
                elif do == "flee":
                    add(a["at"], "bongo", .5); add(a["at"]+.5, "wipe", .7); has = next((x["hold"] for x in sorted(q["acts"], key=lambda x: -x["at"]) if x["who"] == a["who"] and "hold" in x and x["at"] <= a["at"]), next((c.get("hold") for c in q["cast"] if c["id"] == a["who"]), ""))
                    down = a["at"]+min(2.4, max(.8, sh["dur"]-a["at"]-1))+.4                          # the same line as falls() in cartoon.js
                    if has in ("spear", "flag") and down < sh["dur"]-.1: add(down, "clatter", .5)
                elif do == "chase": add(a["at"], "feet", 1)
                elif do in ("walk", "run", "sneak"): add(a["at"], "bongo" if do == "run" and a["who"] not in goose else "feet", min(3, long or 1))
                elif do in ("jump", "hop"): add(a["at"]+(.08 if do == "jump" else 0), "spring", .4)      # he ducks first
                elif do == "faint": add(a["at"]+.5, "hit")
                elif do == "peck": add(a["at"]+.2, "clack2")
            for x in q.get("bubbles") or []: add(x["at"], "pop")
        if q["type"] == "map":
            for x in q.get("lines") or []: add(x["at"], "stones" if x.get("kind") == "wall" else "ray", x.get("for", 1.4))
            for x in q.get("areas") or []: add(x["at"], "wipe", .7)
            for x in q.get("spots") or []: add(x["at"], "label")
            if q.get("walker"): add(q["walker"]["at"], "feet", min(3, q["walker"].get("for", 2)))
        for x in q.get("moves") or [] if q["type"] == "scene" else []:
            add(x["at"], "rub" if "circle" in x else "break" if x.get("sound") == "break" else "move", x["for"]) if x.get("sound") != "none" and set(x) & {"pos", "by", "circle", "size", "h", "sound"} else None
        for x in q.get("rays") or []: add(x["at"], "ray", x["for"])
        for x in (q.get("labels") or [])+(q.get("marks") or [])+(q.get("dims") or [])+(q.get("events") or [])+(q.get("disks") or []): add(x["at"], "bad" if x.get("tone") == "wrong" else "label")
        if q.get("wipe"): add(q["wipe"]["at"], "wipe", q["wipe"]["for"])
        if q["type"] == "share": add(q["cut"], "count", q.get("cutFor", 1.4)); add(q["lit"], "good")
        if q["type"] == "sizes": [add(x["at"], "move", x.get("for", 1.6)) for x in q["items"]]
        if q["type"] == "graph": [add(x["at"], "ray", x.get("for", 2)) for x in q["lines"]]
        if q["type"] == "list": [add(x.get("mark", x["at"]+.6), "good" if x["ok"] else "bad") for x in q["items"] if "ok" in x]
        if q["type"] == "number": add(q["at"], "count", q.get("for", 1.5)); add(q["at"]+q.get("for", 1.5), "hit")
        if q["type"] == "stripes": [add(x["aside"], "hit") for x in q["disks"] if "aside" in x]
    return sorted(out, key=lambda x: x[0])


def sound(i, plan_, out):
    d = meme.WORK/i; dur = plan_[-1]["at"]+plan_[-1]["dur"]
    moods = [[s["at"], s["mood"]] for k, s in enumerate(plan_) if not k or s["mood"] != plan_[k-1]["mood"]]
    j, raw = d/f"_{out.stem}.json", d/f"_{out.stem}_raw.wav"
    j.write_text(json.dumps({"dur": dur, "key": brand().get("key", 0), "cartoon": bool(brand().get("cartoon")), **({"honk": str(KIT/"cartoon/honk.wav")} if (KIT/"cartoon/honk.wav").exists() else {}), "seed": int(hashlib.sha256(i.encode()).hexdigest()[:6], 16), "lines": [{"wav": s["wav"], "at": s["at"]+s["lead"]} for s in plan_ if s["wav"]], "cues": cues(plan_), "moods": moods, "hush": [[s["at"], s["at"]+s["dur"]] for s in plan_ if s["show"]["type"] == "opening"]}))
    r = subprocess.run([py(), str(KIT/"sound.py"), str(j), str(raw)], capture_output=True, text=True, timeout=1800)
    if r.returncode: raise RuntimeError("the sound failed: "+r.stderr.strip()[-300:])
    loud = lambda f: float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
    up = -14-loud(raw)
    for _ in range(3):                         # the limiter takes a little away, so measure and correct
        meme.ff("-i", raw, "-af", f"volume={up:.2f}dB,aresample=192000,alimiter=limit=0.80:level=disabled,aresample=48000", out)
        off = -14-loud(out)
        if abs(off) < .4: break
        up += off
    j.unlink(); raw.unlink()
    return json.loads(r.stdout.strip().splitlines()[-1])


# --- the whole film ---
def render(i, plan_, size, out, say=print):
    d = meme.WORK/i; pic, snd = d/f"_{out.stem}_pic.mp4", d/f"_{out.stem}.wav"
    draw(i, plan_, size, pic, say)
    say("Making the music and the sounds.")
    info = sound(i, plan_, snd)
    part = out.with_name("joining.mp4")
    meme.ff("-i", pic, "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", part)
    part.replace(out); pic.unlink(); snd.unlink()
    return info


def shift(plan_, short=False):
    t, out = 0.0, []
    for k, s in enumerate(plan_):
        s = {**copy.deepcopy(s), "at": round(t, 4), "first": k == 0, "last": k == len(plan_)-1}
        if short: s.update(subs=subs(s), chapter="")
        out.append(s); t += s["dur"]
    return out


def faults(f, plan_, size):
    """Only what a computer can measure."""
    p, bad = meme.probe(f), []
    if not p: return ["no finished video"]
    want = sum(s["dur"] for s in plan_)
    if (p["w"], p["h"]) != size: bad.append(f"wrong size {p['w']}x{p['h']}")
    if abs(p["dur"]-want) > .2: bad.append(f"it is {p['dur']:.1f} seconds long, not {want:.1f}")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-vf", "scale=640:-2,blackdetect=d=0.4:pix_th=0.04,freezedetect=n=0.0003:d=2.5", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r):
        if float(b) < want-.2 and float(a) > .1: bad.append(f"black picture at {float(a):.1f} s")
    for a in re.findall(r"freeze_start: ([\d.]+)", r):
        s = next((s for s in reversed(plan_) if s["at"] <= float(a)), plan_[0]); bad.append(f"nothing moves in shot {s['n']} from {float(a):.1f} s")
    q = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); k = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    if not q or not -15.5 < float(q[-1]) < -12.8: bad.append(f"loudness is {q[-1] if q else '?'} instead of -14")
    if k and float(k[-1]) > -1: bad.append(f"the sound clips ({k[-1]} dB)")
    return bad


def heard(i, plan_, say):
    """The free listener, when it is installed, compares every line with the script."""
    import difflib, story
    bad = []
    for s in plan_:
        f = Path(s["wav"]).with_suffix(".heard")
        if not f.exists():
            w = story.hear(s["wav"])
            if w is None: return None
            f.write_text(" ".join(x["word"] for x in w))
        a, b = "".join(flat(s["say"])), "".join(flat(f.read_text()))
        if not re.search(r"\d", f.read_text()) and difflib.SequenceMatcher(None, a, b).ratio() < .82: bad.append(f"shot {s['n']}: the script says '{s['say'][:70]}', we hear '{f.read_text()[:70]}'")
    return bad


def moments(s):
    """The three seconds of a shot that the picture checker sees. When he runs away at the end it sees him run, not only the empty place behind him."""
    t = [min(s["dur"]-.4, max(.4, s["dur"]*k)) for k in (.3, .62, .95)]; f = next((a["at"] for a in s["show"].get("acts") or [] if a.get("do") == "flee"), None)
    return t if f is None else [min(t[0], max(.4, f-.3)), min(s["dur"]-.1, f+.3), t[2] if s["dur"]-f > 3 else min(s["dur"]-.1, f+.75)]


def sheet(i, plan_, only=(), say=print):
    """Three moments of every shot, side by side, with the shot number."""
    from PIL import Image, ImageDraw
    d = meme.WORK/i/"look"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    use = [s for s in plan_ if not only or s["n"] in only]
    warn = stills(i, [(s, t, d/f"{s['n']:03d}_{k}.jpg") for s in use for k, t in enumerate(moments(s))], say=say)
    out, w, h = [], 640, 360
    for a in range(0, len(use), 5):
        im = Image.new("RGB", (w*3, (h+30)*len(use[a:a+5])), "white"); dr = ImageDraw.Draw(im)
        for r, s in enumerate(use[a:a+5]):
            dr.text((8, r*(h+30)+3), f"shot {s['n']}   {s['at']:.0f} s   {s['say'][:120]}", fill="black", font=meme.font(18))
            for k in range(3): im.paste(Image.open(d/f"{s['n']:03d}_{k}.jpg").resize((w, h), Image.LANCZOS), (k*w, r*(h+30)+30))
        f = d/f"sheet{len(out)+1}.jpg"; im.save(f, quality=88); out.append(f)
    return out, warn


def pictures(i, m, say=print):
    """The real photos. Only from places whose pictures are free to use, and only pictures."""
    from PIL import Image
    d = pics(i); d.mkdir(parents=True, exist_ok=True); bad = []
    Image.MAX_IMAGE_PIXELS = 200_000_000
    for n, p in (m.get("pictures") or {}).items():
        if not re.fullmatch(r"[\w-]{1,60}", n) or not p.get("credit"): bad.append(f"{n}: needs a simple name and a credit"); continue
        if (d/n).exists(): continue
        u = urllib.parse.urlsplit(str(p.get("url")))
        if u.scheme != "https" or u.hostname not in PHOTO_HOSTS: bad.append(f"{n}: only NASA and Wikimedia pictures are allowed"); continue
        try:
            with urllib.request.urlopen(urllib.request.Request(p["url"], headers={"User-Agent": "channel-studio"}), timeout=90) as r:
                b = r.read(80_000_001)
            if len(b) > 80_000_000: raise ValueError("it is too large")
            tmp = d/f"_{n}"; tmp.write_bytes(b); im = Image.open(tmp).convert("RGB"); im.thumbnail((4600, 4600))
            if p.get("crop"): x, y, w, h = p["crop"]; im = im.crop((int(x*im.width), int(y*im.height), int((x+w)*im.width), int((y+h)*im.height)))
            if min(im.size) < 500: raise ValueError(f"it is too small: {im.size}")
            im.save(d/n, "JPEG", quality=94); tmp.unlink(); say(f"Loaded picture {n}.")
        except (OSError, ValueError) as e:
            (d/f"_{n}").unlink(missing_ok=True); bad.append(f"{n}: {e}")
    if bad: raise RuntimeError("pictures are missing. "+"; ".join(bad)[:600])


def texts(m, plan_):
    """Title, description with the chapters and the sources, and subtitles for YouTube."""
    mmss = lambda t: f"{int(t//60)}:{int(t%60):02d}"
    marks = [(0, m["chapters"][0]["title"])]+[(s["at"], s["chapter"]) for s in plan_ if s["chapter"]]
    body = m["description"].strip()+("\n\nCHAPTERS\n"+"\n".join(f"{mmss(t)} {n}" for t, n in marks) if len(marks) > 2 else "")
    body += "\n\nSOURCES\n"+"\n".join(f"{k}. {s['title']} {s['url']}" for k, s in enumerate(m["sources"], 1))
    cr = sorted({p["credit"] for p in (m.get("pictures") or {}).values()})
    body += "\n\nDrawings, animation, music and sounds are made by this channel. The voice is made by a computer."+(f" Pictures: {'; '.join(cr)}." if cr else "")
    f = lambda t: f"{int(t//3600):02d}:{int(t//60%60):02d}:{int(t%60):02d},{int(t%1*1000):03d}"
    rows = [(s["at"]+x["a"], s["at"]+x["b"], x["text"]) for s in plan_ for x in subs(s, 9)]
    return body[:4900], "\n".join(f"{k}\n{f(max(0, a))} --> {f(b)}\n{t}\n" for k, (a, b, t) in enumerate(rows, 1))


def pack(i, dest):
    """Everything for the upload in one folder."""
    m, d = meme.load(i), meme.WORK/i
    body, srt = texts(m, json.loads((d/"plan.json").read_text()))
    shutil.copy2(d/"final.mp4", dest/f"{i}.mp4"); (dest/"subtitles.srt").write_text(srt)
    if m.get("short"): shutil.copy2(d/"short.mp4", dest/f"{i}-short.mp4")
    if m.get("thumb"): shutil.copy2(d/"thumbnail.jpg", dest/"thumbnail.jpg")
    s, line = m.get("short") or {}, "-"*40
    out = f"""UPLOAD THE FILM ON YOUTUBE
1. Open studio.youtube.com, press Create, then Upload videos. Choose {i}.mp4.
2. Paste the title and the description from below.
3. Thumbnail: choose thumbnail.jpg. YouTube asks you to verify your phone number the first time.
4. Audience: No, it is not made for kids.
5. Altered content: answer Yes if the film shows something that looks real but is not. Drawings alone do not need it.
6. Subtitles: add subtitles.srt, with timing.
7. Visibility: Private first. Watch it once on YouTube, then change it to Public or Schedule.

{line}
TITLE
{m['title']}

DESCRIPTION
{body}
"""
    if s: out += f"""
{line}
THE SHORT, ON YOUTUBE AND TIKTOK
File: {i}-short.mp4. On YouTube, choose the film as Related video.

TITLE
{s.get('title', '')}

TEXT
{s.get('description', '')}
"""
    (dest/"text-to-paste.txt").write_text(out)


def words_of(i):
    """The script without the texts of the upload: a new title does not make the film old."""
    m = meme.load(i); s = {k: v for k, v in m.items() if k not in ("title", "description")}
    if s.get("short"): s["short"] = {"shots": s["short"]["shots"]}
    return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()


def made_from(i):
    return hashlib.sha256((words_of(i)+stamp()).encode()).hexdigest()


def fresh(i, m=None):
    f = meme.WORK/i/"joined.txt"
    return (meme.WORK/i/"final.mp4").exists() and f.exists() and f.read_text() == words_of(i)


def make(i, say=print):
    """True when the finished film waits for the owner."""
    m, d = meme.load(i), meme.WORK/i
    if check(m): raise RuntimeError("; ".join(check(m))[:900])
    d.mkdir(parents=True, exist_ok=True)
    pictures(i, m, say)
    p = plan(i, m, say)
    bad = heard(i, p, say)
    if bad: raise RuntimeError("the voice says it wrong: "+"; ".join(bad)[:600])
    say(f"The film is {p[-1]['at']+p[-1]['dur']:.0f} seconds long, with {len(p)} pictures.")
    whole = dress(m, p)                      # p stays as written: the short and the thumbnail count its shots
    info = render(i, whole, BIG, d/"film.mp4", say)
    say("Checking the finished film.")
    bad = faults(d/"film.mp4", whole, BIG)
    if info["voice_over_bed"] < 6: bad.append(f"the music is too loud under the voice ({info['voice_over_bed']} dB)")
    if bad: (d/"faults.txt").write_text("\n".join(bad)); raise RuntimeError("the finished film has faults: "+"; ".join(bad)[:600])
    if m.get("short"):
        say("Making the short.")
        a, b = m["short"]["shots"]; q = shift(p[a-1:b], True)
        if sum(s["dur"] for s in q) > 175: raise RuntimeError("the short is longer than 3 minutes")
        render(i, q, TALL, d/"short.mp4", say); bad += ["short: "+x for x in faults(d/"short.mp4", q, TALL)]
    if m.get("thumb"):
        t = m["thumb"]; s = {**copy.deepcopy(p[t["shot"]-1]), "thumb": t["words"], "thumbTone": t.get("tone"), "first": True, "last": True, "heads": [], "note": "", "chapter": ""}
        s["show"]["labels"] = []; stills(i, [(s, float(t.get("at", s["dur"]*.6)), d/"thumbnail.jpg")])
    body, srt = texts(m, whole)
    (d/"description.txt").write_text(body); (d/"subtitles.srt").write_text(srt)
    (d/"plan.json").write_text(json.dumps(whole, ensure_ascii=False))
    if bad: (d/"faults.txt").write_text("\n".join(bad)); raise RuntimeError("the finished film has faults: "+"; ".join(bad)[:600])
    (d/"faults.txt").unlink(missing_ok=True); (d/"approval.json").unlink(missing_ok=True); (d/"dropped.txt").unlink(missing_ok=True)
    (d/"film.mp4").replace(d/"final.mp4")
    (d/"pick.json").write_text(json.dumps({"take": f"film, {len(p)} shots", "from": 0, "to": 0}))
    (d/"joined.txt").write_text(words_of(i))
    say("The film is ready. It waits for you.")
    return True


def ready():
    """What is missing on this computer, or an empty list."""
    bad = []
    if not os.access(py(), os.X_OK) or any(not (models()/f).exists() for f in VOICE_FILES): bad.append("the free voice is missing. Run: python3 film.py setup")
    if brand().get("voice") == "own" and not own_ready(): bad.append("the own voice is missing. Run: python3 film.py setup --own")
    try: browser()
    except RuntimeError as e: bad.append(str(e))
    return bad


SPACE = {"title": "Space Stories", "about": "Animated true stories of space and engineering: one question, the small physical cause behind it, and the people who saw it or missed it. Long films with sources.",
         "look": "Navy background, brass and steel 3D drawings, blue for what is right, red for the mistake, cream words, real NASA photos.",
         "idea": "A question a curious person would ask, with a small physical cause that can be drawn, a real turn, and primary sources.", "language": "English"}


def start(say=print):
    """The channel of the owner: space stories. The first film is waiting in it. The cat channel only pauses."""
    import channels
    d = channels.BASE/"space"
    if not d.exists(): channels.new("space", **SPACE, kind="film")
    for f in (KIT/"first").glob("*.json"):
        if not (d/"queue"/f.name).exists(): shutil.copy2(f, d/"queue"/f.name)
    p = meme.HERE/"work/paused"; p.parent.mkdir(exist_ok=True)
    if not (d/"work/started").exists(): p.touch(); (d/"work").mkdir(exist_ok=True); (d/"work/started").touch(); say("The space channel is ready. The cat channel is paused, nothing is deleted.")


def setup(say=print):
    if not os.access(VENV/"bin/python", os.X_OK):
        say("Installing the free voice."); subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    subprocess.run([str(VENV/"bin/pip"), "install", "-q", "--disable-pip-version-check", "kokoro-onnx==0.6.1", "soundfile"], check=True)
    d = VENV/"models"; d.mkdir(exist_ok=True)
    good = lambda f, h: f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == h
    old = [Path.home()/"Projects/space-stories/models", meme.HERE.parent/"models"]
    for n, h in VOICE_FILES.items():
        if good(d/n, h): continue
        have = next((o/n for o in old if good(o/n, h)), None)          # already on this computer? then nothing is loaded again
        if have: shutil.copy2(have, d/n); continue
        say(f"Loading the voice file {n}."); subprocess.run(["curl", "-fL", "--retry", "3", "-sS", "-o", str(d/(n+".part")), VOICE_FROM+n], check=True); (d/(n+".part")).rename(d/n)
        if not good(d/n, h): (d/n).unlink(); raise RuntimeError(f"{n} did not arrive correctly. Run it again")
    say("The voice is ready. Drawing with: "+browser())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("setup"); x.add_argument("--own", action="store_true", help="the own voice of a channel, about 5 GB"); s.add_parser("start"); s.add_parser("samples").add_argument("--again", action="store_true")
    for k in ("check", "make", "pictures", "look", "part"):
        x = s.add_parser(k); x.add_argument("id")
        if k == "look": x.add_argument("shots", nargs="*", type=int)
        if k == "part": x.add_argument("a", type=int); x.add_argument("b", type=int); x.add_argument("--tall", action="store_true")
    o = a.parse_args(); say = lambda t: print(t, flush=True)
    try:
        if o.cmd == "setup": (setup_own if o.own else setup)(say); sys.exit()
        if o.cmd == "samples": samples(o.again, say); sys.exit()
        if o.cmd == "start": start(say); sys.exit()
        m = meme.load(o.id)
        if not is_film(m): meme.die(f"{o.id} is not a film")
        if o.cmd == "check":
            b = check(m); print("\n".join("FIX   "+x for x in b) or f"The script is complete: {len(m['chapters'])} chapters, {len(shots(m))} shots, {sum(len(s['say'].split()) for _, s in shots(m))} words."); sys.exit(bool(b))
        if check(m): meme.die("; ".join(check(m))[:900])
        if o.cmd == "pictures": pictures(o.id, m, say)
        elif o.cmd == "look": pictures(o.id, m, say); f, w = sheet(o.id, plan(o.id, m, say), o.shots, lambda t: None); print("\n".join([*(f"FIX   {x}" for x in w), *map(str, f)]))
        elif o.cmd == "part":
            pictures(o.id, m, say); q = shift(plan(o.id, m, say)[o.a-1:o.b], o.tall); f = meme.WORK/o.id/f"part_{o.a}_{o.b}{'_tall' if o.tall else ''}.mp4"
            print(render(o.id, q, TALL if o.tall else BIG, f, say)); print("Faults:", "; ".join(faults(f, q, TALL if o.tall else BIG)) or "none"); print(f)
        else: make(o.id, say)
    except (RuntimeError, subprocess.SubprocessError) as e:
        meme.die(str(e))
