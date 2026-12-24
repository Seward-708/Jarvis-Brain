#!/usr/bin/env python3
"""Tests the film maker in a temporary copy: a stand-in voice and a stand-in Claude, real drawing when a browser is here. No network."""
import copy, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="filmtest_")); S = T/"studio/memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", ".ownvoice"))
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
    def cartoon():
        # the cartoon channel: one man tells every story
        real_brand = film.brand; film.brand = lambda: next(k for k in film.brands.built() if k["id"] == "history")
        C = lambda: json.loads((film.KIT/"first-history/scotland.json").read_text()); q0 = lambda m, n=0: m["chapters"][0]["shots"][n]["show"]
        def cbad(ch): m = C(); ch(m); return " | ".join(film.check(m))
        ok("the first history video is complete", film.check(C()) == [], film.check(C()))
        for name, ch, word in (("a face that does not exist", lambda m: q0(m)["cast"][0].update(face="bored"), "face must be"), ("an act of somebody who is not there", lambda m: q0(m)["acts"][0].update(who="zz"), "known who"), ("a walk to nowhere", lambda m: q0(m)["acts"].append({"who": "me", "at": 1, "do": "walk"}), "needs to"),
                               ("a stage on which nothing happens", lambda m: (q0(m).pop("acts"), q0(m).pop("camera")), "nothing happens"), ("a place outside the map", lambda m: q0(m, 1)["spots"][0].update(lat=70), "outside the view"), ("a long bubble", lambda m: q0(m).update(bubbles=[{"who": "me", "at": 1, "text": "one two three four five six seven eight"}]), "at most 7"),
                               ("stories without him", lambda m: [q0(m, n)["cast"].pop(0) or q0(m, n).update(acts=[{"who": q0(m, n)["cast"][0]["id"], "at": 1, "do": "hop"}], labels=[], bubbles=[], talk=False) for n in (0, 2, 3)], "belongs in almost every one"), ("other kinds of pictures", lambda m: m["chapters"][0]["shots"][2].update(show={"type": "number", "value": 3, "text": "x", "at": 1}), "only stage and map")):
            ok("cartoon refuses: "+name, word in cbad(ch), cbad(ch))
        js = (film.KIT/"cartoon.js").read_text(); part = lambda a, b: js[js.index(a):js.index(b, js.index(a))]
        miss = [w for n, a, b in (("wear", "const WEAR", "export const FACES"), ("face", "export const FACES", "const ARMS"), ("arm", "const ARMS", "const NEAR"), ("what", "const THING", "export const thing"), ("place", "const PLACE", "function ridge"), ("sky", "const SKY", "const PLACE")) for w in film.STAGE[n] if w not in ("wave", "none") and not re.search(rf"[ {{]{w}:", part(a, b))]
        ok("everything the guide allows can be drawn", miss == [] and all(w in (film.KIT/"CARTOON.md").read_text() for v in film.STAGE.values() for w in v), miss)
        c = film.cues([{"at": 1.0, "dur": 5, "show": {"type": "stage", "cast": [{"id": "g", "who": "goose"}, {"id": "me", "who": "hero"}], "acts": [{"who": "g", "at": 1, "do": "honk"}, {"who": "me", "at": 1.5, "do": "flee"}]}}]); ok("the goose is heard, then his feet", [1.0+1, "honk"] == c[0][:2] and [2.5, "bongo"] in [x[:2] for x in c], c)
        ok("the team reads the cartoon guide on this channel only", filmbrain.guide().startswith("# How a cartoon") and "three" not in filmbrain.example()[:5]); film.brand = real_brand; ok("and the film guide on the others", filmbrain.guide().startswith("# How a film"))
    cartoon()
    def moves():
        # his jump and his run away: the pictures, the sounds and the goose behind him
        st = lambda acts, hold="spear", **me: {"type": "stage", "cast": [{"id": "g", "who": "goose", "x": .8, "look": "left"}, {"id": "me", "who": "hero", "x": .4, "hold": hold, **me}], "acts": acts}
        honk, jump, run = {"who": "g", "at": 1, "do": "honk"}, {"who": "me", "at": 1, "do": "jump"}, {"who": "me", "at": 2, "do": "flee"}
        def after(*acts, **me): q = st([dict(a) for a in acts], **me); film.after_him(q); return [(a["at"], a["to"]) for a in q["acts"] if a["do"] == "chase"]
        ok("a goose that honked runs after him, to the same side", after(honk, run) == [(2.79, -.35)] and after(honk, run, look="left") == [(2.79, 1.35)] and after(honk, {"who": "me", "at": 1.2, "do": "run", "to": .2}, run) == [(2.79, 1.35)], after(honk, run))
        ok("but not a goose that was quiet or has something else to do", after(run) == [] and after(honk, run, {"who": "g", "at": 3, "do": "peck"}) == [] and after(honk, jump) == [])
        ok("only the goose can chase", "only the goose" in " ".join(film.check_stage(st([{"who": "me", "at": 1, "do": "chase"}]))) and film.check_stage(st([honk, run, {"who": "g", "at": 3, "do": "chase"}])) == [])
        c = [x[:2] for x in film.cues([{"at": 1.0, "dur": 6, "show": st([honk, jump, run])}])]; js = (film.KIT/"cartoon.js").read_text()
        ok("each sound falls on its picture: he takes off, he runs, he is gone, the spear hits the ground", all(x in c for x in ([2.08, "spring"], [3.0, "bongo"], [3.5, "wipe"], [5.8, "clatter"])) and "Math.min(2.4, Math.max(.8, left - 1))" in js and "SPOT = .5" in js, c)
        ok("without a spear nothing falls", "clatter" not in [x[1] for x in film.cues([{"at": 1.0, "dur": 6, "show": st([honk, run], "")}])] and "clatter" not in [x[1] for x in film.cues([{"at": 1.0, "dur": 6, "show": st([{"who": "me", "at": 1.5, "hold": ""}, run])}])])
        m, real = json.loads((film.KIT/"first-history/scotland.json").read_text()), film.voice; film.voice = lambda i, m, say=print: [("x.wav", {"dur": len(s["say"].split())*.3, "words": [[w, k*.3, k*.3+.28] for k, w in enumerate(s["say"].split())]}) for _, s in film.shots(m)]
        p = film.plan("scotland", m, quiet); film.voice = real; x = p[-1]; away = next(a["at"] for a in x["show"]["acts"] if a.get("do") == "flee")
        ok("the last joke gets its time, and the goose comes along", x["dur"]-away > 2.35 and "chase" in [a.get("do") for a in x["show"]["acts"]] and all(b["at"] == round(a["at"]+a["dur"], 4) or abs(b["at"]-a["at"]-a["dur"]) < .001 for a, b in zip(p, p[1:])), (x["dur"], away))
        a = film.moments(x); ok("the picture checker sees him run, and a long empty stage too", 0 < a[1]-away < .5 < a[2]-away < 1 and a[0] < away and film.moments({"dur": 8, "show": {"acts": [run]}})[2] == 7.6 and film.moments({"dur": 10, "show": {}}) == [3, 6.2, 9.5], (a, away))
    moves()
    sp = channels.BASE/"space"
    ok("the space channel opens once and the cats only pause", channels.info("space")["kind"] == "film" and channels.active() == ["space"] and (S/"queue/job-interview.json").exists(), (channels.active(), opened.stdout+opened.stderr))
    hub = json.loads((sp/"queue/hubble.json").read_text()); ok("the first film waits in it, whole", film.check(hub) == [] and len(hub["chapters"]) == 7, film.check(hub))
    got = filmbrain.think(say=quiet); ok("ideas: only complete ones that the judge likes reach the owner", [x["caption"] for x in got] == ["Why did the bridge hum?"], got)
    i = brain.accept(got[0])
    ok("your yes puts it into the queue, script still to come", meme.problems(i) == [] and "chapters" not in meme.load(i), meme.problems(i))
    m = filmbrain.write(i, quiet); asked = (T/"asked").read_text()
    ok("research, script, fact check, repair, pictures, repair", len(film.shots(m)) == 150 and asked.count("FACT CHECKER") == 2 and asked.count("ANIMATOR") == 2 and asked.count("WRITER") == 2, asked)
    n = asked.count("\n"); filmbrain.write(i, quiet); ok("a finished script is not written again", (T/"asked").read_text().count("\n") == n)
    # the own voice, with a stand-in for VoxCPM2 and for the listener
    import brands, story; real_kits, real_hear = brands.kits, story.hear
    o = film.OWN/"bin"; o.mkdir(parents=True); (o/"python").write_text(f'''#!{sys.executable}
import json, subprocess, sys
from pathlib import Path
q = json.load(sys.stdin); T = {str(T)!r}; r = Path(q["ref"]); open(T+"/own", "a").write(json.dumps(q)+"\\n")
if not r.exists(): r.parent.mkdir(parents=True, exist_ok=True); r.write_text(q["sound"]+str(q["seed"]))
for x in q["lines"]:
    w = x["text"].split(); subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=f=300:d={{len(w)*.3}}:r=48000",x["out"]],check=True)
    open(x["out"][:-4]+".json","w").write(json.dumps({{"dur": len(w)*.3, "words": [[a, n*.3, n*.3+.28] for n, a in enumerate(w)]}}))
'''); (o/"python").chmod(0o755)
    mine_ = {"voice": "own", "sound": "An old man with a low voice"}; brands.kits = lambda: [{**k, **mine_} if k["id"] == "space" else k for k in real_kits()]
    (meme.QUEUE/"v.json").write_text(json.dumps(F)); V = lambda: film.voice("v", meme.load("v"), quiet); jobs = lambda: [json.loads(x) for x in (T/"own").read_text().splitlines()] if (T/"own").exists() else []
    ok("without the own voice the maker says how to get it", "setup --own" in " ".join(film.ready()) and "not installed" in fails(V)); (film.OWN/"ready").touch(); real_l, film.listener = film.listener, lambda: True
    turn = {}
    def hear(f):
        k = Path(f).stem.split("-")[0]; turn[k] = turn.get(k, 0)+1; first = json.loads(Path(f).with_suffix(".json").read_text())["words"]
        return [{"word": "nonsense", "from": 0, "to": 1}] if turn[k] == 1 and first[0][0] == "One" else [{"word": "bolts" if w == "bolt" else w.lower(), "from": s+.1, "to": e+.1} for w, s, e in first]
    story.hear = hear; r = V(); j = jobs()
    ok("a line that is spoken wrong is spoken again, the others are not", len(r) == len(film.shots(F)) and len(j) == 3 and [len(x["lines"]) for x in j] == [0, len(r), 1] and j[1]["lines"][0]["seed"] != j[2]["lines"][0]["seed"], [len(x["lines"]) for x in j])
    w = r[0][1]["words"]; ok("the pictures follow the words that were heard, and unheard words keep their place", [x[0] for x in w] == s0(F)["say"].split() and abs(w[1][1]-.4) < .01 and w[1][2] <= w[2][1]+.001 <= w[3][1]+.002, w)
    ok("the listener's words are kept for the check of the whole film", all(f.with_suffix(".heard").exists() for f, _ in r) and not list(r[0][0].parent.glob("*-?.wav")))
    V(); ok("a finished line is not spoken twice", len(jobs()) == 3)
    mine_["sound"] = "A young woman with a bright voice"; r2 = V(); ok("other words for the sound make a new voice", r2[0][0] != r[0][0] and "young woman" in jobs()[-1]["sound"], jobs()[-1])
    say_ = []; film.samples(say=say_.append); a = film.SPOKEN/"space-own.m4a"; ok("both voices can be compared by ear", a.exists() and (film.SPOKEN/"space-free.m4a").exists() and set(brands.sounds("space")) == {"free", "own"} and not list(film.SPOKEN.glob("new-*")), say_)
    old = (film.SPOKEN/"space.wav").read_text(); film.samples(again=True, say=quiet); ok("another own voice on request", (film.SPOKEN/"space.wav").read_text() != old); ok("the voice before is put aside, not deleted", (film.SPOKEN/"space-before-2.wav").read_text() == old and (film.SPOKEN/"space-before-1.wav").exists())
    note = film.SPOKEN/"space.json"; note.write_text(json.dumps({**json.loads(note.read_text()), "locked": True, "sound": "other words"})); old = (film.SPOKEN/"space.wav").read_text(); film.own_ref(); ok("a voice the owner chose stays when the words about it change", (film.SPOKEN/"space.wav").read_text() == old and json.loads(note.read_text())["locked"])
    (meme.QUEUE/"v.json").write_text(json.dumps({**F, "voice": "bm_george", "voice_wish": True})); n = len(jobs()); V(); ok("another voice for one film only stays possible", len(jobs()) == n)
    brands.kits, story.hear, film.listener = real_kits, real_hear, real_l; (meme.QUEUE/"v.json").unlink(); shutil.rmtree(meme.WORK/"v", ignore_errors=True)
    # the owner's own idea, made fast: one minute on a channel of long films
    import story; asked, real_ask = [], filmbrain.brain.ask; I = {**{q: got[0][q] for q in filmbrain.IDEA if q in got[0]}, "caption": "The bolt that sang"}; lost = []
    def quick_ask(p, *a, **k):
        asked.append(p)
        if "Find 1 true stories" in p: return [] if lost else [I]
        if "JUDGE" in p: return [{"n": 0, "marks": {q: 5 for q in ("question", "cause", "turn", "people", "sources", "draw", "fresh")}, "problem": "p", "fix": "f"}]
        if "collect everything needed" in p: return {"sources": [{"title": "Report", "url": "https://a.org/1"}], "facts": [{"fact": "f", "src": [1], "sure": "certain"}]*6, "how_it_works": "h", "pictures": {}, "open": []}
        if "FACT CHECKER" in p: return {"ok": True, "wrong": []}
        if "WRITER of a film" in p: return {"chapters": [{"title": "One", "mood": "calm", "lines": [{"say": "The loose bolt sings in the wind and nobody hears it at first because the river below is louder", "src": [1], "see": "a bolt"}]*10}], "thumb": "One loose bolt"}
        return {"title": "One", "mood": "calm", "shots": [scene("The loose bolt sings in the wind and nobody hears it at first because the river below is louder", show={**scene("x")["show"], "moves": [{"part": "b", "at": "bolt", "by": [1, 0, 0]}]})]*10}
    filmbrain.brain.ask = quick_ask; before = brain.read(meme.WORK/"ideas.json", [])
    i = story.idea("a bolt that sang", quiet); m = filmbrain.write(i, quiet)
    ok("your own idea becomes a one minute video on a film channel, without a second question", m.get("quick") is True and len(m["chapters"]) == 1 and m["short"]["shots"] == [1, 10] and "165 to 185" in "".join(asked) and "whole story is on the channel" not in m["short"]["description"], m.get("short"))
    ok("it goes to YouTube and TikTok as a Short, and leaves no idea or note behind", meme.places(i) == ("youtube", "tiktok") and meme.places("hubble")[0] == "film" and brain.read(meme.WORK/"ideas.json", []) == before and brain.read(meme.WORK/"typed.json", []) == [])
    lost.append(1); ok("an idea without a true story is not invented, and your words are kept", "no true story" in fails(story.idea, "a bolt that flew to Mars", quiet) and brain.read(meme.WORK/"typed.json", []) == ["a bolt that flew to Mars"])
    filmbrain.brain.ask = real_ask; filmbrain.QUICK = False; story.typed(done="a bolt that flew to Mars")
    try: film.browser(); there = os.access(REAL, os.X_OK)
    except RuntimeError: there = False
    if not there: print("SKIP  drawing: run film.py setup first")
    if there:
        def top(acts, times, dur=6.0, hold=""):                       # how high the highest dark line of each picture is: 0 is the top, 1 the bottom
            q = {"type": "stage", "place": "blank", "talk": False, "cast": [{"id": "me", "who": "hero", "x": .5, "face": "calm", "hold": hold}], "acts": acts}; out = []
            film.stills("moves", [({"n": 1, "at": 0, "dur": dur, "show": q, "heads": [], "words": [], "note": "", "chapter": "", "mood": "calm", "first": False, "last": False}, t, T/f"m{k}.jpg") for k, t in enumerate(times)], (960, 540), quiet)
            for k in range(len(times)):
                b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(T/f"m{k}.jpg"), "-vf", "scale=960:540,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout; out.append(next((y for y in range(540) if min(b[y*960:(y+1)*960]) < 50), 540)/540)
            return out
        s, duck, air, land, end = top([{"who": "me", "at": 1, "do": "jump"}], (.6, 1.05, 1.2, 1.42, 2.4)); ok("he ducks, flies, lands on bent knees and stands again", duck-s > .02 and s-air > .03 and land-s > .02 and abs(end-s) < .01, (s, duck, air, land, end))
        a, b, c = top([{"who": "me", "at": 1, "do": "flee"}], (.6, 3.0, 4.9), hold="spear"); ok("the spear stands there alone, and falls when he is gone", abs(a-b) < .02 and c > .75, (a, b, c))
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
