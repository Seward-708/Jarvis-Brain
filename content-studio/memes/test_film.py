#!/usr/bin/env python3
"""Tests the film maker in a temporary copy: a stand-in voice and a stand-in Claude, real drawing when a browser is here. No network."""
import copy, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="filmtest_")); S = T/"studio/memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film"))
(T/"bin").mkdir()
HERE = Path(__file__).resolve().parent; mine = {}
if (HERE/"config.local.json").exists(): mine = json.loads((HERE/"config.local.json").read_text())
REAL = os.path.expanduser(mine.get("film_python") or str(HERE/".film/bin/python"))      # mixes the sound; without it the drawing part is skipped
(T/"bin/voice").write_text(f'''#!{sys.executable}
import json, os, subprocess, sys
if "voice.py" not in sys.argv[1]: os.execv({REAL!r}, [{REAL!r}, *sys.argv[1:]])
for x in json.load(sys.stdin):
    w = x["text"].split(); d = len(w)*.3
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=f=300:d={{d}}:r=24000",x["out"]],check=True)
    open(x["out"][:-4]+".json","w").write(json.dumps({{"dur": d, "words": [[a, n*.3, n*.3+.28] for n, a in enumerate(w)]}}))
''')
(T/"bin/claude").write_text(f'''#!{sys.executable}
import json, os, sys
p = sys.argv[-1] if len(sys.argv[-1]) > 200 else next((a for a in sys.argv if "You are" in a or "Read the picture" in a), "")+(sys.stdin.read() if not sys.stdin.isatty() else "")
T = {str(T)!r}; I = {{"caption": "Why did the bridge hum?", "title": "Why the bridge hummed", "description": "A true story. With sources.", "logline": "A bolt was loose and the wind played the bridge.", "question": "Why did it hum?", "cause": "one loose bolt", "turn": "it was found by ear", "links": ["https://a.org/1", "https://b.org/2"]}}
open(T+"/asked", "a").write(p[:60].replace("\\n", " ")+"\\n")
if "JUDGE" in p: print(json.dumps([{{"n": 0, "marks": {{k: 8 for k in ("question","cause","turn","people","sources","draw","fresh")}}, "problem": "p", "fix": "f"}}, {{"n": 1, "marks": {{k: 4 for k in ("question","cause","turn","people","sources","draw","fresh")}}, "problem": "p", "fix": "f"}}]))
elif "collect everything needed" in p: print(json.dumps({{"sources": [{{"title": "Report", "url": "https://a.org/1"}}], "facts": [{{"fact": "f", "src": [1], "sure": "certain"}}]*12, "how_it_works": "h", "pictures": {{}}, "open": []}}))
elif "FACT CHECKER" in p: print(json.dumps({{"ok": False, "wrong": [{{"say": "x", "why": "y", "better": "z"}}]}} if not os.path.exists(T+"/seen") else {{"ok": True, "wrong": []}})); open(T+"/seen", "w")
elif "WRITER of a film" in p: print(json.dumps({{"chapters": [{{"title": "One", "mood": "calm", "lines": [{{"say": "The loose bolt sings in the wind", "src": [1], "see": "a bolt"}}]*150}}], "thumb": "One loose bolt"}}))
elif "ANIMATOR" in p:
    ok = "had these faults" in p; print(json.dumps({{"title": "One", "mood": "calm", "shots": [{{"say": "The loose bolt sings in the wind", "src": [1], "show": {{"type": "scene", "parts": [{{"id": "b", "shape": "cyl", "mat": "steel", "r": .5, "h": 2}}], "camera": [{{"eye": [0, 2, 8], "look": [0, 0, 0]}}], "moves": [{{"part": "b", "at": "bolt sings" if ok else "never said", "spin": [0, 90, 0]}}]}}}}]*150}}))
elif "RESEARCHER" in p: print(json.dumps([I, {{**I, "caption": "A weak one"}}, {{"caption": "no sources"}}]))
''')
for f in ("voice", "claude"): (T/"bin"/f).chmod(0o755)
(S/"config.local.json").write_text(json.dumps({"film_python": str(T/"bin/voice"), "reviewer": str(T/"bin/claude"), "ltx": "/x", "model": "/m", "film_workers": 2, **({"browser": os.environ["FILM_BROWSER"]} if os.environ.get("FILM_BROWSER") else {})}))
os.environ.update(HOME=str(T), HERMES_HOME=str(T/".hermes"), PATH=f"{T/'bin'}:"+os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1"); os.environ.pop("MEME_CHANNEL", None)
sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; os.chdir(S)
for _ in range(2): opened = subprocess.run([sys.executable, "film.py", "start"], capture_output=True, text=True)      # twice: the second time changes nothing
os.environ["MEME_CHANNEL"] = "space"
import brain, channels, film, filmbrain, meme
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:600]}"), flush=True)
def fails(f, *a):
    try: f(*a); return ""
    except (Exception, SystemExit) as e: return str(e) or "failed"
quiet = lambda t: None
part = {"id": "b", "shape": "cyl", "mat": "steel", "r": .5, "h": 2}
def scene(say, **k): return {"say": say, "src": [1], "show": {"type": "scene", "parts": [part], "camera": [{"eye": [0, 2, 8], "look": [0, 0, 0]}], "moves": [{"part": "b", "at": "bolt", "by": [1, 0, 0]}], **k}}
F = {"kind": "film", "caption": "The bolt", "title": "The bolt", "description": "A true story.", "logline": "One bolt was loose.", "sources": [{"title": "Report", "url": "https://a.org/1"}],
     "chapters": [{"title": "One", "mood": "calm", "shots": [scene("One small bolt was loose", labels=[{"on": [0, 1, 0], "text": "Loose", "at": "loose", "dx": 150}]), {"say": "It was ten times too big here", "src": [1], "show": {"type": "sizes", "title": "Size", "items": [{"name": "Allowed", "value": 1, "label": "1", "at": "ten"}, {"name": "Found", "value": 10, "label": "10", "at": "big"}]}}]}],
     "thumb": {"shot": 1, "words": "One bolt", "tone": "wrong"}, "short": {"shots": [1, 2], "title": "The bolt", "description": "See the film. #x"}}
