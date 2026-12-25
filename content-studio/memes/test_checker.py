#!/usr/bin/env python3
"""Tests the writers' room and the checker of the films in a temporary copy, with stand-ins for Claude and the voice. The last part draws some pictures when a browser is here. No network."""
import copy, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="checkertest_")); S = T/"studio/memes"; HERE = Path(__file__).resolve().parent
shutil.copytree(HERE, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", ".ownvoice"))
(T/"bin").mkdir()
(T/"bin/voice").write_text(f'''#!{sys.executable}
import json, subprocess, sys
for x in json.load(sys.stdin):
    w = x["text"].split(); d = len(w)*.3
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=f=300:d={{d}}:r=24000",x["out"]],check=True)
    open(x["out"][:-4]+".json","w").write(json.dumps({{"dur": d, "words": [[a, n*.3, n*.3+.28] for n, a in enumerate(w)]}}))
''')
(T/"bin/claude").write_text(f"#!{sys.executable}\nimport time\nopen({str(T/'thinks')!r}, 'w').close(); time.sleep(60)\n")
for f in ("voice", "claude"): (T/"bin"/f).chmod(0o755)
(S/"config.local.json").write_text(json.dumps({"film_python": str(T/"bin/voice"), "reviewer": str(T/"bin/claude"), "ltx": "/x", "model": "/m", "film_workers": 2, **({"browser": os.environ["FILM_BROWSER"]} if os.environ.get("FILM_BROWSER") else {})}))
os.environ.update(HOME=str(T), HERMES_HOME=str(T/".hermes"), PATH=f"{T/'bin'}:"+os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1"); os.environ.pop("MEME_CHANNEL", None)
sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; os.chdir(S)
subprocess.run([sys.executable, "film.py", "start"], capture_output=True, text=True); os.environ["MEME_CHANNEL"] = "space"
import brain, film, filmbrain, meme
strange = film.strange; film.strange = lambda m, **k: [x for x in strange(m) if '"bright"' not in x]      # the drawings of this test count their versions under a name that no real drawing has
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:700]}"), flush=True)
def fails(f, *a, **k):
    try: f(*a, **k); return ""
    except (Exception, SystemExit) as e: return f"{type(e).__name__}: {e}"
def tried(name, f):
    """One group of tests. An error in it is one FAIL, and the next group still runs."""
    try: f()
    except Exception as e:
        import traceback; ok(name, False, f"{type(e).__name__}: {e} | "+" < ".join(f"{x.name}:{x.lineno}" for x in reversed(traceback.extract_tb(e.__traceback__)[-4:])))
    finally:
        for k, v in REAL.items(): setattr(*k, v)
