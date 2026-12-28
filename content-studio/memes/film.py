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
import argparse, collections, contextlib, copy, hashlib, http.client, http.server, itertools, json, math, os, re, secrets, shutil, signal, struct, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request
from pathlib import Path
import brands, meme

KIT, VENV, FPS, BIG, TALL = meme.HERE/"film", meme.HERE/".film", 30, (1920, 1080), (1080, 1920)
VOICE_FILES = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5", "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
VOICE_FROM = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
PHOTO_HOSTS = ("images-assets.nasa.gov", "images-api.nasa.gov", "science.nasa.gov", "www.nasa.gov", "assets.science.nasa.gov", "upload.wikimedia.org", "ntrs.nasa.gov")
ROOM = 10e9                            # so much of the disk stays free, or nothing is drawn
BUSY = (429, 500, 502, 503, 504)      # a site says: not now
CUES = ("at", "until", "cut", "lit", "mark", "aside", "bendAt", "textAt")
SHAPES = {"group": (), "box": ("size",), "ball": ("r",), "cyl": ("r", "h"), "ring": ("r", "w"), "lathe": ("profile",), "dish": ("r", "depth", "thick"), "lens": ("r", "thick"), "tube": ("pts", "r"), "spring": ("r", "h", "w", "turns"), "strip": ("size",), "bag": ("size",), "screw": ("r", "h"), "person": (), "hand": (), "raven": (), "icepipe": ()}
_LOOKS = {"wear": ("shirt", "suit", "coat", "worker", "crew", "astronaut"), "skin": ("light", "tan", "brown", "dark")}
FOLK = {"person": {**_LOOKS, "pose": ("stand", "sit", "kneel", "float"), "hair": ("short", "bob", "bald"), "tone": ("dark", "brown", "grey", "blond", "red"), "hat": ("none",), "hold": ("pick",), "face": ("calm", "happy", "proud", "worried", "scared", "shocked", "angry")},      # the same names as in people.js
        "hand": {**_LOOKS, "pose": ("flat", "grip", "point", "push"), "side": ("left", "right")}}
SIDES = ("left", "right", "bottom", "top", "back", "front")      # a box can be open at any of them
AIMS = {"left", "right", "look"}      # places for the hands and the eyes of a person
DEEDS = {"peck": "on hit hard n every", "back": "", "look": "for", "swallow": "on hit", "land": "", "walk": "n for", "step": "n for", "hop": "n", "sweep": "side", "shake": "", "fit": "on hit for", "bite": "on"}      # what a raven can do, and what one can say with it. The same names as in animals.js
SHOWS = {"raven": "head wings beak eye back ruff crouch tail fan flap spot".split(), "icepipe": "grow cone bite".split()}      # what else can change on them at a word
HOLES = 14      # so many marks the ice can show at once (ice.js)
MATS = "steel brass silver mirror gold copper black dark white grey glass orange concrete rock wood water earth moon skin cloth linen paper plastic grass sand snow foil solar right wrong light".split()
NEEDS = {"scene": ("parts", "camera"), "photo": ("img",), "share": ("n", "whole", "big", "small", "cut", "lit"), "stripes": ("disks",), "sizes": ("title", "items"), "graph": ("title", "x", "y", "lines"),
         "time": ("title", "from", "to", "events"), "list": ("title", "items"), "number": ("value", "text", "at"), "quote": ("text", "who"), "stage": ("place", "cast"), "map": ("view",)}
SKIES, LOOKS, GROUNDS, FAR = ("day", "dusk", "night", "space"), ("strong", "bright", "macro"), ("concrete", "grass", "sand", "snow", "rock", "water", "dark"), ("none", "hills", "mountains")      # the same names as in light.js
MOVES = {"face", "pos", "by", "turn", "spin", "circle", "scale", "fade", "size", "r", "r2", "h", "w", "hole", "depth", "thick", "sag", "twist", "rise", "suck", "crumple", "swing", *AIMS, "do", *SHOWS["raven"], *SHOWS["icepipe"]}
BENDS = {"twist", "rise"}      # only a strip can do that


TOON = ("cartoon.js", "world.js", "lands.js", *(f"lands/{x}.js" for x in ("tools", "wall", "cricket", "paris", "field")), "cartoon/parts.json", "cartoon/land.json")      # the cartoon stage
WILD = ("animals.js", "raven.js", "ice.js")      # only a scene with a raven, an icy pipe or a pick loads them


# what the cartoon can draw; the same names as in cartoon.js
STAGE = {"place": "wall hills camp sea shore ice farm forest room palace city venice desert mountains blank".split(), "sky": "day rain dusk night snow mist".split(), "who": "hero man woman goose sheep".split(),
         "wear": "roman tunic viking clerk venetian builder peasant soldier emperor king chief scholar sailor modern".split(), "face": "calm proud happy scared scream shocked sad angry sneaky tired thinking".split(),
         "arm": "rest heart out up hip think shrug point carry cover salute wave".split(), "hold": "spear torch flag".split(),
         "what": "crate barrel sack scroll letter fire tent socks pants coins coin stone pebble block grave shield sword shovel bucket crown quill bread chest table throne sign tree ship cart house bell bone cat tulip vase wall".split(),
         "do": "walk run sneak flee jump hop shake faint stand leave enter honk peck chase".split(), "prop_do": "drop pop move fall build fade rise shake".split()}
for k, v in {"place": "field", "who": "emu", "wear": "digger farmer", "arm": "aim", "hold": "rifle fork", "do": "ride",               # Australia in 1932, and other stories from 1900 to 1945
             "what": "wheat bush post fence gun truck train newspaper suitcase medal feather pond puff bang"}.items(): STAGE[k] += v.split()
for k, v in {"what": "walnut ball nuts apple opensack wagon gate pistol", "hold": "sword pistol", "do": "dive", "prop_do": "roll"}.items(): STAGE[k] += v.split()      # a farmer's cart at the gate of an old city
for k, v in {"place": "page cricket paris", "wear": "bare blind north morion pensioner peg nopeg onearm waiter shaved bald thief robber", "what": "helmet planks woodleg stache tray cafe wicket bat splash frame", "hold": "bat", "do": "peek", "prop_do": "fly turn gone"}.items(): STAGE[k] += v.split()      # who looks in from a side of the picture, and an empty page on which a place unfolds
ONE = {"sky": SKIES, "look": LOOKS, "ground": GROUNDS, "far": FAR}      # a scene has one of these words
PEEKS = ("left", "top", "right", "bottom")      # from where somebody can look in
STAGE_LOOKS = ("bright", "painted", "paper")      # stronger pictures of the same stage. Without a look every film stays as it was


class Broken(RuntimeError):
    """One shot can not be planned or drawn, because a value in it is wrong. The Animator gets this shot back, the film goes on."""
    def __init__(self, what, shot=None): self.shot = shot; super().__init__(what)


WRONG = (TypeError, KeyError, ValueError, AttributeError, IndexError, ZeroDivisionError, OverflowError)      # what Python says when a value is of the wrong kind


# The kind of every value that the drawing reads. n number, N more than 0, 1 to 2000 whole ones: i, c a CUE, s a word, t words or a number, 2 and 3 lists of so many numbers, h a hole, p a place, d a place or "down", o one or some words,
# P2 and P3 a list of such points, T the points of a tube, l a list of numbers; [x] a list of these things, {x} one of them.
KINDS = {k: dict(x.split(":") for x in v.split()) for k, v in {
    "shot": "heads:[head] note:t pause:n slip:c mend:c stay:b wait:n hold:[hush]", "hush": "before:s for:N", "head": "text:t at:c until:c tone:s loud:t stamp:b x:n y:n", "spark": "on:p at:c for:N r:N", "lamp": "at:c for:N to:n",
    "scene": "parts:[part] moves:[move] camera:[eye] rays:[ray] labels:[label] dims:[dim] sparks:[spark] lamps:[lamp] floor:n light:3 drift:n sky:s look:s ground:s far:s clouds:n focus:n dust:n wall:n grain:n photo:{photo}",
    "part": "id:s shape:s mat:s in:s with:s pos:3 turn:3 size:3 scale:n fade:n r:n r2:n h:n w:n hole:h depth:n thick:n sag:n round:n twist:n rise:n suck:n crumple:n turns:n wall:n waves:n ripples:n span:2 off:2 band:2 sweep:2 paint:s pitch:N head:s profile:P2 pts:T copies:{copies} through:s open:o wear:s skin:s pose:s hair:s tone:s hat:s hold:s spot:k side:s right:p left:p look:p",
    "raven": "id:s shape:s on:s in:s pos:3 turn:3 size:N scale:n fade:n look:p still:b head:3 wings:w beak:k eye:k back:k ruff:k crouch:k tail:n fan:k flap:n spot:k", "icepipe": "id:s shape:s in:s pos:3 turn:3 length:N thick:N scale:n fade:n seed:i grow:k cone:k bite:k coneAt:n marks:[mark]", "mark": "x:n a:n at:c hard:b",
    "copies": "n:i step:3 around:n start:n", "eye": "eye:3 look:3 lens:N at:c for:n",
    "move": "part:s at:c for:n pos:3 by:3 turn:3 spin:3 size:3 scale:n fade:n r:n r2:n h:n w:n hole:h depth:n thick:n sag:n round:n twist:n rise:n suck:n crumple:n circle:{circle} swing:{swing} right:d left:d look:p sound:s do:s on:s hit:2 hard:b n:i every:N side:s head:3 wings:w beak:k eye:k back:k ruff:k crouch:k tail:n fan:k flap:n spot:k grow:k cone:k bite:k",
    "circle": "r:N turns:n lift:n", "swing": "twist:n rise:n turn:3 by:3 every:N", "ray": "pts:P3 at:c until:c for:n r:N tone:s in:s", "label": "text:t at:c until:c dx:n dy:n tone:s", "dim": "text:t at:c until:c dy:n side:s tone:s",
    "photo": "img:s then:s at:c until:c view:{seen} moves:[seen] marks:[ring] wipe:{wipe} blur:{blur}", "seen": "at:c for:n x:n y:n w:N turn:n", "ring": "at:c until:c x:n y:n r:N text:t dx:n dy:n tone:s", "wipe": "at:c for:N", "blur": "at:c for:N px:n",
    "share": "n:i whole:t big:t small:t cut:c lit:c cutFor:N skin:s", "sizes": "title:t items:[size]", "size": "name:t value:n label:t at:c for:N tone:s", "graph": "title:t x:{axis} y:{axis} lines:[curve]", "axis": "name:t range:2 ticks:l", "curve": "name:t pts:P2 at:c for:N dy:n tone:s",
    "time": "title:t from:n to:n events:[event]", "event": "when:n label:t text:t at:c until:c tone:s", "list": "title:t items:[item]", "item": "text:t at:c mark:c tone:s", "number": "value:n from:n decimals:n unit:t before:t text:t at:c for:N textAt:c tone:s", "quote": "text:s who:t", "stripes": "disks:[disk]", "disk": "name:t says:t bend:n bendAt:c at:c aside:c tone:s",
    "stage": "place:s sky:s look:s fold:{fold} cast:[one] props:[prop] acts:[act] bubbles:[bubble] labels:[label] camera:[seen]", "one": "id:s who:s x:n y:n n:i spread:n size:N wear:s face:s arm:s hold:s carry:s look:s color:s hair:s on:s", "prop": "id:s what:s x:n y:n size:N n:i rows:i turn:n text:t look:s on:s driver:s spread:n from:c until:c",
    "act": "who:s at:c do:s to:n y:n size:N for:n face:s arm:s look:s hold:s carry:s over:n wear:s from:s along:n show:n up:n spin:n tilt:n", "fold": "at:c until:c", "bubble": "who:s text:t at:c until:c",
    "map": "view:{globe} moves:[globe] lines:[way] areas:[way] spots:[spot] walker:{walker}", "globe": "at:c for:N lon:n lat:n span:N", "way": "pts:P2 at:c until:c for:N tone:s kind:s", "spot": "lon:n lat:n text:t at:c until:c dx:n dy:n tone:s", "walker": "pts:P2 at:c for:N size:N wear:s face:s show:n"}.items()}
MUST = {"hush": "before for", "size": "name value label", "item": "text", "globe_": "lon lat span", "axis": "name range", "walker": "pts at", "mark": "x"}      # without these the picture says nothing


def is_film(m):
    return isinstance(m, dict) and m.get("kind") == "film"


def shots(m):
    return [(c, s) for c in m["chapters"] for s in c["shots"]]


keep = meme.keep                       # a small file, whole or not at all: when the Mac goes off in this moment the old one is still there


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
            if (k in CUES or k == "from" and "what" in x) and isinstance(v, (str, int, float)) and not isinstance(v, bool): yield x, k
            else: yield from each_cue(v)
    elif isinstance(x, list):
        for v in x: yield from each_cue(v)


def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def bare(x):
    """Without what is left empty: null means the same as not written."""
    return {k: bare(v) for k, v in x.items() if v is not None} if isinstance(x, dict) else [bare(v) for v in x] if isinstance(x, list) else x


def kinds(x, what, name=""):
    """Every value of the wrong kind: words where a number must stand, a number where a list must stand, and the other way round."""
    row = lambda v, n: isinstance(v, list) and len(v) == n and all(map(number, v)); many = lambda v, n: isinstance(v, list) and len(v) > 1 and all(row(p, n) for p in v)
    place = lambda v: row(v, 3) or isinstance(v, dict) and isinstance(v.get("part"), str) and ("off" not in v or row(v["off"], 3))
    TEST = {"n": (number, "a number"), "N": (lambda v: number(v) and v > 0, "a number above 0"), "i": (lambda v: number(v) and v == int(v) and 1 <= v <= 2000, "a whole number from 1 to 2000"), "c": (lambda v: isinstance(v, str) and bool(v.strip()) or number(v), "a CUE: spoken words or seconds"),
            "s": (lambda v: isinstance(v, str), "a word"), "t": (lambda v: isinstance(v, str) or number(v), "words"), "2": (lambda v: row(v, 2), "a list of 2 numbers"), "3": (lambda v: row(v, 3), "a list of 3 numbers"), "h": (lambda v: number(v) or row(v, 2), "a radius or [width, height]"),
            "k": (lambda v: number(v) and 0 <= v <= 1, "a number from 0 to 1"), "b": (lambda v: isinstance(v, bool), "true or false"), "w": (lambda v: all(number(z) and 0 <= z <= 1 for z in (v if isinstance(v, list) and len(v) == 2 else [v])), "a number from 0 (closed) to 1 (open), or [left, right]"),
            "p": (place, "[x, y, z] or {\"part\": id, \"off\": [x, y, z]}"), "d": (lambda v: v == "down" or place(v), "[x, y, z], {\"part\": id} or \"down\""), "o": (lambda v: isinstance(v, str) or isinstance(v, list) and all(isinstance(z, str) for z in v), "a list of words"), "l": (lambda v: isinstance(v, list) and all(map(number, v)), "a list of numbers"),
            "P2": (lambda v: many(v, 2), "a list of points, each one 2 numbers"), "P3": (lambda v: many(v, 3), "a list of points, each one 3 numbers"), "T": (lambda v: isinstance(v, list) and len(v) > 1 and all(row(p, 3) or isinstance(p, dict) for p in v), "a list of points, each one [x, y, z] or a point on a part")}
    if not isinstance(x, dict): return [f"{name or what} must be an object {{...}}"]
    if what == "part" and x.get("shape") in ("raven", "icepipe"): what = x["shape"]
    who, bad = name or what, [f"{name or what} needs {k}" for k in MUST.get(what, "").split() if k not in x]
    for k, how in KINDS[what].items():
        if k not in x or (what, k) == ("part", "look") and x.get("shape") not in FOLK: continue
        v = x[k]
        if how[0] == "[":
            if not isinstance(v, list): bad.append(f"{k} of {who} must be a list [...]"); continue
            for n, z in enumerate(v): bad += kinds(z, how[1:-1], str(z.get("id") or f"{how[1:-1]} {n+1}") if isinstance(z, dict) else f"{how[1:-1]} {n+1}")
        elif how[0] == "{": bad += kinds(v, how[1:-1], f"{k} of {who}")
        elif not TEST[how][0](v) and not (how == "s" and v == "" ): bad.append(f"{k} of {who} must be {TEST[how][1]}, not {json.dumps(v, ensure_ascii=False)[:60]}"+("" if (what, k) != ("part", "size") else ": it needs size [length, thickness, width]" if x.get("shape") == "strip" else ": it needs size [x, y, z]"))
    return bad


