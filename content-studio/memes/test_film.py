#!/usr/bin/env python3
"""Tests the film maker in a temporary copy: a stand-in voice and a stand-in Claude, real drawing when a browser is here. No network."""
import array, copy, json, math, os, re, shutil, subprocess, sys, tempfile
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
strange = film.strange; film.strange = lambda m, **k: [x for x in strange(m) if '"bright"' not in x]      # the drawings of this test count their versions under a name that no real drawing has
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
    def healed(first, then, k="bolt"): return lambda m: (s0(m).update(first), m["chapters"].append({"title": "Two", "shots": [{**{q: v for q, v in copy.deepcopy(s0(m)).items() if q not in ("slip", "mend")}, **then}]}))
    ok("the picture that slipped can click back once, later", bad(healed({"slip": "bolt"}, {"mend": "loose"})) == "" and "mend puts" in bad(healed({}, {"mend": "loose"})) and "mend puts" in bad(healed({"mend": "bolt"}, {"slip": "loose"})) and "never says" in bad(healed({"slip": "bolt"}, {"mend": "rocket"})), (bad(healed({"slip": "bolt"}, {"mend": "loose"})), bad(healed({"mend": "bolt"}, {"slip": "loose"}))))
    no_ = lambda **k: bad(lambda m: s0(m).update(**k))
    ok("a silence stands before a word that is said, never before the first one, and not for long", all(w in no_(hold=[h]) for h, w in (({"before": "rocket", "for": 1}, "must be spoken"), ({"before": "One", "for": 1}, "must be spoken"), ({"before": "bolt", "for": 9}, "at most 5"), ({"before": "bolt"}, "for"))) and no_(hold=[{"before": "bolt", "for": 1}], wait=1.5) == "" and "0 to 8" in no_(wait=20), [no_(hold=[{"before": "bolt"}]), no_(hold=[{"before": "bolt", "for": 1}], wait=1.5)])
    v = {"dur": 2.0, "words": [["One", 0, .3], ["small", .4, .7], ["bolt", .8, 1.1], ["was", 1.2, 1.4], ["loose.", 1.5, 1.9]]}; w, cuts = film.held({"hold": [{"before": "bolt", "for": 1.1}, {"before": "loose", "for": .05}]}, v)
    ok("the silence moves every later word, and a gap that is long enough stays as it is", w["words"][:2] == v["words"][:2] and [round(x[1], 3) for x in w["words"][2:]] == [1.8, 2.2, 2.5] and abs(w["dur"]-3) < 1e-6 and len(cuts) == 1 and abs(cuts[0][2]-1) < 1e-6 and .4 <= cuts[0][0] < cuts[0][1] <= .83, (w, cuts))
    fake = [{"n": k+1, "at": 2.0*k, "dur": 2.0, "say": "x", "words": [["x", 0, 1]], "wav": "x.wav", "show": {"type": "number", "at": .5}, "chapter": "", "mood": "calm"} for k in range(3)]
    d3 = film.dress({"chapters": [{"title": "One", "shots": [1, 2]}, {"title": "Two", "shots": [3]}], "next": "x"*90}, fake); kinds = [s["show"]["type"] for s in d3]; kit = (film.KIT/"kit.js").read_text()
    ok("our opening comes after the first chapter, our closing at the end", kinds == ["number", "number", "opening", "number", "ending"] and d3[3]["at"] == 9.4 and d3[-1]["last"] and not d3[3]["last"] and d3[-1]["show"]["next"] == "" and len(fake) == 3, kinds)
    c = [(round(t-4, 2), k) for t, k, _ in film.cues(d3) if 4 <= t < 9.3]
    ok("the sounds of the opening fall on its pictures", (1.3, "clack") in c and (3.0, "slip") in c and "CLACK = 1.3, NAME = 3;" in kit, c)
    # --- every long film gets our own short opening and closing in the look of its channel: they speak, and their words are recorded once for all films
    keep, asked, two = (film.brand, film.voice, film.heard), [], {"chapters": [{"title": "One", "shots": [1, 2]}, {"title": "Two", "shots": [3]}], "next": "The film after this"}
    film.voice = lambda i, m, say=print: (asked.append(i), [(Path("x.wav"), {"dur": .4*len(s["say"].split())+.2, "words": [[w, round(.4*k+.1, 2), round(.4*k+.4, 2)] for k, w in enumerate(s["say"].split())]}) for _, s in film.shots(m)])[1]; film.heard = lambda i, p, say: []
    for ch, other in (("space", "macro"), ("history", "bright")):
        film.brand = lambda: next(k for k in film.brands.built() if k["id"] == ch); b_ = film.brand(); mine_ = [{**s, "heads": [], "show": {"type": "stage", "cast": [{"id": "me", "who": "hero", "wear": "viking"}]}} for s in fake]
        d = film.dress({**two, "look": b_["film_look"]}, mine_, "x", lambda t: None); a, z = d[2], d[-1]; words_ = json.dumps([a, z])
        ok(f"a long film of {ch} gets the short opening and the closing of its channel, and both speak", [s["n"] for s in d] == [1, 2, "opening", 3, "ending"] and a["words"] and z["words"] and z["subs"] and a["dur"] < 8 and 5 < z["dur"] < 20 and z["last"] and not a["last"] and "The film after this" in words_ and b_["name"] in words_ and "$" not in words_ and round(d[3]["at"], 3) == round(4+a["dur"], 3), ([s["n"] for s in d], a["dur"], z["dur"], words_[:400]))
        ok(f"their sounds have a place: {ch}", all(x[0] >= 0 for x in film.cues(d)) and any(4 <= x[0] < 4+a["dur"] for x in film.cues(d)), film.cues(d)[:9])
        ok(f"a film in another look keeps the drawn opening: {ch}", [bool(s["words"]) for s in film.dress({**two, "look": other}, mine_, "x", lambda t: None)] == [True, True, False, True, False])
    ok("the hero wears in them what he wears in this film", "viking" in json.dumps(a["show"]) and "viking" in json.dumps(z["show"])); ok("the words of the opening and the closing are recorded once for all films", set(asked) == {"_ours"}, asked)
    film.heard = lambda i, p, say: ["shot opening: the script says one thing, we hear another"]; said_ = []; ok("an opening that he does not speak clearly never stops a film: then the drawn one stands there", [bool(s["words"]) for s in film.dress({**two, "look": "paper"}, mine_, "x", said_.append)] == [True, True, False, True, False] and "not spoken clearly" in said_[-1], said_)
    ok("a film with one chapter has no opening", film.dress({"chapters": [{"title": "One", "shots": [1, 2, 3]}]}, fake, "x") is fake); film.brand, film.voice, film.heard = keep
    x = film.subs({"words": [["One", .1, .4], ["small", .5, .8], ["bolt", .9, 1.2]], "dur": 3}, film.LINE); ok("a subtitle knows when each of its words is spoken", len(x) == 1 and x[0]["text"] == "One small bolt" and x[0]["w"] == [[.1, .4], [.5, .8], [.9, 1.2]], x)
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
        truck = lambda m, **q: q0(m).setdefault("props", []).append({"id": "zz", "what": "truck", "x": .5, **q})
        ok("people and things can stand on a truck that somebody drives, but not on nothing", not cbad(lambda m: (truck(m, driver="digger"), q0(m)["cast"][0].update(on="zz"), q0(m)["props"].append({"id": "yy", "what": "bang", "on": q0(m)["cast"][0]["id"]}))) and "on needs the id" in cbad(lambda m: q0(m)["cast"][0].update(on="zz")) and "on needs the id" in cbad(lambda m: truck(m, on="zz")) and "only a truck" in cbad(lambda m: truck(m, what="barrel", driver="digger")), cbad(lambda m: (truck(m, driver="digger"), q0(m)["cast"][0].update(on="zz"))))
        js = (film.KIT/"cartoon.js").read_text(); part = lambda a, b: js[js.index(a):js.index(b, js.index(a))]
        miss = [w for n, a, b in (("wear", "const WEAR", "export const FACES"), ("face", "export const FACES", "const ARMS"), ("arm", "const ARMS", "const NEAR"), ("what", "const THING", "export const thing"), ("place", "const PLACE", "function ridge"), ("sky", "const SKY", "const PLACE")) for w in film.STAGE[n] if w not in ("wave", "none") and not re.search(rf"[ {{]{w}:", part(a, b))]
        size = part("const SIZE", "function prop"); ok("a label finds the top of every thing", [w for w in film.STAGE["what"] if w != "wall" and f"{w}: [" not in size] == [] and "under(l.on[0] * W, l.on[1] * H, where)" in js and "id of a person or a thing" in (film.KIT/"CARTOON.md").read_text())
        ok("everything the guide allows can be drawn", miss == [] and all(w in (film.KIT/"CARTOON.md").read_text() for v in film.STAGE.values() for w in v), miss)
        ok("animals, tools and steps of the guide are known to the drawing too", [w for n in ("who", "hold", "do") for w in film.STAGE[n] if w not in ("hero", "man", "woman", "stand") and f'"{w}"' not in js and f" {w}:" not in js] == [])
        emus = lambda m: q0(m).update(place="field", cast=q0(m)["cast"]+[{"id": "em", "who": "emu", "x": .7, "n": 5, "spread": .5}], props=[{"id": "tr", "what": "truck", "x": .3}], acts=[{"who": "em", "at": 1, "do": "peck", "for": 2}, {"who": "tr", "at": 1, "do": "move", "to": .6}, {"who": q0(m)["cast"][0]["id"], "at": 1, "do": "ride", "to": .6}], labels=[], bubbles=[])
        ok("emus, a truck and a man who rides on it are allowed", cbad(emus) == "" and "ride needs to" in cbad(lambda m: (emus(m), q0(m)["acts"][2].pop("to"))), cbad(emus))
        ok("a carried thing stays in the picture, and a big thing keeps a normal line", "X: inside(s," in js and "W - need" in js and "pen = 1 / Math.max(1, (p.size || 1) / 1.3)" in js and "grave: () =>" in js and "wall grave" not in js)
        # what the Animator takes away stays away: words from an older try can not come back by themselves
        c = film.cues([{"at": 1.0, "dur": 5, "show": {"type": "stage", "cast": [{"id": "g", "who": "goose"}, {"id": "me", "who": "hero"}], "acts": [{"who": "g", "at": 1, "do": "honk"}, {"who": "me", "at": 1.5, "do": "flee"}]}}]); ok("the goose is heard, then his feet", [1.0+1, "honk"] == c[0][:2] and [2.5, "bongo"] in [x[:2] for x in c], c)
        def stamps(): a = film.stamp(); t_ = film.TOON; film.TOON = (); b_ = film.stamp(); film.TOON = t_; return a != b_
        here = stamps(); film.brand = real_brand; ok("a new cartoon draws only the cartoon films again", here and not stamps()); film.brand = lambda: next(k for k in film.brands.built() if k["id"] == "history")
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
    bad_ = copy.deepcopy(hub); sc = next(s for c in bad_["chapters"] for s in c["shots"] if any(p["shape"] == "group" for p in s["show"].get("parts") or [])); sc["show"]["moves"].append({"part": next(p["id"] for p in sc["show"]["parts"] if p["shape"] == "group"), "at": 0, "fade": 0}); ok("a group that should fade is refused", any("can not fade" in x for x in film.check(bad_)), film.check(bad_))
    two_ = lambda h, sw: [{"id": "a", "shape": "cyl", "mat": "steel", "r": 1.28, "hole": 1.2, "h": 2, "sweep": [160, 380]}, {"id": "b", "shape": "cyl", "mat": "steel", "r": 1.33, "hole": h, "h": .1, "sweep": sw}]
    ok("two parts that share a surface are refused, because they flicker", len(film.flicker(two_(1.2, [160, 380]))) == 1 and film.flicker(two_(1.17, [158, 382])) == [], film.flicker(two_(1.17, [158, 382])))
    road = {"id": "deck", "shape": "strip", "mat": "concrete", "size": [8, .05, .8], "waves": 2}; wall = {"id": "wall", "shape": "strip", "mat": "steel", "size": [8, .14, .03], "with": "deck", "off": [.04, .4]}; rod = {"id": "rod", "shape": "tube", "mat": "steel", "r": .02, "pts": [[2, 1, .4], {"on": "deck", "x": 2, "z": .4}]}
    swing = {"part": "deck", "at": "bolt", "swing": {"twist": 30, "every": 3}}
    def bridge(parts, *moves): return lambda m: s0(m)["show"].update(parts=copy.deepcopy(parts), moves=copy.deepcopy(list(moves) or [swing]))
    ok("a road twists in one piece, and its walls and rods go with it", bad(bridge([road, wall, rod])) == "", bad(bridge([road, wall, rod])))
    for name, ch, word in (("a wall that goes with something that is no strip", bridge([part, {**wall, "with": "b"}], {"part": "b", "at": "bolt", "by": [1, 0, 0]}), "must be a strip that comes before it"), ("a rod that hangs on nothing", bridge([rod, road]), "hangs on deck"), ("a twist of something that can not twist", bridge([part, road], {"part": "b", "at": "bolt", "twist": 20}), "only a strip can"),
                           ("a swing without a direction", bridge([road], {"part": "deck", "at": "bolt", "swing": {"every": 2}}), "a swing needs"), ("a wall that is moved twice", bridge([road, wall], swing, {**swing, "part": "wall"}), "moves along by itself"), ("a road without a size", bridge([{**road, "size": 8}]), "needs size")):
        ok("refuses: "+name, word in bad(ch), bad(ch))
    man = {"id": "prof", "shape": "person", "wear": "suit", "pos": [-1, 0, 0], "right": {"part": "b", "off": [0, 0, .1]}, "look": [0, 1, 0]}; reach = {"part": "prof", "at": "bolt", "left": [0, 1, 0]}; full = bridge([man, part, {"id": "h", "shape": "hand", "pose": "grip"}], reach, {"part": "prof", "at": "loose", "right": "down"}, {"part": "prof", "at": 0, "by": [1, 0, 0]})
    ok("people and hands stand in a scene, and a hand may hold a thing that comes later in the list", bad(full) == "", bad(full))
    for name, ch, word in (("clothes nobody has", bridge([part, {**man, "wear": "crown"}], reach), "wear of prof must be one of"), ("a hand on a thing that is not there", bridge([part, {**man, "right": {"part": "zz"}}], reach), "right of prof needs a place"), ("eyes for a box", bridge([part, man], {"part": "b", "at": "bolt", "look": [0, 0, 0]}), "is no person"), ("a person as a pattern", bridge([part, {**man, "copies": {"n": 3}}], reach), "can not have copies")):
        ok("refuses: "+name, word in bad(ch), bad(ch))
    gate = {"id": "w", "shape": "box", "mat": "grey", "size": [2, 2, .1], "hole": .4}; can = {"id": "can", "shape": "box", "mat": "steel", "size": [.6, .5, .6], "hole": [.5, .5], "through": "y"}; bag_ = {"id": "bag", "shape": "bag", "mat": "plastic", "size": [.7, .8, .7]}; hose = {"id": "hose", "shape": "tube", "mat": "orange", "r": .04, "ribs": True, "pts": [[0, 0, 0], [.4, .3, 0], [.8, 0, 0]]}
    room = {"id": "room", "shape": "box", "mat": "grey", "size": [2, 1.4, 1], "open": ["front", "bottom"], "wall": .04}
    full = bridge([gate, can, bag_, hose, room], {"part": "bag", "at": "bolt", "suck": .3}, {"part": "w", "at": "loose", "hole": .6}, {"part": "can", "at": 0, "hole": [.4, .4]}); ok("a wall with an opening, an open can, a clear bag and a hose stand in a scene", bad(full) == "", bad(full))
    rag = {"id": "rag", "shape": "ball", "r": .3, "mat": "linen", "crumple": .5}; ok("a crumpled towel stands in a scene and can be crumpled more", bad(bridge([part, rag], {"part": "rag", "at": "bolt", "crumple": .9})) == "", bad(bridge([part, rag], {"part": "rag", "at": "bolt", "crumple": .9})))
    seal = {**bag_, "id": "seal", "mat": "grey", "band": [-.3, -.18], "round": .05}; ok("a strip of tape sticks on a bag, and leaves a side open", bad(bridge([part, bag_, seal, {**seal, "id": "cut", "open": ["front"]}], {"part": "seal", "at": "bolt", "fade": 1})) == "", bad(bridge([part, bag_, seal, {**seal, "id": "cut", "open": ["front"]}], {"part": "seal", "at": "bolt", "fade": 1})))
    for name, ch, word in (("a crumpled box", bridge([{**part, "id": "x", "crumple": .5}]), "only a ball can be crumpled"), ("tape above the bag", bridge([part, {**seal, "band": [.5, 3]}]), "band of seal is a strip"), ("tape on a box", bridge([{**part, "id": "x", "band": [0, .1]}]), "band of x is a strip"), ("tape that is open at the top", bridge([part, {**seal, "open": ["top"]}]), "open of seal leaves out"), ("a towel crumpled three times over", bridge([part, rag], {"part": "rag", "at": "bolt", "crumple": 3}), "crumple of rag is a number")):
        ok(f"{name} is refused", word in bad(ch), bad(ch))
    for name, ch, word in (("a hole as big as the wall", bridge([part, {**gate, "hole": 1.1}]), "hole of w must be smaller"), ("a hole through a side that is not there", bridge([part, {**gate, "through": "up"}]), "through of w must be"), ("a round hole that becomes square", bridge([gate], {"part": "w", "at": "bolt", "hole": [.3, .3]}), "stays round"), ("a hole that grows out of its wall", bridge([gate], {"part": "w", "at": "bolt", "hole": 1.2}), "hole of w must be smaller"), ("a box open at a side that is not there", bridge([part, {**room, "open": ["door"]}]), "open of room takes away"), ("a ball that is open", bridge([part, {"id": "o", "shape": "ball", "mat": "steel", "r": .2, "open": "top"}]), "open of o takes away"), ("a box that is sucked in", bridge([part], {"part": "b", "at": "bolt", "suck": .2}), "only a bag can"), ("a bag without its size", bridge([part, {"id": "bag", "shape": "bag", "mat": "plastic", "size": 1}]), "needs size [x, y, z]")):
        ok("refuses: "+name, word in bad(ch), bad(ch))
    def shows(p, **more):
        def ch(m): m["pictures"] = {"real": {"url": "https://images-assets.nasa.gov/image/a/a~orig.jpg", "credit": "NASA"}}; bridge([part], {"part": "b", "at": "bolt", "by": [1, 0, 0]})(m); s0(m)["show"]["photo"] = p; s0(m).update(more); [s.pop("slip", None) for _, s in film.shots(m)] if "slip" not in more else None
        return ch
    ok("a real photo may go over a drawing at a word", bad(shows({"img": "real", "at": "loose", "marks": [{"at": "loose +0.8", "x": .5, "y": .5, "text": "The bolt"}]})) == "", bad(shows({"img": "real", "at": "loose"})))
    for name, ch, word in (("a photo that is not in the list", shows({"img": "other", "at": "loose"}), "picture other is not in the list"), ("a photo that nobody calls", shows({"img": "real"}), "the word at which it comes"), ("a photo at a word that is never said", shows({"img": "real", "at": "zebra"}), "never says"), ("a photo in the shot that slips", shows({"img": "real", "at": "loose"}, slip="bolt"), "can not slip"), ("a mark without a place", shows({"img": "real", "at": "loose", "marks": [{"at": "loose", "text": "x"}]}), "need at, x and y")):
        ok("refuses: "+name, word in bad(ch), bad(ch))
    seen_ = lambda dur=10, **q: film.moments({"dur": dur, "heads": q.pop("heads", []), "show": q}); lab = lambda a, b=None: {"at": a, **({"until": b} if b else {})}
    ok("the checker sees the usual three moments", seen_() == [3, 6.2, 9.5], seen_()); m1, m2 = seen_(labels=[lab(.2, 2), lab(4, 5.5), lab(8)]), seen_(heads=[lab(1, 2.4)], labels=[lab(k, k+1.2) for k in (3, 5, 7)])
    ok("a label that ends early is seen too, and every one if three moments can do it", any(.7 <= t <= 1.75 for t in m1) and any(4.5 <= t <= 5.25 for t in m1) and m1[2] >= 8.5 and sum(any(k+.5 <= t <= k+.95 for t in m2) for k in (3, 5, 7)) >= 2, (m1, m2))
    m3 = seen_(moves=[{"part": "deck", "at": 1, "swing": {"twist": 30, "every": 2.6}}]); ok("what swings is seen far out", all(abs(abs(math.sin((t-1)/2.6*6.2832))-1) < .01 for t in m3) and len(set(m3)) == 3 and max(m3) <= 9.6, m3); ok("a very short shot has moments too", len(seen_(.7)) == 3 and all(0 < t <= .7 for t in seen_(.7)), seen_(.7))
    m4 = seen_(type="scene", labels=[lab(.3)], photo={"img": "real", "at": 6.0}); m5 = seen_(type="scene", labels=[lab(6.5)], photo={"img": "real", "at": .2, "until": 4.0}); ok("the checker sees the drawing with its words, and the photo", m4[0] < 6 <= m4[2]-.9 and .8 <= m4[0] and 1.1 <= m5[0] <= 3.75 and m5[2] >= 7, (m4, m5))
    js_ = (film.KIT/"people.js").read_text(); ok("the program and the drawing know the same clothes, poses and hands", all(f"  {w}: {{" in js_ for w in film.FOLK["person"]["wear"]) and f'POSES = {json.dumps(list(film.FOLK["person"]["pose"]))}' in js_ and f'GRIPS = {json.dumps(list(film.FOLK["hand"]["pose"]))}' in js_ and all(w in (film.KIT/"WRITE.md").read_text() for v in film.FOLK["person"].values() for w in v))
    say_ = [[w, n*.5, n*.5+.4] for n, w in enumerate("it was wrong but it was late".split())]; near_ = [{"word": w[0], "from": w[1]+.1, "to": w[2]} for w in say_]
    late_ = [[w, a+(1.5 if n > 2 else 0), b+(1.5 if n > 2 else 0)] for n, (w, a, b) in enumerate(say_)]; back_ = film.retime(late_, near_, 6.0)
    ok("words that our times put too late move to where they are really spoken", all(abs(x[1]-y["from"]) < .05 for x, y in zip(back_, near_)) and film.retime(say_, near_, 6.0) == say_ and film.retime(late_, near_[:2], 6.0) == late_, back_)
    sh_ = lambda q, heads=(): {"n": 4, "dur": 5.0, "show": q, "heads": list(heads)}
    pho_ = lambda a, b=None, **q: sh_({"type": "scene", "photo": {"img": "real", "at": a, **({"until": b} if b else {})}, **q}); r_ = film.reading([pho_(2.0), pho_(4.0), pho_(2.0, labels=[{"text": "Hidden", "at": 1.5}]), pho_(0, 2.4, labels=[{"text": "After", "at": 1.0}]), pho_(1, 3.5, labels=[{"text": "Cut", "at": .5, "until": 3.9}])])
    ok("a photo that is gone at once, and words that it covers, are found", len(r_) == 3 and "the photo is there for only 1.0" in r_[0] and "Hidden" in r_[1] and "Cut" in r_[2], r_)
    ok("a photo over a drawing is heard, loaded and named", [1.0+2, "wipe", .7] in film.cues([{"at": 1.0, "dur": 5, "show": {"type": "scene", "parts": [], "photo": {"img": "real", "at": 2}}}]) and film.photos({"show": {"type": "scene", "photo": {"img": "real"}}}) == ["real"] and film.photos({"show": {"type": "photo", "img": "a", "then": "b"}}) == ["a", "b"] and film.photos({"show": {"type": "stage"}}) == [])
    r_ = film.reading([sh_({"type": "stripes", "disks": [{"at": 2.0}]}), sh_({"type": "scene", "labels": [{"text": "Lens", "at": 4.4}]}), sh_({"type": "scene", "labels": [{"text": "Fine", "at": 1.0, "until": 3.0}]}, [{"text": "Short", "at": 1.0, "until": 1.5}])]); ok("an empty beginning and words too short to read are found", len(r_) == 3 and "empty" in r_[0] and "Lens" in r_[1] and "Short" in r_[2], r_)
    got = filmbrain.think(say=quiet); ok("ideas: only complete ones that the judge likes reach the owner", [x["caption"] for x in got] == ["Why did the bridge hum?"], got)
    i = brain.accept(got[0])
    ok("your yes puts it into the queue, script still to come", meme.problems(i) == [] and "chapters" not in meme.load(i), meme.problems(i))
    m = filmbrain.write(i, quiet); asked = (T/"asked").read_text()
    ok("research, script, fact check, repair, pictures, repair", len(film.shots(m)) == 150 and asked.count("FACT CHECKER") == 2 and asked.count("ANIMATOR") == 2 and asked.count("WRITER") == 2, asked)
    n = asked.count("\n"); filmbrain.write(i, quiet); ok("a finished script is not written again", (T/"asked").read_text().count("\n") == n)
    # the shared lock: it is held while drawing, and gone after it, after a stop and after low memory
    lock = T/"bin/lock"; lock.write_text(f"#!/bin/sh\nshift\necho in >> {T}/held\n\"$@\"\necho out >> {T}/held\n"); lock.chmod(0o755); cfg = json.loads((S/"config.local.json").read_text())
    def use(x): (S/"config.local.json").write_text(json.dumps({**cfg, "gpu_lock": str(x)}))
    held = lambda: (T/"held").read_text().split() if (T/"held").exists() else []
    use(lock)
    with film.chip(quiet) as on: inside = on() and held() == ["in"]
    ok("drawing holds the shared lock and gives it back", inside and held() == ["in", "out"], held())
    p = subprocess.Popen([sys.executable, "-c", "import film, time\nwith film.stops_cleanly(), film.chip(print):\n try: print('drawing', flush=True); time.sleep(60)\n except (Exception, SystemExit): time.sleep(60)"], cwd=S, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    while "drawing" != p.stdout.readline().strip(): pass
    p.terminate(); p.wait(15); ok("a stopped film gives the lock back too", held() == ["in", "out"]*2, held())
    (T/"bin/full").write_text("#!/bin/sh\nexit 75\n"); (T/"bin/full").chmod(0o755); use(T/"bin/full")
    def enter():
        with film.chip(quiet): pass
    ok("no memory, no drawing", "memory" in fails(enter)); (S/"config.local.json").write_text(json.dumps(cfg))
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
    # a stop in the middle: what was spoken and what was good stays
    G_ = copy.deepcopy(F); [s.update(say=s["say"]+" again") for _, s in film.shots(G_)]; (meme.QUEUE/"v.json").write_text(json.dumps(G_)); n_ = len(jobs()); lines_ = lambda: [len(x["lines"]) for x in jobs()[n_:]]
    def right(f): return [{"word": w.lower(), "from": s, "to": e} for w, s, e in json.loads(Path(f).with_suffix(".json").read_text())["words"]]
    def breaks(f): raise RuntimeError("stopped here")
    def first_only(f): story.hear = breaks; return right(f)
    story.hear = first_only; stopped_ = fails(V); half_ = lines_(); story.hear = right; r_ = V(); story.hear = hear
    ok("after a stop no spoken piece is spoken again", "stopped here" in stopped_ and half_ == lines_() == [len(r_)] and all(f.with_suffix(".good").exists() for f, _ in r_) and not list(r_[0][0].parent.glob("*.part")) and not list(r_[0][0].parent.glob("*-?.wav")), (stopped_, half_, lines_()))
    (meme.QUEUE/"v.json").write_text(json.dumps(F))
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
        if "FACT CHECKER" in p: return {"ok": True, "wrong": []} if not verdicts or verdicts.pop(0) else {"ok": False, "wrong": [{"say": "x", "why": "y", "better": "z"}]}
        if "WRITER of a film" in p: return {"chapters": [{"title": "One", "mood": "calm", "lines": [{"say": "The loose bolt sings in the wind and nobody hears it because the river is louder", "src": [1], "see": "a bolt"}]*10}], "thumb": "One loose bolt"}
        return {"title": "One", "mood": "calm", "shots": [scene("The loose bolt sings in the wind and nobody hears it because the river is louder")]*10}
    verdicts = []; filmbrain.brain.ask = quick_ask; before = brain.read(meme.WORK/"ideas.json", [])
    i = story.idea("a bolt that sang", quiet); many = lambda w: sum(w in p for p in asked)
    count = lambda: (many("FACT CHECKER"), many("WRITER of a film")); up = filmbrain.REPAIRS; draft = meme.WORK/i/"draft.json"
    verdicts += [0]*(up+1); bad = fails(filmbrain.write, i, quiet); ok("a script that still has mistakes after the last repair never goes on", f"after {up} repairs" in bad and not (meme.WORK/i/"script.json").exists() and "chapters" not in meme.load(i) and count() == (up+1, up+1), (bad, count()))
    del asked[:]; verdicts += [0, 0, 0, 0, 1]; keep_ = draft.exists(); m = filmbrain.write(i, quiet); ok("a new try goes on with the kept script, and the last repair is checked too", keep_ and not draft.exists() and len(m["chapters"]) == 1 and not verdicts and count() == (5, 4), (keep_, verdicts, count()))
    checks_ = [q for q in asked if "FACT CHECKER" in q]; ok("the fact checker hears what was repaired after its last check", "REPAIRED AFTER" not in checks_[0] and all("REPAIRED AFTER" in q for q in checks_[1:]), [q[-900:-600] for q in checks_])
    def again(*v): (meme.QUEUE/f"{i}.json").write_text(json.dumps({k: x for k, x in m.items() if k not in ("chapters", "sources", "pictures", "thumb", "short")})); shutil.rmtree(meme.WORK/i/"chapters", ignore_errors=True); (meme.WORK/i/"script.json").unlink(missing_ok=True); del asked[:]; verdicts[:] = v; filmbrain.write(i, quiet); return count()
    S_, F_ = {"kind": "style", "say": "x"}, {"kind": "fact", "say": "x"}; quick0 = quick_ask
    def quick_ask(p, *a, **k):
        if "FACT CHECKER" in p and verdicts and isinstance(verdicts[0], list): asked.append(p); return {"ok": False, "wrong": verdicts.pop(0)}
        return quick0(p, *a, **k)
    filmbrain.brain.ask = quick_ask
    ok("when only the style is left after two repairs the script goes on", again([S_], [S_, S_], [S_]) == (3, 3) and not verdicts, count())
    ok("a wrong fact is always repaired, also beside style and without a name", again([S_], [S_], [S_, F_], [{"say": "x"}], []) == (5, 5) and not verdicts, count())
    del asked[:]; m = filmbrain.write(i, quiet) if "chapters" not in meme.load(i) else meme.load(i); again()
    ok("your own idea becomes a one minute video on a film channel, without a second question", m.get("quick") is True and len(m["chapters"]) == 1 and m["short"]["shots"] == [1, 10] and "135 to 150" in "".join(asked) and "whole story is on the channel" not in m["short"]["description"], m.get("short"))
    ok("it goes to YouTube and TikTok as a Short, and leaves no idea or note behind", meme.places(i) == ("youtube", "tiktok") and meme.places("hubble")[0] == "film" and brain.read(meme.WORK/"ideas.json", []) == before and brain.read(meme.WORK/"typed.json", []) == [])
    lost.append(1); ok("an idea without a true story is not invented, and your words are kept", "no true story" in fails(story.idea, "a bolt that flew to Mars", quiet) and brain.read(meme.WORK/"typed.json", []) == ["a bolt that flew to Mars"])
    # weak pictures go back alone: the part is checked as a part, the film as a whole
    real_f = film.pictures, film.plan, film.sheet, film.upright, film.hollow; film.pictures = film.plan = film.upright = lambda *a: None; film.hollow = lambda *a: []; film.sheet = lambda i, p, only, say, tall: ([meme.WORK/i/"sheet1.jpg"], []); looks, fixed = [[3], []], []
    def look_ask(p, *a, **k):
        if "Read the picture" in p: return {"weak": [{"shot": n, "why": "too dark", "fix": "more light"} for n in looks.pop(0)]}
        fixed.append(p)
        return {"title": "One", "mood": "calm", "shots": [{**film.shots(m)[2][1], "show": {**film.shots(m)[2][1]["show"], "bright": len(fixed)}}]}
    filmbrain.brain.ask = look_ask; bad = fails(filmbrain.look, i, quiet); new = meme.load(i); ok("one weak picture is repaired alone, and the short keeps its length", bad == "" and not looks and film.shots(new)[2][1]["show"].get("bright") == 1 and len(film.shots(new)) == 10 and new["short"]["shots"] == [1, 10], (bad, looks))
    side = [film.shots(new)[n][1] for n in (1, 3)]; ok("a repair sees how the same things look in the shot before and after it", all(json.dumps(s["say"], ensure_ascii=False) in fixed[0].split("BEFORE AND AFTER")[1].split("AS THEY ARE")[0] for s in side) and [x["say"] for x in filmbrain.around(new, [1])] == [side[0]["say"]] and not any({"moves", "camera", "labels"} & set(x["show"]) for x in filmbrain.around(new, [3])), (len(fixed), [s["say"] in fixed[0] for s in side], "BEFORE AND AFTER" in fixed[0], filmbrain.around(new, [1])))
    def looked(*rounds, on=False):
        if not on: (meme.WORK/i/"mended.json").unlink(missing_ok=True)
        left = [list(r) for r in rounds]; (meme.WORK/i/"looked.txt").unlink(missing_ok=True); (meme.WORK/i/"weak.json").unlink(missing_ok=True); (meme.WORK/i/"passed.json").unlink(missing_ok=True); (meme.WORK/i/"remarks.json").unlink(missing_ok=True)
        def eyes(p, *a, **k): return {"weak": [{"shot": 3, "why": "w", "fix": "f", **({"kind": x} if x else {})} for x in left.pop(0)]} if "Read the picture" in p else look_ask(p, *a, **k)
        filmbrain.brain.ask = eyes; return filmbrain.look(i, quiet), len(left)
    ok("a picture that could only be nicer sends nothing back", looked(["nicer"], ["broken"]) == (True, 1))
    ok("a broken picture is repaired until it is right", looked(["broken", "nicer"], [""], []) == (True, 0) and not (meme.WORK/i/"look.json").exists())
    ok("one that stays broken is repaired three times, then it is a note for the owner", looked(*[["broken"]]*5) == (True, 1) and [x["say"] for x in brain.read(meme.WORK/i/"look.json", [])] == ["W."] and not (meme.WORK/i/"weak.json").exists(), brain.read(meme.WORK/i/"look.json", []))
    ok("a stop does not begin the repairs again", looked(["broken"], [], on=True) == (True, 1), brain.read(meme.WORK/i/"mended.json", {}))
    film.sheet, void = (lambda i, p, only, say, tall: ([], [])), []; film.hollow = lambda *a: void.append(1) or [f"shot 3: {film.HOLLOW} for 1.0 seconds"]; ok("an empty moment goes back twice at most, and no film fails for it", looked() == (True, 0) and len(void) == 3, void); film.hollow = lambda *a: []
    kept_ = meme.load(i); film.sheet = lambda i, p, only, say, tall: ([], ["shot 3: the words leave the picture"]); ok("what the program measures is never let through: the last way out is a plain card with the words", looked() == (True, 0) and film.shots(meme.load(i))[2][1]["show"] == {"type": "quote", "text": film.shots(kept_)[2][1]["say"], "who": "One"}, film.shots(meme.load(i))[2][1]); filmbrain.save(i, kept_)
    saw, heard = [], []; film.sheet = lambda i, p, only, say, tall: (saw.append((only, tall)) or [meme.WORK/i/"sheet1.jpg"], []); m_ = meme.load(i); film.shots(m_)[3][1]["slip"] = "bolt"; filmbrain.save(i, m_)
    def tired(p, *a, **k):
        if "Read the picture" in p: heard.append(p); return {"weak": [{"shot": 3, "why": "w", "fix": "f"}]}
        raise filmbrain.brain.Tired("the plan is used up")
    [(meme.WORK/i/f).unlink(missing_ok=True) for f in ("passed.json", "mended.json", "remarks.json")]; filmbrain.brain.ask = tired; stop_ = fails(filmbrain.look, i, quiet); filmbrain.brain.ask = lambda p, *a, **k: (heard.append(p) or {"weak": []}) if "Read the picture" in p else look_ask(p); again_ = filmbrain.look(i, quiet)
    ok("after a stop only the shots that did not pass are looked at again", "used up" in stop_ and again_ is True and saw == [(tuple(range(1, 11)), True), ((3,), True)], (stop_, again_, saw))
    ok("the checker knows the sign of the channel and never calls it a fault", "In shot 4 the picture breaks on purpose" in heard[0] and "breaks on purpose" not in heard[1], heard[0][:500])
    (meme.WORK/i/"looked.txt").unlink(); saw.clear(); ok("a film in which every shot passed goes on at once", filmbrain.look(i, quiet) is True and saw == [])
    # a film is seen wide, its Short upright; both must be right, and each can be repaired alone
    long_ = {**copy.deepcopy(F), "chapters": [copy.deepcopy(F["chapters"][0]), {**copy.deepcopy(F["chapters"][0]), "title": "Two"}]}; (meme.QUEUE/"both.json").write_text(json.dumps(long_)); saw.clear(); heard.clear()
    def both(p, *a, **k):
        heard.append(p)
        if "Read the picture" in p: return {"weak": [{"shot": 1, "why": "cut off", "fix": "go back"}] if "9 wide" in p and sum("9 wide" in x for x in heard) == 1 else []}
        return {"title": "One", "mood": "calm", "shots": [scene("One small bolt was loose", camera=[{"eye": [0, 2, 8], "look": [0, 0, 0], "tall": {"eye": [0, 2, 20]}}])]}
    filmbrain.brain.ask = both; got_ = filmbrain.look("both", quiet); new = meme.load("both"); anim = [p for p in heard if "ANIMATOR" in p]
    ok("a film is looked at wide, and its Short upright", got_ and saw == [((1, 2, 3, 4), False), ((1, 2), True), ((1,), False), ((1,), True)], saw)
    ok("what is wrong only upright is repaired only upright", len(anim) == 1 and filmbrain.PHONE+"go back Why: cut off" in anim[0] and "ALSO SHOWN UPRIGHT" in anim[0] and s0(new)["show"]["camera"][0]["tall"] == {"eye": [0, 2, 20]}, [p[-900:] for p in anim])
    ok("the checker reads all spoken words of its shots", "shot 2: It was ten times too big here" in heard[0] and "shot 3" not in heard[1])
    ok("the Animator of a one minute video thinks upright from the start", "THIS VIDEO IS UPRIGHT" in next(p for p in asked if "ANIMATOR" in p) and "UPRIGHT" not in filmbrain.frame(False) and "THE SUBTITLES" in filmbrain.frame(False) and "ALSO SHOWN UPRIGHT" in filmbrain.frame() and "THE SUBTITLES" in filmbrain.frame(), [p[:80] for p in asked])
    (meme.QUEUE/"both.json").unlink()
    film.pictures, film.plan, film.sheet, film.upright, film.hollow = real_f
    up_ = copy.deepcopy(new); q = s0(up_)["show"]; wide_ = {"dur": 5, "show": q, "heads": []}; was_ = film.look_of(wide_); q["camera"][0]["tall"]["eye"] = [0, 2, 30]
    ok("the values for phones change nothing in the wide film", film.look_of(wide_) == was_ and film.stand(copy.deepcopy(q))["camera"][0] == {"eye": [0, 2, 30], "look": [0, 0, 0]} and film.check(up_) == [], film.check(up_))
    q["labels"] = [{"on": [0, 1, 0], "text": "Loose", "at": "loose", "tall": {"on": {"part": "zz"}}}]; ok("a fault that is only in the upright version is found", len(film.check(up_)) == 1 and "a label needs" in film.check(up_)[0], film.check(up_))
    # real photos: only those that the film shows, with the pauses that the site wants, and no film stops for a photo that can not be used
    import io, urllib.error, urllib.request
    from PIL import Image
    def jpg(w, h): b = io.BytesIO(); Image.new("RGB", (w, h), "grey").save(b, "JPEG"); return b.getvalue()
    def net(q, timeout=0):
        web.append(q.full_url); a = answers.get(q.full_url.rsplit("/", 1)[1], [jpg(900, 700)]); a = a.pop(0) if len(a) > 1 else a[0]
        if isinstance(a, bytes): return io.BytesIO(a)
        raise urllib.error.HTTPError(q.full_url, a[0], "no", {"Retry-After": str(a[1])}, None)
    G = copy.deepcopy(F); G["pictures"] = {k: {"url": f"https://upload.wikimedia.org/wikipedia/commons/1/11/{k}.jpg", "credit": f"by {k}"} for k in ("one", "two", "never")}
    G["chapters"][0]["shots"][1]["show"] = {"type": "photo", "img": "one", "then": "two", "wipe": {"at": "ten"}}; (meme.QUEUE/"photo1.json").write_text(json.dumps(G))
    d, real_net, real_sleep = film.pics("photo1"), urllib.request.urlopen, film.time.sleep; web, slept = [], []
    def load_(**a): answers.clear(); answers.update({k.replace("__", "-").replace("_jpg", ".jpg"): v for k, v in a.items()}); del web[:], slept[:]; shutil.rmtree(d, ignore_errors=True); return fails(film.pictures, "photo1", G, quiet)
    answers = {}; urllib.request.urlopen, film.time.sleep = net, slept.append
    try:
        ok("only the photos that the film shows are loaded, and the site gets the pause it asks for", film.check(G) == [] and load_(one_jpg=[(429, 20), (429, 1), jpg(900, 700)]) == "" and {f.name for f in d.iterdir()} == {"one", "two"} and not any("never" in u for u in web) and slept == [20, 15, 2], (film.check(G), web, slept))
        ok("a very large photo comes in the ready-made size of the site", load_(**{"one_jpg": [(429, 600)]}) == "" and web[1] == "https://upload.wikimedia.org/wikipedia/commons/thumb/1/11/one.jpg/3840px-one.jpg" and slept[0] == 3 and (d/"one").exists(), (web, slept))
        ok("a site that stays busy is not a photo that can not be used", "does not answer at the moment" in load_(one_jpg=[(429, 1)]) and len(web) == 6 and (d/"two").exists(), (web, slept))
        ok("only shown photos are named in the text under the video", "by one; by two" in film.texts(G, [])[0] and "never" not in film.texts(G, [])[0], film.texts(G, [])[0])
        real_f = film.plan, film.sheet, film.upright, film.hollow; film.plan = film.upright = lambda *a: None; film.hollow = lambda *a: []; film.sheet = lambda i, p, only, say, tall: ([meme.WORK/i/"sheet1.jpg"], []); wish = []
        def other(p, *a, **k):
            if "Read the picture" in p: return {"weak": []}
            wish.append(p); return {"title": "One", "mood": "calm", "shots": [scene("It was ten times too big here", moves=[{"part": "b", "at": "ten", "by": [1, 0, 0]}])]}
        filmbrain.brain.ask = other; load_(); (d/"one").unlink(); answers["one.jpg"] = [jpg(300, 300)]; got_ = filmbrain.look("photo1", quiet); new = meme.load("photo1"); s_ = [s for _, s in film.shots(new)]
        ok("a photo that can not be used is replaced by a drawing, and the film goes on", got_ and len(wish) == 1 and "too small" in wish[0] and set(new["pictures"]) == {"two", "never"} and s_[1]["show"]["type"] == "scene" and s_[1]["say"] == "It was ten times too big here" and s_[0] == s0(F), (got_, len(wish), new["pictures"], s_[1]))
        film.plan, film.sheet, film.upright, film.hollow = real_f; real_toon = filmbrain.toon; heard = []
        def first(p, *a, **k): heard.append(p); raise RuntimeError("enough")
        filmbrain.brain.ask = first; (meme.QUEUE/"photo2.json").write_text(json.dumps({k: v for k, v in F.items() if k in ("kind", *filmbrain.IDEA)}))
        for t_ in (False, True): filmbrain.toon = lambda: t_; fails(filmbrain.write, "photo2", quiet)
        filmbrain.toon = real_toon; ok("the Researcher of a cartoon looks for facts, not for photos that nobody sees", len(heard) == 2 and "real pictures" in heard[0] and '"pictures"' in heard[0] and "real pictures" not in heard[1] and '"pictures"' not in heard[1] and heard[1].count('"open"') == 1, [h[-700:] for h in heard])
    finally: urllib.request.urlopen, film.time.sleep = real_net, real_sleep; [(meme.QUEUE/f"photo{k}.json").unlink(missing_ok=True) for k in (1, 2)]
    two = {**copy.deepcopy(F), "chapters": [copy.deepcopy(F["chapters"][0]), {**copy.deepcopy(F["chapters"][0]), "title": "Two"}]}; two["chapters"][1]["shots"][0]["slip"] = "loose"; told = []
    s0(two).update(heads=[{"text": "Loose bolt", "at": "bolt"}], note="A note")
    def animator(p, *a, **k):
        n = p.split("THE CHAPTER: ")[1].split("THE SHOTS")[0].count('"say"'); left = 1 if "give only these 1 shots" in p else n
        s = lambda cue: {**scene("One small bolt was loose", moves=[{"part": "b", "at": cue, "by": [0, 1, 0]}]), "slip": "bolt"}; asked2.append((n, left)); return {"title": "x", "mood": "calm", "shots": [s("bolt"), s("never said")][n-left:]}
    asked2 = []; filmbrain.brain.ask = animator; (meme.QUEUE/"twice.json").write_text(json.dumps(two)); filmbrain.redraw("twice", meme.load("twice"), {}, {1: ["it is dull"], 3: ["it is dull"]}, told.append); new = meme.load("twice"); s_ = [s for _, s in film.shots(new)]
    ok("a repair that brings a second slip is kept, and the slip stays where it was", s_[0]["show"]["moves"][0]["by"] == [0, 1, 0] and [k for k, s in enumerate(s_) if "slip" in s] == [2] and film.check(new) == [], (s_[0], film.check(new)))
    ok("a second title that the Animator took away does not come back", not {"heads", "note"} & set(s_[0]), s_[0])
    ok("weak shots of two chapters go into one question, and only the wrong one is asked again", asked2 == [(2, 2), (2, 1), (2, 1), (2, 1)], asked2)
    ok("a repair that does not fit leaves the picture as it was, and the film goes on", s_[2] == two["chapters"][1]["shots"][0] and "did not fit" in told[-1], told)
    m = copy.deepcopy(two); s0(m)["slip"] = "bolt"; filmbrain.one_slip(m); ok("a new film slips at its first mistake", [k for k, (_, s) in enumerate(film.shots(m)) if "slip" in s] == [0]); (meme.QUEUE/"twice.json").unlink()
    filmbrain.brain.ask = real_ask; filmbrain.QUICK = False; story.typed(done="a bolt that flew to Mars")
    try: film.browser(); there = os.access(REAL, os.X_OK)
    except RuntimeError: there = False
    if not there: print("SKIP  drawing: run film.py setup first")
    if there:
        from PIL import Image, ImageChops, ImageStat
        m = copy.deepcopy(F); bridge([road, wall, rod])(m); q = s0(m)["show"]; q["moves"][0].update(at=.1, **{"for": 99}); q["labels"] = [{"on": {"part": "deck", "off": [2, 0, .4]}, "text": "Up", "at": -1, "dx": 90}]; q["rays"] = [{"pts": [[-3, 1, 1], [0, 2, 1], [3, 1, 1]], "at": -2, "for": 1, "smooth": True, "arrow": True}]
        shot = {"n": 1, "at": 0, "dur": 5.0, "heads": [], "words": [], "note": "", "chapter": "", "mood": "calm", "first": False, "last": False, "show": q}; pic = [T/f"road{k}.jpg" for k in range(3)]; warn = film.stills("road", [(shot, x, f) for x, f in zip((.1, 3.85, 2.35), pic)], (640, 360), quiet); a_, b_, c_ = [Image.open(f).convert("L") for f in pic]; far = lambda x, y: ImageStat.Stat(ImageChops.difference(x, y)).mean[0]
        p_ = film.plan("bolt", F, quiet); k_ = next(n for n, s in enumerate(p_) if s["show"].get("labels")); l_ = copy.deepcopy(F); s_ = film.shots(l_)[k_][1]; s_["show"]["labels"][-1].pop("until", None); s_["show"]["labels"][-1]["at"] = round(p_[k_]["words"][-1][2], 2); s_["heads"] = [{"text": "Short", "at": .5, "until": .9}]; r_ = film.plan("bolt", l_, quiet)
        ok("words that would be gone too soon stay until one has read them, and no other shot gets longer", abs(r_[k_]["dur"]-p_[k_]["words"][-1][2]-1.25) < .05 and r_[k_]["heads"][0]["until"] >= 1.74 and not [x for x in film.reading(r_) if f"shot {k_+1}:" in x and "there for only" in x] and all(a["dur"] == b["dur"] for n, (a, b) in enumerate(zip(p_, r_)) if n != k_), (p_[k_]["dur"], r_[k_]["dur"], r_[k_]["heads"], p_[k_]["words"][-1]))
        (meme.QUEUE/"bolt.json").write_text(json.dumps(F)); p_ = film.plan("bolt", F, quiet); a_1, a_2 = film.sheet("bolt", p_, (), quiet)[0], film.sheet("bolt", film.upright(F, p_), (), quiet, True)[0]
        ok("the test pictures are wide, and upright for phones", [Image.open(f).size for f in (*a_1, *a_2)] == [(1920, 780), (1920, 599)] and a_1[0].exists(), (a_1, a_2))
        sea = lambda **c: {**shot, "show": {"type": "scene", "drift": 0, "parts": [{"id": "w", "shape": "box", "mat": "water", "size": [30, .1, 16]}, {"id": "c", "shape": "tube", "mat": "steel", "r": .05, "pts": [[x, 1.45*(x/4)**2+.6, 0] for x in range(-4, 5)], **c}], "camera": [{"eye": [0, 1.6, 9], "look": [0, .6, 0], "lens": 40}]}}
        sea_1 = sea(); w_ = [T/f"sea{k}.jpg" for k in range(4)]; bad_ = film.stills("sea", [(sea_1, .5, w_[0]), (sea_1, 2.5, w_[1]), (sea(smooth=True), .5, w_[2]), (sea(smooth=False), .5, w_[3])], (360, 640), quiet); w_ = [Image.open(f).convert("L") for f in w_]; glare = sum(w_[0].histogram()[236:])/(360*640)
        ok("water has small waves that move, and no lamp is mirrored in it", bad_ == [] and glare < .01 and far(w_[0], w_[1]) > .3, (bad_, glare, far(w_[0], w_[1])))
        ok("a hanging cable is a soft curve, unless one asks for corners", far(w_[0], w_[2]) < .01 < far(w_[0], w_[3]), (far(w_[0], w_[2]), far(w_[0], w_[3])))
        slip_ = {**sea(), "show": {**sea()["show"], "labels": [{"on": [-.9, 3.2, 0], "text": "Words in the middle", "at": 0, "dx": 60, "dy": -20}]}}; v_ = [T/f"slip{k}.jpg" for k in range(3)]; bad_ = film.stills("slip", [(slip_, 2.5, v_[0]), ({**slip_, "slip": .5}, 2.5, v_[1]), ({**sea(), "slip": .5}, 2.5, v_[2])], (640, 360), quiet); v_ = [Image.open(f).convert("L") for f in v_]
        box_ = ImageChops.difference(v_[1], v_[2]).point(lambda z: 255 if z > 60 else 0).getbbox(); low_ = (330, 200, 640, 330); w_ = (box_[0]+6, box_[1]+4, box_[2]-6, box_[3]-4)
        ok("when the picture breaks at the slip, words across the middle stay in one piece", bad_ == [] and box_[0] < 300 < 340 < box_[2] and far(v_[0].crop(w_), v_[1].crop(w_)) < 6 and far(v_[0].crop(low_), v_[1].crop(low_)) > .5, (bad_, box_, far(v_[0].crop(w_), v_[1].crop(w_)), far(v_[0].crop(low_), v_[1].crop(low_))))
        tied = lambda p: {**shot, "show": {**q, "labels": [], "rays": [], "parts": [road, wall, {**rod, "pts": [[2, 1, .4], p]}]}}; k_ = [T/f"knot{k}.jpg" for k in range(3)]; bad_ = film.stills("knot", [(tied({"on": "deck", "x": 2, "z": .4}), 3.85, k_[0]), (tied({"on": "wall", "x": 2, "y": .07}), 3.85, k_[1]), (tied({"on": "deck", "x": 2, "z": .1}), 3.85, k_[2])], (640, 360), quiet); k_ = [Image.open(f).convert("L") for f in k_]
        ok("a rod that holds the road ends on top of its side wall, with a knot, while it twists", bad_ == [] and far(k_[0], k_[1]) < .01 < far(k_[0], k_[2]), (bad_, far(k_[0], k_[1]), far(k_[0], k_[2])))
        still = lambda **c: {**shot, "show": {"type": "scene", "drift": 0, "parts": [part], "camera": [{"eye": [0, 0, 9], "look": [0, 0, 0], "lens": 40}], **c}}; words = [(still(), 0), (still(dims=[{"a": [-1, 1.2, 0], "b": [1, 1.2, 0], "text": "Narrow", "at": 0}]), 0), (still(labels=[{"on": [0, 1.2, 0], "text": "Loose", "at": 0, "dx": 60, "dy": 0}]), 0), (still(), 1), (still(labels=[{"on": [0, 1.2, 0], "text": "Loose", "at": 0, "dx": 60, "dy": 0}]), 1)]
        n_ = [T/f"word{k}.jpg" for k in range(5)]; bad_ = film.stills("word", [(s, 2.5, f) for (s, z), f in zip(words, n_) if not z], (640, 360), quiet)+film.stills("word", [(s, 2.5, f) for (s, z), f in zip(words, n_) if z], (360, 640), quiet); n_ = [Image.open(f).convert("L") for f in n_]; bx = lambda a, b: ImageChops.difference(n_[a], n_[b]).point(lambda z: 255 if z > 24 else 0).getbbox(); m_1, l_1, l_2 = bx(0, 1), bx(0, 2), bx(3, 4)
        ok("the word of a measure from left to right stands over its middle", bad_ == [] and abs(m_1[0]+m_1[2]-640) < 6 and m_1[3]-m_1[1] > 18, (bad_, m_1))
        ok("a label is bigger in an upright picture", l_2[3]-l_2[1] > l_1[3]-l_1[1]+2, (l_1, l_2))
        wide_ = Image.new("RGB", (1200, 700), (40, 60, 90)); [wide_.paste((250, 250, 250), b) for b in ((0, 0, 60, 700), (1140, 0, 1200, 700))]; film.pics("pho").mkdir(parents=True); wide_.save(film.pics("pho")/"wide", "JPEG"); ph = lambda **c: {**shot, "show": {"type": "photo", "img": "wide", **c}}; f_ = [T/f"pho{k}.jpg" for k in range(3)]
        bad_ = film.stills("pho", [(ph(), 2, f_[0]), (ph(fill=True), 2, f_[1])], (360, 640), quiet)+film.stills("pho", [(ph(), 2, f_[2])], (640, 360), quiet); f_ = [Image.open(f).convert("L") for f in f_]; row = lambda im, y: [im.getpixel((x, y)) > 130 for x in (3, im.width//2, im.width-4)]
        ok("an upright video shows a wide photo from edge to edge, and fills its height only when one asks for it", bad_ == [] and row(f_[0], 288) == [True, False, True] and row(f_[0], 20) == [False]*3 and row(f_[1], 288) == [False]*3 and row(f_[2], 180) == [True, False, True], (bad_, [row(x, x.height*45//100) for x in f_]))
        over = {**shot, "show": {"type": "scene", "drift": 0, "parts": [part], "camera": [{"eye": [0, 0, 9], "look": [0, 0, 0], "lens": 40}], "labels": [{"on": [0, 1.2, 0], "text": "Drawn", "at": 0}], "photo": {"img": "wide", "at": 1.0, "until": 3.0, "credit": "Image: NASA"}}}; bare = {**over, "show": {k: v for k, v in over["show"].items() if k != "photo"}}
        low = lambda dy, **kw: {**shot, "subs": [{"a": 0, "b": 9, "text": "words of the voice"}], **kw, "show": {"type": "scene", "drift": 0, "parts": [{"id": "a", "shape": "box", "mat": "steel", "size": [1, 1, 1], "pos": [0, -.6, 0]}], "camera": [{"eye": [0, .5, 8], "look": [0, 0, 0], "lens": 40}], "labels": [{"on": {"part": "a"}, "text": "Its label", "at": 0, "dx": -60, "dy": dy}]}}
        l_ = [T/f"low{k}.jpg" for k in range(3)]; bad_ = film.stills("low", [(low(560), 2, l_[0]), (low(-980, heads=[{"text": "The title of this shot", "at": .2}]), 2, l_[1]), (low(560, subs=[]), 2, l_[2])], (360, 640), quiet); l_ = [Image.open(f).convert("L") for f in l_]; ok("on a phone a label goes out of the way of the subtitle and of the title", bad_ == [] and ImageStat.Stat(ImageChops.difference(l_[0], l_[2])).mean[0] > .5, bad_)
        o_ = [(over, .6), (over, 2.4), (over, 4.4), (bare, .6), (bare, 4.4), (ph(), 2.4), (over, 1.35)]; o_ = [(s, t, T/f"over{k}.jpg") for k, (s, t) in enumerate(o_)]; bad_ = film.stills("pho", o_, (640, 360), quiet)+film.stills("pho", [(over, 2.4, T/"over7.jpg")], (360, 640), quiet); P_ = [Image.open(f).convert("L") for *_, f in o_]; tall_ = Image.open(T/"over7.jpg").convert("L")
        ok("a photo goes over a drawing, names its maker, and leaves it again", bad_ == [] and far(P_[0], P_[3]) < .01 and far(P_[2], P_[4]) < .01 and far(P_[1], P_[3]) > 20 and far(P_[1].crop((0, 0, 640, 300)), P_[5].crop((0, 0, 640, 300))) < 1 and far(P_[1].crop((0, 320, 200, 360)), P_[5].crop((0, 320, 200, 360))) > 5 and row(tall_, 288) == [True, False, True] and max(tall_.crop((100, 92, 260, 112)).getdata()) > 150, (bad_, far(P_[0], P_[3]), far(P_[2], P_[4]), far(P_[1], P_[3]), far(P_[1].crop((0, 0, 640, 300)), P_[5].crop((0, 0, 640, 300))), far(P_[1].crop((0, 320, 200, 360)), P_[5].crop((0, 320, 200, 360))), row(tall_, 288), max(tall_.crop((100, 92, 260, 112)).getdata())))
        ok("the photo comes from the right", P_[6].getpixel((632, 180)) > 130 > P_[6].getpixel((6, 180)), (P_[6].getpixel((632, 180)), P_[6].getpixel((6, 180))))
        who = lambda *moves, **c: {**shot, "show": {"type": "scene", "drift": 0, "parts": [{"id": "b", "shape": "box", "mat": "steel", "size": [.3, .3, .3], "pos": [.62, 1.1, 0]}, {"id": "p", "shape": "person", "h": 1.8, "wear": "shirt", "turn": [0, 90, 0], **c}], "moves": list(moves), "camera": [{"eye": [0, 1.2, 6], "look": [0, .9, 0], "lens": 40}]}}
        folk_ = {"shirt": who(), **{w: who(wear=w) for w in film.FOLK["person"]["wear"][1:]}, **{w: who(pose=w) for w in film.FOLK["person"]["pose"][1:]}, "bob": who(hair="bob"), "bald": who(hair="bald"), "grey": who(tone="grey"), "holds": who(right={"part": "b", "off": [-.15, 0, 0]}), "walks": who({"part": "p", "at": 0, "for": 4, "by": [.4, 0, 0]}), "too far": who(right=[4, 1, 0]), **{f"hand {w}": {**shot, "show": {"type": "scene", "drift": 0, "parts": [{"id": "h", "shape": "hand", "pose": w}], "camera": [{"eye": [0, .5, 4], "look": [0, .4, 0], "lens": 40}]}} for w in film.FOLK["hand"]["pose"]}}
        near_ = {"camera": [{"eye": [0, .5, 4], "look": [0, .5, 0], "lens": 40}]}; core_ = {"id": "c", "shape": "ball", "mat": "orange", "r": .3, "pos": [0, .5, 0]}; put = lambda *parts, **q: {**shot, "show": {"type": "scene", "drift": 0, "parts": list(parts), **near_, **q}}
        clear = {"wall": put({"id": "w", "shape": "box", "mat": "white", "size": [1.6, 1.6, .1], "pos": [0, .5, 0]}), "opening": put({"id": "w", "shape": "box", "mat": "white", "size": [1.6, 1.6, .1], "pos": [0, .5, 0], "hole": .4}), "frame": put({"id": "w", "shape": "box", "mat": "white", "size": [1.6, 1.6, .1], "pos": [0, .5, 0], "hole": [.8, .4]}), "core": put(core_), "bagged": put(core_, {"id": "bag", "shape": "bag", "mat": "plastic", "size": [.9, 1, .9], "pos": [0, .6, 0]}),
                 "taped": put(core_, {"id": "bag", "shape": "bag", "mat": "plastic", "size": [.9, 1, .9], "pos": [0, .6, 0]}, {"id": "seal", "shape": "bag", "mat": "orange", "size": [.9, 1, .9], "pos": [0, .6, 0], "band": [-.1, .1]}), "half taped": put(core_, {"id": "bag", "shape": "bag", "mat": "plastic", "size": [.9, 1, .9], "pos": [0, .6, 0]}, {"id": "seal", "shape": "bag", "mat": "orange", "size": [.9, 1, .9], "pos": [0, .6, 0], "band": [-.1, .1], "open": ["front"]}), "sucked": put(core_, {"id": "bag", "shape": "bag", "mat": "plastic", "size": [.9, 1, .9], "pos": [0, .6, 0], "suck": .3}), "sack": put(core_, {"id": "bag", "shape": "bag", "mat": "cloth", "size": [.9, 1, .9], "pos": [0, .6, 0]}), "pipe": put({"id": "h", "shape": "tube", "mat": "orange", "r": .1, "pts": [[-.8, .5, 0], [0, .7, 0], [.8, .5, 0]]}), "smooth ball": put({"id": "h", "shape": "ball", "mat": "linen", "r": .5, "pos": [0, .6, 0]}), "towel": put({"id": "h", "shape": "ball", "mat": "linen", "r": .5, "crumple": .6, "pos": [0, .6, 0]}), "hose": put({"id": "h", "shape": "tube", "mat": "orange", "r": .1, "ribs": True, "pts": [[-.8, .5, 0], [0, .7, 0], [.8, .5, 0]]})}
        clear.update({f"room {k}": put(core_, {"id": "w", "shape": "box", "mat": "white", "size": [1.6, 1.6, 1.2], "pos": [0, .5, 0], **q}) for k, q in (("shut", {}), ("front", {"open": "front"}), ("through", {"open": ["front", "back"]}))}); clear["back"] = put({"id": "w", "shape": "box", "mat": "white", "size": [1.6, 1.6, 1.2], "pos": [0, .5, 0], "open": ["front"]}); clear["tunnel"] = put({"id": "w", "shape": "box", "mat": "white", "size": [1.6, 1.6, 1.2], "pos": [0, .5, 0], "open": ["front", "back"]})
        clear["sea"] = put({"id": "w", "shape": "box", "mat": "water", "size": [60, .2, 60], "pos": [0, -1, 0]}, {"id": "dot", "shape": "ball", "mat": "dark", "r": .01, "pos": [0, .5, 0]}, camera=[{"eye": [6, 3, 6], "look": [0, .8, 0], "lens": 30}])
        clear.update({k: put({"id": "h", "shape": "tube", "mat": "white", "r": .35, "pts": [[0, .5, -3], [0, .5, -1.5], [0, .5, 0]], **q}) for k, q in (("rod", {}), ("mouth", {"ribs": True}))})
        up = lambda pts, y=0, **q: put({"id": "b", "shape": "box", "mat": "steel", "size": [.8, .3, .8], "pos": [0, y, 0]}, {"id": "h", "shape": "tube", "mat": "orange", "r": .12, "ribs": True, "pts": pts}, **q); lift = [{"part": "b", "at": 0, "by": [0, 1.2, 0], "for": .5}]
        clear.update({"held": up([[0, -1.4, 0], [0, -.8, 0], {"on": "b", "y": -.15}], moves=lift), "loose": up([[0, -1.4, 0], [0, -.8, 0], [0, -.15, 0]], moves=lift), "there": up([[0, -1.4, 0], [0, 1.05, 0]], 1.2)})
        (T/"clear").mkdir(); warn_ = film.stills("clear", [(s, 2.0, T/"clear"/f"{k}.jpg") for k, s in clear.items()], (640, 360), quiet); P_ = {k: Image.open(T/"clear"/f"{k}.jpg").convert("L") for k in clear}; mid = {k: sum(p.crop((312, 172, 328, 188)).getdata())/256 for k, p in P_.items()}
        ok("one looks through the hole of a wall, round or with corners", warn_ == [] and mid["wall"] > 100 and mid["opening"] < 60 and mid["frame"] < 60 and far(P_["opening"], P_["frame"]) > .02, (warn_, mid)); ok("a clear bag shows what is in it, a sack hides it, and suction draws the bag in", abs(mid["bagged"]-mid["core"]) < 45 and abs(mid["sack"]-mid["core"]) > 25 and far(P_["bagged"], P_["core"]) > .02 and far(P_["sucked"], P_["bagged"]) > .02 and far(P_["hose"], P_["pipe"]) > .01 and far(P_["towel"], P_["smooth ball"]) > .005 and far(P_["taped"], P_["bagged"]) > far(P_["half taped"], P_["bagged"]) > .005, (far(P_["taped"], P_["bagged"]), far(P_["half taped"], P_["bagged"]), far(P_["towel"], P_["smooth ball"]), mid, far(P_["bagged"], P_["core"]), far(P_["sucked"], P_["bagged"]), far(P_["hose"], P_["pipe"])))
        im_ = Image.open(T/"clear"/"sea.jpg").convert("RGB"); line_ = [next((y for y in range(20, 340) if im_.getpixel((x, y))[2] > 1.25*im_.getpixel((x, y-6))[2] and im_.getpixel((x, y))[2] > 60), 0) for x in range(40, 600, 40)]
        ok("one looks into a box without its front, and through one without front and back", abs(mid["room front"]-mid["core"]) < 60 < abs(mid["room shut"]-mid["core"]) and mid["back"] > 60 and mid["tunnel"] < 60, mid)
        ok("a hose is open at its end and dark inside, a rod is not", mid["mouth"] < .3*mid["rod"] > 30 and P_["mouth"].getpixel((364, 180)) > 100, (mid["mouth"], mid["rod"], P_["mouth"].getpixel((364, 180))))
        orange = {k: [y for y in range(360) if (lambda c: c[0] > 1.5*c[2] and c[0] > 60)(Image.open(T/"clear"/f"{k}.jpg").convert("RGB").getpixel((320, y)))] for k in ("held", "loose", "there")}
        ok("a hose goes along with the thing that holds its end", abs(min(orange["held"])-min(orange["there"])) < 6 and min(orange["loose"]) > min(orange["held"])+40 and len(orange["held"]) > 1.5*len(orange["loose"]), {k: (min(v), max(v), len(v)) for k, v in orange.items()})
        fly = lambda n, *cam, **q: {**shot, "n": n, "dur": 6.0, "subs": [{"a": 0, "b": 6, "text": "words of the voice"}], "show": {"type": "scene", "stars": True, "parts": [{"id": "a", "shape": "ball", "mat": "steel", "r": .6}, {"id": "b", "shape": "ball", "mat": "gold", "r": .6, "pos": [0, -14, 0]}], "camera": [{"eye": [0, 0, 7], "look": [0, 0, 0], "lens": 42}, *cam], "labels": [{"on": [0, -7, 0], "text": "Only words", "at": 1}], **q}}; to = lambda y, at, dt: {"at": at, "for": dt, "eye": [0, y, 7], "look": [0, y, 0]}
        lost_ = film.hollow("fly", [fly(1, to(-7, .5, .6), to(-14, 3.5, .6)), fly(2, to(-14, 2, .8)), fly(3, to(-7, .5, .6), photo={"img": "wide", "at": .6, "until": 5.0, "credit": "x"})], (), True)
        ok("an empty moment is measured: not a quick flight, not words alone, not while a photo is there", len(lost_) == 1 and lost_[0].startswith("shot 1: "+film.HOLLOW) and "words of the voice" in lost_[0], lost_)
        ok("the sea ends in a straight and level line, never in a corner", min(line_) > 0 and max(line_)-min(line_) <= 4, line_)
        sea_ = lambda size, eye, **q: put({"id": "w", "shape": "box", "mat": "water", "size": size, "pos": [0, -.2, 0], **q}, camera=[{"eye": eye, "look": [0, -.2, 0], "lens": 40}]); (T/"hand").mkdir(); B_ = {"small sea": sea_([26, .8, 16], [6, 2.2, 5]), "big sea": sea_([600, .8, 600], [6, 2.2, 5]), "pool": sea_([4, .3, 3], [6, 2.2, 5]), "cut": sea_([26, .8, 16], [0, -.3, 14]), "cut big": sea_([600, .8, 600], [0, -.3, 700]),
              **{k: put({"id": "h", "shape": "hand", "h": 1, "pose": k, "wear": "crew", "turn": [0, 90, 0], "pos": [0, -.2, 0]}, camera=[{"eye": [0, .3, 5], "look": [0, 0, 0], "lens": 46}]) for k in ("flat", "push")}}
        film.stills("hand", [(s, 1.0, T/"hand"/f"{k}.jpg") for k, s in B_.items()], (640, 360), quiet); P_ = {k: Image.open(T/"hand"/f"{k}.jpg").convert("L") for k in B_}
        ok("a small sea reaches the horizon too, a pool stays a pool, and a sea is cut when the camera dives", far(P_["small sea"], P_["big sea"]) < .5 and far(P_["pool"], P_["big sea"]) > 3 and P_["cut"].getpixel((320, 20)) < 40 and P_["cut"].getpixel((320, 330)) < 40, (far(P_["small sea"], P_["big sea"]), far(P_["pool"], P_["big sea"]), P_["cut"].getpixel((320, 20)), P_["cut"].getpixel((320, 330))))
        ok("the arm of a pushing hand comes from behind, the arm of an open hand from below", P_["push"].getpixel((120, 250)) > 90 > P_["flat"].getpixel((120, 250)) and P_["flat"].getpixel((320, 335)) > 90 > P_["push"].getpixel((320, 335)), [P_[k].getpixel(q) for k in ("push", "flat") for q in ((120, 250), (320, 335))])
        long_ = {"id": "r", "shape": "strip", "mat": "white", "size": [4, .1, .6], "waves": 2}; wave = lambda **q: put({**long_, **q}, {"id": "dot", "shape": "ball", "mat": "dark", "r": .01, "pos": [0, 2, 0]}, camera=[{"eye": [0, .3, 7], "look": [0, 0, 0], "lens": 46}]); (T/"wave").mkdir(); W_ = {"flat": wave(), "two": wave(rise=.25), "eight": wave(rise=.25, ripples=8), "twist": wave(twist=40, ripples=8), "twist2": wave(twist=40)}
        film.stills("wave", [(s, 2.0, T/"wave"/f"{k}.jpg") for k, s in W_.items()], (640, 360), quiet); P_ = {k: Image.open(T/"wave"/f"{k}.jpg").convert("L") for k in W_}; tops = lambda p: [next((y for y in range(40, 330) if p.getpixel((x, y)) > 110), 330) for x in range(110, 530, 6)]; turns = lambda y: sum((b-a)*(c-b) < 0 for a, b, c in zip(y[::2], y[2::2], y[4::2]))
        ok("a road ripples in short waves and still twists in two halves", turns(tops(P_["eight"])) >= 6 and turns(tops(P_["two"])) <= 3 and far(P_["twist"], P_["twist2"]) < .3 < 1 < far(P_["twist"], P_["flat"]), (turns(tops(P_["eight"])), turns(tops(P_["two"])), far(P_["twist"], P_["twist2"])))
        (T/"folk").mkdir(); warn_ = film.stills("folk", [(s, 2.0, T/"folk"/f"{k}.jpg") for k, s in folk_.items()], (320, 180), quiet); P_ = {k: Image.open(T/"folk"/f"{k}.jpg").convert("L") for k in folk_}; same_ = [k for k in folk_ if k != "shirt" and far(P_[k], P_["shirt"]) < .02]+[f"{a} is {b}" for a in P_ for b in P_ if a < b and a.startswith("hand") and b.startswith("hand") and far(P_[a], P_[b]) < .02]
        ok("all people, poses and hands of the guide are really drawn", same_ == [], same_); ok("a hand that can not come to its place is told, all others reach it", len(warn_) == 1 and "the right hand of p does not reach its place" in warn_[0], warn_)
        st = lambda **q: {**shot, "show": {"type": "stage", "place": "blank", "talk": False, "cast": [], "acts": [], **q}}; G_ = film.STAGE; one_ = lambda **c: st(cast=[{"id": "a", "who": "man", "x": .5, **c}])
        man_ = lambda x, **c: {"id": f"m{x}", "who": "man", "x": x, "wear": "digger", **c}; T_ = {"edge": st(cast=[man_(.12), man_(.8, wear="clerk", look="left")], camera=[{"x": .5, "y": .7, "w": .55}]), "plain": st(cast=[man_(.5)]), "label": st(cast=[man_(.5)], labels=[{"on": "m0.5", "text": "On the face", "at": 0, "dx": 0, "dy": 90}]), "waits": st(cast=[man_(.5), man_(-.3, who="emu")], camera=[{"w": 1}]), "title": {**st(cast=[man_(.5)], camera=[{"x": .5, "y": .5, "w": .5}]), "heads": [{"text": "Two rows of very big words", "at": 0}]}, "no man": {**st(), "heads": [{"text": "Two rows of very big words", "at": 0}]}}
        train = lambda x, *acts, gun=True: st(props=[{"id": "t", "what": "train", "x": x, "size": .8}, *([{"id": "g", "what": "gun", "size": .6, "on": "t"}] if gun else [])], acts=list(acts)); W_ = {"at 3": train(.3), "at 5": train(.5), "no gun": train(.3, gun=False), "goes": train(.3, {"who": "t", "at": 0, "do": "move", "to": .5, "for": .5}), "shot": st(props=[{"id": "g", "what": "gun", "x": .4}, {"id": "b", "what": "bang", "on": "g"}]), "rifle": st(cast=[man_(.3, hold="rifle", arm="aim")], props=[{"id": "b", "what": "bang", "on": "m0.3", "size": .6}]), "truck": st(props=[{"id": "t", "what": "truck", "x": .5, "front": True}]), "driven": st(props=[{"id": "t", "what": "truck", "x": .5, "front": True, "driver": "digger"}]), "manned": st(props=[{"id": "t", "what": "truck", "x": .5, "front": True}, {"id": "g", "what": "gun", "on": "t", "size": .5}], cast=[{"id": "me", "who": "hero", "wear": "digger", "on": "t", "size": .6}]), "armed": st(props=[{"id": "t", "what": "truck", "x": .5, "front": True}, {"id": "g", "what": "gun", "on": "t", "size": .5}])}
        (T/"deck").mkdir(); warn_ = film.stills("deck", [(s, 2.0, T/"deck"/f"{k}.jpg") for k, s in T_.items()], (360, 640), quiet)+film.stills("deck", [(s, 2.0, T/"deck"/f"{k}.jpg") for k, s in W_.items()], (640, 360), quiet); P_ = {k: Image.open(T/"deck"/f"{k}.jpg").convert("RGB") for k in [*T_, *W_]}; dark_ = lambda p, *box: sum(max(v) < 60 for v in p.crop(box).getdata())
        ok("nobody who stands in a cartoon is cut off at the side", dark_(P_["edge"], 0, 60, 2, 470) == dark_(P_["edge"], 358, 60, 360, 470) == 0 and min(dark_(P_["edge"], 4, 60, 176, 470), dark_(P_["edge"], 184, 60, 356, 470)) > 900, [dark_(P_["edge"], *b) for b in ((0, 60, 2, 470), (358, 60, 360, 470), (4, 60, 176, 470), (184, 60, 356, 470))])
        ok("a label finds a place beside the face, and big words stand above the hat", far(P_["plain"].crop((138, 210, 242, 298)).convert("L"), P_["label"].crop((138, 210, 242, 298)).convert("L")) < .3 < far(P_["plain"].convert("L"), P_["label"].convert("L")) and abs(dark_(P_["title"], 0, 20, 360, 112)-dark_(P_["no man"], 0, 20, 360, 112)) < 40, (far(P_["plain"].crop((138, 210, 242, 298)).convert("L"), P_["label"].crop((138, 210, 242, 298)).convert("L")), far(P_["plain"].convert("L"), P_["label"].convert("L")), dark_(P_["title"], 0, 20, 360, 112), dark_(P_["no man"], 0, 20, 360, 112)))
        gun_ = lambda k, x: P_[k].crop((x, 255, x+64, 285)).convert("L"); ok("a gun on the wagon stands there and goes along with the train", far(gun_("at 3", 112), gun_("at 5", 240)) < 4 < 20 < far(gun_("at 3", 112), gun_("no gun", 112)) and far(P_["goes"].convert("L"), P_["at 5"].convert("L")) < .05 and far(P_["truck"].convert("L"), P_["driven"].convert("L")) > .05 and far(P_["waits"].convert("L"), P_["plain"].convert("L")) < .02, (far(gun_("at 3", 112), gun_("at 5", 240)), far(gun_("at 3", 112), gun_("no gun", 112)), far(P_["goes"].convert("L"), P_["at 5"].convert("L")), far(P_["truck"].convert("L"), P_["driven"].convert("L")), far(P_["waits"].convert("L"), P_["plain"].convert("L"))))
        muzzle_ = [y for y in range(150, 330) if sum(abs(a-b) for a, b in zip(P_["armed"].getpixel((298, y)), P_["truck"].getpixel((298, y)))) > 90]; stock_ = P_["manned"].getpixel((271, 222))
        ok("a gun on a truck stands in front of the man and looks over the cab", 3 < len(muzzle_) and max(muzzle_) < 228 and max(P_["truck"].getpixel((335, 229))) < 60 and stock_[0] > stock_[1]+25 > stock_[2]+25 and stock_[1] < 115, (muzzle_, stock_))
        ok("a shot flashes at the end of the barrel", warn_ == [] and all(p[0] > 225 and p[1] > 190 and p[2] < 170 for p in (P_["shot"].getpixel((322, 279)), P_["rifle"].getpixel((298, 215)))), (warn_, P_["shot"].getpixel((322, 279)), P_["rifle"].getpixel((298, 215))))
        kinds = {"nothing": st(), "man": one_(), **{f"thing {w}": st(props=[{"id": "a", "what": w, "x": .5}]) for w in G_["what"]}, **{f"who {w}": one_(who=w) for w in G_["who"]}, **{f"place {w}": st(place=w) for w in G_["place"] if w != "blank"}, **{f"wear {w}": one_(wear=w) for w in G_["wear"] if w != "tunic"}, **{f"hold {w}": one_(hold=w) for w in G_["hold"]}, "aim": one_(hold="rifle", arm="aim")}
        d_ = T/"kinds"; d_.mkdir(); warn_ = film.stills("kinds", [(s, 1.0, d_/f"{k}.jpg") for k, s in kinds.items()], (320, 180), quiet); P_ = {k: Image.open(d_/f"{k}.jpg").convert("L") for k in kinds}
        same = [k for k in kinds if k not in ("nothing", "man", "who man") and far(P_[k], P_["man" if k.startswith(("wear", "hold", "aim")) else "nothing"]) < .02]; ok(f"all {len(kinds)} things, people, places and clothes of the guide are really drawn", warn_ == [] and same == [] and far(P_["aim"], P_["hold rifle"]) > .02, (warn_, same))
        ok("the road really twists: up and down are different pictures", warn == [] and far(a_, b_) > .5 and far(b_, c_) > .5, (warn, far(a_, b_), far(b_, c_)))
        def top(acts, times, dur=6.0, hold=""):                       # how high the highest dark line of each picture is: 0 is the top, 1 the bottom
            q = {"type": "stage", "place": "blank", "talk": False, "cast": [{"id": "me", "who": "hero", "x": .5, "face": "calm", "hold": hold}], "acts": acts}; out = []
            film.stills("moves", [({"n": 1, "at": 0, "dur": dur, "show": q, "heads": [], "words": [], "note": "", "chapter": "", "mood": "calm", "first": False, "last": False}, t, T/f"m{k}.jpg") for k, t in enumerate(times)], (960, 540), quiet)
            for k in range(len(times)):
                b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(T/f"m{k}.jpg"), "-vf", "scale=960:540,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout; out.append(next((y for y in range(540) if min(b[y*960:(y+1)*960]) < 50), 540)/540)
            return out
        s, duck, air, land, end = top([{"who": "me", "at": 1, "do": "jump"}], (.6, 1.05, 1.2, 1.42, 2.4)); ok("he ducks, flies, lands on bent knees and stands again", duck-s > .02 and s-air > .03 and land-s > .02 and abs(end-s) < .01, (s, duck, air, land, end))
        a, b, c = top([{"who": "me", "at": 1, "do": "flee"}], (.6, 3.0, 4.9), hold="spear"); ok("the spear stands there alone, and falls when he is gone", abs(a-b) < .02 and c > .75, (a, b, c))
        # the goose is a real one: three free recordings, or the honk the owner chose
        G_, about = film.KIT/"cartoon", (film.KIT/"cartoon/GOOSE.md").read_text(); real_kit = film.KIT; film.KIT = T/"kit"; (T/"kit/cartoon").mkdir(parents=True); [(T/f"kit/cartoon/{f}.wav").write_bytes(b"x") for f in ("goose1", "goose2")]; free = [Path(f).name for f in film.geese()]
        (T/"kit/cartoon/honk.wav").write_bytes(b"x"); own = [Path(f).name for f in film.geese()]; film.KIT = real_kit; ok("the goose is a recording: the owner's own honk first, else the free ones", (free, own) == (["goose1.wav", "goose2.wav"], ["honk.wav"]), (free, own))
        kit_ = sorted(G_.glob("goose*.wav")); ok("the free recordings are there, small, and it is written where they are from and that everybody may use them", len(kit_) == 3 and all(f.stat().st_size < 100000 for f in kit_) and "freesound.org/s/389607" in about and "publicdomain/zero/1.0" in about, kit_)
        (T/"g.json").write_text(json.dumps({"dur": 6, "cartoon": True, "seed": 5, "lines": [], "cues": [[1.0, "honk", .6], [3.0, "honk", .6], [5.0, "honk", .35]], "moods": [[0, "bright"]], "hush": [[0, 6]], "honk": [str(f) for f in kit_]})); r = subprocess.run([str(film.py()), str(film.KIT/"sound.py"), str(T/"g.json"), str(T/"g.wav")], capture_output=True, text=True)
        x = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", str(T/"g.wav"), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout); loud = lambda a, b: (sum(v*v for v in x[int(a*8000):int(b*8000)])/max(1, int((b-a)*8000)))**.5
        ok("the loud part of a honk comes when the beak opens, a quiet start before it", r.returncode == 0 and all(loud(t+.05, t+.2) > 2*loud(t-.22, t-.05) > 2*loud(t-.9, t-.5) for t in (1, 3, 5)), (r.stderr[-300:], [[round(loud(t+a, t+b)) for a, b in ((-.9, -.5), (-.22, -.05), (.05, .2))] for t in (1, 3, 5)]))
        import math, struct, wave
        with wave.open(str(T/"two.wav"), "wb") as f: f.setparams((1, 2, 24000, 0, "NONE", "")); f.writeframes(b"".join(struct.pack("<h", int(14000*math.sin(k*.115)) if k/24000 < .5 or .7 <= k/24000 < 1.2 else 0) for k in range(30000)))
        (T/"h.json").write_text(json.dumps({"dur": 5, "cartoon": True, "seed": 5, "lines": [{"wav": str(T/"two.wav"), "at": 1.0, "cuts": [[.46, .72, 1.0]]}], "cues": [], "moods": [[0, "calm"]], "hush": [[0, 5]], "honk": []})); r = subprocess.run([str(film.py()), str(film.KIT/"sound.py"), str(T/"h.json"), str(T/"h.wav")], capture_output=True, text=True); keep_ = x
        x = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", str(T/"h.wav"), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout); h_ = [round(loud(a, b)) for a, b in ((1.05, 1.45), (1.6, 2.6), (2.75, 3.15), (3.4, 4))]; x = keep_
        ok("the silence is really in the sound, and nothing of the voice is lost", r.returncode == 0 and min(h_[0], h_[2]) > 6*max(h_[1], h_[3], 1) and abs(h_[0]-h_[2]) < .1*h_[0], (r.stderr[-300:], h_))
        ok("the second honk is not the first one again", sum(abs(x[8000+k]-x[24000+k]) for k in range(1600)) > .5*sum(abs(x[8000+k]) for k in range(1600)))
        (meme.QUEUE/"bolt.json").write_text(json.dumps(F)); film.make("bolt", quiet); d = meme.WORK/"bolt"
        ok("makes film, short, thumbnail, texts and subtitles", all((d/f).stat().st_size > 60 for f in ("final.mp4", "short.mp4", "thumbnail.jpg", "description.txt", "subtitles.srt")) and meme.technical("bolt") == [], meme.technical("bolt"))
        t = meme.probe(d/"short.mp4"); ok("the short is upright", (t["w"], t["h"]) == (1080, 1920), t)
        ok("not in the upload folder before the owner's yes", fails(meme.pack, "bolt") and not (meme.READY/"bolt").exists())
        ok("a wrong name in the yes is refused", fails(meme.approve, "bolt", "approve other"))
        meme.approve("bolt", "approve bolt"); meme.pack("bolt"); names = {f.name for f in (meme.READY/"bolt").iterdir()}
        ok("after the yes everything for the upload is in one folder", {"bolt.mp4", "bolt-short.mp4", "thumbnail.jpg", "subtitles.srt", "text-to-paste.txt"} <= names, names)
        # a video of one minute is drawn upright only. The owner must be able to say yes to it, and to an older one that is still wide
        tall, wide = T/"tall.mp4", T/"wide.mp4"; shutil.copy(d/"short.mp4", tall); shutil.copy(d/"final.mp4", wide)
        real = {k: getattr(film, k) for k in ("render", "pictures", "heard", "faults", "stills")}; drawn = []
        def stand_in(i, p, size, out, say=print): drawn.append(size); shutil.copy(tall if size == film.TALL else wide, out); return {"voice_over_bed": 20, "pieces": set()}
        film.render, film.pictures, film.heard, film.faults = stand_in, lambda *a: None, lambda *a: [], lambda *a: []; film.stills = lambda i, todo, *a, **k: [shutil.copy(d/"thumbnail.jpg", o) for _, _, o in todo] and []
        try:
            Q = {**F, "quick": True}; (meme.QUEUE/"minute.json").write_text(json.dumps(Q)); shutil.copytree(d, meme.WORK/"minute", ignore=shutil.ignore_patterns("approval.json", "final.mp4", "short.mp4", "print.json")); film.make("minute", quiet)
            z = meme.probe(meme.WORK/"minute/final.mp4"); a = (drawn == [film.TALL], (z["w"], z["h"]), meme.technical("minute")); meme.approve("minute", "approve minute"); meme.pack("minute")
            ok("a one minute video is drawn upright once, and the owner can say yes to it", a == (True, (1080, 1920), []) and meme.approved("minute") and {"minute.mp4", "minute-short.mp4"} <= {f.name for f in (meme.READY/"minute").iterdir()}, a)
            shutil.copy(wide, meme.WORK/"minute/final.mp4"); n = meme.WORK/"minute/pick.json"; n.write_text(json.dumps({**json.loads(n.read_text()), "sizes": {f: (meme.WORK/"minute"/f).stat().st_size for f in ("final.mp4", "short.mp4")}})); ok("a one minute video from before the update, still wide, can get its yes too", meme.technical("minute") == [], meme.technical("minute"))
            shutil.copy(tall, meme.WORK/"bolt/final.mp4"); x = meme.technical("bolt"); shutil.copy(wide, meme.WORK/"bolt/final.mp4"); ok("a long film that came out upright is still refused", any("wrong size 1080x1920" in y for y in x) and meme.technical("bolt") == [], x)
        finally: [setattr(film, k, v) for k, v in real.items()]
        m = meme.load("bolt"); m["chapters"][0]["shots"][0]["say"] = "One big bolt was loose"; (meme.QUEUE/"bolt.json").write_text(json.dumps(m))
        ok("a changed script needs a new film and a new yes", not film.fresh("bolt") and not meme.approved("bolt"))
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)} of {len(res)} passed"); sys.exit(not all(res))