quiet, told = (lambda t: None), []
Tired = brain.Tired
class Away(getattr(brain, "Away", Tired)): pass
REAL = {(film, k): getattr(film, k) for k in ("pictures", "plan", "sheet", "upright", "hollow", "check", "make", "brand", "stamp")}
REAL.update({(filmbrain, k): getattr(filmbrain, k) for k in ("toon", "QUICK", "write", "look") if hasattr(filmbrain, k)}); REAL.update({(brain, k): getattr(brain, k) for k in ("ask", "once")}); REAL[(brain.helper, "tell")] = brain.helper.tell
WORDS = "bolt wheel tower river engine window bridge hammer signal garden copper lantern rocket mirror ladder anchor".split()
line = lambda n: f"Here the {WORDS[n-1]} moves for a long time and everybody looks at it"
def shot(n, **k): return {"say": line(n), "src": [1], "show": {"type": "scene", "parts": [{"id": "b", "shape": "cyl", "mat": "steel", "r": .5, "h": 2}], "camera": [{"eye": [0, 2, 8], "look": [0, 0, 0]}], "moves": [{"part": "b", "at": WORDS[n-1], "by": [1, 0, 0]}], **k}}
def new(i, n=3, parts=1, **k):
    shutil.rmtree(meme.WORK/i, ignore_errors=True); L = [shot(x) for x in range(1, n+1)]; per = -(-n//parts); told.clear()
    m = {"kind": "film", "caption": "The bolt", "title": "The bolt", "description": "A true story.", "logline": "One bolt was loose.", "sources": [{"title": "Report", "url": "https://a.org/1"}],
         "chapters": [{"title": f"Part {c+1}", "mood": "calm", "shots": L[c*per:(c+1)*per]} for c in range(parts)], "thumb": {"shot": 1, "words": "One bolt", "tone": "wrong"}, "short": {"shots": [1, per], "title": "The bolt", "description": "See the film. #x"}, "quick": parts == 1, **k}
    filmbrain.save(i, m); brain.write(filmbrain.notes(i), {"sources": m["sources"], "facts": [{"fact": "The bolt was loose in 1932.", "src": [1]}], "how_it_works": "h", "pictures": {}}); return i
said = lambda i: [s for _, s in film.shots(meme.load(i))]
file = lambda i, f, e=None: brain.read(meme.WORK/i/f, e)
class Room:
    """A stand-in for Claude. eyes: {number of the shot: [remark or None for each look]}; every new drawing gets another place, so that it is another picture."""
    def __init__(self, eyes=None, warn=None, tired=0): self.eyes, self.warn, self.looks, self.draws, self.other, self.n, self.tired = eyes or {}, warn or {}, [], [], [], 0, tired
    def ask(self, p, *a, **k):
        if p.startswith("Read the picture"):
            self.looks.append(p); out = []
            for n in map(int, re.findall(r"(?m)^shot (\d+): ", p.split("For every shot ask")[0])):
                x = self.eyes.get(n); x = x(n) if callable(x) else x.pop(0) if x else None
                if x: out.append({"shot": n, "why": "the hose is thin", "fix": "make it thick", "say": "The hose is thin", **x})
            return {"weak": out}
        if "You are the ANIMATOR" in p:
            self.draws.append(p)
            if self.tired and len(self.draws) >= self.tired: raise Away("No internet.")
            some = [x for x in json.loads(re.search(r"THE CHAPTER: [^\n]*\n(\[.*\])\n", p)[1])]; self.n += 1
            return {"title": "x", "mood": "calm", "shots": [self.draw(x) for x in some]}
        self.other.append(p); return self.answer(p) if hasattr(self, "answer") else {"ok": True, "wrong": []}
    def draw(self, x): n = next(k for k in range(1, 17) if line(k) == x["say"]); s = shot(n); s["show"]["bright"] = self.n; return s
    def on(self):
        film.pictures, film.plan, film.upright, film.hollow = (lambda *a: None), (lambda *a: []), (lambda *a: []), (lambda *a: [])
        self.sheets = []; film.sheet = lambda i, p, only, say, tall=False: (self.sheets.append((only, tall)) or [meme.WORK/i/f"sheet{k+1}.jpg" for k in range(-(-len(only)//film.ROWS[tall]))], [f"shot {n}: {w}" for n, w in self.warn.items() if n in only and not said_plain(self.at, n)])
        brain.ask = self.ask; return self
    def look(self, i): self.at = i; return filmbrain.look(i, told.append)
def said_plain(i, n):
    try: return bool(said(i)[n-1].get("plain"))
    except (OSError, IndexError, KeyError): return False
always = lambda **x: lambda n: {"kind": "broken", **x}
try:
    def opinions():
        r = Room({2: always()}).on(); i = new("opinion"); got = r.look(i)
        ok("0: a shot that the checker never likes holds no film: after three repairs it is a note for the owner", got is True and len(r.draws) == 3 and [x["say"] for x in file(i, "look.json", [])] == ["The hose is thin."] and said(i)[1]["show"]["type"] == "scene", (got, len(r.draws), file(i, "look.json"), told))
        ok("0: the note has the second in the video", 3 < file(i, "look.json")[0]["at"] < 12, file(i, "look.json"))
        ok("0: the last repair draws the shot new, with one large simple thing", "DRAW THIS SHOT NEW" in r.draws[2] and "DRAW THIS SHOT NEW" not in "".join(r.draws[:2]), r.draws[-1][-900:])
        m = meme.load(i); film.shots(m)[1][1]["show"]["bright"] = 99; filmbrain.save(i, m); r.draws.clear(); got = r.look(i); ok("0: the counter is still there after a new start", got is True and not r.draws and file(i, "mended.json") == {line(2): 3}, (len(r.draws), file(i, "mended.json")))
        r = Room({2: [{"kind": "nicer"}]}).on(); i = new("wish"); got = r.look(i); ok("0: a mere wish sends no picture back", got is True and not r.draws and len(r.looks) == 1 and not (meme.WORK/i/"look.json").exists(), (len(r.draws), len(r.looks)))
        r = Room({2: always(kind="false", why="there were two ships", fix="show two ships")}).on(); i = new("false"); got = r.look(i); s = said(i)[1]
        ok("0: a picture that would tell something false is never let through: a plain card with the words", got is True and len(r.draws) == 3 and s["show"] == {"type": "quote", "text": line(2), "who": "Part 1"} and s["say"] == line(2) and film.check(meme.load(i)) == [], (got, s))
        ok("0: the owner reads that there is no drawing", [x["say"] for x in file(i, "look.json", [])] == [filmbrain.CARD] and len(r.looks) == 4, (file(i, "look.json"), len(r.looks)))
        r = Room({1: always()}).on(); i = new("both", 6, 2); r.look(i); ok("0: a remark about both sizes is one sentence", [x["say"] for x in file(i, "look.json", [])] == ["The hose is thin."] and {t for _, t in r.sheets} == {False, True}, file(i, "look.json"))
        r = Room({1: always(kind="false")}).on(); i = new("thumb"); r.look(i); ok("0: the picture under the title is a real one, not the plain card", said(i)[0].get("plain") and meme.load(i)["thumb"]["shot"] == 2, meme.load(i)["thumb"])
        r = Room(warn={2: "the words leave the picture"}).on(); i = new("measured"); got = r.look(i); ok("0: a measured fault never passes as it is", got is True and said(i)[1].get("plain") and len(r.draws) == 3, (got, said(i)[1]))
        r = Room({n: always(kind="false") for n in range(1, 13)}).on(); i = new("all", 12); got = r.look(i); kinds = [s["show"]["type"] for s in said(i)]
        ok("0: also when no picture comes right the film is complete", got is True and film.check(meme.load(i)) == [] and kinds.count("list") == 3, (got, kinds, film.check(meme.load(i))))
        filmbrain.toon = lambda: True; film.brand = lambda: {"cartoon": True}; x = filmbrain.words_only({"say": line(1)+" and then it falls down into the cold water", "src": [1], "show": {"type": "stage", "cast": [{"id": "me", "who": "hero", "wear": "roman"}]}}, "One", "quote")
        m = {**meme.load(i), "chapters": [{"title": "One", "mood": "calm", "shots": [x]}], "short": None, "thumb": None}; ok("0: on the channel of the cartoon the man says the words of the plain card", film.check(m) == [] and x["show"]["cast"][0]["wear"] == "roman" and " ".join(h["text"] for h in x["heads"]) == x["say"], film.check(m))
    tried("0: opinions", opinions)

    def stops():
        r = Room({2: [{"kind": "broken"}]}, tired=1).on(); i = new("away"); was = said(i); e = fails(r.look, i)
        ok("1: no internet is no repair that did not fit: the film waits", e.startswith("Away") and said(i) == was and file(i, "mended.json", {}) == {} and "did not fit" not in "".join(told), (e, told))
        r.tired = 0; n = len(r.looks); got = r.look(i); ok("1: after it the repair goes on without another look at the same picture", got is True and len(r.looks) == n+1 and len(r.draws) == 2 and r.sheets[-1][0] == (2,), (got, len(r.looks), r.sheets))
        r = Room({2: [{"kind": "broken"}]}).on(); i = new("signed"); a = r.ask; brain.ask = lambda p, *x, **k: a(p, *x, **k) if p.startswith("Read") else (_ for _ in ()).throw(RuntimeError("API Error: Connection error.")); e = fails(r.look, i)
        ok("1: an error of Claude is no answer of the Animator", "Connection" in e and file(i, "mended.json", {}) == {}, (e, told))
        r = Room({2: [{"kind": "broken"}], 9: [{"kind": "broken"}]}).on(); i = new("half", 14, 2); a, n = r.ask, []
        def once(p, *x, **k):
            if p.startswith("Read"): n.append(1)
            if len(n) == 2: raise Tired("The Claude plan is used up for now.")
            return a(p, *x, **k)
        brain.ask = once; e = fails(r.look, i); done = len(file(i, "passed.json", {})); brain.ask = a; got = r.look(i)
        ok("0: a stop in the middle keeps what passed and what was found", e.startswith("Tired") and done == 6 and got is True and len(r.draws) == 1 and sum(line(8) in p for p in r.looks) == 1, (e, done, got, len(r.draws)))
        p = subprocess.Popen([sys.executable, "-B", "filmbrain.py", "write", "stopme"], cwd=S, env={**os.environ, "MEME_CHANNEL": "space"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (meme.QUEUE/"stopme.json").write_text(json.dumps({"kind": "film", "caption": "x", "title": "x", "description": "xxx", "logline": "xxx"})); t = time.time()
        while not (T/"thinks").exists() and p.poll() is None and time.time()-t < 40: time.sleep(.1)
        p.send_signal(signal.SIGTERM); out = p.communicate(timeout=30)[0]; (meme.QUEUE/"stopme.json").unlink()
        ok("7: a stop says one plain line and no word of Python", p.returncode == 130 and out.strip().split("\n")[-1] == "Stopped. What is finished stays." and "KeyboardInterrupt" not in out, (p.returncode, out[-300:]))
    (meme.QUEUE/"stopme.json").write_text(json.dumps({"kind": "film", "caption": "x", "title": "x", "description": "xxx", "logline": "xxx"})); tried("1: stops", stops)

    def remarks():
        long, order = "It is wrong because "+"this part of the picture is far too dark to see "*14, "Move the wheel to the left, and give it one lamp from above, and take the second label away for good"
        r = Room({2: [{"kind": "broken", "why": long, "fix": order}, {"kind": "broken", "why": "too small", "fix": "Make the wheel big"}]}).on(); i = new("whole"); r.look(i)
        ok("15: the whole order reaches the Animator, and it stands first", order+" Why: It is wrong because" in r.draws[0], r.draws[0][-1800:-600])
        ok("15: the Animator still knows what it repaired in the round before", "ALREADY REPAIRED" not in r.draws[0] and "ALREADY REPAIRED BEFORE, it must stay repaired: "+order in r.draws[1], r.draws[1][-1500:-500])
        ok("15: a text that is too long ends with a whole sentence", filmbrain.short("One is here. Two is there. Three is far away", 30) == "One is here. Two is there.", filmbrain.short("One is here. Two is there. Three is far away", 30))
        ok("0: the checker never asks for a victim, and says what the owner may read", "Nobody is shown dying" in r.looks[0] and "for the owner of the film" in r.looks[0])
        r = Room().on(); r.look(new("many", 14, 1)); ok("0: three sheets of pictures go into one question", len(r.looks) == 1 and "sheet1.jpg in this folder, then sheet2.jpg and sheet3.jpg" in r.looks[0], (len(r.looks), r.looks[0][:200]))
        i = new("old"); r = Room().on(); (meme.WORK/i/"weak.json").write_text('{"2": ["old"]}'); r.look(i); one_ = not (meme.WORK/i/"weak.json").exists(); (meme.WORK/i/"weak.json").write_text('{"2": ["old"]}'); r.look(i)
        ok("52: the list of weak pictures goes away when all have passed", one_ and not (meme.WORK/i/"weak.json").exists())
    tried("15: remarks", remarks)

    def prints():
        from PIL import Image
        r = Room().on(); color, i = {1: "navy", 2: "navy", 3: "navy"}, new("print")
        def sheet(i, p, only, say, tall=False):
            r.sheets.append((only, tall)); d = meme.WORK/i/"look"/("phone" if tall else ""); shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
            for n in only:
                for k in range(3): im = Image.new("RGB", (540, 960), "white"); im.paste(color[n], (200, 300, 300, 600)); im.save(d/f"{n:03d}_{k}.jpg", quality=80+k)
            return [d/"sheet1.jpg"], []
        film.sheet = sheet; r.look(i); a = len(r.looks)
        with open(film.KIT/"kit.js", "a") as f: f.write("\n// a comment\n")
        got = r.look(i); ok("34: a new drawing program that changes nothing one can see costs no question", (a, len(r.looks), got) == (1, 1, True) and r.sheets == [((1, 2, 3), True)]*2, (a, len(r.looks), r.sheets))
        with open(film.KIT/"kit.js", "a") as f: f.write("\n// the man has another coat\n")
        color[2] = "brown"; got = r.look(i); ok("34: only the picture that looks different is shown to the checker again", len(r.looks) == 2 and got and r.sheets[-1][0] == (2,) and "shot 2:" in r.looks[1] and "shot 1:" not in r.looks[1], (len(r.looks), r.sheets))
        n = len(r.sheets); r.look(i); ok("34: and then nothing is drawn or asked any more", len(r.sheets) == n and len(r.looks) == 2, r.sheets)
        m = meme.load(i); film.shots(m)[0][1]["show"]["bright"] = 5; filmbrain.save(i, m); r.look(i); ok("34: pictures that are not in the film any more leave no file behind", len(list((meme.WORK/i/"prints").glob("*.png"))) == 3, list((meme.WORK/i/"prints").glob("*")))
    tried("34: prints", prints)

    I = {"caption": "Why did the bridge hum?", "title": "Why the bridge hummed", "description": "A true story. With sources.", "logline": "A bolt was loose and the wind played the bridge.", "question": "Why did it hum?", "cause": "one loose bolt", "turn": "it was found by ear", "links": ["https://a.org/1", "https://b.org/2"]}
    FACTS = {"sources": [{"title": "Report (page would not open)", "url": "https://a.org/1", "opened": False}, {"title": "Bridges of 1932 (second edition)", "url": "https://a.org/2", "opened": True}], "facts": [{"fact": "f", "src": [1], "sure": "certain"}]*12, "how_it_works": "h", "pictures": {}, "open": []}
    def idea(i, **k): shutil.rmtree(meme.WORK/i, ignore_errors=True); filmbrain.save(i, {"kind": "film", **I, **k}); told.clear(); return i
    def chapters():
        r = Room({2: [{"kind": "broken", "why": "the scroll floats", "fix": "put it on the table"}]}).on(); i = idea("habit"); r.at = i; long = lambda n: line(n)+" "+"while the wind sings in the wires "*9
        def answer(p):
            if "collect everything" in p: return copy.deepcopy(FACTS)
            if "WRITER" in p[:60]: return {"chapters": [{"title": f"Part {c+1}", "mood": "calm", "lines": [{"say": long(n)[:215].rsplit(" ", 1)[0], "src": [1], "see": "x"} for n in range(c*3+1, c*3+4)]*2} for c in range(5)], "thumb": "One bolt", "title": "The bolt", "description": "A true story."}
            return {"ok": True, "wrong": []}
        r.answer = answer; r.draw = lambda x: {"say": x["say"], "src": [1], "show": {**shot(1)["show"], "moves": [{"part": "b", "at": .5, "by": [1, 0, 0]}], "bright": r.n}}; brain.ask = r.ask
        plain = film.brand; film.brand = lambda: {**plain(), "film_look": "bright"}; filmbrain.write(i, told.append); film.brand = plain; m = meme.load(i)
        ok("the look the owner chose is in every new film, and the Animator knows it", m.get("look") == "bright" and all('THE LOOK OF THIS FILM is "bright"' in p for p in r.draws) and filmbrain.looked({}) == "", (m.get("look"), len(r.draws)))
        ok("13: the first chapter is looked at and repaired before the others are drawn", len(r.draws) == 6 and "CHANGE THIS" in r.draws[1] and [len(c["shots"]) for c in m["chapters"]] == [6]*5 and len(r.looks) == 4 and all(max(o) <= 6 for o, _ in r.sheets), (len(r.draws), len(r.looks), r.sheets))
        ok("13: what was wrong in it is in the question for every other chapter", all("Do not repeat these faults" in p and "put it on the table Why: the scroll floats" in p for p in r.draws[2:]) and "Do not repeat" not in r.draws[0], [p[-300:] for p in r.draws[2:3]])
        n = len(r.looks); filmbrain.look(i, told.append); later = "".join(r.looks[n:]); ok("13: its pictures are not looked at a second time", "shot 1:" not in later and "shot 7:" in later and len(r.draws) == 6, later[:400])
        ok("9: the title of a source is clean, and what did not open is said", [s["title"] for s in m["sources"]] == ["Report", "Bridges of 1932 (second edition)"] and m["sources"][0]["opened"] is False and "opened" not in m["sources"][1] and any("1 of 2 sources did not open" in t for t in told), (m["sources"], told[:4]))
        r = Room().on(); r.at = i = idea("once"); r.answer = answer; r.draw = lambda x: {"say": x["say"], "src": [1], "show": {**shot(1)["show"], "moves": [{"part": "b", "at": .5 if r.n > 1 else "never said", "by": [1, 0, 0]}]}}; a = r.ask
        def stop(p, *x, **k):
            if "ANIMATOR" in p and len(r.draws) == 1: raise Tired("The Claude plan is used up for now.")
            return a(p, *x, **k)
        brain.ask = stop; e = fails(filmbrain.write, i, told.append); brain.ask = a; filmbrain.write(i, told.append)
        ok("14: a stop does not throw the drawing plan away: the next run asks with the last answer and its faults", e.startswith("Tired") and "Your last answer" in r.draws[1] and "never said" in r.draws[1] and "Part 1" in r.draws[1] and not list((meme.WORK/i/"chapters").glob("*.try.json")), (e, r.draws[1][-300:]))
        r = Room().on(); r.at = i = idea("card"); r.answer = answer; r.draw = lambda x: {"say": x["say"], "src": [1], "show": {**shot(1)["show"], "moves": [{"part": "b", "at": "never said" if line(4) in x["say"] else .5, "by": [1, 0, 0]}], "bright": r.n}}; filmbrain.write(i, told.append); P = [n for n, s in enumerate(said(i), 1) if s.get("plain")]
        ok("14: one shot that never comes right does not end the film, and only that shot is asked again", P == [7, 10] and film.check(meme.load(i)) == [] and sum("give only these 2 shots" in p for p in r.draws) == 3, (P, len(r.draws), film.check(meme.load(i))))
    tried("13: chapters", chapters)

    def texts():
        r = Room().on(); r.at = i = new("notes"); m = meme.load(i); m["short"]["noted"] = ""; film.shots(m)[0][1]["note"] = "The boat is from the legend"; filmbrain.save(i, m); a = meme.load(i)["short"]["description"]
        filmbrain.true_words(i, quiet); n = len(r.other); m = meme.load(i); film.shots(m)[0][1]["note"] = "The exact shape is not known"; filmbrain.save(i, m); b = meme.load(i)["short"]["description"]; filmbrain.true_words(i, quiet)
        ok("the text of the Short follows the notes on the drawings, also when a repair changes one", a.startswith("See the film. #x\n\n") and "legend" in a and "exact shape" in b and "legend" not in b and b.startswith("See the film. #x\n\n"), (a, b))
        ok("only the new note is asked, not the whole text once more", len(r.other) == n+1 and "exact shape" in r.other[-1] and "See the film" not in r.other[-1].split("WORDS IN THE PICTURES")[1], r.other[n:])
        i = new("older"); b = meme.load(i)["short"]["description"]; m = meme.load(i); film.shots(m)[0][1]["note"] = "The drawing is not to scale"; filmbrain.save(i, m); ok("the text of an older film stays as it is", meme.load(i)["short"]["description"] == b)
    tried("texts of the Short", texts)

    def scripts():
        W = lambda n: {"chapters": [{"title": "One", "mood": "calm", "lines": [{"say": "The loose bolt sings in the wind all night", "src": [1], "see": "x"}]*(n//9)}], "thumb": "One bolt", "title": "The bolt", "description": "A true story."}
        r = Room().on(); r.at = i = idea("words", quick=True); order, sizes = [], [90, 140]
        def answer(p):
            kind = "facts" if "collect everything" in p else "script" if "WRITER" in p[:60] else "check"; order.append((kind, p)); return copy.deepcopy(FACTS) if kind == "facts" else W(sizes.pop(0)) if kind == "script" else {"ok": True, "wrong": []}
        r.answer = answer; r.draw = lambda x: {"say": x["say"], "src": [1], "show": {**shot(1)["show"], "moves": [{"part": "b", "at": .5, "by": [1, 0, 0]}]}}; brain.ask = r.ask; e = fails(filmbrain.write, i, told.append)
        ok("49: a script with too few words is made longer before the facts are checked", e == "" and [k for k, _ in order] == ["facts", "script", "script", "check"] and "It has 90 spoken words" in order[2][1] and "Make it longer" in order[2][1] and "sings in the wind" in order[2][1], (e, [k for k, _ in order], told))
        i = idea("short", quick=True); order.clear(); sizes[:] = [90]*9; e = fails(filmbrain.write, i, told.append); ok("49: a script that stays too short is kept for the next try", "too short" in e and (meme.WORK/i/"draft.json").exists(), e)
        x = filmbrain.lines_right({"chapters": [{"title": "One", "lines": [{"say": 'He said "stop" [loudly] to '+"all the men of the town "*4+"and left. Then "+"the wind came again and again "*5+"in 1932", "src": "2"}]}]}, 2)["chapters"][0]["lines"]
        ok("49: a line that is too long for one picture is cut at a sentence, and signs that nobody can say go away", len(x) == 2 and x[0]["say"].startswith("He said stop loudly to") and x[0]["say"].endswith("and left.") and x[1]["src"] == [1] and "of 48" not in str(film.check_shot({}, {**shot(1), **x[1], "show": shot(1)["show"]}, 2)), x)
        i = idea("list", quick=True); order.clear(); sizes[:] = [140]; brain.ask = REAL[(brain, "ask")]; brain.once = lambda p, *x: [r.ask(p)]*(2 if "collect everything" in p and "Your last answer was a list" not in p else 1); e = fails(filmbrain.write, i, told.append)
        ok("49: an answer in a list is taken, and a longer list is asked again", e == "" and sum("collect everything" in p for _, p in order) == 2, e); brain.once = REAL[(brain, "once")]
        r = Room().on(); i = new("mark"); b = json.dumps(meme.load(i)); (meme.WORK/i/"chapters").mkdir(exist_ok=True); [(meme.WORK/i/f).write_text("{}") for f in ("draft.json", "script.json", "chapters/1.json")]; filmbrain.save(i, {"kind": "film", **I}); brain.ask = lambda p, *a, **k: {**I, "caption": "Another bridge?"}; filmbrain.change(i, "another bridge", quiet)
        ok("4: a changed idea gets new facts and new words", meme.load(i)["caption"] == "Another bridge?" and not any((meme.WORK/i/f).exists() for f in ("facts.json", "draft.json", "script.json", "chapters/1.json")))
        got = []
        def two(p, *a, **k):
            if "The owner watched it" in p: got.append("which"); return {"voice": "", "shots": [{"shot": 1, "say": "", "picture": "brighter"}, {"shot": 3, "say": "", "picture": "darker"}]}
            got.append("draw")
            if got.count("draw") == 2: raise Tired("used up")
            s = shot(1 if line(1) in p.split("THE CHAPTER")[1].split("THE SHOTS")[0] else 3); s["show"]["bright"] = 7; return {"title": "x", "mood": "calm", "shots": [s]}
        i = new("wishes"); brain.ask = two; e = fails(filmbrain.change, i, "x", quiet); filmbrain.change(i, "x", quiet); ok("14: a change that was stopped goes on where it was", e.startswith("Tired") and got == ["which", "draw", "draw", "draw"] and [s["show"].get("bright") for s in said(i)] == [7, None, 7], (e, got))
        brain.ask = lambda *a, **k: (_ for _ in ()).throw(Tired("The Claude plan is used up for now.")); e = fails(filmbrain.quick, "why did the bridge hum", quiet); ok("1: a used up plan is not called an idea without sources", e.startswith("Tired"), e)
        filmbrain.QUICK = False
    tried("49: scripts", scripts)

    def owner():
        WISH = "Why did the bridge hum? The answer comes at the end, not in the first sentence."; r = Room({1: [{"kind": "broken", "why": "it is dark", "fix": "more light"}]}).on(); asked = []
        def answer(p):
            if '"marks"' in p: return [{"n": 0, "marks": {k: 9 for k in filmbrain.TESTS}, "problem": "", "fix": "", "missing": []}]
            if "Find 1 true stories" in p: return [copy.deepcopy(I)]
            if "collect everything" in p: return copy.deepcopy(FACTS)
            if "WRITER" in p[:60]: return {"chapters": [{"title": "One", "mood": "calm", "lines": [{"say": "The loose bolt sings in the wind all night", "src": [1], "see": "x"}]*15}], "thumb": "One bolt", "title": "The bolt", "description": "A true story."}
            return {"ok": True, "wrong": []}
        r.answer = answer; r.draw = lambda x: {"say": x["say"], "src": [1], "show": {**shot(1)["show"], "moves": [{"part": "b", "at": .5, "by": [1, 0, 0]}], "bright": r.n}}; brain.ask = lambda p, *a, **k: (asked.append(p), r.ask(p))[1]
        i = filmbrain.quick(WISH, quiet); r.at = i; filmbrain.write(i, told.append); filmbrain.look(i, told.append); who = {w: [p for p in asked if t in p] for w, t in (("judge", "JUDGE of film ideas"), ("facts", "RESEARCHER of a film."), ("writer", "WRITER of a film"), ("fact checker", "FACT CHECKER. You did not"), ("animator", "You are the ANIMATOR"), ("pictures", "Read the picture"))}
        ok("everybody who works on a film reads what the owner typed, not only the one who finds the idea", all(P and all("THE OWNER ASKS FOR: "+WISH in p for p in P) for P in who.values()), {k: [("comes at the end" in p) for p in P] for k, P in who.items()}); t = film.texts(meme.load(i), [])[0]; ok("the wish never stands in the public text", "OWNER" not in t and "comes at the end" not in t, t)
        ok("a video of one minute gets about 65 to 72 seconds of words", "135 to 150 spoken words" in who["writer"][0], who["writer"][0][-900:]); ok("one is one: no '1 shots' and no '1 faults'", any("repairing 1 shot." in t for t in told) and not any(re.search(r"\b1 (repaired )?(shots|faults|pictures|sentences)\b", t) for t in told), [t for t in told if "1 " in t])
        x = {**copy.deepcopy(I), "kind": "film", "wish": WISH, "judge": {"average": 9}}; k = brain.accept(x, liked=False); ok("an idea that waited for a yes keeps the wish too", meme.load(k).get("wish") == WISH, meme.load(k)); (meme.QUEUE/f"{k}.json").unlink(); (meme.QUEUE/f"{i}.json").unlink()
        said_ = []; asks = []
        def ask(p, *a, **k):
            asks.append(p)
            if "The owner watched it" in p: return {"voice": "", "shots": [{"shot": 1, "say": "Exactly 96 men died here while the bolt moves", "picture": ""}, {"shot": 2, "say": "Nobody saw the wheel that day", "picture": ""}, {"shot": 3, "say": "", "picture": "darker"}]}
            if "FACT CHECKER" in p: return {"wrong": [{"shot": 1, "why": "the report counts 95", "better": "About 95 men died here while the bolt moves"}, {"shot": 2, "why": "one man saw it", "better": ""}]}
            L = json.loads(re.search(r"THE CHAPTER: [^\n]*\n(\[.*\])\n", p)[1]); s = shot(1); s["show"]["moves"][0]["at"] = .5; s["show"]["bright"] = len(asks); return {"title": "x", "mood": "calm", "shots": [{**s, "say": L[0]["say"]}]}
        i = new("newwords"); m = meme.load(i); m["wish"] = "Funny."; filmbrain.save(i, m); brain.ask = ask; e = fails(filmbrain.change, i, "say how many died", said_.append); q = [p for p in asks if "FACT CHECKER" in p]; S_ = said(i)
        ok("new words after a change are compared with the sources before the voice says them", e == "" and len(q) == 1 and "Exactly 96 men" in q[0] and S_[0]["say"].startswith("About 95 men") and S_[1]["say"] == line(2) and any("is not right" in t for t in said_), (e, len(q), [s["say"] for s in S_], said_))
        ok("a change says what it does, and a later repair knows it", said_[0] == "Reading your wish." and any("picture 1 of 3 new" in t for t in said_) and meme.load(i)["wish"] == "Funny. Later the owner said: say how many died", (said_, meme.load(i).get("wish")))
        n = []; brain.ask = lambda p, *a, **k: (n.append(p), {"title": "x", "mood": "calm", "shots": [{**shot(k), "show": {**shot(k)["show"], "weather": "rain", "sky": "sunny"}} for k in (1, 2)]})[1]
        mine_ = film.strange; film.strange = strange; got = filmbrain.draw_plan({**meme.load(new("odd")), "chapters": []}, {"title": "x", "mood": "calm", "shots": [shot(1), shot(2)]}, copy.deepcopy(FACTS), [], told.append); film.strange = mine_; ok("a word that the drawing program does not know costs one question, never the picture", len(n) == 2 and 'no "weather"' in n[1] and [set(s_["show"]) & {"weather", "sky"} or s_["show"]["type"] for s_ in got["shots"]] == ["scene", "scene"], (len(n), n[-1][-300:], got["shots"]))
        i = new("public"); brain.ask = lambda p, *a, **k: {"wrong": [{"id": n, "why": "x", "better": "A bolt was loose. #x"} for n in range(1, 12) if f'"id": {n}, "shot": 0' in p and "See the film" in p.split(f'"id": {n}, ')[1].split('"id"')[0]]}; told.clear(); filmbrain.true_words(i, told.append)
        ok("a repair of the text under the video is said in one sentence", "Fact checker: the text under the video was put right." in told and not any("See the film" in t for t in told), told)
        i = new("oldnotes"); (meme.WORK/i).mkdir(parents=True, exist_ok=True); brain.write(meme.WORK/i/"passed.json", ["a", "b"]); brain.write(meme.WORK/i/"mended.json", {line(1): 3}); a = filmbrain.Book(i).mended; brain.write(meme.WORK/i/"passed.json", {}); ok("notes of the program before do not use up the repairs of a film", a == {} and filmbrain.Book(i).mended == {line(1): 3}, a)
        t = [filmbrain.for_owner(e) for e in (RuntimeError("Expecting value: line 1 column 1 (char 0)"), ValueError("Expecting value"), KeyError("words"))]; ok("the owner never reads words of Python", all("Press Try again" in x and "Expecting" not in x and "words" not in x for x in t), t); filmbrain.QUICK = False
    tried("the wish of the owner", owner)

    def missing():
        marks = {k: 8 for k in filmbrain.TESTS}; gone = [["camel", "sheep"], []]; seen = []
        def judge(p, *a, **k):
            seen.append((p, k))
            if "JUDGE" in p: return [{"n": n, "marks": marks, "problem": "p", "fix": "f", "missing": g} for n, g in enumerate(gone)]
            return [{**I, "caption": "Why do camels walk far?"}, {**I, "caption": "Why do sheep walk far?"}]
        brain.ask = judge; filmbrain.toon = lambda: True; got = filmbrain.think(say=told.append)
        ok("36: an idea with a camel gets the mark, one with sheep does not, and comes first", [(x["caption"][7:12], x.get("missing")) for x in got] == [("sheep", None), ("camel", ["camel"])] and "missing" not in got[1]["judge"] and brain.read(meme.WORK/"ideas.json", [])[-1]["missing"] == ["camel"], got)
        ok("36: the Researcher and the judge know what can be drawn", all("goose, sheep" in p and "THE PICTURES CAN SHOW ONLY THIS" in p for p, _ in seen), [p[:80] for p, _ in seen])
        ok("49: where a list is wanted the question says so", all(k.get("many") is True for _, k in seen), [k for _, k in seen]); (meme.WORK/"ideas.json").unlink()
    tried("36: missing", missing)

    def memory():
        O = meme.HERE.parent/"channels/old-iron"; (O/"queue").mkdir(parents=True); (O/"work").mkdir(); (O/"work/paused").touch(); (O/"channel.json").write_text(json.dumps({"name": "Old Iron"})); W, asked, sent = meme.WORK/"ideas.json", [], []
        video = lambda i, caption, title, **k: (O/f"queue/{i}.json").write_text(json.dumps({"kind": "film", **I, "caption": caption, "title": title, "logline": "The wind moved a thin new bridge until it broke.", **k}))
        def find(*got, f=lambda: filmbrain.think(say=told.append)):
            """got: the ideas of the Researcher, each with its marks and what the judge says about it"""
            asked.clear(); told.clear(); sent.clear(); W.unlink(missing_ok=True)
            brain.ask = lambda p, *a, **k: (asked.append(p), [{"n": n, "marks": {k: m for k in filmbrain.TESTS}, "problem": "p", "fix": "f", **more} for n, (_, m, more) in enumerate(got)] if "JUDGE" in p else [{**I, "caption": c, "title": "About: "+c} for c, *_ in got])[1]
            f(); return [x["caption"] for x in brain.read(W, [])]
        brain.helper.tell = lambda t, *v: sent.append(t); video("sang", "Why did the Tacoma bridge sing?", "The Bridge That Sang"); new_name, same = "Who killed the singing giant?", {"repeats": ["Why did the Tacoma bridge sing?"]}
        a = find((new_name, 9, same), ("Why has the Tacoma bridge two clocks?", 8, {"repeats": []})); ok("memory: the same story under another title is left out, another story at the same place stays", a == ["Why has the Tacoma bridge two clocks?"], a)
        ok("memory: one plain line names both titles and the channel", [t for t in told if "left out" in t] == [f'Judge: left out "{new_name}". It is the same story as "Why did the Tacoma bridge sing?" on Old Iron.'] and not sent, (told, sent))
        ok("memory: the Researcher and the judge get the list, also from a paused channel, and Claude is not asked once more", len(asked) == 2 and all('- "Why did the Tacoma bridge sing?" (Old Iron) The wind moved' in p and "Do not bring them again" in p for p in asked), [p[-900:] for p in asked])
        a = find(("Why DID the Tacoma Bridge sing", 9, {}), ("Why did the Tacoma bridge close?", 8, {})); ok("memory: the same title on another channel is left out, also when the judge does not see it", a == ["Why did the Tacoma bridge close?"], (a, told))
        a = find((new_name, 9, {}), ("Who paid for the clock?", 8, {"repeats": ["The tower of Pisa"]}), ("Who sold the lamp?", 8, {"repeats": "none"})); ok("memory: a judge that says nothing, or names a story that is not there, throws nothing away", len(a) == 3 and not any("left out" in t for t in told), (a, told))
        a = find((new_name, 9, {"repeats": '"Why did the Tacoma bridge sing?" (Old Iron)'}), ("Who sold the lamp?", 8, {"repeats": ["The tower of Pisa (Old Iron)"]})); ok("memory: the judge may write the channel behind the name", a == ["Who sold the lamp?"], (a, told))
        x, y = "Why did the ferry turn back?", "What frightened the captain?"
        for name, got, best in (("the first", ((x, 9, {}), (y, 8, {"repeats": [x]})), x), ("the second", ((x, 8, {}), (y, 9, {"repeats": [x]})), y), ("each names the other", ((x, 8, {"repeats": [y]}), (y, 9, {"repeats": [x]})), y), ("one title", ((x, 8, {}), (x.upper(), 9, {})), x.upper())):
            a = find(*got); ok(f"memory: of two ideas for one story only the better one stays: {name}", a == [best] and sum("left out" in t for t in told) == 1, (a, told))
        a = find((x, 9, {"repeats": ["Why did the Tacoma bridge sing?"]}), (y, 8, {"repeats": [x]})); ok("memory: a second idea for a story that is told already goes with the first", a == [], (a, told))
        want = 'Your idea "the bridge that sang" goes on, but there is a video about it already: "The Bridge That Sang" on Old Iron.'
        a = find((new_name, 4, same), f=lambda: filmbrain.think("the bridge that sang", 1, told.append, mine=True)); ok("memory: what the owner typed is made all the same, and the owner reads that there is a video", a == [new_name] and sent == [want] and want in told and "make it all the same" in asked[0] and "Do not bring them again" not in asked[0], (a, sent, told))
        find((new_name, 4, same), f=lambda: filmbrain.quick("the bridge that sang", told.append)); i = meme.QUEUE/"who-killed-the-singing-giant.json"; ok("memory: also when it becomes a quick video", i.exists() and sent == [want], (sent, told)); i.unlink(); filmbrain.QUICK = False
        (O/"work/sang").mkdir(); (O/"work/sang/dropped.txt").write_text("owner said no: dull"); own = lambda: filmbrain.think("the bridge that sang", 1, told.append, mine=True); find((new_name, 9, same), f=own); a = sent[:]; b = find((new_name, 9, same)); ok("memory: a video that the owner threw away is no video any more, but nobody brings its story again", a == [] and b == [], (a, b))
        brain.remember("refused", {"caption": "Who sold the lamp?", "logline": "The keeper needed bread."}, "dull"); brain.write(O/"work/ideas.json", [{**I, "caption": "Who paid for the clock?"}]); brain.write(O/"work/picked.json", [{"caption": "Who rang the bell?", "action": "A goat did."}])
        a = find(("Who sold the lamp?", 9, {}), ("Who paid for the clock?", 9, {}), ("Who rang the bell?", 9, {}), (x, 8, {})); ok("memory: refused, waiting and picked ideas count too", a == [x] and all(w in asked[0] for w in ("(Old Iron) A goat did.", ") The keeper needed bread.")), (a, told))
        (O/"queue/old.json").write_text(json.dumps({"caption": "Me on my last day", "seconds": 5, "prompt": "Real-looking footage, one shot. "*5+"The mug slides off the edge."})); a = [x for x in brain.known().splitlines() if "my last day" in x and "(Old Iron)" in x]; ok("memory: an older clip has no story in its file, so the end of its prompt says what happens", len(a) == 1 and a[0].endswith("The mug slides off the edge.") and len(a[0]) < 160, a)
        (O/"queue/old.json").write_text(json.dumps({"kind": "film", "wish": "Please make the bridge larger. "*900, **json.loads((O/"queue/sang.json").read_text()), "caption": "Who moved the lamp?"})); a = [x for x in brain.told() if x["caption"] == "Who moved the lamp?"]; ok("memory: a film stays known also when a long wish of the owner stands before its title", len(a) == 1 and a[0]["about"].startswith("The wind moved"), a)
        (O/"queue/broken.json").write_text("{"); (O/"queue/empty.json").write_bytes(b""); (O/"queue/folder.json").mkdir(); (O/"queue/half.json").write_text(json.dumps({"caption": "Who cut the rope?", "title": "x"})[:-8]); (O/"queue/odd.json").write_bytes(b'\xff\xfe[1, 2]')
        for t in ("[{", '"x"', "7", '[1, null, {"caption": null}, {"caption": 5}, {}]', '{"refused": 3}', '{"refused": [1, {"why": "x"}]}'): [(O/f).parent.mkdir(exist_ok=True) or (O/f).write_text(t) for f in ("work/ideas.json", "brain/memory.json", "channel.json")]; a = brain.told(); ok(f"memory: a broken file stops nothing: {t[:22]}", {"Why did the Tacoma bridge sing?", "Who cut the rope?", "Who rang the bell?"} <= {y["caption"] for y in a}, a)
        shutil.rmtree(O/"queue"); (O/"queue").mkdir(); long = ["x"*1000]*180; [video(f"v{k}", f"Story number {k}", "x", chapters=long) for k in range(400)]; [os.utime(O/f"queue/v{k}.json", (k+1e9, k+1e9)) for k in range(400)]; t = time.time(); a = brain.told(); t = time.time()-t; size = (O/"queue/v1.json").stat().st_size
        ok("memory: 400 long videos are listed in a moment, the newest first", t < .5 and size > 180000 and [y["caption"] for y in a if y["caption"].startswith("Story number")] == [f"Story number {k}" for k in range(399, -1, -1)], (round(t, 2), size, len(a))); a = brain.known().splitlines(); ok("memory: Claude gets the newest ones, in short lines", len(a) == 201 and max(map(len, a)) < 260 and "Story number 399" in "".join(a) and "Story number 5" not in a[-1], (len(a), a[-1]))
        shutil.rmtree(O); W.unlink(missing_ok=True)
    tried("memory", memory)

    def approved():
        r = Room({2: always(), 3: always(kind="false")}).on(); i = new("yes", approved=True); was = (meme.QUEUE/f"{i}.json").read_text(); got = r.look(i)
        ok("44: a script that the owner approved is not changed by an opinion, it becomes a note", got is True and (meme.QUEUE/f"{i}.json").read_text() == was and not r.draws and len(file(i, "look.json", [])) == 2, (got, len(r.draws), file(i, "look.json")))
        r = Room(warn={2: "the words leave the picture"}).on(); i = new("yes2", approved=True); r.look(i); s = said(i); ok("44: only what the program measures is repaired in it, and it never becomes a card", len(r.draws) == 3 and s[1]["show"]["bright"] == 3 and not s[1].get("plain") and s[0] == shot(1), (len(r.draws), s[1]))
        ok("44: a film that came with the program is approved, another one is not", filmbrain.agreed("hubble", json.loads((film.KIT/"first/hubble.json").read_text())) and not filmbrain.agreed("wish", meme.load("wish")))
    tried("44: approved", approved)

    def facts():
        def check(m, facts=None):
            bad = REAL[(film, "check")](m); known = json.dumps(facts)+" ".join(s["say"] for _, s in film.shots(m)) if facts and "chapters" in m else None
            return bad+[f"shot {n}: '{x['text']}' stands on the picture, but no source and no word of the voice says it" for n, (_, s) in enumerate(film.shots(m), 1) for x in s["show"].get("labels") or [] if x["text"] not in known] if known else bad
        film.check = check; lab = lambda t: [{"on": [0, 1, 0], "text": t, "at": .5}]
        r = Room({2: [{"kind": "broken"}]}).on(); i = new("names"); d = r.draw; r.draw = lambda x: {**d(x), "show": {**d(x)["show"], "labels": lab("Prof. Miller" if len(r.draws) == 1 else "1932")}}; r.look(i)
        ok("35: a name on a picture that is not in the facts goes back to the Animator, a year from them passes", len(r.draws) == 2 and "Prof. Miller' stands on the picture" in r.draws[1] and said(i)[1]["show"]["labels"][0]["text"] == "1932", (len(r.draws), r.draws[-1][-300:]))
        r = Room().on(); i = new("names2"); m = meme.load(i); film.shots(m)[1][1]["show"]["labels"] = lab("Prof. Miller"); filmbrain.save(i, m); d2 = r.draw; r.draw = lambda x: {**d2(x), "show": {**d2(x)["show"], "labels": lab("Prof. Miller")}}; r.look(i)
        ok("35: a false name never stays on a picture", said(i)[1].get("plain") is True and "Miller" not in json.dumps(meme.load(i)), said(i)[1])
        for k in ("check",): setattr(film, k, REAL[(film, k)])
        r = Room().on(); r.at = i = new("text"); m = meme.load(i); film.shots(m)[0][1]["show"]["labels"] = lab("40 feet"); film.shots(m)[1][1]["heads"] = [{"text": "Built in 1900", "at": .5}, {"text": "The wheel", "at": 1.5}]; m["short"]["description"] = "About 40 feet long. #x"; filmbrain.save(i, m); brain.write(filmbrain.notes(i), {**file(i, "facts.json"), "facts": [{"fact": "The hall is 40 feet long. The town was built in 1900.", "src": [1]}]}); r.look(i); n = (len(r.looks), len(r.sheets))
        def reads(p):
            w = json.loads(p.split("WORDS IN THE PICTURES\n")[1].split("\nIs every")[0]); return {"wrong": [{"id": x["id"], "why": "no source says it", "better": "" if "1900" in x["words"] else "40 inches" if x["shot"] else "It was found. #x"} for x in w if "1900" in x["words"] or "40 feet" in x["words"]]}
        r.answer = reads; a, b = filmbrain.true_words(i, told.append), filmbrain.true_words(i, told.append); s = said(i)
        ok("35: false words in a picture are put right or taken away, each word is asked once, and one reads why", (a, b, len(r.other)) == (True, False, 1) and s[0]["show"]["labels"][0]["text"] == "40 inches" and [h["text"] for h in s[1]["heads"]] == ["The wheel"] and meme.load(i)["short"]["description"] == "It was found. #x" and any("no source says it" in t for t in told), (a, b, len(r.other), s[0]["show"]["labels"], s[1].get("heads"), told))
        r.look(i); ok("35: a picture in which only words changed is measured again, not judged again", len(r.looks) == n[0] and r.sheets[n[1]:] == [((1, 2), True)], (n, len(r.looks), r.sheets))
        i = new("text2", approved=True); m = meme.load(i); film.shots(m)[0][1]["note"] = "Built in 1900"; filmbrain.save(i, m); was = meme.load(i); a = filmbrain.true_words(i, told.append); ok("44: in an approved script a doubtful word is only a note", a is False and meme.load(i) == was and "1900" in file(i, "look.json")[0]["say"], file(i, "look.json"))
        lost = []
        def pictures(i, m, say=print, *a): raise film.Unusable({"small": "it is too small"})
        film.pictures = pictures; i = idea("photo"); r.answer = lambda p: {**copy.deepcopy(FACTS), "pictures": {"small": {"url": "https://x"}, "good": {"url": "https://y", "credit": "NASA", "shows": "it"}}} if "collect everything" in p else {}; fails(filmbrain.write, i, told.append)
        ok("6: a photo that can not be used is gone before the Animator sees it", list(file(i, "facts.json")["pictures"]) == ["good"], file(i, "facts.json"))
    tried("35: facts", facts)

    def breaks():
        r = Room().on(); i = new("js"); plain_sheet = film.sheet
        def sheet(i, p, only, say, tall=False):
            if 2 in only and "bright" not in said(i)[1]["show"]: raise RuntimeError("a picture could not be drawn: shot 2: TypeError: prof.reduce is not a function")
            return plain_sheet(i, p, only, say, tall)
        film.sheet = sheet; got = r.look(i); ok("50: a shot that the drawing program can not draw goes back to the Animator, and the film goes on", got is True and len(r.draws) == 1 and "prof.reduce is not a function" in r.draws[0] and "stops at this picture" in r.draws[0] and r.sheets[0][0] == (1, 3), (got, len(r.draws), r.sheets))
        r = Room().on(); i = new("py")
        def plan(i, m, say=print):
            for _, s in film.shots(m):
                if s["say"] == line(2) and "bright" not in s["show"] and not s.get("plain"): raise TypeError("'<' not supported between instances of 'str' and 'int'")
            return []
        film.plan = plan; got = r.look(i); ok("50: also when the times of one shot can not be planned", got is True and len(r.draws) == 1 and "shot 1: the drawing program stops" in r.draws[0] and line(2) in r.draws[0].split("THE CHAPTER")[1].split("THE SHOTS")[0], (got, len(r.draws)))
        r = Room().on(); r.at = i = new("late"); n = []
        def make(i, say=print):
            n.append(1)
            if "bright" not in said(i)[2]["show"]: raise RuntimeError("the finished film has faults: nothing moves in shot 3 from 31.2 s")
            return True
        film.make = make; got = filmbrain.finish(i, told.append); ok("50: a fault in the finished film goes back to the Animator too", got is True and len(n) == 2 and len(r.draws) == 1 and "nothing moves for 3 seconds or more in this shot" in r.draws[0], (got, len(n), len(r.draws)))
        film.make = lambda i, say=print: (_ for _ in ()).throw(RuntimeError("the finished film has faults: loudness is -20 instead of -14")); e = fails(filmbrain.finish, i, told.append); ok("28: an error reaches the owner in plain words, and the exact one is kept", "Press Try again" in e and "loudness" not in e and "loudness" in (meme.WORK/i/"stopped.txt").read_text(), e)
        filmbrain.look = lambda i, say: (_ for _ in ()).throw(subprocess.TimeoutExpired(["claude", "-p", "You are the ANIMATOR"], 1800)); e = fails(filmbrain.finish, i, told.append); ok("28: an answer that never comes is said in plain words", "Claude did not answer" in e and "ANIMATOR" not in e, e)
        def weak(i, say): (meme.WORK/i/"weak.json").write_text(json.dumps({"2": ["In the upright version for phones: the words \"About 12\" are there for only 1.1 seconds. Begin earlier"], "3": ["x"]})); return False
        filmbrain.look = weak; got = filmbrain.finish(i, told.append); t = (meme.WORK/i/"needs-you").read_text()
        ok("28: the owner reads one plain sentence with the time, no order for the Animator", got is False and re.fullmatch(r"2 moments of this film are not clear enough yet, the first one at 0:0\d\. Press Try again, or throw it away\.", t), t)
        filmbrain.look = REAL[(filmbrain, "look")]
        for e, w in (("shot 3: it says a number but names no source", "drawing"), ("Claude is signed out. Open Terminal, type claude and sign in.", "signed out"), ("API Error: 500", "did not answer"), ("the script is still too short. It is kept", "script")): t = filmbrain.for_owner(RuntimeError(e)); ok(f"28: plain words for: {e[:34]}", w in t and "shot" not in t, t)
        r = Room().on(); i = new("bug", 12); film.sheet = lambda i, p, only, say, tall=False: (_ for _ in ()).throw(RuntimeError(f"a picture could not be drawn: shot {only[0]}: ReferenceError: x is not defined")); e = fails(r.look, i); ok("50: when no picture can be drawn at all, that is no work for the Animator", "ReferenceError" in e and not r.draws, (e, len(r.draws)))
        r = Room().on(); r.at = i = new("own", approved=True); r.draw = lambda x: shot(2); film.make = lambda i, say=print: said(i)[1].get("plain") or (_ for _ in ()).throw(RuntimeError("a picture could not be drawn: shot 2: TypeError: x")); got = filmbrain.finish(i, told.append); ok("50: without its plain card there would be no video, so an approved script gets one too", got is True and [bool(s.get("plain")) for s in said(i)] == [False, True, False], (got, said(i)[1]))
    tried("50: breaks", breaks)

    # with a real browser: the plain cards are clean pictures in all sizes, and a small print knows the same picture again
    try: film.browser(); there = True
    except RuntimeError: there = False; print("SKIP  drawing: no browser")
    def drawn():
        i = new("real"); m = meme.load(i); long = "The people of the town had waited eleven years for the bridge, and when the first wind came in October 1932 it began to sing so loudly that nobody could sleep"
        m["chapters"][0]["shots"] = [{**filmbrain.words_only({"say": t, "src": [1]}, "The night of the wind", k)} for t in (line(1), long) for k in ("quote", "list")]; m["short"]["shots"] = [1, 4]; ok("0: the plain cards are complete", film.check(m) == [], film.check(m)); filmbrain.save(i, m)
        p = film.plan(i, m, quiet); _, a = film.sheet(i, p, (), quiet); w = [Path(x) for x in _]; wide = shutil.copy2(w[0], T/"wide.jpg"); t_, b = film.sheet(i, film.upright(m, p), (), quiet, True); shutil.copy2(t_[0], T/"tall.jpg")
        ok("0: the program finds no fault in a plain card, wide and upright", a == [] and b == [], a+b)
        j = new("wrong", 2); x = meme.load(j); film.shots(x)[1][1]["show"]["parts"][0].update(shape="lathe", profile="left"); files, w = filmbrain.sheets(j, x, (1, 2), quiet, measure=False); ok("50: a real picture that can not be drawn is named, and the others are drawn", [f[1:] for f in files] == [((1,), False), ((1,), True)] and len(w) == 1 and w[0].startswith("shot 2: "+filmbrain.UNDRAWN+": TypeError: ") and "http" not in w[0], (files, w))
        filmbrain.QUICK = True; B = filmbrain.Book(i); B.passes(1, "k"); film.sheet(i, film.upright(m, p), (1, 2), quiet, True); ok("34: a real picture that is drawn again has the same print, another one has not", B.same(1, "k") and not B.same(2, "k")); filmbrain.QUICK = False
        filmbrain.toon = lambda: True; film.brand = lambda: {"cartoon": True}; j = new("toon"); m = meme.load(j); m["chapters"][0]["shots"] = [filmbrain.words_only({"say": t, "src": [1]}, "One", "quote") for t in (line(1), long)]; m["short"]["shots"] = [1, 2]; p = film.plan(j, m, quiet)
        t_, a = film.sheet(j, p, (), quiet); shutil.copy2(t_[0], T/"toon.jpg"); t_, b = film.sheet(j, film.upright(m, p), (), quiet, True); shutil.copy2(t_[0], T/"toontall.jpg"); ok("0: the plain card of the cartoon has no measured fault", film.check(m) == [] and a == [] and b == [], film.check(m)+a+b)
        if os.environ.get("KEEP"): [shutil.copy2(T/f, os.environ["KEEP"]) for f in ("wide.jpg", "tall.jpg", "toon.jpg", "toontall.jpg")]
    if there: tried("0: drawn", drawn)
finally: shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)}/{len(res)} passed"); sys.exit(0 if all(res) else 1)