# --- the words on the pictures and the facts ---
ONES = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}; TENS = {w: n*10 for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}; SCALE = {"hundred": 100, "thousand": 1000, "million": 10**6, "billion": 10**9}
NTH = {**{w: n for n, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth".split(), 1)}, **{w[:-1]+"ieth": n for w, n in TENS.items()}, **{w+"th": n for w, n in SCALE.items()}}
PARTS = {"half": (.5, 2, 50), "quarter": (.25, 4, 25), "third": (3, 33), "once": (1,), "twice": (2,), "double": (2,), "dozen": (12,), "both": (2,), "pair": (2,), "oh": (0,), "a": (1,), "percent": ()}
TITLES = {"prof", "professor", "dr", "doctor", "mr", "mrs", "ms", "sir", "lord", "lady", "king", "queen", "emperor", "general", "captain", "colonel", "major", "admiral", "president", "engineer", "bishop", "pope", "saint"}
SMALL = set("a an and as at by for from in into is it its no not of off on or our the to too was with".split()); KNOWN = {"nasa", "ok", "usa", "uk", "us", "eu", "tv", "3d"}
DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers(text):
    """Every number in a text, written in digits or in words, also the way years are spoken: nineteen thirty three."""
    out, row, text = set(), [], str(text).lower().replace("-", " ")
    for g in re.finditer(DIGITS.pattern+r"(?:\s*(hundred|thousand|million|billion))?", text): v = float(re.match(DIGITS, g[0])[0].replace(",", "")); out |= {v, v*SCALE.get(g[1], 1)}
    def value(w):
        total = part = 0
        for x in w:
            if x in SCALE: part = max(1, part)*SCALE[x]; total, part = (total+part, 0) if SCALE[x] > 100 else (total, part)
            else: part += ONES.get(x, TENS.get(x, NTH.get(x, 0)))
        return total+part
    def close():
        w = [x for x in row if x != "and"]; row.clear(); w = w[:40]
        for a in range(len(w)):
            for b in range(a+1, min(len(w), a+9)+1):
                q = w[a:b]
                if "point" in q:                               # one point three, two point two million
                    k = q.index("point"); big = SCALE.get(q[-1], 1); tail = "".join(str(value([x])) for x in q[k+1:len(q)-(big > 1)] if x != "point")
                    if tail: out.add(float(f"{value(q[:k])}.{tail}")*big)
                    continue
                out.add(float(value(q)))
                for k in range(1, len(q)):                     # nineteen | thirty three, nineteen | oh five
                    l, r = value(q[:k]), value(q[k:])
                    if 10 <= l < 100 and r < 100: out.add(float(l*100+r))
    for x in re.findall(r"[a-z]+|[.,;:!?]", text):
        if x in ONES or x in TENS or x in SCALE or x in NTH or row and x in ("and", "point", "oh", "o"): row.append("zero" if x in ("oh", "o") else x)
        else: close()
        if x in PARTS: out |= set(map(float, PARTS[x]))
    close(); return out


def unsaid(m, facts):
    """Names, numbers and years in titles, labels, measures and notes that stand neither in the script nor in the facts. Nobody may invent them on a picture."""
    text = json.dumps([{k: m.get(k) for k in ("caption", "title", "description", "logline", "sources")}, [c.get("title") for c in m["chapters"]], [[s.get("say"), s.get("spoken")] for _, s in shots(m)], [l for c in m["chapters"] for l in c.get("lines") or []], facts], ensure_ascii=False)
    root = lambda w: re.sub(r"['’]?s$", "", w.lower().strip(".'’-")); every = re.findall(r"[^\W\d_][\w'’-]*", text); have = {root(z) for w in every for z in (w, *w.split("-"))}; names = {root(w) for w in every if w[0].isupper()}; count, bad = numbers(text), []
    for n, (_, s) in enumerate(shots(m), 1):
        seen = set()
        for x in [s, stand(copy.deepcopy(s))]:
            q = x["show"]; seen |= {str(z["text"]) for z in [*(x.get("heads") or []), *(q.get("labels") or []), *(q.get("dims") or []), *(q.get("marks") or []), *((q.get("photo") or {}).get("marks") or [])] if z.get("text")} | {str(x["note"]) for _ in [0] if x.get("note")}
        for t in sorted(seen):
            for g in re.finditer(DIGITS.pattern+r"(?:\s*(hundred|thousand|million|billion))?", t, re.I):
                v = float(re.match(DIGITS, g[0])[0].replace(",", "")); scaled = v*SCALE.get((g[1] or "").lower(), 1)
                if v <= 10 and (re.search(r"\b(step|try|part|no|number|test|day|chapter|phase|stage)\W*$", t[:g.start()], re.I) or t.strip(" .:)#") == g[0]): continue      # it only counts the pictures
                if scaled not in count: bad.append(f"shot {n}: the words \"{t}\" say {g[0]}, but this number stands neither in the script nor in the facts. Write only what they say, or take it away")
            for part in re.split(r"[.!?:]\s+(?=[A-Z0-9])(?<!Dr\.\s)(?<!Mr\.\s)(?<!Prof\.\s)", t):
                w = re.findall(r"[^\W\d_][\w'’.-]*", part); big = [k for k, x in enumerate(w) if x[0].isupper()]; low = [x for k, x in enumerate(w) if k not in big and x.lower() not in SMALL]
                if not big or len(w) > 1 and all(x.isupper() for x in w): continue
                good = lambda x: root(x) in have or root(x) in KNOWN or all(root(z) in have for z in x.split("-")) or len(x.strip(".'’")) < 2 or root(x) in TITLES
                after = {k for k in big if k and root(w[k-1]) in TITLES}; lost = [k for k in big if not good(w[k])]
                whole = not low and len(big) > 1                 # Every Word Large: a full name, or only a way of writing
                if whole: lost = [k for k in lost if k in after or len(lost) == len(big) or any(root(w[j]) in names and k-1 <= j <= k+1 for j in big if j != k)]
                else: lost = [k for k in lost if k or k in after]                         # the first word of a line is always written large
                if lost: bad.append(f"shot {n}: the words \"{t}\" name {w[lost[0]].strip('.')}, but this name stands neither in the script nor in the facts. Take it away, and write what is no name with a small first letter")
    return bad


# --- the script ---
def check(m, facts=None):
    """What is missing or impossible. An incomplete film never reaches the owner or the renderer. With the facts of the Researcher the words on the pictures are compared with them too."""
    try: return check_(m, facts)
    except WRONG as e: return [f"the script is not written correctly ({type(e).__name__}: {e})"]


def check_(m, facts):
    bad = [f"no {k}" for k in ("caption", "title", "description", "logline") if not isinstance(m.get(k), str) or len(m[k].strip()) < 3]
    if m.get("look") and m["look"] not in [*LOOKS, *STAGE_LOOKS]: bad.append(f"look must be one of: {', '.join(dict.fromkeys([*LOOKS, *STAGE_LOOKS]))}")
    if "chapters" not in m: return bad                    # an idea that the owner chose; the script comes later
    if len(str(m.get("title"))) > 100: bad.append("the title is longer than 100 letters")
    ch = m.get("chapters")
    if not isinstance(ch, list) or not ch or any(not isinstance(c, dict) or not c.get("title") or not isinstance(c.get("shots"), list) or not c["shots"] for c in ch):
        return bad+["every chapter needs a title and shots"]
    odd = [n for n, (_, s) in enumerate(shots(m), 1) if not isinstance(s, dict)]
    if odd: return bad+[f"shot {n} is not written correctly: it must be an object with say, src and show" for n in odd]
    src = m.get("sources")
    if not isinstance(src, list) or not src or any(not isinstance(s, dict) or not s.get("title") or not str(s.get("url", "")).startswith("https://") for s in src):
        return bad+["the film has no list of sources with links"]
    if m.get("open"): bad.append("facts still to check: "+"; ".join(map(str, m["open"]))[:300])
    if m.get("look") is not None and m["look"] not in [*LOOKS, *STAGE_LOOKS]: bad.append(f"look must be one of: {', '.join(dict.fromkeys([*LOOKS, *STAGE_LOOKS]))}")
    if m.get("look"):                                      # one film, one look. Only the look inside a thing may stand beside it, for a special moment
        own = [(n, s["show"]) for n, (_, s) in enumerate(shots(m), 1) if isinstance(s.get("show"), dict) and s["show"].get("look")]; near = [n for n, q in own if q["look"] == "macro" and q.get("type") == "scene"]
        bad += [f"shot {n}: this film has the look {m['look']}. Take \"look\": \"{q['look']}\" away"+("; only \"macro\" may stand beside it" if m["look"] in LOOKS and q.get("type") == "scene" else "") for n, q in own if q["look"] != m["look"] and n not in near]
        if m["look"] != "macro" and len(near) > 2: bad += [f"shot {n}: macro is only for one or two special moments of a film, and shots {near[0]} and {near[1]} have it already. Take \"look\" away here" for n in near[2:]]
    if sum("slip" in s for _, s in shots(m)) > 1: bad.append("the picture may slip only once in a film, at the moment of the mistake")
    broke = next((n for n, (_, s) in enumerate(shots(m), 1) if "slip" in s), 0); mends = [n for n, (_, s) in enumerate(shots(m), 1) if "mend" in s]
    if mends and (len(mends) > 1 or not broke or mends[0] <= broke): bad.append("mend puts the picture back that slipped: only once, and in a shot after the slip")
    row, was = 0, ""
    for n, (_, s) in enumerate(shots(m), 1):
        s = bare(s)
        for x in [s]+([stand(copy.deepcopy(s))] if '"tall"' in json.dumps(s) else []):      # the upright version has values of its own, and they must be right too
            try: new = [f"shot {n}: {b}" for b in check_shot(m, x, len(src))]
            except WRONG as e: new = [f"shot {n} is not written correctly ({type(e).__name__}: {e})"]
            bad += [b for b in new if b not in bad]
        kind = s.get("show", {}).get("type") if isinstance(s.get("show"), dict) else ""
        row = row+1 if kind == was and kind not in ("scene", "stage") else 1; was = kind
        if row == 4: bad.append(f"shots {n-3} to {n} are all '{kind}'; change the kind of picture")
    if brand().get("cartoon"):                             # the owner: one man tells every story of this channel
        every = [s["show"] for _, s in shots(m) if isinstance(s.get("show"), dict)]; him = sum(any(c.get("who") == "hero" for c in q.get("cast") or [] if isinstance(c, dict)) or bool(q.get("walker")) for q in every)
        if {q.get("type") for q in every}-{"stage", "map"}: bad.append("this channel shows only stage and map pictures")
        if him < len(every)*.8: bad.append(f"the man of this channel is in only {him} of {len(every)} pictures; he belongs in almost every one")
    p = m.get("short")
    if p and not (isinstance(p, dict) and isinstance(p.get("shots"), list) and len(p["shots"]) == 2 and all(type(x) is int for x in p["shots"]) and 1 <= p["shots"][0] <= p["shots"][1] <= len(shots(m)) and p.get("title") and p.get("description")): bad.append("the short needs shots [first, last], a title and a description")
    p = m.get("thumb")
    if p and not (isinstance(p, dict) and type(p.get("shot")) is int and 1 <= p["shot"] <= len(shots(m)) and isinstance(p.get("words"), str) and p["words"].strip() and len(p["words"].split()) <= 5): bad.append("the thumbnail needs a shot and at most 5 words")
    if facts and not bad: bad += unsaid(m, facts)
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
    bad += kinds(s, "shot")+kinds(q, q["type"], "the picture")+([] if q["type"] != "map" or not isinstance(q["view"], dict) else [f"the view needs {k}" for k in MUST["globe_"].split() if k not in q["view"]])
    if bad: return bad
    text = " ".join(flat(say))
    if not 0 <= s.get("wait", 0) <= 8: bad.append("wait is the time before he speaks: 0 to 8 seconds")
    for h in s.get("hold") or []:
        t = " ".join(flat(h["before"]))
        if not t or f" {t} " not in f" {text} " or f"{text} ".startswith(t+" "): bad.append(f"hold: \"{h['before']}\" must be spoken in this shot, after other words. A silence before the first word is \"wait\"")
        if h["for"] > 5: bad.append("hold: a silence is at most 5 seconds long")
    for x, k in each_cue([q, s.get("heads") or [], [{"at": s[k]} for k in ("slip", "mend") if k in s]]):
        if isinstance(x[k], str) and f" {' '.join(flat(cue_words(x[k])[0]))} " not in f" {text} ": bad.append(f"it waits for the words '{x[k]}', but the voice never says them")
    if q["type"] == "stage": bad += check_stage(q, m.get("look") or "")
    if q["type"] == "map": bad += check_map(q)
    if q["type"] == "scene":
        for k, v in ONE.items():
            if m.get("look") and q.get(k) is not None and q[k] not in v: bad.append(f"{k} must be one of: {', '.join(v)}")      # a film from before was drawn and watched without it, see strange()
        seen, strips, groups = set(), set(), {p.get("id") for p in q["parts"] if p.get("shape") == "group"}
        for p in q["parts"]:
            if p.get("shape") not in SHAPES: bad.append(f"part {p.get('id')} has an unknown shape {p.get('shape')}"); continue
            bad += [f"part {p.get('id')} needs {k}" for k in SHAPES[p["shape"]] if k not in p]
            if p["shape"] in FOLK:
                bad += [f"{k} of {p.get('id')} must be one of: {', '.join(v)}" for k, v in FOLK[p["shape"]].items() if p.get(k) is not None and p[k] not in v]
                if p.get("copies"): bad.append(f"{p.get('id')} can not have copies: write every one as a part of its own")
            elif p["shape"] in SHOWS: pass      # wild() looks at them
            elif p["shape"] != "group" and p.get("mat") not in MATS: bad.append(f"part {p.get('id')} has an unknown material {p.get('mat')}")
            if p.get("paint") and (p["paint"] not in MATS or not p.get("sweep")): bad.append(f"paint of {p.get('id')} is the material of its cut faces, and it needs sweep [from, to]")
            if not p.get("id") or p["id"] in seen: bad.append(f"part names must be there and different: {p.get('id')}")
            if p.get("in") and p["in"] not in seen: bad.append(f"part {p['id']} is in {p['in']}, which must come before it")
            if p["shape"] == "strip" and (not isinstance(p.get("size"), list) or len(p["size"]) != 3): bad.append(f"strip {p.get('id')} needs size [length, thickness, width]")
            if p["shape"] in ("box", "bag") and (not isinstance(p.get("size"), list) or len(p["size"]) != 3): bad.append(f"{p['shape']} {p.get('id')} needs size [x, y, z]"); continue
            if p["shape"] == "box" and p.get("hole"): bad += holed(p)
            if "crumple" in p and (p["shape"] != "ball" or not isinstance(p["crumple"], (int, float)) or not 0 <= p["crumple"] <= 1): bad.append(f"crumple of {p.get('id')} is a number from 0 to 1, and only a ball can be crumpled")
            if "band" in p and (p["shape"] != "bag" or not isinstance(p["band"], list) or len(p["band"]) != 2 or not all(isinstance(v, (int, float)) for v in p["band"]) or not -p["size"][1]/2 <= p["band"][0] < p["band"][1] <= p["size"][1]*.4): bad.append(f"band of {p.get('id')} is a strip of a bag: [from, to], both measured from its middle, below its top")
            if p.get("open"):
                gone = p["open"] if isinstance(p["open"], list) else [p["open"]]
                if p["shape"] == "bag" and p.get("band"):
                    if len(set(gone)) > 3 or not set(gone) <= {"front", "back", "left", "right"}: bad.append(f"open of {p.get('id')} leaves out sides of the tape: front, back, left, right")
                elif p["shape"] != "box" or p.get("hole") or len(set(gone)) > 5 or not set(gone) <= set(SIDES): bad.append(f"open of {p.get('id')} takes away sides of a box without a hole: {', '.join(SIDES)}")
            if p.get("with") and p["with"] not in strips: bad.append(f"part {p['id']} goes with {p['with']}, which must be a strip that comes before it")
            if p["shape"] == "tube":
                for x in p.get("pts") or []:
                    if isinstance(x, dict) and (x.get("on") not in seen or x["on"] in strips and "x" not in x or not all(isinstance(x.get(k, 0), (int, float)) for k in "xyz")): bad.append(f"a point of {p['id']} hangs on {x.get('on')}: that must be a part that comes before it in the list, with x, y and z as numbers, and on a strip the point needs x")
            if p["shape"] == "strip": strips.add(p.get("id"))
            seen.add(p.get("id"))
        bad += flicker(q["parts"]) + wild(q); folk = {p["id"] for p in q["parts"] if p.get("shape") == "person" and p.get("id")}
        birds = {p["id"] for p in q["parts"] if p.get("shape") == "raven" and p.get("id")}
        for x in [p for p in q["parts"] if p.get("id") in folk | birds]+[v for v in q.get("moves") or [] if AIMS & set(v)]:
            who = x.get("part") or x.get("id")
            if who in birds and not AIMS & set(x) - {"look"}: bad += [f"look of {who} needs a place: [x,y,z] or a part of this scene"] if "look" in x and not place_ok(x["look"], seen) else []; continue
            if who not in folk: bad.append(f"{who} is no person: only a person has left, right and look"); continue
            bad += [f"{k} of {who} needs a place: [x,y,z] or a part of this scene" for k in AIMS & set(x) if not (place_ok(x[k], seen) or x[k] == "down" and "part" in x and k != "look")]
        for v in q.get("moves") or []:
            of = next((p for p in q["parts"] if p.get("id") == v.get("part")), {})
            if "crumple" in v and (of.get("shape") != "ball" or not isinstance(v["crumple"], (int, float)) or not 0 <= v["crumple"] <= 1): bad.append(f"crumple of {v.get('part')} is a number from 0 to 1, and only a ball can be crumpled")
            if "suck" in v and of.get("shape") != "bag": bad.append(f"{v.get('part')} can not be sucked in, only a bag can")
            if "hole" in v and of.get("shape") == "box": bad += holed({**of, "hole": v["hole"]}) if type(v["hole"]) is type(of.get("hole")) or not isinstance(v["hole"], list) and not isinstance(of.get("hole"), list) else [f"the hole of {of['id']} stays round, or stays square: write it in the part and in the move in the same way"]
            if v.get("part") in groups and "fade" in v: bad.append(f"{v['part']} is a group and can not fade: fade its parts, or let it come in from outside the picture")
            if v.get("part") in seen-strips and BENDS & (set(v) | set(v.get("swing") or {})): bad.append(f"{v['part']} can not twist or ripple, only a strip can")
            if v.get("swing") is not None and (not isinstance(v["swing"], dict) or not {"twist", "rise", "turn", "by"} & set(v["swing"])): bad.append(f"a swing needs twist, rise, turn or by: {json.dumps(v)[:90]}")
            on = next((p["with"] for p in q["parts"] if p.get("id") == v.get("part") and p.get("with")), None)
            if on and any(w.get("part") == on and w.get("at") == v.get("at") and MOVES & set(w) & set(v) for w in q["moves"]): bad.append(f"{v['part']} goes with {on} and moves along by itself: take its own move away")
            if "face" in v and (v["face"] not in FOLK["person"]["face"] or not any(p.get("id") == v.get("part") and p.get("toon") for p in q["parts"])): bad.append(f"face is one of: {', '.join(FOLK['person']['face'])}, and only for a person with toon: {json.dumps(v)[:90]}")
            if v.get("part") not in seen or "at" not in v or not MOVES & set(v): bad.append(f"a move needs a known part, a time and a change: {json.dumps(v)[:90]}")
        for x in (q.get("labels") or []): bad += [] if place_ok(x.get("on"), seen) and x.get("text") and "at" in x else [f"a label needs on, text and at: {json.dumps(x)[:90]}"]
        for x in (q.get("dims") or []): bad += [] if place_ok(x.get("a"), seen) and place_ok(x.get("b"), seen) and x.get("text") and "at" in x else [f"a measure needs a, b, text and at: {json.dumps(x)[:90]}"]
        for x in (q.get("sparks") or []): bad += [] if place_ok(x.get("on"), seen) and "at" in x else [f"sparks need on and at: {json.dumps(x)[:90]}"]
        for x in (q.get("lamps") or []): bad += [] if "at" in x and 0 <= x.get("to", -1) <= 1.5 and (q.get("look") or m.get("look") or q.get("sky")) else [f"lamps need at and to (0 is dark, 1 is as before), and a scene with a look or a sky: {json.dumps(x)[:90]}"]
        for x in (q.get("rays") or []): bad += [] if isinstance(x.get("pts"), list) and len(x["pts"]) > 1 and all(len(p) == 3 for p in x["pts"]) and "at" in x and x.get("in", None) in seen | {None} else [f"a ray needs pts and at: {json.dumps(x)[:90]}"]
        if not all(len(c.get("eye", [])) == 3 and len(c.get("look", [])) == 3 for c in q["camera"]) or any("at" not in c for c in q["camera"][1:]): bad.append("the camera needs eye and look, and later places need at")
        if not (q.get("moves") or q.get("rays") or len(q["camera"]) > 1): bad.append("nothing happens in this scene: move a part, send light, or move the camera to something")
    if q["type"] == "scene" and q.get("photo") is not None:
        p = q["photo"]
        if not isinstance(p, dict) or p.get("img") not in (m.get("pictures") or {}): bad.append(f"picture {p.get('img') if isinstance(p, dict) else p} is not in the list of pictures")
        elif "at" not in p: bad.append("a photo over a drawing needs the word at which it comes: at")
        elif any("at" not in x or "x" not in x or "y" not in x for x in [*(p.get("marks") or []), *(p.get("moves") or [])]): bad.append("marks and moves of a photo need at, x and y")
        if "slip" in s or "mend" in s: bad.append("the picture can not slip in a shot in which a photo goes over the drawing")
    if q["type"] == "photo":
        for k in ("img", "then"):
            if q.get(k) and q[k] not in (m.get("pictures") or {}): bad.append(f"picture {q[k]} is not in the list of pictures")
        if q.get("then") and not (q.get("wipe") or {}).get("at"): bad.append("two pictures need a wipe with a time")
        if not (q.get("moves") or q.get("marks") or q.get("then") or q.get("blur")): bad.append("a still photo is not enough: point at something, go closer, or change it")
    for k, need in (("items", ("at",)), ("events", ("at", "when", "label", "text")), ("disks", ("at", "bend", "name", "says")), ("lines", ("at", "pts", "name"))):
        for x in q.get(k) or [] if q["type"] in ("sizes", "list", "time", "stripes", "graph") else []:
            bad += [f"one of the {k} has no {z}" for z in need if z not in x]
    return bad


def holed(p):
    """What is wrong with the hole of a box."""
    s, h, t = p["size"], p["hole"], p.get("through")
    if t not in (None, "x", "y", "z"): return [f"through of {p.get('id')} must be x, y or z"]
    side = "xyz".index(t) if t else s.index(min(s)); room = [a for k, a in enumerate(s) if k != side]; h = h if isinstance(h, list) else [2*h, 2*h]
    return [] if len(h) == 2 and all(0 <= a < b*.98 for a, b in zip(h, room)) else [f"the hole of {p.get('id')} must be smaller than the box: a radius, or [width, height] in the order x, y, z without the side it goes through"]


def wild(q):
    """The raven, the ice, and a person with a pick: everything that a plan can get wrong with them."""
    bad, parts = [], {p.get("id"): p for p in q["parts"] if isinstance(p, dict)}; order = list(parts); pipes = [k for k, p in parts.items() if p.get("shape") == "icepipe"]; moves = [v for v in q.get("moves") or [] if isinstance(v, dict)]; num = lambda v, d=0: v if isinstance(v, (int, float)) and not isinstance(v, bool) else d
    for k, p in parts.items():
        if p.get("shape") not in SHOWS: continue
        what = "a raven" if p["shape"] == "raven" else "an icepipe"; known = KINDS[p["shape"]]
        if "copies" in p: bad.append(f"{k} can not have copies: write every one as a part of its own")
        if odd_ := [x for x in p if x not in known and x not in ("copies", "tall")]: bad.append(f"{k} is {what}: it has no {', '.join(odd_)}. It knows: {', '.join(x for x in known if x not in ('id', 'shape'))}")
        if p["shape"] == "raven" and "on" in p:
            if p["on"] not in pipes or order.index(p["on"]) > order.index(k): bad.append(f"{k} stands on {p['on']}, which must be an icepipe that comes before it")
            if "in" in p: bad.append(f"{k} is carried by {p['on']} already: take in away")
            if p["on"] in pipes and not .2 <= num(parts[p["on"]].get("thick"), .35*num(p.get("size"), 1))/max(.01, num(p.get("size"), 1)*num(p.get("scale"), 1)) <= 1.2: bad.append(f"{p['on']} is too {'thin' if num(parts[p['on']].get('thick')) < num(p.get('size'), 1)*.2 else 'thick'} for {k}: thick is good from {num(p.get('size'), 1)*.2:g} to {num(p.get('size'), 1)*1.2:g} for a raven of the size {num(p.get('size'), 1):g}")
            elif p["on"] in pipes and abs(num((p.get("pos") or [0])[0])) > num(parts[p["on"]].get("length"), 3*num(p.get("size"), 1))/2: bad.append(f"{k} stands beside {p['on']}: on a pipe pos is measured from its middle, and this one is {num(parts[p['on']].get('length'), 3*num(p.get('size'), 1)):g} long")
        if p["shape"] == "icepipe":
            half = num(p.get("length"), 3)/2
            for x in p.get("marks") or [] if isinstance(p.get("marks"), list) else []:
                if isinstance(x, dict) and ("length" in p and abs(num(x.get("x"))) > half or abs(num(x.get("a"))) > 110): bad.append(f"a mark of {k} is not on its ice: x goes from {-half:g} to {half:g}, and a from -110 (behind) over 0 (the top) to 110 (the side of the viewer)")
            if "length" in p and abs(num(p.get("coneAt"))) > half: bad.append(f"the snow cone of {k} stands beside the pipe: coneAt goes from {-half:g} to {half:g}")
            struck = sum(int(num(v.get("n"), 1)) for v in moves if v.get("do") in ("peck", "fit") and (v.get("on") or (parts.get(v.get("part")) or {}).get("on") or (pipes[0] if (parts.get(v.get("part")) or {}).get("hold") else "")) == k); own = len(p["marks"]) if isinstance(p.get("marks"), list) else 0
            if struck+own > HOLES: bad.append(f"{k} gets {struck+own} holes, and the ice can show {HOLES}: fewer pecks or fewer marks")
    for v in moves:
        k, p = v.get("part"), parts.get(v.get("part")) or {}; bird, pick, do = p.get("shape") == "raven", p.get("shape") == "person" and p.get("hold") == "pick", v.get("do")
        if do is None:
            if "spot" in v and not (bird or pick): bad.append(f"{k} has no spot: only a raven and a person with a pick have a red spot")
            for w, keys in SHOWS.items():
                if (no := [x for x in keys if x in v and x != "spot"]) and p.get("shape") != w: bad.append(f"{k} is no {w}: only {'a raven' if w == 'raven' else 'an icepipe'} has {', '.join(no)}")
            if p.get("shape") in SHOWS and (no := [x for x in v if x not in ("part", "at", "for", "pos", "by", "turn", "spin", "scale", "fade", "circle", "swing", "sound", "even", "tall", *sum(SHOWS.values(), [])) and x not in AIMS]): bad.append(f"{k} can not change its {', '.join(no)}")
            continue
        if not bird and p.get("shape") == "person" and not pick: bad.append(f'{k} can not {do} without a pick: write "hold": "pick" in the part'); continue
        if not bird and not pick: bad.append(f"{k} can not {do}: only a raven can do something, or a person with a pick"); continue
        if do not in (DEEDS if bird else ("peck",)): bad.append(f"{k} can not {do}: {'a raven can '+', '.join(DEEDS) if bird else 'a person with a pick can only peck'}"); continue
        if no := [x for x in v if x not in ("part", "at", "do", "sound", "tall", *DEEDS[do].split())]: bad.append(f"{k} does {do}, and {', '.join(no)} does not belong to that: write what else changes as a move of its own")
        if do == "sweep" and v.get("side") not in (None, "left", "right"): bad.append(f"side of {k} is the wing that sweeps: left or right")
        on = v.get("on") or (p.get("on") if bird else (pipes or [""])[0])
        if (v.get("on") or not bird) and do in ("peck", "swallow", "fit", "bite") and on not in pipes: bad.append(f"{k} needs an icepipe of this scene to {do}{'' if not v.get('on') else ', and '+str(on)+' is none'}"); continue
        if do in ("fit", "bite") and on not in pipes: bad.append(f'{k} needs an icepipe for {do}: let it stand on one, or write "on": the id of the icepipe'); continue
        if "hit" in v and on not in pipes: bad.append(f"hit of {k} is a place on an icepipe: let it stand on one, or write on")
        elif isinstance(v.get("hit"), list) and len(v["hit"]) == 2 and (abs(num(v["hit"][0])) > num(parts[on].get("length"), 99)/2 or abs(num(v["hit"][1])) > 110): bad.append(f"hit of {k} is not on the ice of {on}: it is [x, a], x from {-num(parts[on].get('length'), 3)/2:g} to {num(parts[on].get('length'), 3)/2:g} along the pipe, and a from -110 (behind) over 0 (the top) to 110 (the side of the viewer)")
        if do == "peck" and int(num(v.get("n"), 1)) > 1 and num(v.get("every"), .5) < (.45 if v.get("hard") else .25): bad.append(f"{k} can not peck so fast: every is at least {'.45' if v.get('hard') else '.25'} seconds")
        if do == "bite" and not (num(parts[on].get("cone")) or any(w.get("part") == on and num(w.get("cone")) for w in moves)): bad.append(f'{k} takes the top off a snow cone, and {on} has none: give it "cone": 1, or let cone grow before')
        if do == "fit" and "hit" not in v and not (parts[on].get("marks") or any(w.get("do") == "peck" and w is not v for w in moves)): bad.append(f"{k} has no hole for its beak: give {on} marks, let somebody peck there first, or write hit")
    def spots(x):                                                              # "where" names a place on a raven or a pick: for a label, sparks, a look or a hand
        if isinstance(x, dict) and "where" in x and "part" in x:
            p = parts.get(x["part"]) or {}; can = ("beak", "eye", "head", "feet") if p.get("shape") == "raven" else ("pick",) if p.get("hold") == "pick" else ()
            if x["where"] not in can: bad.append(f"where of {x['part']} must be one of: {', '.join(can)}" if can else f"{x['part']} has no where: only a raven has one (beak, eye, head, feet) and a person with a pick (pick). Use off")
        for y in x.values() if isinstance(x, dict) else x if isinstance(x, list) else []: spots(y)
    spots({k: v for k, v in q.items() if k in ("parts", "moves", "labels", "sparks", "dims")})
    for k, p in parts.items():
        if p.get("spot") and p.get("shape") == "person" and p.get("hold") != "pick": bad.append(f"spot of {k} is the red spot at the tip of a pick: it needs hold")
        if p.get("hold") and p.get("shape") == "person" and p.get("pose", "stand") not in ("stand", "kneel"): bad.append(f"{k} can not work with a pick in the pose {p['pose']}: let {k} stand or kneel")
    return bad


def flicker(parts):
    """Two round parts that share a surface fight for the same pixels, and the picture sizzles."""
    c = [p for p in parts if p.get("shape") == "cyl" and not p.get("turn") and "r2" not in p and {"r", "h"} <= set(p)]
    bad = []
    def apart(a, b):
        """Two pieces of a ring that stand at different angles never touch. Pieces that only meet at an edge do not lie in each other either."""
        x, y = a.get("sweep"), b.get("sweep")
        if not (x and y): return False
        (s, e), (t, f) = sorted(x), sorted(y)
        return e-s < 360 and f-t < 360 and all(t+n >= e or f+n <= s for n in range(-1080, 1081, 360))
    for k, a in enumerate(c):
        for b in c[k+1:]:
            if apart(a, b): continue
            pa, pb = a.get("pos") or [0, 0, 0], b.get("pos") or [0, 0, 0]
            if a.get("in") != b.get("in") or pa[0] != pb[0] or pa[2] != pb[2] or a.get("copies") or b.get("copies"): continue
            if min(pa[1]+a["h"]/2, pb[1]+b["h"]/2)-max(pa[1]-a["h"]/2, pb[1]-b["h"]/2) < .01: continue
            ha, hb = a.get("hole") or 0, b.get("hole") or 0
            if min(a["r"], b["r"])-max(ha, hb) < 1e-4: continue                       # one stands free inside the other
            if ha and ha == hb or a["r"] == b["r"] or a.get("sweep") and a.get("sweep") == b.get("sweep"): bad.append(f"{a.get('id')} and {b.get('id')} share a surface and will flicker: make the hole, the size or the cut a little different")
    return bad


def strange(m, off=False):
    """Words in a 3D scene that the program does not know. It would leave them out without a word, so the Animator hears it once. A finished film is not stopped by them: it was drawn and watched without. With off they are taken out: they are worth one question, not a whole picture."""
    out = []
    for n, (_, s) in enumerate(shots(m), 1):
        q = s.get("show") if isinstance(s, dict) and isinstance(s.get("show"), dict) else {}
        if q.get("type") != "scene": continue
        if off:
            for k in [k for k in q if k not in KINDS["scene"] and k not in ("type", "stars") or k in ONE and q[k] not in ONE[k]]: del q[k]
        out += [f"shot {n}: a scene has no {json.dumps(k)}, so it would not be seen. It can have: {', '.join([*KINDS['scene'], 'stars'])}" for k in q if k not in KINDS["scene"] and k not in ("type", "stars")]
        out += [f"shot {n}: {k} must be one of: {', '.join(v)}" for k, v in ONE.items() if q.get(k) is not None and q[k] not in v]
    return out


def check_stage(q, look=""):
    """Only what the cartoon can draw, so that no picture stays empty. look: the look of the whole film."""
    bad, ids, look = [], {}, q.get("look") or look
    if q.get("fold") and (not isinstance(q["fold"], dict) or look not in ("painted", "paper")): bad.append('"fold" is {"at": 0, "until": CUE}, and only the looks painted and paper can do it')
    if q.get("look") and q["look"] not in STAGE_LOOKS: bad.append(f"look must be one of: {', '.join(STAGE_LOOKS)}")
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
            if "on" in c and (ids.get(c["on"]) != "props" and not (c.get("what") in ("bang", "puff") and c["on"] in ids) and c["on"] not in [p.get("id") for p in q.get("props") or [] if kind == "cast"] or c["on"] == c.get("id")): bad.append(f"{c.get('id')}: on needs the id of a thing that comes before it in props, such as the truck, the train or a table")
            if c.get("driver") and (c["driver"] not in STAGE["wear"] or c.get("what") != "truck"): bad.append(f"{c.get('id')}: only a truck has a driver, and he wears one of: {', '.join(STAGE['wear'])}")
            if c.get("carry") and c["carry"] not in STAGE["what"]: bad.append(f"{c['id']} cannot carry {c['carry']}")
            if c.get("wear") == "onearm" and c.get("hold") and c.get("carry"): bad.append(f"{c['id']} has one arm: give him hold or carry, not both")
    for a in q.get("acts") or []:
        if a.get("who") not in ids or "at" not in a: bad.append(f"an act needs a known who and at: {json.dumps(a)[:90]}"); continue
        if not set(a) & {"do", "face", "arm", "look", "hold", "carry", "wear", "sketch"}: bad.append(f"an act changes something: {json.dumps(a)[:90]}")
        do = STAGE["do" if ids[a["who"]] == "cast" else "prop_do"]
        if a.get("do") and a["do"] not in do: bad.append(f"{a['who']} cannot {a['do']}; it can: {', '.join(do)}")
        if a.get("do") == "peek":
            if look not in STAGE_LOOKS: bad.append(f"{a['who']}: only a film with a look can peek")
            if a.get("from", "bottom") not in PEEKS: bad.append(f"{a['who']}: from must be one of: {', '.join(PEEKS)}")
            if not 0 <= a.get("along", .5) <= 1 or not 0 <= a.get("show", 560) <= 1000: bad.append(f"{a['who']}: along goes from 0 to 1, and show from 0 (out of the picture) to 1000")
        if a.get("do") == "chase" and ids[a["who"]] == "cast" and next(c for c in q["cast"] if c.get("id") == a["who"]).get("who") != "goose": bad.append(f"{a['who']} cannot chase; only the goose does")
        if a.get("do") in ("walk", "run", "sneak", "ride", "move") and "to" not in a and "y" not in a: bad.append(f"{a['who']}: {a['do']} needs to")
        for k in ("face", "arm", "wear"):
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
    return isinstance(on, list) and len(on) == 3 and all(map(number, on)) or isinstance(on, dict) and on.get("part") in seen and (on.get("off") is None or isinstance(on["off"], list) and len(on["off"]) == 3 and all(map(number, on["off"])))


# --- voice ---
def py():
    return meme.path(meme.config().get("film_python") or str(VENV/"bin/python"))


def models():
    return Path(meme.path(meme.config().get("film_models") or str(VENV/"models")))


def spoken(o):
    """What was written down about one spoken line: its length and its words. None when it is not there, or when the note or the sound is cut: then the line is spoken again."""
    try:
        x = json.loads(o.with_suffix(".json").read_text()); x["words"][0], float(x["dur"])
        with open(o, "rb") as h: b = h.read(8)
        if b[:4] != b"RIFF" or struct.unpack("<I", b[4:8])[0]+8 <= o.stat().st_size: return x
    except (OSError, ValueError, KeyError, TypeError, IndexError, struct.error): pass
    for k in (".json", ".times", ".heard", ".good"): o.with_suffix(k).unlink(missing_ok=True)


def when_said(o):
    """The times that the listener wrote down for one line, or None."""
    try: x = json.loads(o.with_suffix(".times").read_text()); return x if isinstance(x, list) else None
    except (OSError, ValueError): return None


def voice(i, m, say=print):
    """One sound file for each shot, made once for the same words and voice."""
    own, sp, d = brand().get("voice") == "own" and not m.get("voice_wish"), float(m.get("speed") or 1), meme.WORK/i/"voice"
    if own: return own_voice(i, m, say)
    v = m.get("voice") or brand().get("voice") or "am_michael"; v = FREE if v == "own" else v
    d.mkdir(parents=True, exist_ok=True)
    f = lambda s: d/(hashlib.sha256(f"{v}|{sp}|{s['spoken'] if s.get('spoken') else s['say']}|3".encode()).hexdigest()[:16]+".wav")
    out = [f(s) for _, s in shots(m)]
    todo = {str(o): (s.get("spoken") or s["say"]) for o, (_, s) in zip(out, shots(m)) if not spoken(o)}
    if todo:
        if not os.access(py(), os.X_OK): raise RuntimeError("the free voice is not installed. Run: python3 film.py setup")
        say(f"Recording the voice: {len(todo)} pieces.")
        r = subprocess.run([py(), str(KIT/"voice.py"), str(models()), v, str(sp)], input=json.dumps([{"text": t, "out": o} for o, t in todo.items()]), capture_output=True, text=True, timeout=1800)
        if r.returncode: raise RuntimeError("the voice failed: "+r.stderr.strip()[-300:])
    rec = {o: spoken(o) for o in out}
    if not all(rec.values()): raise RuntimeError("the voice failed: a line was not written completely")
    new = [o for o in rec if when_said(o) is None]
    if new:                                                # the listener says when each word is really spoken
        import story
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as x:
            for o, w in zip(new, x.map(story.hear, new)):
                if w is not None: keep(o.with_suffix(".times"), json.dumps(w))
    for o in rec:
        if t := when_said(o): rec[o]["words"] = retime(rec[o]["words"], t, rec[o]["dur"])
    return [(o, rec[o]) for o in out]


def retime(words, heard_, dur):
    """Our times come from the pauses, and sometimes the wrong pause was taken. Where the listener disagrees clearly, the listener is right."""
    import difflib
    a = [(z, k) for k, x in enumerate(words) for z in flat(x[0])]; b = [(z, x["from"]) for x in heard_ for z in flat(x["word"])]; real = {}
    for m in difflib.SequenceMatcher(None, [z for z, _ in a], [z for z, _ in b], autojunk=False).get_matching_blocks():
        for n in range(m.size): real.setdefault(a[m.a+n][1], b[m.b+n][1])
    off = [abs(words[k][1]-t) for k, t in real.items()]
    if len(real) < .6*len(words) or max(off) <= .55 and sum(x > .4 for x in off) < 3: return words
    known = [(-1, 0.0)]+sorted(real.items())+[(len(words), dur)]; at = []
    for k in range(len(words)):                            # a word the listener wrote in another way lies between its neighbours
        (i, x), (j, y) = max(q for q in known if q[0] <= k), min(q for q in known if q[0] >= k); at.append(x if i == j else x+(y-x)*(k-i)/(j-i))
    for k in range(1, len(at)): at[k] = max(at[k], at[k-1]+.03)
    return [[w[0], round(s, 3), round(min(dur, max(s+.03, min(s+max(.12, w[2]-w[1]), e))), 3)] for w, s, e in zip(words, at, at[1:]+[dur])]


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
    try: old = json.loads(note.read_text()) if note.exists() else {}
    except (OSError, ValueError): old = {}
    if note.exists() and not old.get("seed"):            # the note is cut. The voice is still there, and nobody asked for another one
        old = {"seed": 1, "sound": sound, "locked": True} if ref.exists() else {}; old and keep(note, json.dumps(old))
    if again or old.get("sound") != sound and not (old.get("locked") and ref.exists()):
        SPOKEN.mkdir(parents=True, exist_ok=True)
        if ref.exists(): ref.replace(next(f for n in range(1, 10**6) if not (f := SPOKEN/f"{meme.CHANNEL}-before-{n}.wav").exists()))
        old = {"seed": old.get("seed", 0)+1, "sound": sound}; keep(note, json.dumps(old))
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


def height(f):
    """How high a voice is, in Hertz: the middle of all places where it sounds. 0 when nothing sounds."""
    import array
    x = array.array("h"); raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-af", "highpass=f=60,lowpass=f=700", "-ar", "4000", "-f", "s16le", "-"], capture_output=True).stdout; x.frombytes(raw[:len(raw)//2*2]); n, got = 160, []
    parts = [x[a:a+n+58] for a in range(0, len(x)-n-58, 240)]; power = [sum(v*v for v in p[:n]) for p in parts]; loud = sorted(power)[int(len(power)*.9)]*.06 if power else 0
    for p, e in zip(parts, power):
        if e <= max(loud, n*400): continue
        r, tail = [], e
        for k in range(1, 58): tail += p[n+k-1]**2-p[k-1]**2; r.append(sum(map(int.__mul__, p[:n], p[k:k+n]))/math.sqrt(e*max(tail, 1)))
        top = max(r[8:]); k = next(k for k in range(8, len(r)) if r[k] >= .9*top and r[k] >= r[k-1] and (k+1 == len(r) or r[k] >= r[k+1]) or k+1 == len(r))      # the first high place: the later ones are the same wave twice
        if top > .6 and k+1 < len(r): a, b, c = r[k-1:k+2]; got.append(4000/(k+1+(a-c)/(2*(a-2*b+c) or 1)))
    return sorted(got)[len(got)//2] if len(got) > 3 else 0


def own_voice(i, m, say=print):
    """A made voice sometimes says a word wrong, or speaks one line much higher than the others. Every line is listened to and measured, and a wrong one is spoken again, at most three times. The best one stays."""
    import story
    d, (ref, _) = meme.WORK/i/"voice", own_ref(); d.mkdir(parents=True, exist_ok=True)
    if not ref.exists(): ref = own_job([], say)
    key = hashlib.sha256(ref.read_bytes()).hexdigest(); every = [s for _, s in shots(m)]; text = lambda s: s.get("spoken") or s["say"]
    out = [d/(hashlib.sha256(f"{key}|{text(s)}|1".encode()).hexdigest()[:16]+".wav") for s in every]
    todo = {o: text(s) for o, s in zip(out, every) if not spoken(o) or not o.with_suffix(".good").exists()}
    if todo: say(f"Recording the voice: {len(todo)} pieces.")
    best, own = {}, height(ref) if todo else 0
    for turn in range(3):
        if not todo: break
        if turn: say(f"Recording the voice again: {len(todo)} pieces were not clear.")
        tries = {o: o.with_name(f"{o.stem}-{turn}.wav") for o in todo}
        fresh = [{"text": t, "out": str(tries[o]), "seed": 11+turn} for o, t in todo.items() if not spoken(tries[o])]      # after a stop only what is missing is spoken
        if fresh: own_job(fresh, say)
        for o, t in list(todo.items()):
            f = tries[o]; w = story.hear(f); q = spoken(f)
            if not q: raise RuntimeError("the own voice failed: a line was not written completely")
            said = " ".join(x["word"] for x in w or [])
            mark = 1.0 if w is None or re.search(r"\d", said+t) and len(said) > len(t)*.4 else likeness(t, said)
            high = height(f) if own else 0; off = abs(high/own-1) if high else 0; rank = (mark >= .93, -off if mark >= .93 else mark)      # first the right words, then the height of the chosen voice
            if o not in best or rank > best[o]:
                best[o] = rank
                f.replace(o); f.with_suffix(".json").unlink(); q["words"] = match(t, q["words"], w) if w else q["words"]
                keep(o.with_suffix(".json"), json.dumps(q, ensure_ascii=False))
                if w is not None: keep(o.with_suffix(".heard"), said)
            else: f.unlink(); f.with_suffix(".json").unlink()
            if mark >= .93 and off <= .25: todo.pop(o); o.with_suffix(".good").touch()      # at once, so a stop costs no finished piece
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
    raise Broken(f"the voice never says '{t}'")


def held(s, v):
    """A longer silence before one word, for a joke: "hold": [{"before": "birds", "for": 1.1}] lets him be silent for 1.1 seconds before he says birds. Gives the line with its new times, and where its sound is cut: from, to, seconds more."""
    w, more, cuts = [list(x) for x in v["words"]], 0.0, []
    have = [(z, k) for k, x in enumerate(w) for z in flat(x[0])]
    for h in s.get("hold") or []:
        want = flat(h["before"]); n = next((have[k][1] for k in range(len(have)-len(want)+1) if [z for z, _ in have[k:k+len(want)]] == want), None)
        if not n: raise Broken(f"the voice never says '{h['before']}' after another word, so there is no place for the silence")
        a, b = v["words"][n-1][2], v["words"][n][1]; x = max(0.0, float(h["for"])-max(0.0, b-a))
        if x > .02: cuts.append([round(max(v["words"][n-1][1], min(a, b)-.04), 3), round(max(a, b)+.02, 3), round(x, 3)]); w[n:] = [[z, c+x, d+x] for z, c, d in w[n:]]; more += x
    return {**v, "words": w, "dur": v["dur"]+more}, sorted(cuts)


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


FOR = {"sparks": .9, "lamps": .6, "moves": 1.4, "rays": 1.6, "camera": 2.5, "blur": 1.0, "wipe": .9}


def plan(i, m, say=print):
    """The exact time of everything, from the recorded words. A shot that can not be planned is named: only this one goes back."""
    at = [None]
    try: return timed(i, m, say, at)
    except (Broken, *WRONG) as e:
        if not at[0]: raise
        raise Broken(f"shot {at[0]}: it can not be planned: {e}" if isinstance(e, Broken) else f"shot {at[0]}: it can not be planned, one value is of the wrong kind ({type(e).__name__}: {e})", at[0]) from e


SCALED = "Drawing, not to scale"      # under every drawing of a wide film. In an upright one it stands in the text under the video: there it would cover the picture


def timed(i, m, say, at):
    out, t = [], 0.0
    rec, every = voice(i, m, say), shots(m)
    for n, ((c, s), (wav, v)) in enumerate(zip(every, rec)):
        at[0], begins, s = n+1, s is c["shots"][0], bare(s); lead, (v, cuts) = float(s.get("wait", .45 if n == 0 else .3)), held(s, v)      # wait: so many seconds of picture before he speaks
        words = [[w, a+lead, b+lead] for w, a, b in v["words"]]
        dur = round((lead+v["dur"]+float(s.get("pause", .45))+(.9 if n == len(every)-1 else 0))*FPS)/FPS
        q, heads = copy.deepcopy(s["show"]), copy.deepcopy(s.get("heads") or [])
        if m.get("look") in LOOKS and q["type"] == "scene": q.setdefault("look", m["look"])      # the look of the whole film. A scene can have its own
        for x, k in each_cue([q, heads]): x[k] = round(when(x[k], words, dur), 3)
        for k, d in FOR.items():
            for x in ([q[k]] if isinstance(q.get(k), dict) else q.get(k) or []): "do" in x or x.setdefault("for", 99 if x.get("swing") else d)      # a swing goes on to the end of the shot, and what a raven does has its own time
        for x in heads: x.setdefault("at", .3)
        if q["type"] == "stage":
            if m.get("look") in STAGE_LOOKS: q.setdefault("look", m["look"])      # the look of the whole film
            after_him(q)
            if n == len(every)-1: dur = max([dur]+[round((a["at"]+2.4)*FPS)/FPS for a in q.get("acts") or [] if a.get("do") == "flee"])      # the last joke may end: he is gone, the goose behind him, and the spear falls
        for x in [*(q.get("labels") or []), *(q.get("dims") or []), *(h for h in heads if not h.get("room"))]:        # words that nobody has the time to read stay longer: first to the end of the shot, then the shot waits for them. "room": big words of our own opening, he says them
            if (a := max(0, x["at"])) < dur+1 and min(x.get("until") or dur, dur)-a < 1.2:
                if x.get("until"): x["until"] = max(x["until"], min(a+1.25, dur))
                if min(x.get("until") or dur, dur)-a < 1.2: x.pop("until", None); dur = max(dur, round((a+1.25)*FPS)/FPS)
        if q["type"] == "scene" and q.get("photo"):
            q["photo"]["credit"] = "Image: "+m["pictures"][q["photo"]["img"]]["credit"]
            for x in q["photo"].get("moves") or []: x.setdefault("for", FOR["moves"]); x.setdefault("w", 1)
        slip = {**{k: round(when(s[k], words, dur), 3) for k in ("slip", "mend") if s.get(k) is not None}, **({"stay": True} if s.get("stay") else {})}
        if q["type"] == "quote":
            a, w = flat(q["text"]), [(z, x[1]) for x in words for z in flat(x[0])]; q["words"] = [next((b for z, b in w[k:] if z == y), .3+k*.25) for k, y in enumerate(a)] if len(a) == len(q["text"].split()) else []
        note = s.get("note") or (SCALED if q["type"] == "scene" else "Image: "+m["pictures"][q["img"]]["credit"] if q["type"] == "photo" else "")
        out.append({"n": n+1, "at": round(t, 4), "dur": dur, "say": s["say"], "words": words, "wav": str(wav), "lead": lead, "show": q, "heads": heads, "note": note, "first": n == 0, "last": n == len(every)-1,
                    "chapter": c["title"] if begins and n else "", "mood": c.get("mood", "calm"), **({"cuts": cuts} if cuts else {}), **slip})
        out[-1]["subs"] = subs(out[-1], LINE); t += dur
    return paint(out)


def paint(plan_):
    b = brand()
    if b.get("sign", "ring") != "ring" or b.get("colors") and b["colors"] != next((k["colors"] for k in brands.built() if k["sign"] == "ring"), None):      # the first channel uses the colours that the drawings were made in
        for x in plan_: x["colors"] = b["colors"]
    return plan_


def brand():
    """The name, colours, voice and sign of the current channel. A film channel without a kit has no opening."""
    return next((k for k in brands.kits() if k["id"] == meme.CHANNEL), {})


def own_look():
    """The look the owner chose for every film of this channel, or "". Films from before keep the pictures they have."""
    v = brand().get("film_look"); return v if v in (STAGE_LOOKS if brand().get("cartoon") else LOOKS) else ""


OPEN = {"spring": (5.0, [(.1, "wind", 1.3), (1.75, "boing", 1), (2.35, "label", 1)]), "stone": (5.0, [(.05, "creak", 1.5), (1.6, "stone", 1), (2.3, "hit", 1), (2.56, "hit", 1)]),
        "depth": (5.4, [(.05, "deep", 2.0), (2.0, "bell", 3), (2.55, "good", 1)]), "coins": (5.2, [(.1, "coins", 1.6), (1.95, "crash", 1.2), (2.6, "bad", 1)]),
        "goose": (5.6, [(.9, "feet", .9), (2.0, "honk", .6), (2.08, "spring", .4), (2.95, "bongo", .5), (3.45, "wipe", .7), (3.74, "feet", .9), (5.0, "clatter", .5)])}      # the same moments as SIGN in kit.js, the goose in cartoon.js


def ours(m, plan_, i, say):
    """The short opening and closing in the look the owner chose, written like every other shot in film/own/CHANNEL.json: they speak, and have subtitles and sounds. The hero wears what he wears in this film. None: there is none for this look, then the drawn ones stay."""
    b = brand(); f = KIT/"own"/f"{b.get('id')}.json"
    if i is None or not f.exists() or not own_look() or (m.get("look") or own_look()) != (q := json.loads(f.read_text()))["look"]: return None
    wear = collections.Counter(c.get("wear") or "roman" for s in plan_ for c in s["show"].get("cast") or [] if c.get("who") == "hero").most_common(1); wear = wear[0][0] if wear else "roman"
    words = {"$name": b["name"], "$line": b.get("line", ""), "$wear": wear, "$other": next(w for w in ("morion", "digger", "viking") if w != wear), "$next": m["next"] if len(str(m.get("next") or "")) in range(1, 71) else q.get("next", "")}
    put = lambda x: {k: put(v) for k, v in x.items()} if isinstance(x, dict) else [put(v) for v in x] if isinstance(x, list) else words.get(x, x) if isinstance(x, str) else x
    p = plan("_ours", {"look": q["look"], "pictures": {}, "chapters": [{"title": "", "shots": [put(q["open"]), put(q["end"])]}], **{k: m[k] for k in ("voice", "speed", "voice_wish") if k in m}}, say)      # one folder for all films: the words are recorded once
    for s, n in zip(p, ("opening", "ending")):
        s["n"] = n
        if flat(s["say"]) == flat(b["name"]): s["subs"] = []      # his words stand there already, as the name
    if heard("_ours", p, say): say("Our short opening is not spoken clearly. This film gets the drawn one."); return None      # it must never stop a film
    return p


def dress(m, plan_, i=None, say=lambda t: None):
    """Our own opening after the first chapter, when the viewer already wants the answer, and our closing with room for the next film."""
    b = brand()
    if not b.get("name") or len(m["chapters"]) < 2: return plan_
    own = lambda kind, dur, mood, **q: {"n": kind, "at": 0, "dur": dur, "say": "", "words": [], "wav": "", "lead": 0, "show": {"type": kind, "name": b["name"], **q}, "heads": [], "note": "", "chapter": "", "mood": mood, "first": False, "last": False}
    k = len(m["chapters"][0]["shots"])
    if o := ours(m, plan_, i, say): o[0]["mood"], o[1]["mood"] = plan_[k-1]["mood"], plan_[-1]["mood"]; return shift(paint(plan_[:k]+o[:1]+plan_[k:]+o[1:]))
    return shift(paint(plan_[:k]+[own("opening", OPEN.get(b.get("sign"), (5.4,))[0], plan_[k-1]["mood"], line=b.get("line", ""), sign=b.get("sign", "ring"))]+plan_[k:]+[own("ending", 14.0, plan_[-1]["mood"], sign=b.get("sign", "ring"), next=m["next"] if len(str(m.get("next") or "")) in range(1, 71) else "")]))


def clear(q, a, b):
    """When the words of a drawing can be seen: the longer time before or after a photo that goes over it."""
    p = q.get("photo") if q.get("type") == "scene" else None
    return max((a, min(b, p["at"])), (max(a, p.get("until", b)), b), key=lambda x: x[1]-x[0]) if p and isinstance(p.get("at"), (int, float)) else (a, b)


def reading(plan_):
    """Faults of time that one sees only in the running film: words too short to read, a picture that begins empty."""
    bad = []
    for s in plan_:
        q = s["show"]; first = {"stripes": "disks", "sizes": "items", "time": "events", "list": "items", "graph": "lines"}.get(q["type"])
        own = [*(q.get("labels") or []), *(q.get("dims") or [])]; p = (q.get("photo") or {}) if q["type"] == "scene" else {}
        if p and min(p.get("until", s["dur"]), s["dur"])-max(0, p["at"]) < 2: bad.append(f"shot {s['n']}: the photo is there for only {max(0, min(p.get('until', s['dur']), s['dur'])-max(0, p['at'])):.1f} seconds. It needs 2 or more: begin earlier or make the pause longer")
        for x in [*own, *(q.get("marks") or []), *(p.get("marks") or []), *(h for h in s["heads"] if not h.get("room"))]:
            a, b = max(0, x["at"]), min(x.get("until") or s["dur"], s["dur"])
            if any(x is y for y in own): a, b = clear(q, a, b)
            long = b-a
            if long < 1.2: bad.append(f"shot {s['n']}: the words \"{x.get('text')}\" are there for only {max(0, long):.1f} seconds. They need 1.2 or more: begin earlier, end later, or make the pause longer")
        if first and not q.get("title") and min(x["at"] for x in q[first]) > .4: bad.append(f"shot {s['n']}: the picture is empty at the beginning. Let the first thing begin at -0.5")
    return bad


LINE = 7      # so many words of a subtitle stand in a wide picture at once


def subs(sh, most=4):
    """What he says, in the picture: big words for the short, a few at a time, and a line for the long film. A name and a date stay together (W. A. Jameson), and the rows of one phrase are about equally long, so no last word flashes by alone."""
    parts, row, out = [], [], []; first = lambda w: re.fullmatch(r"([A-Z]\.)+|(Dr|Mr|Mrs|Ms|St|Prof)\.", w[0])      # belongs to the word after it
    for k, w in enumerate(sh["words"]):
        row.append(w); after = sh["words"][k+1][0] if k+1 < len(sh["words"]) else ""
        if re.search(r"[.,!?;:]$", w[0]) and not first(w) and not (w[0][-1] == "," and re.fullmatch(r"\d{4}[.,!?;:]?", after)): parts.append(row); row = []
    for p in [x for x in [*parts, row] if x]:
        def cost(a, b):
            z = p[b-1]; name = b < len(p) and p[b][0][:1].isupper() and z[0][:1].isupper() and p[b][0] != "I" and not (b == 1 and not re.search(r"[A-Z]\.$", z[0]))
            return (z[2]-p[a][1])**2+99*(b-a > most)+(b < len(p))*(99*bool(first(z))+9*name+.5*(z[0].lower() in ("a", "an", "the", "of", "in", "on", "at", "to", "and", "or", "by", "with", "for", "from")))
        best = {0: (0, [0])}                               # words used so far: how good, and where it is cut
        for _ in range(-(-len(p)//most)): best = {b: min((c+cost(a, b), [*cuts, b]) for a, (c, cuts) in best.items() if a < b) for b in range(min(best)+1, len(p)+1)}
        cuts = best[len(p)][1]; out += [p[a:b] for a, b in zip(cuts, cuts[1:])]
    return [{"a": r[0][1]-.05, "b": out[k+1][0][1]-.05 if k+1 < len(out) else min(sh["dur"], r[-1][2]+1.2), "text": " ".join(w[0] for w in r), "w": [[round(w[1], 3), round(w[2], 3)] for w in r]} for k, r in enumerate(out)]      # w: from when to when each word is spoken: then it is lit


# --- pictures ---
def browser():
    c = meme.config().get("browser")
    home = Path.home()
    num = lambda f: [int(x) for x in re.findall(r"\d+", f.parent.parent.name)]      # the newest one
    quiet = [str(f) for d in (".cache/hyperframes/chrome/chrome-headless-shell/*/*/chrome-headless-shell", ".cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell") for f in sorted(home.glob(d), key=num, reverse=True)]      # Chrome without windows: Chrome itself shows up in the Dock at every start
    tries = [c and meme.path(c), *quiet, "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/opt/pw-browsers/chromium",
             *sorted(map(str, home.glob("Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*"))), shutil.which("google-chrome"), shutil.which("chromium")]
    f = next((x for x in tries if x and os.path.isfile(x) and os.access(x, os.X_OK)), None)
    if not f: raise RuntimeError("no browser for drawing. Install Google Chrome, it is free")
    return f


@contextlib.contextmanager
def chip(say):
    """Holds the lock that every heavy job on this Mac shares, while the browser draws. A small program holds it: it lets go by itself when this one ends,
    and the guard stops it when memory runs low. Without a lock in the settings nothing waits."""
    g = meme.config().get("gpu_lock")
    if not g:
        yield lambda: True; return
    fd, note = tempfile.mkstemp(prefix="drawing-"); os.close(fd)
    p = subprocess.Popen([meme.path(g), "run", "/bin/sh", "-c", 'echo go; while kill -0 "$1" 2>/dev/null && [ -e "$2" ]; do sleep 1; done', "drawing", str(os.getpid()), note], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    got = False
    try:
        say("Waiting for the graphics chip.")
        got = p.stdout.readline().strip() == "go"
        if not got: raise meme.Later("too little memory is free to draw. Close other heavy programs and try again")
        yield lambda: p.poll() is None
    finally:
        os.unlink(note)
        if not got and p.poll() is None: os.killpg(p.pid, signal.SIGTERM)       # still in the line: leave it
        try: p.wait(20)
        except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGTERM)
        p.stdout.close()


@contextlib.contextmanager
def stops_cleanly():
    """The app stops a job with a plain signal. Then the browsers and the lock must go too."""
    if threading.current_thread() is not threading.main_thread():
        yield; return
    def stop(*a): signal.signal(signal.SIGTERM, signal.SIG_IGN); raise KeyboardInterrupt                  # not an ordinary error: nobody may catch it and go on with the next film
    old = signal.signal(signal.SIGTERM, stop)
    try: yield
    finally: signal.signal(signal.SIGTERM, old)


class Quiet(http.server.ThreadingHTTPServer):
    """The browser that is closed in the middle of an answer is no error. A job must end with its own last line, not with this one."""
    daemon_threads = True
    def handle_error(self, request, address):
        if not isinstance(sys.exc_info()[1], ConnectionError): super().handle_error(request, address)


VALUE = re.compile(r"\s*(TypeError|RangeError|ReferenceError|SyntaxError|IndexSizeError)\b(?!.*Failed to fetch)")      # what the browser says when a value of the shot is wrong. No graphics chip or a full disk is not the fault of a shot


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
                f = {"": KIT/"page.html", "kit.js": KIT/"kit.js", "people.js": KIT/"people.js", "light.js": KIT/"light.js", **{f: KIT/f for f in WILD}, "three.js": KIT/"three.js", "font.css": meme.HERE/"app/font.css", **{f: KIT/f for f in TOON}}.get(p) or (pics/p[4:] if p and re.fullmatch(r"pic/[\w-]+", p) else None)
                if not f or not f.exists(): return self.out(404)
                self.out(200, f.read_bytes(), {".js": "text/javascript", ".json": "application/json", ".css": "text/css", ".html": "text/html; charset=utf-8"}.get(f.suffix, "image/jpeg"))

            def do_POST(self):
                b = self.rfile.read(int(self.headers.get("Content-Length") or 0)); p, q = self.path_(); j = me.open.get(q.get("job"))
                if p == "bad":
                    t = b.decode(errors="replace"); n = j[0]["shot"]["n"] if j else None; me.bad.append((f"shot {n or '?'}: {t}", n if type(n) is int and VALUE.match(t) else None)); return self.out(200)
                if not p or not j: return self.out(404)
                try:
                    if p == "frame": j[1](int(q["f"]), b)
                    elif p == "done":
                        j[1](None, None); me.warn.update((j[0]["shot"]["n"], x) for x in json.loads(b or b"[]"))
                        with me.L: me.open.pop(q["job"]); me.done += 1
                        me.say(f"Drawing part {me.done} of {me.all}.") if me.done % max(1, me.all//50) == 0 else None
                    self.out(200)
                except (OSError, RuntimeError, ValueError) as e:
                    me.bad.append((str(e), None)); self.out(500)

        self.srv = Quiet(("127.0.0.1", 0), H)

    def run(self, workers):
        if not self.jobs: return
        with stops_cleanly(), chip(self.say) as held: self.work(workers, held)

    def work(self, workers, held):
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        homes, ps = [tempfile.mkdtemp(prefix="draw-") for _ in range(min(workers, len(self.jobs)))], []
        mac = sys.platform == "darwin"
        try:
            for k, h in enumerate(homes):
                ps.append(subprocess.Popen([browser(), "--headless=new", f"--user-data-dir={h}", "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--mute-audio", "--use-mock-keychain", "--password-store=basic", "--disable-extensions", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-component-update", "--disable-sync",
                                            "--no-proxy-server", *(["--use-angle=metal"] if mac else ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]), f"http://127.0.0.1:{self.srv.server_port}/{self.key}/?me={k}", "--remote-debugging-port=0"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True))
            seen, at = -1, time.monotonic()                      # this clock stands still while a Mac sleeps: after a closed lid the drawing goes on
            while self.done < self.all and not self.bad:
                time.sleep(.2)
                if not held(): raise meme.Later("the drawing was stopped, because too little memory was free. The finished pieces are kept")
                now = (self.done, sum(len(x[0].get("got", [])) for x in list(self.open.values())))
                if now != seen: seen, at = now, time.monotonic()
                if time.monotonic()-at > 240: raise RuntimeError("the drawing stopped moving")
                if all(p.poll() is not None for p in ps) and self.done < self.all: raise RuntimeError("the browser closed by itself")
        finally:
            for p in ps:
                try: os.killpg(p.pid, 9); p.wait(10)
                except (OSError, subprocess.TimeoutExpired): pass
            self.srv.shutdown(); self.srv.server_close()
            for h in homes: shutil.rmtree(h, ignore_errors=True)
        if self.bad:
            t, n = self.bad[0]
            if n: raise Broken(f"shot {n}: it can not be drawn, one value in it is wrong: {t.split(': ', 1)[1]}"[:600], n)
            raise RuntimeError("a picture could not be drawn: "+t[:600])


def workers():
    return int(meme.config().get("film_workers") or max(1, min(6, (os.cpu_count() or 4)//2)))


def flat_(x):
    """Without the values for phones: they change nothing in the wide film, so it is not drawn again for them."""
    return {k: flat_(v) for k, v in x.items() if k != "tall"} if isinstance(x, dict) else [flat_(v) for v in x] if isinstance(x, list) else x


def look_of(sh):
    """Only what changes the picture. The same picture is never drawn twice."""
    keep = {k: sh[k] for k in ("dur", "show", "heads", "note", "first", "last", "chapter", "subs", "thumb", "thumbTone", "slip", "mend", "stay", "colors") if k in sh}
    return json.dumps(flat_(keep), sort_keys=True, ensure_ascii=False)


def geese():                                              # the voice of the goose: the honk the owner chose, else the free recordings of the kit
    return [str(f) for f in ([KIT/"cartoon/honk.wav"] if (KIT/"cartoon/honk.wav").exists() else sorted((KIT/"cartoon").glob("goose*.wav")))]

def stamp(q=""):
    """The drawing kit behind a picture. A new cartoon changes nothing on the channels that show no cartoon, and a new raven nothing in a film without one."""
    return hashlib.sha256(b"".join((KIT/f).read_bytes() for f in ("kit.js", "three.js", *(TOON if brand().get("cartoon") else ("people.js", "light.js")), *(WILD if re.search(r'"(raven|icepipe|pick)"', q) else ())))).hexdigest()


def pics(i):
    return meme.WORK/i/"pictures"


def stills(i, want, size=BIG, say=lambda t: None, check=True):
    """want: [(shot, second, file)]. Single pictures, for looking before rendering. check: the page also measures the whole shot, and says what is surely wrong."""
    by = collections.defaultdict(list)
    for sh, t, f in want: by[id(sh)].append((sh, t, f))
    jobs = []
    for k, x in enumerate(by.values()):
        sh = x[0][0]; fr = {min(round(t*FPS), round(sh["dur"]*FPS)-1): f for _, t, f in x}
        jobs.append({"id": f"s{k}", "shot": sh, "frames": sorted(fr), "fps": FPS, "w": size[0], "h": size[1], "to": {str(a): str(b) for a, b in fr.items()}, "check": check})
    def sink(j):
        j["got"] = []
        def put(f, b):
            if f is not None: Path(j["to"][str(f)]).write_bytes(b); j["got"].append(f)
        return put
    s = Studio(pics(i), jobs, sink, say); s.run(workers())
    return [f"shot {n}: {x}" for n, x in sorted(s.warn)]


def frames(f):
    """How many pictures are in a piece. 0 when it is cut."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip().strip(",")
    return int(r) if r.isdigit() else 0


def rotten(pieces):
    """Plays every piece of a finished film, and throws away those that can not be read to their end. True when there were some: then the film is put together once more."""
    from concurrent.futures import ThreadPoolExecutor
    def bad(f): r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "null", "-"], capture_output=True, text=True); return bool(r.returncode or r.stderr.strip())
    with ThreadPoolExecutor(4) as x: gone = [f for f, b in zip(pieces, x.map(bad, pieces)) if b]
    for f in gone: Path(f).unlink(missing_ok=True)
    return bool(gone)


def draw(i, plan_, size, out, say=print):
    """All frames, in pieces of 4 seconds that are kept. A changed shot costs only its own time."""
    seg, files = meme.WORK/i/"pieces", []
    seg.mkdir(parents=True, exist_ok=True); want = {}
    for sh in plan_:
        n, look = round(sh["dur"]*FPS), look_of(sh); kit = stamp(json.dumps(sh["show"]))
        photo = "".join(hashlib.sha256((pics(i)/k).read_bytes()).hexdigest() for k in photos(sh))
        for a in range(0, n, 120):
            fr = [a, min(n, a+120)]
            f = seg/(hashlib.sha256(f"{kit}|{size}|{look}|{photo}|{fr}".encode()).hexdigest()[:20]+".mp4"); files.append(f); want.setdefault(f, (sh, range(*fr)))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as x:                       # a piece that a hard end of the Mac has cut is drawn again
        for f, n in zip(kept := [f for f in want if f.exists()], x.map(frames, kept)):
            if n != len(want[f][1]): f.unlink(missing_ok=True)
    jobs = [{"id": f"j{k}", "shot": sh, "frames": list(fr), "fps": FPS, "w": size[0], "h": size[1], "file": str(f)} for k, (f, (sh, fr)) in enumerate((f, x) for f, x in want.items() if not f.exists())]
    def sink(j):
        f = Path(j["file"]); part = f.with_suffix(f".{os.getpid()}.part.mp4"); j["got"] = []
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-g", "60",
                              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-video_track_timescale", "30000", str(part)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        def put(n, b):
            if n is not None: p.stdin.write(b); j["got"].append(n); return
            p.stdin.close(); err = p.stderr.read().decode()
            if p.wait() or len(j["got"]) != len(j["frames"]): raise RuntimeError("packing the pictures failed: "+err[-300:])
            with open(part, "rb") as h: os.fsync(h.fileno())      # really on the disk before it gets its name
            part.rename(f)
        return put
    if jobs:
        if shutil.disk_usage(seg).free < ROOM: raise meme.Later("The disk is almost full. Free 10 GB, then the film goes on by itself. Everything that is ready is kept")
        say(f"Drawing {sum(len(j['frames']) for j in jobs)} pictures.")
        try: Studio(pics(i), jobs, sink, say).run(workers())
        finally:
            for f in seg.glob(f"*.{os.getpid()}.part.mp4"): f.unlink()      # another run may be drawing too
    lst = out.with_suffix(".txt"); lst.write_text("".join(f"file '{f}'\n" for f in files))
    meme.ff("-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", out); lst.unlink()
    return files


def tidy(i, used):
    """When a film is finished the pieces of its older versions go away. Without this the disk fills up."""
    for f in (meme.WORK/i/"pieces").glob("*.mp4") if used else ():
        if str(f) not in used: f.unlink(missing_ok=True)


# --- sound ---
def deed(x):
    """What a raven or a pick does is heard: [(seconds after its word, sound, length)]."""
    n, a = x.get("n"), x["at"]; early = min(.95, max(0, a))
    if x["do"] == "peck": return [(k*x.get("every", .5), "crack" if x.get("hard") else "peck", .3) for k in range(n or 1) if a+k*x.get("every", .5) >= 0]      # the same moments as in animals.js
    return [] if a < 0 else {"land": [(-early, "wings", early)], "walk": [(0, "claws", x.get("for") or .35+(n or 4)/2.3)], "step": [(0, "claws", x.get("for") or .35+(n or 1)/2.3)], "hop": [(.45+.55*k, "claws", .1) for k in range(n or 1)], "swallow": [(.05, "peck", .2)], "bite": [(0, "frost", .25)],
                            "fit": [(x.get("for", 1.6), "clack", .3)], "sweep": [(.15, "wipe", .8)], "shake": [(.1, "ruffle", 1.0)]}.get(x["do"], [])


def cues(plan_):
    """What one sees, one hears. Read from the pictures, so a sound can never be at the wrong place."""
    out = []
    for k, sh in enumerate(plan_):
        q, t, add = sh["show"], sh["at"], lambda a, kind, d=.5: out.append([round(sh["at"]+a, 3), kind, d])
        if k and not q.get("calm"): add(0, "push")
        if q.get("fold"): add(q["fold"].get("at", 0), "unfold", .5); add(q["fold"]["until"], "fold", .3) if q["fold"].get("until") else None
        if "slip" in sh: add(sh["slip"], "slip")
        if "mend" in sh: add(.12, "slip"); add(sh["mend"], "mend")
        for x in sh.get("heads") or []: add(x["at"], "hit" if x.get("big") or x.get("stamp") else "label") if x["at"] > .3 or x["at"] > .1 and not x.get("big") else None      # words that jump into the picture are heard
        if q.get("sign") in OPEN and q["type"] == "opening": [add(*x) for x in OPEN[q["sign"]][1]]
        elif q["type"] == "opening": add(.05, "closer", 1.25); add(1.3, "clack"); add(1.36, "almost", 3.4); add(q.get("at", 3.0), "slip")      # the same moments as in kit.js
        if q.get("sign") in OPEN and q["type"] == "ending":
            add(1.5, "good")
            if q["sign"] == "goose": add(5.2, "feet", 1.6); add(8, "honk", .35); add(8.08, "spring", .4)
        elif q["type"] == "ending": add(.1, "almost", 1.5); add(1.5, "fit", 7); [add(*x) for x in ((2.05, "pop"), (8.2, "slip"), (9.7, "mend")) if q.get("look")]
        if q["type"] == "stage":
            goose = {c["id"] for c in q["cast"] if c["who"] == "goose"}; things = {p["id"]: p for p in q.get("props") or []}
            for a in q.get("acts") or []:
                do, long = a.get("do"), a.get("for")
                if do == "peek":                                   # he pops in like paper, and is gone with a zip
                    if a["at"] >= 0: before = [x.get("show", 560) for x in q["acts"] if x["who"] == a["who"] and x.get("do") == "peek" and x["at"] < a["at"]]; now = a.get("show", 560); add(a["at"], "zip" if now <= 1 else "paper" if not before or before[-1] <= 1 else "slide", .3) if not a.get("quiet") else None
                    continue
                if do in ("fly", "turn", "gone"):
                    if do == "fly": what, d = things[a["who"]].get("what"), long or 1; add(a["at"], "whistle" if a.get("fall") else "swish", d); add(a["at"]+d, "clonk" if what == "helmet" else "plop" if what == "walnut" and a.get("fall") else "tap") if a.get("fall") else None
                    continue
                if a["who"] in things: add(a["at"]+(.42 if do == "drop" else 0), {"drop": "hit", "pop": "hit" if things[a["who"]].get("what") == "bang" else "pop", "move": "move", "fall": "clatter", "build": "stones", "rise": "ray", "shake": "clatter"}.get(do, "label"), long or {"build": 3, "move": 1.4}.get(do, .6))
                elif do == "honk": add(a["at"], "honk", .35 if a.get("small") else .6)
                elif do == "flee":
                    add(a["at"], "bongo", .5); add(a["at"]+.5, "wipe", .7); has = next((x["hold"] for x in sorted(q["acts"], key=lambda x: -x["at"]) if x["who"] == a["who"] and "hold" in x and x["at"] <= a["at"]), next((c.get("hold") for c in q["cast"] if c["id"] == a["who"]), ""))
                    down = a["at"]+min(2.4, max(.8, sh["dur"]-a["at"]-1))+.4                          # the same line as falls() in cartoon.js
                    if has in ("spear", "flag", "fork") and down < sh["dur"]-.1: add(down, "clatter", .5)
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
            if "do" in x: [add(x["at"]+a, kind, d) for a, kind, d in deed(x) if x.get("sound") != "none"]; continue
            if "grow" in x and x["at"] >= 0 and x.get("sound") != "none": add(x["at"], "frost", min(x["for"], max(.2, sh["dur"]-x["at"])))
            add(x["at"], "rub" if "circle" in x else "break" if x.get("sound") == "break" else "feet" if x.get("part") in {p["id"] for p in q["parts"] if p.get("shape") == "person" and p.get("pose", "stand") == "stand"} else "claws" if x.get("part") in {p["id"] for p in q["parts"] if p.get("shape") == "raven"} else "move", min(x["for"], max(.2, sh["dur"]-x["at"]))) if x.get("sound") != "none" and set(x) & {"pos", "by", "circle", "size", "h", "sound"} else None
        for x in q.get("sparks") or []: add(x["at"], "crash", x["for"])
        for x in q.get("rays") or []: add(x["at"], "ray", x["for"])
        for x in (q.get("labels") or [])+(q.get("marks") or [])+(q.get("dims") or [])+(q.get("events") or [])+(q.get("disks") or []): add(x["at"], "bad" if x.get("tone") == "wrong" else "label")
        if q.get("wipe"): add(q["wipe"]["at"], "wipe", q["wipe"]["for"])
        if q["type"] == "scene" and q.get("photo"):
            add(q["photo"]["at"], "wipe", .7)
            for x in q["photo"].get("marks") or []: add(x["at"], "bad" if x.get("tone") == "wrong" else "label")
        if q["type"] == "share": add(q["cut"], "count", q.get("cutFor", 1.4)); add(q["lit"], "good")
        if q["type"] == "sizes": [add(x["at"], "move", x.get("for", 1.6)) for x in q["items"]]
        if q["type"] == "graph": [add(x["at"], "ray", x.get("for", 2)) for x in q["lines"]]
        if q["type"] == "list": [add(x.get("mark", x["at"]+.6), "good" if x["ok"] else "bad") for x in q["items"] if "ok" in x]
        if q["type"] == "number": add(q["at"], "count", q.get("for", 1.5)); add(q["at"]+q.get("for", 1.5), "hit")
        if q["type"] == "stripes": [add(x["aside"], "hit") for x in q["disks"] if "aside" in x]
    return sorted(out, key=lambda x: x[0])


def peak(f):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float((re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r) or ["-99"])[-1])


def sound(i, plan_, out):
    d = meme.WORK/i; dur = plan_[-1]["at"]+plan_[-1]["dur"]
    moods = [[s["at"], s["mood"]] for k, s in enumerate(plan_) if not k or s["mood"] != plan_[k-1]["mood"]]
    j, raw = d/f"_{out.stem}.json", d/f"_{out.stem}_raw.wav"
    j.write_text(json.dumps({"dur": dur, "key": brand().get("key", 0), "cartoon": bool(brand().get("cartoon")), "honk": geese(), "seed": int(hashlib.sha256(i.encode()).hexdigest()[:6], 16), "lines": [{"wav": s["wav"], "at": s["at"]+s["lead"], "cuts": s.get("cuts") or []} for s in plan_ if s["wav"]], "cues": cues(plan_), "moods": moods, "hush": [[s["at"], s["at"]+s["dur"]] for s in plan_ if s["show"]["type"] == "opening"]}))
    r = subprocess.run([py(), str(KIT/"sound.py"), str(j), str(raw)], capture_output=True, text=True, timeout=1800)
    if r.returncode: raise RuntimeError("the sound failed: "+r.stderr.strip()[-300:])
    loud = lambda f: float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
    up = -14-loud(raw)
    top, test = .78, d/f"_{out.stem}_peak.m4a"
    for _ in range(8):                         # the limiter takes a little away and the packing adds peaks, so measure the packed sound and correct
        meme.ff("-i", raw, "-af", f"volume={up:.2f}dB,aresample=192000,alimiter=limit={top:.3f}:level=disabled,aresample=48000", out)
        meme.ff("-i", out, "-c:a", "aac", "-b:a", "256k", test); off, over = -14-loud(out), peak(test)+1.6
        if abs(off) < .4 and over <= 0: break
        up += off if abs(off) >= .4 else 0
        if over > 0: top *= 10**(-(over+.1)/20)
    test.unlink()
    j.unlink(); raw.unlink()
    return json.loads(r.stdout.strip().splitlines()[-1])


# --- the whole film ---
def render(i, plan_, size, out, say=print):
    d = meme.WORK/i; pic, snd = d/f"_{out.stem}_pic.mp4", d/f"_{out.stem}.wav"
    made = draw(i, plan_, size, pic, say)
    say("Making the music and the sounds.")
    info = sound(i, plan_, snd)
    part = out.with_name("joining.mp4")
    meme.ff("-i", pic, "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", part)
    part.replace(out); pic.unlink(); snd.unlink()
    return {**info, "pieces": {str(f) for f in made or ()}}


def stand(x):
    """The upright version for phones: whatever has values of its own for it, in "tall", takes them."""
    if isinstance(x, dict):
        own = x.pop("tall", None)
        if isinstance(own, dict): x.update(own)
    for v in x.values() if isinstance(x, dict) else x if isinstance(x, list) else (): stand(v)
    return x


def upright(m, plan_):
    """The shots of the Short, as they are drawn for phones."""
    a, b = m["short"]["shots"]; return shift(plan_[a-1:b], True, len(plan_))


def shift(plan_, short=False, whole=None):
    t, out = 0.0, []
    for k, s in enumerate(plan_):
        s = {**copy.deepcopy(s), "at": round(t, 4), "first": k == 0, "last": k == len(plan_)-1}
        if short:
            if whole is None or len(plan_) < whole: s["wide"] = copy.deepcopy(s["show"])      # what the wide film shows at the same time: what waits outside of it must wait here too
            stand([s["show"], s["heads"]]); s.update(subs=subs(s), chapter="", note="" if s.get("note") == SCALED else s.get("note", ""))
        out.append(s); t += s["dur"]
    return out


def faults(f, plan_, size):
    """Only what a computer can measure."""
    p, bad = meme.probe(f), []
    if not p: return ["no finished video"]
    want = sum(s["dur"] for s in plan_)
    if (p["w"], p["h"]) != size: bad.append(f"wrong size {p['w']}x{p['h']}")
    if abs(p["dur"]-want) > .2: bad.append(f"it is {p['dur']:.1f} seconds long, not {want:.1f}")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-vf", "scale=640:-2,blackdetect=d=0.4:pix_th=0.04,freezedetect=n=0.002:d=3", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r):
        if float(b) < want-.2 and float(a) > .1: bad.append(f"black picture at {float(a):.1f} s")
    for a in re.findall(r"freeze_start: ([\d.]+)", r):
        s = next((s for s in reversed(plan_) if s["at"] <= float(a)), plan_[0]); bad.append(f"nothing moves in shot {s['n']} from {float(a):.1f} s")
    q = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); k = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    if not q or not -15.5 < float(q[-1]) < -12.8: bad.append(f"loudness is {q[-1] if q else '?'} instead of -14")
    if k and float(k[-1]) > -1.5: bad.append(f"the sound is too close to clipping ({k[-1]} dB)")
    return bad


def heard(i, plan_, say):
    """The free listener, when it is installed, compares every line with the script."""
    import difflib, story
    bad = []
    for s in plan_:
        f = Path(s["wav"]).with_suffix(".heard"); wrong = lambda: not re.search(r"\d", f.read_text(errors="replace")) and difflib.SequenceMatcher(None, "".join(flat(s["say"])), "".join(flat(f.read_text(errors="replace")))).ratio() < .82
        if not f.exists() or wrong():                     # an old note that does not fit may be cut: it is listened to once more
            w = story.hear(s["wav"])
            if w is None: return None
            keep(f, " ".join(x["word"] for x in w))
        if wrong(): bad.append(f"shot {s['n']}: the script says '{s['say'][:70]}', we hear '{f.read_text()[:70]}'")
    return bad


ROWS = (5, 6)      # so many shots stand on one sheet of test pictures: wide, upright


def moments(s):
    """Three moments of a shot for the checker. Together they show every label, title and arrow at least once, and what swings is seen far out, not in the middle where it looks straight. When he runs away the checker sees him run, not only the empty place behind him."""
    q, end, num = s["show"], s["dur"]-.4, lambda v, d: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else d
    base, spans = [min(end, max(.4, s["dur"]*k)) for k in (.3, .62, .95)], []
    f = next((a["at"] for a in q.get("acts") or [] if a.get("do") == "flee"), None)
    if f is not None: base = [min(base[0], max(.4, f-.3)), min(s["dur"]-.1, f+.3), base[2] if s["dur"]-f > 3 else min(s["dur"]-.1, f+.75)]
    runs = lambda c: 0 if f is None else (min(c) < f)+any(f < t < f+.5 for t in c)+(s["dur"]-f > 3 or any(f+.5 < t < f+1 for t in c))      # before, on the spot, on his way out
    for x in [*(s.get("heads") or []), *(y for k in ("labels", "dims", "marks", "rays", "bubbles") for y in q.get(k) or [])]:
        a, b = max(.4, num(x.get("at"), 0)+(num(x.get("for"), 0) if "pts" in x else 0)+.5), min(end, num(x.get("until"), 99)-.25)
        if any(x is y for k in ("labels", "dims", "rays") for y in q.get(k) or []): a, b = clear(q, a, b)
        if b >= a: spans.append((a, b))
    if q.get("type") == "scene" and q.get("photo"):
        p = q["photo"]
        for x in [p, *(p.get("marks") or [])]: a, b = num(x.get("at"), 0)+.9, min(end, num(x.get("until"), 99)-.25, num(p.get("until"), 99)-.25); spans += [(a, b)]*(3 if x is p else 1) if b >= a else []      # the checker must see the photo
    sees = lambda c: sum(any(a <= t <= b for t in c) for a, b in spans); some = sorted({round(t, 2) for t in [*base, *(t for a, b in spans[:14] for t in (a, (a+b)/2, b))]})
    best = list(max(itertools.combinations(some, 3), key=lambda c: (runs(c), sees(c), min(c[1]-c[0], c[2]-c[1]) >= .5, -sum(abs(x-y) for x, y in zip(c, base))), default=base))
    v = next((v for v in q.get("moves") or [] if isinstance(v.get("swing"), dict)), None)
    for k, t in enumerate(best) if v else []:
        a, e = num(v.get("at"), 0), num(v["swing"].get("every"), 2)
        if a < t < a+num(v.get("for"), 99): u = a+e/4+max(0, round((t-a-e/4)/(e/2)))*e/2; new = [*best[:k], u, *best[k+1:]]; best = new if .4 <= u <= end and sees(new) >= sees(best) else best
    return sorted(best)


def sheet(i, plan_, only=(), say=print, tall=False):
    """Three moments of every shot, side by side, with the shot number. The upright ones for phones stand in a folder of their own, two shots in a line."""
    from PIL import Image, ImageDraw
    d = meme.WORK/i/"look"/("phone" if tall else ""); shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    use = [s for s in plan_ if not only or s["n"] in only]
    warn = stills(i, [(s, t, d/f"{s['n']:03d}_{k}.jpg") for s in use for k, t in enumerate(moments(s))], TALL if tall else BIG, say)
    warn += [x for x in reading(plan_) if not only or int(re.match(r"shot (\d+)", x)[1]) in only]
    out, per, (row, w, h) = [], ROWS[tall], (2, 320, 569) if tall else (1, 640, 360)
    for a in range(0, len(use), per):
        part = use[a:a+per]; im = Image.new("RGB", (w*3*row, (h+30)*-(-len(part)//row)), "white"); dr = ImageDraw.Draw(im)
        for r, s in enumerate(part):
            x, y = r % row*w*3, r//row*(h+30); dr.text((x+8, y+3), f"shot {s['n']}   {s['at']:.0f} s   {s['say'][:120//row]}", fill="black", font=meme.font(18))
            for k in range(3): im.paste(Image.open(d/f"{s['n']:03d}_{k}.jpg").resize((w, h), Image.LANCZOS), (x+k*w, y+30))
        f = d/f"sheet{len(out)+1}.jpg"; im.save(f, quality=88); out.append(f)
    return out, warn


HOLLOW = "the picture is nearly empty"


def hollow(i, plan_, only=(), tall=False, step=.2, least=.7):
    """Drawn scenes in which one sees only background above the words for a while: the camera flies through nothing, or the thing is gone. Measured on small pictures, twice each: with everything, and with nothing in it."""
    from PIL import Image, ImageChops
    size, part = ((180, 320), .72) if tall else ((320, 180), .8); bad = []
    with tempfile.TemporaryDirectory() as d:
        d, want, look_ = Path(d), [], []
        for s in plan_:
            q = s["show"]
            if q.get("type") != "scene" or only and s["n"] not in only: continue
            full = {**{k: v for k, v in s.items() if k not in ("slip", "mend", "note")}, "subs": [], "heads": [], "show": {k: v for k, v in q.items() if k not in ("photo", "labels", "dims")}}
            bare = {**full, "show": {**full["show"], "parts": [{"id": "dot", "shape": "ball", "mat": "dark", "r": .0001, "pos": [0, -900, 0]}], "moves": [], "rays": []}}; P, T = q.get("photo"), []
            for k in range(int((s["dur"]-.3)/step)):
                t = .2+k*step
                if P and P["at"]-.1 <= t <= (P.get("until") or 1e9)+.6: continue      # a photo covers the drawing
                T.append(t); want += [(full, t, d/f"{s['n']}_{k}a.jpg"), (bare, t, d/f"{s['n']}_{k}b.jpg")]; look_.append((s, t, k))
        if want: stills(i, want, size, check=False)
        gone = collections.defaultdict(list)
        for s, t, k in look_:
            a, b = (Image.open(d/f"{s['n']}_{k}{x}.jpg").convert("L") for x in "ab"); h = ImageChops.difference(a, b).crop((0, 0, size[0], int(size[1]*part))).histogram()
            if sum(h[14:]) < .01*sum(h): gone[s["n"]].append((s, t))
        for n, G in gone.items():
            best = run = [G[0]]
            for x in G[1:]: run = [*run, x] if x[1]-run[-1][1] < step*1.5 else [x]; best = max(best, run, key=len)
            s, t, long = best[0][0], best[0][1], len(best)*step
            if long >= least: said = next((x["text"] for x in s.get("subs") or [] if x["a"] <= t+long/2 <= x["b"]), ""); bad.append(f"shot {n}: {HOLLOW} for {long:.1f} seconds{f', while one hears: {said}' if said else ''}. Above the words there is only background. Keep the thing in the picture until the next one is there, or put the two places closer together")
    return bad


class Unusable(RuntimeError):
    """These photos can never be used, {name: why}. The film can go on without them."""
    def __init__(self, lost): self.lost = lost; super().__init__("pictures can not be used. "+"; ".join(f"{n}: {w}" for n, w in lost.items())[:600])


def photos(s):
    """The photos of one shot: its own picture, a second one after a wipe, or one that goes over a drawing."""
    q = s["show"]; return [k for k in ([q.get("img"), q.get("then")] if q.get("type") == "photo" else [(q.get("photo") or {}).get("img")] if q.get("type") == "scene" else []) if k]


def shown(m):
    """The photos that the film really shows. A cartoon shows none, whatever the Researcher found."""
    return {k for _, s in shots(m) for k in photos(s)}


def load(u, say=print, waits=(3, 15, 60, 180)):
    """One photo from the web. The site says how long a program must wait, and a film does not stop for that. Very large files it gives only in its own ready-made size."""
    u = urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~")                                      # a name with other letters
    for w in (*waits, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "personal-video-maker/1.0"}), timeout=90) as r:
                b = r.read(80_000_001); full = str((getattr(r, "headers", None) or {}).get("Content-Length") or "")
                if full.isdigit() and len(b) < min(int(full), 80_000_001): raise http.client.IncompleteRead(b[:0], int(full)-len(b))      # cut in the middle: Python does not say so by itself, and half a photo looks like a bad one
                return b
        except (OSError, http.client.HTTPException) as e:
            code, more = getattr(e, "code", None), str((getattr(e, "headers", None) or {}).get("Retry-After", "")); more = int(more) if more.isdigit() else 0
            if w is None or code not in (None, *BUSY) or isinstance(e, http.client.InvalidURL): raise
            big = re.fullmatch(r"(https://upload\.wikimedia\.org/wikipedia/[\w-]+)/(\w/\w\w)/([^/?]+)", u)
            if code == 429 and more > 120 and big: tif = re.search(r"\.tiff?$", big[3], re.I); u = f"{big[1]}/thumb/{big[2]}/{big[3]}/{'lossy-page1-' if tif else ''}3840px-{big[3]}{'.jpg' if tif else ''}"
            else: w = max(w, min(more, 600))
        if w > 3: say(f"The picture site wants a pause. I ask again in {w} seconds.")
        time.sleep(w)


def half_photo(f):
    with open(f, "rb") as h: a = h.read(2); h.seek(max(0, f.stat().st_size-2)); return not a or a == b"\xff\xd8" and h.read(2) != b"\xff\xd9"


def pictures(i, m, say=print, waits=(3, 15, 60, 180)):
    """The real photos of the film. Only from places whose pictures are free to use, and only pictures. A busy site, no internet or a cut download only make the film wait."""
    from PIL import Image
    d = pics(i); d.mkdir(parents=True, exist_ok=True); lost, later, need, asked = {}, [], shown(m), False
    Image.MAX_IMAGE_PIXELS = 200_000_000
    for n, p in (m.get("pictures") or {}).items():
        if n not in need: continue
        if not re.fullmatch(r"[\w-]{1,60}", n) or not p.get("credit"): lost[n] = "needs a simple name and a credit"; continue
        if (d/n).exists() and not half_photo(d/n): continue
        u = urllib.parse.urlsplit(str(p.get("url")))
        if u.scheme != "https" or u.hostname not in PHOTO_HOSTS: lost[n] = "only NASA and Wikimedia pictures are allowed"; continue
        if asked: time.sleep(2)                                # one after the other, with a breath between
        asked = True
        try: b = load(p["url"], say, waits)
        except (OSError, http.client.HTTPException) as e:
            if getattr(e, "code", None) in (None, *BUSY) and not isinstance(e, http.client.InvalidURL): later.append(f"{n}: {e}")
            else: lost[n] = str(e)
            continue
        tmp = d/f"_{n}"; tmp.write_bytes(b)
        try:
            if len(b) > 80_000_000: raise ValueError("it is too large")
            im = Image.open(tmp).convert("RGB"); im.thumbnail((4600, 4600))
            if p.get("crop"): x, y, w, h = p["crop"]; im = im.crop((int(x*im.width), int(y*im.height), int((x+w)*im.width), int((y+h)*im.height)))
            if min(im.size) < 500: raise ValueError(f"it is too small: {im.size}")
        except (OSError, ValueError, Image.DecompressionBombError) as e: lost[n] = str(e); continue
        finally: tmp.unlink(missing_ok=True)
        im.save(tmp, "JPEG", quality=94); tmp.replace(d/n); say(f"Loaded picture {n}.")
    if lost: raise Unusable(lost)
    if later: raise meme.Later("the site with the real photos does not answer at the moment. The film waits and goes on by itself, everything that is ready is kept. "+"; ".join(later)[:300])


SENTENCE = re.compile(r"\b(is|are|was|were|has|had|have|does|do|did|can|could|would|may|might|must|will|shows?|stands?|means?|comes?|came|looks?|looked|gives?|gave|lies|lay|made|took|moves?|moved|began|knows?|knew|says?|said)\b", re.I)


def noted(m, short=False):
    """What stands small under the drawings of the wide film. An upright picture has no room for letters that one can read on a phone, so there the text under the video says it (filmbrain.py puts it into the text of the short)."""
    every = [s for _, s in shots(m)]; p = (m.get("short") or {}).get("shots"); every = every[p[0]-1:p[1]] if short and p else every
    said = [re.fullmatch(r"(?:drawing(?:, (not to scale))?[.,]\s*)?(.*?)[.\s]*", " ".join(str(s["note"]).split())+".", re.I) for s in every if s.get("note") and s["show"].get("type") != "photo"]
    own = list(dict.fromkeys(x[:1].upper()+x[1:]+"." for g in said if g and g[2] for x in re.split(r"(?<=[a-z)])\.\s+(?=[A-Z])", g[2]))); part = [x for x in own if not x.startswith("Drawing of ") and (len(x.split()) < 4 or not SENTENCE.search(x))]
    own = [x for x in own if x not in part]                 # "The cap, cut open" is right under a drawing, but nobody understands it alone. The general sentence stands for it
    plain = bool(part) or any(g and g[1] for g in said) or any(s["show"].get("type") == "scene" and not s.get("note") for s in every)
    return "\n\n"+" ".join([*(["The drawings are not to scale."] if plain else []), *own])[:900] if plain or own else ""


def texts(m, plan_):
    """Title, description with the chapters and the sources, and subtitles for YouTube."""
    mmss = lambda t: f"{int(t//60)}:{int(t%60):02d}"
    marks = [(0, m["chapters"][0]["title"])]+[(s["at"], s["chapter"]) for s in plan_ if s["chapter"]]
    body = m["description"].strip()+("\n\nCHAPTERS\n"+"\n".join(f"{mmss(t)} {n}" for t, n in marks) if len(marks) > 2 else "")
    used = {n for _, s in shots(m) for n in s.get("src") or ()}      # only what the film really says something from. A source that nobody used is no source
    body += "\n\nSOURCES\n"+"\n".join(f"{k}. {s['title']} {s['url']}" for k, s in enumerate([s for n, s in enumerate(m["sources"], 1) if n in used] or m["sources"], 1))
    cr = sorted({p["credit"] for n, p in (m.get("pictures") or {}).items() if n in shown(m)})
    if m.get("quick"): body += noted(m)
    body += "\n\nDrawings, animation, music and sounds are made by this channel. The voice is made by a computer."+(f" Pictures: {'; '.join(cr)}." if cr else "")
    def lines(s):                                          # one or two lone words join the line before them, or the line after
        got = subs(s, 9); k = 0
        while k < len(got):
            x = got[k]
            if len(got) > 1 and (x["b"]-x["a"] < 1 or len(x["text"].split()) == 1):
                j = k-1 if k else 0; got[j:j+2] = [{"a": got[j]["a"], "b": got[j+1]["b"], "text": got[j]["text"]+" "+got[j+1]["text"]}]; k = max(0, j)
            else: k += 1
        return got
    f = lambda t: f"{int(t//3600):02d}:{int(t//60%60):02d}:{int(t%60):02d},{int(t%1*1000):03d}"
    rows = [(s["at"]+x["a"], s["at"]+x["b"], x["text"]) for s in plan_ for x in lines(s)]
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
    return hashlib.sha256((words_of(i)+stamp(json.dumps(meme.load(i)))).encode()).hexdigest()


def fresh(i, m=None):
    f = meme.WORK/i/"joined.txt"
    return (meme.WORK/i/"final.mp4").exists() and f.exists() and f.read_text() == words_of(i) and not meme.damaged(i)


def make(i, say=print):
    """True when the finished film waits for the owner."""
    m, d = meme.load(i), meme.WORK/i
    if check(m): raise RuntimeError("; ".join(check(m))[:900])
    d.mkdir(parents=True, exist_ok=True)
    pictures(i, m, say)
    p = plan(i, m, say)
    whole = dress(m, p, i, say)              # p stays as written: the short and the thumbnail count its shots
    bad = heard(i, [s for s in whole if s["wav"]], say)
    if bad: raise RuntimeError("the voice says it wrong: "+"; ".join(bad)[:600])
    say(f"The film is {p[-1]['at']+p[-1]['dur']:.0f} seconds long, with {len(p)} pictures.")
    up = m.get("quick") is True and m.get("short") and upright(m, p); up = up if up and len(up) == len(whole) else None      # a video of one minute is only seen upright, so it is only drawn upright
    def checked(plan_, size, f):
        """Renders and measures. A kept piece that can not be read is drawn again, once: that is no fault of the film."""
        x = render(i, plan_, size, f, say); say("Checking the finished film."); wrong = faults(f, plan_, size)
        if wrong and rotten(sorted(x.get("pieces", ()))): say("Some finished pieces were damaged. They are drawn again."); x = render(i, plan_, size, f, say); wrong = faults(f, plan_, size)
        return x, wrong
    if up and sum(s["dur"] for s in up) > 175: raise RuntimeError("the short is longer than 3 minutes")
    info, bad = checked(*((up, TALL) if up else (whole, BIG)), d/"film.mp4")
    if info["voice_over_bed"] < 6: bad.append(f"the music is too loud under the voice ({info['voice_over_bed']} dB)")
    if bad: (d/"faults.txt").write_text("\n".join(bad)); raise RuntimeError("the finished film has faults: "+"; ".join(bad)[:600])
    if up and not bad: shutil.copy2(d/"film.mp4", d/"_short.mp4"); (d/"_short.mp4").replace(d/"short.mp4")
    elif m.get("short"):
        say("Making the short.")
        q = upright(m, p)
        if sum(s["dur"] for s in q) > 175: raise RuntimeError("the short is longer than 3 minutes")
        x, wrong = checked(q, TALL, d/"short.mp4"); info["pieces"] = info.get("pieces", set()) | x.get("pieces", set()); bad += ["short: "+x for x in wrong]
    if m.get("thumb"):
        t = m["thumb"]; s = {**copy.deepcopy(p[t["shot"]-1]), "thumb": t["words"], "thumbTone": t.get("tone"), "first": True, "last": True, "heads": [], "subs": [], "note": "", "chapter": ""}
        s["show"]["labels"] = []
        if t.get("camera"): s["show"]["camera"] = t["camera"]
        if s["show"].get("parts"): s["show"]["parts"] = [x for x in s["show"]["parts"] if x.get("id") not in t.get("hide", [])]      # only a scene has parts
        stills(i, [(s, float(t.get("at", s["dur"]*.6)), d/"thumbnail.jpg")], check=False)
    body, srt = texts(m, whole)
    keep(d/"description.txt", body); keep(d/"subtitles.srt", srt)
    keep(d/"plan.json", json.dumps(whole, ensure_ascii=False))
    if bad: (d/"faults.txt").write_text("\n".join(bad)); raise RuntimeError("the finished film has faults: "+"; ".join(bad)[:600])
    (d/"faults.txt").unlink(missing_ok=True); (d/"approval.json").unlink(missing_ok=True); (d/"dropped.txt").unlink(missing_ok=True)
    (d/"film.mp4").replace(d/"final.mp4")
    keep(d/"pick.json", json.dumps({"take": f"film, {len(p)} shots", "from": 0, "to": 0, "sizes": {n: (d/n).stat().st_size for n in ("final.mp4", "short.mp4", "thumbnail.jpg") if (d/n).exists()}}))
    keep(d/"joined.txt", words_of(i))
    tidy(i, info.get("pieces"))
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
         "look": "A sheet of millimeter paper in daylight, brass and steel 3D drawings with real shadows, blue for what is right, red for the mistake, few big words, real NASA photos.",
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
        if k == "part": x.add_argument("a", type=int); x.add_argument("b", type=int)
        if k in ("look", "part"): x.add_argument("--tall", action="store_true", help="upright, as on a phone")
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
        elif o.cmd == "look": pictures(o.id, m, say); p = plan(o.id, m, say); f, w = sheet(o.id, shift(p, True) if o.tall else p, o.shots, lambda t: None, o.tall); print("\n".join([*(f"FIX   {x}" for x in w), *map(str, f)]))
        elif o.cmd == "part":
            pictures(o.id, m, say); q = shift(plan(o.id, m, say)[o.a-1:o.b], o.tall); f = meme.WORK/o.id/f"part_{o.a}_{o.b}{'_tall' if o.tall else ''}.mp4"
            print(render(o.id, q, TALL if o.tall else BIG, f, say)); print("Faults:", "; ".join(faults(f, q, TALL if o.tall else BIG)) or "none"); print(f)
        else: make(o.id, say)
    except (RuntimeError, subprocess.SubprocessError) as e:
        meme.die(str(e))