def bad(change):
    m = copy.deepcopy(F); change(m); return "; ".join(film.check(m))
s0 = lambda m: m["chapters"][0]["shots"][0]
try:
    ok("a complete film passes", film.check(F) == [], film.check(F))
    for name, ch, word in (("no source, no sentence", lambda m: s0(m).pop("src"), "sourc"), ("a source that is not in the list", lambda m: s0(m).update(src=[7]), "sourc"), ("a picture that waits for a word nobody says", lambda m: s0(m)["show"]["moves"][0].update(at="screw"), "screw"),
                           ("a move of something that is not there", lambda m: s0(m)["show"]["moves"][0].update(part="zz"), "zz"), ("facts still to check stop the film", lambda m: m.update(open=["the year"]), "the year"), ("an unknown shape", lambda m: s0(m)["show"]["parts"][0].update(shape="cat"), "cat")):
        ok("refuses: "+name, word in bad(ch), bad(ch))
    def twice(m): s0(m).update(slip="bolt"); m["chapters"].append({"title": "Two", "shots": [{**copy.deepcopy(s0(m))}]})
    ok("the picture slips once, on a word that is said", "slip only once" in bad(twice) and bad(lambda m: s0(m).update(slip="loose")) == "" and "never says" in bad(lambda m: s0(m).update(slip="rocket")))
    fake = [{"n": k+1, "at": 2.0*k, "dur": 2.0, "say": "x", "words": [["x", 0, 1]], "wav": "x.wav", "show": {"type": "number", "at": .5}, "chapter": "", "mood": "calm"} for k in range(3)]
    d3 = film.dress({"chapters": [{"title": "One", "shots": [1, 2]}, {"title": "Two", "shots": [3]}], "next": "x"*90}, fake); kinds = [s["show"]["type"] for s in d3]; kit = (film.KIT/"kit.js").read_text()
    ok("our opening comes after the first chapter, our closing at the end", kinds == ["number", "number", "opening", "number", "ending"] and d3[3]["at"] == 9.4 and d3[-1]["last"] and not d3[3]["last"] and d3[-1]["show"]["next"] == "" and len(fake) == 3, kinds)
    c = [(round(t-4, 2), k) for t, k, _ in film.cues(d3) if 4 <= t < 9.3]
    ok("the sounds of the opening fall on its pictures", (1.3, "clack") in c and (3.0, "slip") in c and "CLACK = 1.3, NAME = 3;" in kit, c)
    sp = channels.BASE/"space"
    ok("the space channel opens once and the cats only pause", channels.info("space")["kind"] == "film" and channels.active() == ["space"] and (S/"queue/job-interview.json").exists(), (channels.active(), opened.stdout+opened.stderr))
    hub = json.loads((sp/"queue/hubble.json").read_text()); ok("the first film waits in it, whole", film.check(hub) == [] and len(hub["chapters"]) == 7, film.check(hub))
    got = filmbrain.think(say=quiet); ok("ideas: only complete ones that the judge likes reach the owner", [x["caption"] for x in got] == ["Why did the bridge hum?"], got)
    i = brain.accept(got[0])
    ok("your yes puts it into the queue, script still to come", meme.problems(i) == [] and "chapters" not in meme.load(i), meme.problems(i))
    m = filmbrain.write(i, quiet); asked = (T/"asked").read_text()
    ok("research, script, fact check, repair, pictures, repair", len(film.shots(m)) == 150 and asked.count("FACT CHECKER") == 2 and asked.count("ANIMATOR") == 2 and asked.count("WRITER") == 2, asked)
    n = asked.count("\n"); filmbrain.write(i, quiet); ok("a finished script is not written again", (T/"asked").read_text().count("\n") == n)
    try: film.browser(); there = os.access(REAL, os.X_OK)
    except RuntimeError: there = False
    if not there: print("SKIP  drawing: run film.py setup first")
    if there:
        (meme.QUEUE/"bolt.json").write_text(json.dumps(F)); film.make("bolt", quiet); d = meme.WORK/"bolt"
        ok("makes film, short, thumbnail, texts and subtitles", all((d/f).stat().st_size > 60 for f in ("final.mp4", "short.mp4", "thumbnail.jpg", "description.txt", "subtitles.srt")) and meme.technical("bolt") == [], meme.technical("bolt"))
        t = meme.probe(d/"short.mp4"); ok("the short is upright", (t["w"], t["h"]) == (1080, 1920), t)
        ok("not in the upload folder before the owner's yes", fails(meme.pack, "bolt") and not (meme.READY/"bolt").exists())
        ok("a wrong name in the yes is refused", fails(meme.approve, "bolt", "approve other"))
        meme.approve("bolt", "approve bolt"); meme.pack("bolt"); names = {f.name for f in (meme.READY/"bolt").iterdir()}
        ok("after the yes everything for the upload is in one folder", {"bolt.mp4", "bolt-short.mp4", "thumbnail.jpg", "subtitles.srt", "text-to-paste.txt"} <= names, names)
        m = meme.load("bolt"); m["chapters"][0]["shots"][0]["say"] = "One big bolt was loose"; (meme.QUEUE/"bolt.json").write_text(json.dumps(m))
        ok("a changed script needs a new film and a new yes", not film.fresh("bolt") and not meme.approved("bolt"))
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)} of {len(res)} passed"); sys.exit(not all(res))
