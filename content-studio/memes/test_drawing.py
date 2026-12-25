#!/usr/bin/env python3
"""Tests what the drawing measures by itself, the plan, the photos, the own voice and the captions, in a temporary copy. No network. KEEP=folder keeps the pictures."""
import array, contextlib, copy, http.client, io, json, math, os, re, shutil, subprocess, sys, tempfile, threading, time, types, urllib.error, wave
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="drawtest_")); S = T/"studio/memes"; HERE = Path(__file__).resolve().parent
shutil.copytree(HERE, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", ".ownvoice"))
chrome = os.environ.get("FILM_BROWSER") or next((str(p) for p in Path("/opt/pw-browsers").rglob("*") if p.name in ("headless_shell", "chrome-headless-shell") and p.is_file()), "") if Path("/opt/pw-browsers").exists() else ""
(S/"config.local.json").write_text(json.dumps({"ltx": "/x", "model": "/m", "film_workers": 2, **({"browser": chrome} if chrome else {})}))
os.environ.update(HOME=str(T), PYTHONDONTWRITEBYTECODE="1"); os.environ.pop("MEME_CHANNEL", None); sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; os.chdir(S)
import film, meme
from PIL import Image, ImageChops
res = []
def ok(name, cond, info=""): res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:900]}"), flush=True)
def fails(f, *a, **k):
    try: f(*a, **k); return None
    except (Exception, SystemExit) as e: return e
quiet = lambda t: None; PICS = Path(os.environ["KEEP"]) if os.environ.get("KEEP") else T/"pictures"; PICS.mkdir(parents=True, exist_ok=True)
def words(s): return [[a, n*.3, n*.3+.28] for n, a in enumerate(s.split())]
real_voice = film.voice; film.voice = lambda i, m, say=print: [(Path("x.wav"), {"dur": len(s["say"].split())*.3, "words": words(s["say"])}) for _, s in film.shots(m)]
KIT = {k["id"]: k for k in film.brands.built()}
def channel(n): film.brand = lambda: KIT[n]
channel("space")
def movie(*s, **k): return {"kind": "film", "caption": "The bolt", "title": "The bolt", "description": "A true story.", "logline": "One bolt was loose.", "sources": [{"title": "Report", "url": "https://a.org/1"}], "pictures": {}, "chapters": [{"title": "One", "mood": "calm", "shots": list(s)}], **k}
def shot(show, say="One two three four five six seven eight nine ten", **k): return {"say": say, "src": [1], "show": show, **k}
def scene(parts, **k): return {"type": "scene", "parts": parts, "camera": [{"eye": [0, 1.5, 8], "look": [0, 1, 0], "lens": 40}], "moves": [{"part": parts[0]["id"], "at": 1, "turn": [0, 1, 0]}], **k}
def stage(place, cast=(), props=(), **k): return {"type": "stage", "place": place, "cast": [{"id": "me", "who": "hero", "x": .2}, *cast], "props": list(props), "acts": [{"who": "me", "at": 1, "face": "proud"}], **k}
BALL = {"id": "b", "shape": "ball", "mat": "steel", "r": .5, "pos": [0, 1, 0]}
try:
    # --- a wrong value gives the shot back
    good = movie(shot(scene([BALL, {"id": "l", "shape": "lathe", "mat": "brass", "profile": [[0, 0], [1, 0], [1, 1]]}], labels=[{"on": {"part": "b"}, "text": "The ball", "at": "three", "until": None}])), shot({"type": "sizes", "title": "Size", "items": [{"name": "A", "value": 1, "label": "1", "at": 0}, {"name": "B", "value": 2, "label": "2", "at": "two"}]}))
    ok("a plan with an empty value where nothing is needed is right", film.check(good) == [], film.check(good))
    def odd(f): m = copy.deepcopy(good); f(m["chapters"][0]["shots"]); return " / ".join(film.check(m))
    for name, f, word in (("a word where a list must stand", lambda s: s[0]["show"]["parts"][1].update(profile="round"), "shot 1: profile of l"), ("a list where a number must stand", lambda s: s[0]["show"]["parts"][0].update(r=[1]), "shot 1: r of b"), ("a number where a place must stand", lambda s: s[0]["show"]["labels"][0].update(on=5), "shot 1: a label needs on"),
                          ("a number in quote marks", lambda s: s[1]["show"]["items"][1].update(value="2"), "shot 2: value of size 2"), ("an object where a list must stand", lambda s: s[0]["show"].update(moves={"part": "b"}), "shot 1: moves"), ("a camera of words", lambda s: s[0]["show"]["camera"][0].update(eye=["a", 1, 2]), "shot 1: eye"),
                          ("a million copies", lambda s: s[0]["show"]["parts"][0].update(copies={"n": 1e6}), "shot 1: n of copies"), ("a missing number", lambda s: s[1]["show"]["items"][0].pop("value"), "shot 2: size 1 needs value"), ("a shot that is only a word", lambda s: s.__setitem__(1, "two"), "shot 2 is not written"), ("a time that is a list", lambda s: s[0]["show"]["labels"][0].update(at=["three"]), "shot 1: at of label")):
        ok("refuses with the number of the shot: "+name, word in odd(f), odd(f))
    WALK = " / ".join(film.check(movie(shot({"type": "map", "view": {"lon": 2, "lat": 49, "span": 16}, "walker": {"pts": [[2, 49], [3, 49]], "at": None}}))))
    ok("a man on a map without his time is refused", "shot 1: walker" in WALK and "needs at" in WALK, WALK)
    ok("a whole film of the wrong kind is refused and stops nothing", all(isinstance(film.check(x), list) and film.check(x) for x in ({**good, "chapters": [{"title": "a", "shots": 5}]}, {**good, "short": "x"}, {**good, "thumb": [1]}, {**good, "thumb": {"shot": "1", "words": "x"}}, {**good, "sources": 3})))
    late = copy.deepcopy(good); late["chapters"][0]["shots"][1]["show"]["items"][1]["at"] = "eleven"; e = fails(film.plan, "x", late, quiet); ok("a shot that can not be planned is named", isinstance(e, film.Broken) and e.shot == 2 and "eleven" in str(e), e)
    ok("the example films are right", all(film.check(json.loads((S/f).read_text())) == [] for f in ("film/first/hubble.json",)))

    # --- words on the pictures and the facts
    F = {"facts": [{"fact": "The bridge fell on November 7, 1940. The deck was 39 feet wide.", "src": [1]}], "how_it_works": "Leon Moisseiff planned it."}
    def said(text, kind="labels", say="It fell in nineteen forty and Farquharson saw it, one point three miles away, with two hundred men"):
        q = scene([BALL]); s = shot(q, say); q.update({kind: [{"on": [0, 0, 0], "a": [0, 0, 0], "b": [1, 0, 0], "text": text, "at": 0}]}) if kind in ("labels", "dims") else s.update(heads=[{"text": text}] if kind == "heads" else [], **({"note": text} if kind == "note" else {})); return film.check(movie(s), F)
    ok("names, numbers and years of the script and of the facts may stand on a picture", not [x for t in ("Prof. Farquharson", "November 1940", "1.3 miles", "39 feet", "Leon Moisseiff", "200 men", "The loose bolt", "Loose Bolt", "Try 3", "STOP", "Drawing. The shape is not known.", "In 1940, two hundred men") for x in said(t)], [said(t) for t in ("Prof. Farquharson", "39 feet", "Loose Bolt", "1.3 miles")])
    for t, k, w in (("Prof. Smith", "labels", "Smith"), ("Filmed by Elliott", "note", "Elliott"), ("Built in 1938", "heads", "1938"), ("42 feet", "dims", "42"), ("Clark Eldridge", "labels", "Clark"), ("2 million dollars", "labels", "2 million")): ok(f"a name or number that nobody found is refused: {t}", any("shot 1" in x and w in x for x in said(t, k)), said(t, k))
    ok("without facts nothing is compared", film.check(movie(shot(scene([BALL], labels=[{"on": [0, 0, 0], "text": "Prof. Smith, 1938", "at": 0}])))) == [])
    ok("years are understood as they are spoken", {1933, 73, 1.3, 2.2e6, 1905, 175000, 50} <= film.numbers("nineteen thirty three. Seventy three miles, one point three, two point two million, nineteen oh five, one hundred and seventy five thousand, one fiftieth"))

    # --- photos: a pause, not an end
    P = {"pictures": {"a": {"url": "https://upload.wikimedia.org/a.jpg", "credit": "Me"}}, "chapters": [{"shots": [{"show": {"type": "photo", "img": "a"}}]}]}; b = io.BytesIO(); Image.effect_noise((900, 700), 40).convert("RGB").save(b, "JPEG"); b = b.getvalue()
    class Web:
        def __init__(self, what, size=None): self.what, self.headers = what, {"Content-Length": str(size or len(what))}
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self, n): return self.what
    real_open, real_time, slept, asked = film.urllib.request.urlopen, film.time, [], []; film.time = types.SimpleNamespace(**{**vars(time), "sleep": slept.append})
    def site(*answers):
        A = list(answers); asked.clear(); shutil.rmtree(film.pics("p"), ignore_errors=True)
        def web(q, timeout=0):
            asked.append(q); x = A.pop(0) if len(A) > 1 else A[0]
            if isinstance(x, Exception): raise x
            return x
        film.urllib.request.urlopen = web; return fails(film.pictures, "p", P, quiet)
    busy = lambda n: urllib.error.HTTPError("u", n, "no", {}, io.BytesIO())
    for name, x in (("a busy site", busy(429)), ("no internet", urllib.error.URLError("nodename")), ("a site that closes the line", http.client.RemoteDisconnected("bye")), ("an answer that is cut every time", http.client.IncompleteRead(b"x", 9))): e = site(x); ok(f"{name} makes the film wait and does not end it", isinstance(e, meme.Later) and "goes on by itself" in str(e), (type(e), e))
    e = site(busy(429), busy(503), Web(b)); ok("after a busy time the photo is loaded and the film goes on", e is None and (film.pics("p")/"a").exists() and len(asked) == 3, e)
    e = site(Web(b[:len(b)//2], len(b)), Web(b)); ok("a photo that arrives only half is loaded again", e is None and len(asked) == 2, (e, len(asked)))
    e = site(busy(404)); ok("a photo that is gone is still replaced", isinstance(e, film.Unusable) and "a" in e.lost, e)
    ok("the site learns nothing about the owner or the program", "studio" not in asked[0].get_header("User-agent").lower() and "channel" not in asked[0].get_header("User-agent").lower())
    film.urllib.request.urlopen, film.time = real_open, real_time

    # --- captions
    row = lambda t, n=4: [x["text"] for x in film.subs({"words": words(t), "dur": 99}, n)]
    ok("the captions keep a name and a date together, and no last word stands alone", row("The slide buried W. A. Jameson.") == ["The slide buried", "W. A. Jameson."] and row("On November eighth, 1933, it fell.") == ["On November eighth, 1933,", "it fell."] and "New York City" in row("One bridge near New York City fell in the wind.") and min(len(x.split()) for x in row("Its concrete went in a few inches at a time.")) > 1 and row("No. One.") == ["No.", "One."] and row("") == [], row("One bridge near New York City fell in the wind."))

    # --- the own voice keeps its height
    def tone(f, hz, dur=2.0):
        with wave.open(str(f), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(array.array("h", [int(7000*(math.sin(2*math.pi*hz*k/24000)+.6*math.sin(4*math.pi*hz*k/24000))) for k in range(int(dur*24000))]).tobytes())
    import story
    for hz in (110, 160, 250): tone(T/"t.wav", hz); ok(f"the height of a voice is measured: {hz}", abs(film.height(T/"t.wav")/hz-1) < .03, film.height(T/"t.wav"))
    ref, spoken, HZ = T/"ref.wav", [], {"One low line here.": [158], "One high line here.": [250, 240, 165], "One line that stays high.": [250, 215, 260]}; tone(ref, 160); real_ref, real_job, real_hear = film.own_ref, film.own_job, story.hear
    film.own_ref = lambda again=False: (ref, {})
    def job(lines, say=print):
        for x in lines: n = sum(t == x["text"] for t in spoken); spoken.append(x["text"]); tone(x["out"], HZ[x["text"]][n]); Path(x["out"]).with_suffix(".json").write_text(json.dumps({"dur": 2.0, "words": words(x["text"])}))
        return ref
    film.own_job = job; story.hear = lambda f: [{"word": w, "from": a, "to": b_} for w, a, b_ in words(next(t for t in spoken[::-1] if t.split()[1] in Path(f).name or True))] if False else None
    got = film.own_voice("own", movie(*[shot({}, t) for t in HZ]), quiet); H_ = [film.height(f) for f, _ in got]
    ok("a line that is much too high is spoken again, at most three times, and the nearest one stays", [spoken.count(t) for t in HZ] == [1, 3, 3] and abs(H_[0]-158) < 5 and abs(H_[1]-165) < 5 and abs(H_[2]-215) < 6, (spoken, H_))
    n = len(spoken); film.own_voice("own", movie(*[shot({}, t) for t in HZ]), quiet); ok("a finished line is not spoken twice", len(spoken) == n); film.own_ref, film.own_job, story.hear = real_ref, real_job, real_hear

    # --- the disk and small files
    d = meme.WORK/"full"; (d/"pieces").mkdir(parents=True); real_disk = film.shutil.disk_usage; film.shutil.disk_usage = lambda p: types.SimpleNamespace(free=5e9, total=1e12, used=1e12); p1 = film.plan("full", good, quiet)
    e = fails(film.draw, "full", p1[:1], (320, 180), d/"x.mp4", quiet); ok("a nearly full disk makes the film wait", isinstance(e, meme.Later) and "disk" in str(e), e); film.shutil.disk_usage = real_disk
    for f in ("old.mp4", "new.mp4"): (d/"pieces"/f).write_text("x")
    film.tidy("full", {str(d/"pieces/new.mp4")}); ok("the pieces of older versions go away when a film is finished", [f.name for f in (d/"pieces").iterdir()] == ["new.mp4"])
    f = T/"small.json"; f.write_text("old"); real = Path.replace; Path.replace = lambda *a: (_ for _ in ()).throw(OSError("off")); fails(film.keep, f, "new"); Path.replace = real; a = f.read_text(); film.keep(f, "new"); ok("a small file is whole or as it was", a == "old" and f.read_text() == "new")

    # --- files that a hard end of the Mac has cut
    cut_ = lambda f: f.write_bytes(f.read_bytes()[:f.stat().st_size*6//10]); JOBS = []
    pg = io.BytesIO(); Image.effect_noise((320, 180), 60).convert("RGB").save(pg, "JPEG"); pg = pg.getvalue()
    class Drawer:                                         # a stand-in for the browser
        def __init__(self, pics, jobs, sink, say): self.jobs, self.sink = jobs, sink; JOBS.append(len(jobs))
        def run(self, n):
            for j in self.jobs:
                put = self.sink(j); [put(k, pg) for k in j["frames"]]; put(None, b"")
    real_studio, film.Studio = film.Studio, Drawer; long_ = [{**p1[0], "dur": 8.5}]; film.draw("cut", long_, (320, 180), T/"a.mp4", quiet); whole_ = (T/"a.mp4").stat().st_size; P_ = sorted((meme.WORK/"cut/pieces").glob("*.mp4")); film.draw("cut", long_, (320, 180), T/"a.mp4", quiet)
    cut_(P_[0]); P_[1].write_bytes(b""); e = fails(film.draw, "cut", long_, (320, 180), T/"a.mp4", quiet); ok("a drawn piece that is cut is drawn again, the whole ones are kept", e is None and JOBS == [3, 2] and (T/"a.mp4").stat().st_size == whole_, (e, JOBS))
    z = P_[2].read_bytes(); P_[2].write_bytes(z[:len(z)//3]+bytes(len(z)//2)+z[len(z)//3+len(z)//2:]); a = film.rotten(P_); ok("a piece with a hole in the middle is found when the film is played to its end", a is True and [f.exists() for f in P_] == [True, True, False] and film.rotten(P_[:2]) is False, a); film.Studio = real_studio
    v = T/"v.wav"; tone(v, 160); v.with_suffix(".json").write_text(json.dumps({"dur": 2.0, "words": [["a", 0, 1]]})); v.with_suffix(".times").write_text("[{\"wo"); a = film.spoken(v) is not None, film.when_said(v); v.with_suffix(".json").write_text('{"dur": 2.'); b = film.spoken(v), v.with_suffix(".times").exists()
    v.with_suffix(".json").write_text(json.dumps({"dur": 2.0, "words": [["a", 0, 1]]})); cut_(v); ok("a spoken line whose sound or note is cut counts as not spoken", a == (True, None) and b == (None, False) and film.spoken(v) is None, (a, b))
    said_ = []; film.voice = real_voice; story_hear, story.hear = story.hear, lambda f: None; real_run = film.subprocess.run
    def speak(a, **k):
        if "voice.py" not in str(a[1:2]): return real_run(a, **k)
        for x in json.loads(k["input"]): said_.append(x["text"]); tone(x["out"], 160, 1.0); Path(x["out"]).with_suffix(".json").write_text(json.dumps({"dur": 1.0, "words": words(x["text"])}))
        return types.SimpleNamespace(returncode=0, stderr="")
    film.subprocess.run = speak; film.py, py_ = (lambda: sys.executable), film.py; V = movie(shot({}, "One small line."), shot({}, "Another small line.")); got = film.voice("vo", V, quiet); got[0][0].with_suffix(".json").write_text(""); e = fails(film.voice, "vo", V, quiet)
    ok("a cut note of the voice does not stop the film: only this line is spoken again", e is None and said_ == ["One small line.", "Another small line.", "One small line."], (e, said_)); film.subprocess.run, film.py, story.hear = real_run, py_, story_hear
    ref = film.SPOKEN/f"{meme.CHANNEL}.wav"; ref.parent.mkdir(parents=True, exist_ok=True); tone(ref, 160); ref.with_suffix(".json").write_text('{"seed": 3, "so'); r_, n = film.own_ref(); ok("a cut note about the own voice never changes the voice", ref.exists() and r_ == ref and n["seed"] == 1 and not list(ref.parent.glob("*before*")) and film.own_ref()[1] == n, n); ref.unlink(); ref.with_suffix(".json").unlink()
    d = meme.WORK/"yes"; d.mkdir(parents=True, exist_ok=True); shutil.copy(T/"a.mp4", d/"final.mp4"); shutil.copy(T/"a.mp4", d/"short.mp4"); (d/"plan.json").write_text("[]"); (d/"thumbnail.jpg").write_bytes(pg)
    meme.QUEUE.mkdir(parents=True, exist_ok=True); (meme.QUEUE/"yes.json").write_text(json.dumps({**good, "short": {"shots": [1, 1], "title": "t", "description": "d"}})); film.keep(d/"joined.txt", film.words_of("yes")); a = film.fresh("yes"), meme.damaged("yes")
    keep_ = {f: (d/f).read_bytes() for f in ("final.mp4", "short.mp4", "plan.json")}; got = {}
    for f in keep_: cut_(d/f) if f != "plan.json" else (d/f).write_text('[{"n": 1'); got[f] = meme.damaged("yes"), film.fresh("yes"), str(fails(meme.approve, "yes", "approve yes")); (d/f).write_bytes(keep_[f])
    ok("a finished video that is cut is never fresh and gets no yes, and it says so in plain words", a == (True, []) and all(x == [f] and y is False and "damaged" in z and "Try again" in z for f, (x, y, z) in got.items()) and not (d/"approval.json").exists() and film.fresh("yes"), (a, got))

    # --- a video of one minute is only drawn upright
    real_ = {k: getattr(film, k) for k in ("pictures", "plan", "heard", "render", "faults", "stills", "check", "texts")}; made = []
    film.pictures = film.stills = lambda *a, **k: None; film.plan = lambda i, m, say=print: real_["plan"](i, m, say); film.heard = lambda *a: []; film.faults = lambda *a: []; film.check = lambda *a: []
    def render(i, p, size, out, say): made.append((out.name, size)); out.write_bytes(b"film "+out.name.encode()+bytes(9)); return {"voice_over_bed": 12, "pieces": set()}
    film.render = render; film.voice = lambda i, m, say=print: [(Path("x.wav"), {"dur": len(s["say"].split())*.3, "words": words(s["say"])}) for _, s in film.shots(m)]
    for n, quick in (("one", True), ("film", False)): (meme.QUEUE/f"{n}.json").write_text(json.dumps({**good, "short": {"shots": [1, 2], "title": "t", "description": "d"}, **({"quick": True} if quick else {})})); made.append(fails(film.make, n, quiet))
    ok("a video of one minute is drawn once, upright, a film wide and its Short upright", made == [("film.mp4", film.TALL), None, ("film.mp4", film.BIG), ("short.mp4", film.TALL), None] and (meme.WORK/"one/final.mp4").read_bytes() == (meme.WORK/"one/short.mp4").read_bytes(), made)
    for k, v in real_.items(): setattr(film, k, v)

    # --- what stands in public under the video
    src = movie(shot({"type": "scene", "parts": []}, src=[3]), shot({"type": "scene", "parts": []}, src=[1, 3]), sources=[{"title": f"Page {n}", "url": f"https://a.org/{n}"} for n in (1, 2, 3)]); t = film.texts(src, [])[0]
    ok("only the sources that a sentence rests on stand under the video, counted from one", "1. Page 1 https" in t and "2. Page 3 https" in t and "Page 2" not in t, t)
    N_ = lambda *n: film.noted(movie(*[{**shot(scene([BALL])), "note": x} for x in n])); t = N_("Drawing, not to scale. The cap, cut open", "Drawing. The wall is cut open here", "Drawing. Half of the men")
    ok("the text under the video has no pieces of sentences from the small notes", t == "\n\nThe drawings are not to scale. The wall is cut open here.", t)
    ring = {"id": "left", "shape": "cyl", "mat": "concrete", "r": 4.9, "hole": 3.4, "h": 1, "pos": [0, 0, 0], "sweep": [0, 60]}; F_ = lambda s: bool(film.flicker([ring, {**ring, "id": "right", "sweep": s}]))
    ok("pieces of a ring at different angles do not flicker, pieces that lie in each other do", [F_(s) for s in ([180, 240], [60, 120], [-60, 0], [30, 90], [0, 60], [330, 390], [0, 360])] == [False, False, False, True, True, True, True], [F_(s) for s in ([180, 240], [60, 120], [-60, 0], [30, 90], [0, 60], [330, 390], [0, 360])])

    # --- the small server of the drawings
    s_, err = film.Studio(T, [], lambda j: None, quiet), io.StringIO(); threading.Thread(target=s_.srv.serve_forever, daemon=True).start()
    with contextlib.redirect_stderr(err):
        import socket, struct
        for _ in range(4): c = socket.create_connection(("127.0.0.1", s_.srv.server_port)); c.sendall(f"GET /{s_.key}/three.js HTTP/1.1\r\nHost: x\r\n\r\n".encode()); c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)); c.close()
        time.sleep(.6)
    ok("a browser that is closed in the middle writes no error into the job", err.getvalue() == "", err.getvalue()); s_.srv.shutdown(); s_.srv.server_close()
    jump, real_time = [0], film.time; film.time = types.SimpleNamespace(**{**vars(time), "time": lambda: time.time()+jump[0]}); real_popen, real_browser = film.subprocess.Popen, film.browser
    s_ = types.SimpleNamespace(key="k", jobs=[1], done=1, all=2, bad=[], open={}, srv=types.SimpleNamespace(serve_forever=lambda: None, shutdown=lambda: None, server_close=lambda: None, server_port=1)); film.browser = lambda: "/bin/true"
    film.subprocess.Popen = lambda *a, **k: types.SimpleNamespace(pid=2**30, poll=lambda: None, wait=lambda t=0: 0); threading.Timer(.4, lambda: jump.__setitem__(0, 600)).start(); threading.Timer(1.2, lambda: setattr(s_, "done", 2)).start()
    e = fails(film.Studio.work, s_, 1, lambda: True); ok("ten minutes with a closed lid do not stop the drawing", e is None and jump[0] == 600, e); film.time, film.subprocess.Popen, film.browser = real_time, real_popen, real_browser
    ok("a fault of the shot and a fault of the computer are two things", all(bool(film.VALUE.match(t)) == w for t, w in (("TypeError: prof.reduce is not a function", True), ("SyntaxError: Failed to execute 'addColorStop'", True), ("Error: Error creating WebGL context.", False), ("TypeError: Failed to fetch", False), ("Error: the frame was refused", False))))

    if not chrome and fails(film.browser): print("no browser here: the drawing part is skipped"); raise StopIteration
    SEEN = {}
    def draws(name, shows, tall=False, at=(.35, .6, .97), size=None, whole=99, **k):
        """Draws shots and gives what the program measured, {name: [faults]}."""
        m = movie(*[shot(q) if "show" not in q else q for q in shows.values()], pictures={"p": {"url": "u", "credit": "NASA"}, "q": {"url": "u", "credit": "NASA"}}); p = film.plan("d", m, quiet); every = film.shift(p, True, whole) if tall else p; size = size or ((540, 960) if tall else (960, 540)); key = list(shows)
        for s in every: s.update(k)
        w = film.stills("d", [(s, t*s["dur"] if s["dur"]*t < s["dur"]-.4 else s["dur"]-.45, PICS/f"{name}_{key[s['n']-1]}_{j}.jpg") for s in every for j, t in enumerate(at)], size)
        out = {n: [x.split(": ", 1)[1] for x in w if x.startswith(f"shot {j}:")] for j, n in enumerate(key, 1)}; SEEN[name] = out; return out
    pic = lambda name, j=1: Image.open(PICS/f"{name}_{j}.jpg").convert("RGB")

    # --- the stage: what nobody may do, and what is right
    channel("history"); ship = {"id": "s", "what": "ship", "x": .6}; man = {"id": "k", "who": "man", "x": .6}; away = {"id": "me", "who": "hero", "x": .2}
    def sea(**k): q = stage("sea", **k); q["cast"][0]["on"] = "s"; q["props"] = [ship, *q["props"]]; return q
    LAND = {"signs": stage("shore", [man], [{"id": "g", "what": "sign", "x": .4, "text": "1804"}, {**ship, "y": .12, "x": .8, "size": .6}]), "letter": stage("camp", props=[{"id": "l", "what": "letter", "x": .6, "y": .3, "size": 1.7}]), "piled": stage("camp", props=[{"id": "c", "what": "crate", "x": .6}, {"id": "b", "what": "barrel", "on": "c"}]),
            "stacked": stage("camp", props=[{"id": "c", "what": "crate", "x": .6, "size": 1.5}, {"id": "b", "what": "barrel", "x": .6, "y": .165, "tall": {"y": .135}}]), "village": stage("hills", [{"id": "w", "who": "sheep", "x": .5}], [{"id": "h", "what": "house", "x": .8, "size": 2}, {"id": "h2", "what": "house", "x": .45, "size": .6, "y": .1}]),
            "falls": stage("hills", props=[{"id": "c", "what": "crate", "x": .6}], acts=[{"who": "c", "at": 1, "do": "drop"}, {"who": "me", "at": 1.6, "do": "jump"}]), "near": stage("camp", props=[{"id": "l", "what": "letter", "x": .6, "text": "Send socks", "size": .8}], camera=[{"x": .5, "y": .5, "w": 1}, {"at": 1.2, "x": .6, "y": .75, "w": .25, "for": .5}], cast=[], acts=[{"who": "l", "at": .5, "do": "shake"}])}
    LAND["near"]["cast"] = [{**away, "x": 1.4}]
    RIGHT = {"aboard": sea(), "goose": sea(cast=[{"id": "g", "who": "goose", "x": .25}]), "behind": {**stage("sea", props=[{**ship, "front": True, "size": 1.4, "x": .3}]), "cast": [{**away, "x": .3}]}, "far": sea(props=[{**ship, "id": "t", "x": .2, "y": .05, "size": .6}]), **LAND}
    BAD = {"walks": (stage("sea"), "me stands on open water"), "crowd": (sea(cast=[{"id": "m", "who": "man", "x": .2, "n": 4, "spread": .3}]), "m stands on open water"), "house": (sea(props=[{"id": "h", "what": "house", "x": .2}]), "the house h stands on open water"), "barrel": (sea(props=[{"id": "b", "what": "barrel", "x": .15}]), "the barrel b stands on open water"),
           "flies": (stage("shore", props=[{**ship, "y": .4}]), "the ship s hangs in the sky"), "over": (stage("hills", props=[{**ship, "y": .12}]), "the ship s hangs in the sky"), "hangs": (stage("camp", props=[{"id": "b", "what": "barrel", "x": .7, "y": .5}]), "the barrel b hangs in the air"), "lifted": (stage("camp", [{**man, "y": .4}]), "k stands in the sky"),
           "sheep": (stage("hills", [{"id": "w", "who": "sheep", "x": .5, "size": 1.6}], [{"id": "h", "what": "house", "x": .8, "size": .8}]), "the sheep w is higher than the house h"), "tiny": (stage("camp", props=[{"id": "g", "what": "sign", "x": .6, "size": .45, "text": "Saint-Domingue"}]), "too small to read")}
    for tall in (False, True):
        way = "upright" if tall else "wide"; g = draws("right_"+way, RIGHT, tall); ok(f"nothing is said about good stages, {way}", not any(g.values()), {k: v for k, v in g.items() if v})
        g = draws("bad_"+way, {k: v[0] for k, v in BAD.items()}, tall)
        for k, (_, w) in BAD.items(): ok(f"measured, {way}: {k}", any(w in x for x in g[k]) and len(g[k]) == 1, g[k])

    # --- maps
    view = {"type": "map", "view": {"lon": 2, "lat": 49, "span": 16}, "walker": {"pts": [[8, 46], [8.5, 46]], "at": 0, "for": 1, "size": .2}}
    MAPS = {"close": {**view, "spots": [{"lon": 2.35, "lat": 48.86, "text": "Livingston, Paris", "at": 0}, {"lon": 2.7, "lat": 48.7, "text": "Monroe", "at": .5}, {"lon": 2.0, "lat": 49.2, "text": "Bonaparte", "at": 1}]}, "edge": {**view, "spots": [{"lon": 9.2, "lat": 49, "text": "France", "at": 0, "dx": 200}, {"lon": 2, "lat": 54, "text": "The northern sea", "at": 0}]},
            "gone": {**view, "moves": [{"at": 1.2, "lon": 30, "lat": 55, "span": 16, "for": .8}], "spots": [{"lon": 2.35, "lat": 48.86, "text": "Paris", "at": 0}, {"lon": 30, "lat": 55, "text": "Russia", "at": 2.2}]}, "title": {"show": {**view, "spots": [{"lon": 2, "lat": 53.2 , "text": "Holland", "at": 0}]}, "say": "One two three four five six seven eight nine ten", "src": [1], "heads": [{"text": "Three men and one very large piece of land", "at": 0}]},
            "north": {"type": "map", "view": {"lon": 20, "lat": 66, "span": 120}, "spots": [{"lon": 100, "lat": 60, "text": "Siberia", "at": 0}]}, "pacific": {"type": "map", "view": {"lon": 178, "lat": 62, "span": 40}, "lines": [{"pts": [[170, 60], [-170, 60]], "at": 0, "for": .3}], "spots": [{"lon": -172, "lat": 64, "text": "Alaska", "at": 0}, {"lon": 172, "lat": 64, "text": "Russia", "at": 0}]}}
    for tall in (False, True): way = "upright" if tall else "wide"; g = draws("map_"+way, MAPS, tall); ok(f"names on a map never lie on each other, on a title or at the edge, {way}", not any(g.values()), {k: v for k, v in g.items() if v})
    L = [json.loads(x) for x in subprocess.run(["node", "--input-type=module", "-e", f"import {{coast}} from {json.dumps(str(S/'film/cartoon.js'))}; import fs from 'fs'; for (const r of JSON.parse(fs.readFileSync({json.dumps(str(S/'film/cartoon/land.json'))}))) console.log(JSON.stringify(coast(r).p));"], capture_output=True, text=True).stdout.splitlines()] if shutil.which("node") else []
    if L: ok("no coast jumps around the world, also where it closes", len(L) == 1351 and max(abs(a[0]-b_[0]) for p in L for a, b_ in zip(p, p[1:]+p[:1]) if min(a[1], b_[1]) > -9000) < 18000)
    def dark(im, y0, y1):                                # the longest dark line from left to right in these rows
        im = im.crop((0, int(im.height*y0), im.width, int(im.height*y1))).convert("L"); px = im.load(); return max(sum(px[x, y] < 90 for x in range(im.width))/im.width for y in range(im.height))
    ok("no thick line runs across the top of a map of the north", dark(pic("map_wide_north"), 0, .6) < .5 and dark(pic("map_upright_north"), 0, .6) < .5, (dark(pic("map_wide_north"), 0, .6), dark(pic("map_upright_north"), 0, .6)))

    # --- the market cart and the city gate; many walnuts roll; he throws himself on them
    channel("history"); NEW = ("walnut", "nuts", "apple", "opensack", "wagon", "gate", "pistol"); lone = lambda w, **k: {"type": "stage", "place": "blank", "cast": [{"id": "me", "who": "hero", "x": -.6}], "talk": False, "props": [{"id": "a", "what": w, "x": .5, "y": .1, "size": .8, **k}], "acts": [{"who": "a", "at": 1, "do": "shake", "for": .1}]}
    g = draws("things", {w: lone(w) for w in NEW}, at=(.6,)); empty = {w: len(set(pic("things_"+w, 0).resize((160, 90)).tobytes()[::3])) for w in NEW}; ok("the gate, the cart, the sack, the nuts, the apple and the pistol are drawn", film.check(movie(*[shot(lone(w)) for w in NEW])) == [] and min(empty.values()) > 60 and not any(g.values()), (empty, g))
    ROLL = {"type": "stage", "place": "blank", "cast": [{"id": "me", "who": "hero", "x": -.6}], "talk": False, "props": [{"id": "w", "what": "walnut", "n": 9, "x": .2, "spread": .4}], "acts": [{"who": "w", "at": .5, "do": "roll", "to": .7, "for": .8}]}; draws("roll", {"nuts": ROLL}, at=(.1, .9))
    brown = lambda im: [x for x in range(im.width) for y in range(0, im.height, 3) if (p := im.getpixel((x, y)))[0]-p[2] > 60]; a, b = brown(pic("roll_nuts", 0)), brown(pic("roll_nuts", 1)); ok("walnuts wait in the sack, then every one rolls to a place of its own", not a and b and min(b) > .4*960 and max(b)-min(b) > .25*960, (len(a), b and (min(b), max(b))))
    DIVE = {**stage("blank"), "cast": [{"id": "me", "who": "hero", "x": .2, "face": "happy"}], "acts": [{"who": "me", "at": 1, "do": "dive", "to": .55}]}; g = draws("dive", {"he": DIVE}, at=(.2, .8)); ink_ = lambda im: [y for y in range(im.height) if sum(im.getpixel((x, y))[0] < 60 for x in range(0, im.width, 4)) > 1]; a, b = ink_(pic("dive_he", 0)), ink_(pic("dive_he", 1))
    ok("after a dive he lies flat on the ground and is seen whole", (b[-1]-b[0]) < .8*(a[-1]-a[0]) and not g["he"], (a[0], a[-1], b[0], b[-1], g))

    # --- the stronger looks: an option, and nothing else changes
    SCENE = {"type": "stage", "place": "city", "cast": [{"id": "me", "who": "hero", "x": .1, "size": 1.5, "y": -.04, "face": "happy"}, {"id": "a", "who": "man", "wear": "peasant", "x": .8}], "props": [{"id": "g", "what": "gate", "x": .5, "size": 1.95, "y": .055}, {"id": "c", "what": "wagon", "x": .4, "y": .03}, {"id": "b", "what": "barrel", "x": .7}, {"id": "w", "what": "walnut", "n": 5, "x": .7, "y": -.05, "size": 1.5}], "acts": [{"who": "me", "at": -.4, "do": "dive", "to": .6}, {"who": "w", "at": -.5, "do": "roll", "to": .5, "y": -.15}, {"who": "a", "at": 1, "hold": "sword", "arm": "up"}], "camera": [{"x": .5, "y": .5, "w": .9}, {"at": 1, "w": 1, "turn": 6}]}
    LOOK = {n: {**shot({**copy.deepcopy(SCENE), **({"look": n} if n != "old" else {})}), "heads": [{"text": "A city for walnuts?", "at": 0, "until": 1.5, "big": True}]} for n in ("old", *film.STAGE_LOOKS)}; g = draws("look", LOOK, True, at=(0, .5), size=(540, 960), first=True)
    light = {n: sum((im := pic("look_"+n, 0).convert("L").resize((54, 96))).tobytes())/(54*96) for n in LOOK}; ok("the very first picture is bright in every look, never black", min(light.values()) > 90, light)
    part = lambda n: pic("look_"+n, 1).crop((0, 200, 540, 700)); far = lambda a, b: sum(ImageChops.difference(part(a), part(b)).convert("L").tobytes())/(540*500); ok("each look is a picture of its own", all(far(a, b) > 12 for a in LOOK for b in LOOK if a < b), {(a, b): round(far(a, b)) for a in LOOK for b in LOOK if a < b})
    yellow = lambda n: sum(p[0] > 200 and p[1] > 170 and p[2] < 90 for p in (lambda b: zip(b[::3], b[1::3], b[2::3]))(pic("look_"+n, 0).crop((0, 40, 540, 260)).tobytes())); ok("the big words stand there from the first picture on", all(yellow(n) > 3000 for n in film.STAGE_LOOKS), {n: yellow(n) for n in LOOK})
    whole = {**movie(LOOK["old"], LOOK["paper"]), "look": "paper"}; two = film.check({**movie(LOOK["old"], LOOK["painted"]), "look": "paper"}); ok("a film has only one look", len(two) == 1 and "shot 2" in two[0] and "painted" in two[0], two)
    ok("a look can be given for the whole film, and one that nobody can draw is refused", [s["show"]["look"] for s in film.plan("d", whole, quiet)] == ["paper", "paper"] and film.check(whole) == [] and any("look must be" in x for x in film.check({**whole, "look": "oil"})) and any("look must be" in x for x in film.check(movie(shot({**SCENE, "look": "oil"})))), film.check(whole))
    else_ = [shot({**SCENE, "place": x, "sky": y, "look": n, "props": SCENE["props"][2:]}) for n in film.STAGE_LOOKS for x, y in (("camp", "rain"), ("sea", "night"), ("palace", "day"))]
    ok("other places can have a strong look too", not (e := fails(film.stills, "d", [(p, 1, PICS/f"place_{p['n']}.jpg") for p in film.shift(film.plan("d", movie(*else_), quiet), True)], (270, 480))), e)

    # --- he looks in from a side, and a place unfolds from an empty page
    peek = lambda side, **k: {"type": "stage", "place": "page", "look": "paper", "still": True, "calm": True, "cast": [{"id": "me", "who": "hero", "size": 2}], "props": [], "acts": [{"who": "me", "at": .6, "do": "peek", "from": side, "show": 600, **k}, {"who": "me", "at": 2.2, "do": "peek", "show": 0}]}
    g = draws("peek", {x: peek(x) for x in film.PEEKS}, at=(.05, .5, .97), size=(640, 360)); black = lambda x, j: (lambda im: [(a, b) for a in range(0, 640, 4) for b in range(0, 360, 4) if max(im.getpixel((a, b))) < 60])(pic("peek_"+x, j)); mid_ = {x: (sum(a for a, _ in B)/len(B)/640, sum(b for _, b in B)/len(B)/360) for x in film.PEEKS if (B := black(x, 1))}
    ok("he looks in from every side, and before and after it nobody is there", len(mid_) == 4 and mid_["left"][0] < .35 and mid_["right"][0] > .65 and mid_["top"][1] < .45 and mid_["bottom"][1] > .55 and not any(black(x, j) for x in film.PEEKS for j in (0, 2)), (mid_, {x: [len(black(x, j)) for j in (0, 1, 2)] for x in film.PEEKS}))
    folds = {n: {**stage("city", props=[{"id": "b", "what": "barrel", "x": .6}], fold={"at": .4, "until": 2.3}), "look": n} for n in ("paper", "painted")}; folds["gate"] = {**folds["paper"], "props": [{"id": "g", "what": "gate", "x": .5, "size": 1.95, "y": .055}]}; draws("fold", {**folds, **{f"empty_{n}": {**peek("left"), "look": n, "acts": [{"who": "me", "at": 9, "face": "sad"}], "cast": [{"id": "me", "who": "hero", "x": -.6}]} for n in ("paper", "painted")}}, at=(.05, .5, .97), size=(640, 360))
    gap = lambda n, j: sum(ImageChops.difference(pic("fold_"+n, j).crop((0, 0, 640, 300)), pic("fold_empty_"+folds[n]["look"], 0).crop((0, 0, 640, 300))).convert("L").tobytes())/640/300; ok("a place unfolds from the page and folds away again", all(gap(n, 1) > 25 and gap(n, 0) < 6 and gap(n, 2) < 6 for n in folds), {n: [round(gap(n, j), 1) for j in (0, 1, 2)] for n in folds})
    no = lambda q, w: any(w in x for x in film.check(movie(shot(q)))); ok("a wrong side, a wrong part of him, a cap nobody can draw, and a pop-up without its look are refused", no(peek("behind"), "from must be") and no(peek("left", along=3), "along goes") and no(peek("left", show=4000), "along goes") and no({**peek("left"), "look": None}, "with a look") and no({**folds["paper"], "look": "bright"}, "fold") and no({**folds["paper"], "fold": 3}, "fold") and no({**stage("camp"), "acts": [{"who": "me", "at": 1, "wear": "fez"}]}, "wear must be") and film.check(movie(*[shot(peek(x)) for x in film.PEEKS], *[shot(q) for q in folds.values()])) == [], film.check(movie(*[shot(peek(x)) for x in film.PEEKS], *[shot(q) for q in folds.values()])))

    # --- drawings: water, air, waiting, measures, titles, notes
    channel("space"); water = {"id": "sea", "shape": "box", "mat": "water", "size": [40, 1, 40], "pos": [0, -.5, 0]}; prof = {"id": "prof", "shape": "person", "wear": "suit", "h": 1.8, "pos": [0, 0, 0]}; slab = lambda i, y, **k: {"id": i, "shape": "box", "mat": "wood", "size": [2.4, .2, 1.4], "pos": [0, y, 0], **k}
    g = draws("feet", {"wet": scene([water, prof]), "boat": scene([water, slab("boat", .1), {**prof, "pos": [0, .2, 0]}]), "pool": scene([{"id": "pool", "shape": "box", "mat": "water", "size": [3, .1, 3], "pos": [0, 0, 0]}, {**prof, "pos": [0, .05, 0]}], floor=-.05), "puddle": scene([{**water, "size": [20, .04, 20], "pos": [0, 0, 0]}, {**prof, "pos": [0, .02, 0]}], floor=-.02), "floor": scene([slab("table", -1), prof], floor=0),
                       "air": scene([{**prof, "pos": [0, 1.2, 0]}, {**slab("rock", .1), "pos": [3, .1, 0]}], floor=0), "table": scene([slab("table", .7), {**prof, "pos": [0, .8, 0]}], floor=0), "void": scene([prof])}, at=(.5,))
    ok("a person who stands on open water or on nothing is found", any("prof" in x and "open water" in x for x in g["wet"]) and any("prof" in x and "nothing" in x for x in g["air"]), g); ok("a person on a boat, a table, the floor or in a puddle is right", not any(g[k] for k in ("boat", "pool", "puddle", "floor", "table", "void")), g)
    towel = lambda **k: {"id": "towel", "shape": "box", "mat": "linen", "size": [.8, .3, .5], "pos": [0, 3.9, 0], **k}; comes = [{"part": "towel", "at": "seven", "for": .8, "pos": [0, 1.2, 0]}]; WAIT = {"early": scene([slab("table", 0), towel()], moves=comes), "faded": scene([slab("table", 0), towel(fade=0)], moves=[{**comes[0], "fade": 1}]), "farther": scene([slab("table", 0), towel(pos=[0, 7, 0])], moves=comes),
            "own": scene([slab("table", 0), towel(tall={"pos": [0, 7, 0]})], moves=comes), "hidden": scene([slab("table", 0), {**slab("door", 0), "size": [2.4, 1.6, .1], "pos": [0, 3.8, 1]}, towel()], moves=comes), "there": scene([slab("table", 0), towel(pos=[0, 2, 0])], moves=comes)}
    g = draws("wait", WAIT, True, at=(.2, .97)); ok("upright: a thing that waits outside the wide picture and is seen too early is found", any("towel" in x and "waits for its word" in x for x in g["early"]), g["early"]); ok("one that is invisible, far away, hidden or part of the picture is right", not any(g[k] for k in WAIT if k != "early"), g)
    ok("the wide picture says nothing about it", not any(draws("waitwide", WAIT, at=(.5,)).values()))
    g = draws("alone", {"corner": scene([slab("table", 0), towel(pos=[0, 4.75, 0])], moves=comes), "above": scene([slab("table", 0), towel()], moves=comes)}, True, at=(.2,), whole=2); ok("in a video that is only upright a piece at the edge is found, a whole thing in the picture is not", g["corner"] and not g["above"], g)

    # --- a scene outside has a sky
    dam = lambda **k: scene([{"id": "dam", "shape": "box", "mat": "concrete", "size": [2, 2, 1], "pos": [0, 1, 0]}], floor=0, labels=[{"on": {"part": "dam"}, "text": "The dam", "at": 0}], **k); SKY_ = {"none": dam(), "day": dam(sky="day"), "dusk": dam(sky="dusk"), "night": dam(sky="night"), "old": dam(sky="sunny", ground="mud", far="sea", look="warm"), "above": {**dam(sky="day"), "floor": None, "camera": [{"eye": [0, 9, 1], "look": [0, 0, 0]}]}}; SKY_["above"].pop("floor")
    for tall in (False, True):
        way = "upright" if tall else "wide"; g = draws("sky_"+way, SKY_, tall, at=(.6,)); top = {k: pic(f"sky_{way}_{k}", 0).crop((0, 0, 60, 40)).resize((1, 1)).getpixel((0, 0)) for k in SKY_}; low = {k: pic(f"sky_{way}_{k}", 0).crop((0, int(pic(f"sky_{way}_{k}", 0).height*.6), 30, int(pic(f"sky_{way}_{k}", 0).height*.62))).resize((1, 1)).getpixel((0, 0)) for k in SKY_}
        ok(f"a scene outside has a day, a dusk or a night, {way}", not any(g.values()) and top["day"][2] > 200 and top["day"][2] > top["day"][0]+25 and top["dusk"][0] > top["dusk"][2]+25 and sum(top["none"]) < 120 and sum(top["night"]) < .5*sum(top["day"]) and top["night"][2] > top["night"][0]+50 and low["day"] != low["none"] and len(set(top.values())) >= 4 and top["old"] == top["none"], (top, low, {k: v for k, v in g.items() if v}))
    ok("a word in a scene that the program does not know is said to the Animator, and stops no finished film", any("sky must be one of" in x for x in film.strange(movie(shot(dam(sky="sunny"))))) and any('no "weather"' in x and "shot 2" in x for x in film.strange(movie(shot(dam(sky="day")), shot(dam(weather="rain"))))) and film.strange(movie(shot(dam(sky="day", stars=True)))) == [] and all(any(f"{k} must be one of" in x for x in film.strange(movie(shot(dam(**{k: "x"}))))) and film.check(movie(shot(dam(**{k: "x"})))) == [] and any(f"{k} must be one of" in x for x in film.check(movie(shot(dam(**{k: "x"})), look="bright"))) for k in film.ONE) and not any("weather" in x or "sky" in x for x in film.check(movie(shot(dam(weather="rain", sky="sunny"))))))

    # --- measures: the line never runs through its own words
    rod = {"id": "rod", "shape": "box", "mat": "dark", "size": [.1, .1, .1], "pos": [0, -9, 0]}; dim = lambda a, b_, text, **k: scene([rod], dims=[{"a": a, "b": b_, "text": text, "at": 0, "tone": "wrong", **k}], drift=0)
    DIMS = {"steep": dim([-.5, 0, 0], [.4, 2, 0], "28 feet"), "slant": dim([-1, 0, 0], [.6, 1.6, 0], "twenty eight feet"), "right": dim([.9, 0, 0], [.9, 2, 0], "2 thousand feet"), "left": dim([-.9, 0, 0], [-.9, 2, 0], "2 thousand feet", side="left"), "flat": dim([-1, 1, 0], [1, 1, 0], "1.3 mm"), "free": dim([-.3, 0, 0], [-.3, 2, 0], "9 m")}
    def line_ends(name):                                  # the measure is red: nothing red may be missing between its ends. The plate would cover it
        im = pic(name); W, H = im.size; red = [(x, y) for y in range(H) for x in range(W) if (p := im.getpixel((x, y)))[0] > 170 and p[1] < 160 and p[2] < 140]; return red
    for tall in (False, True):
        way = "upright" if tall else "wide"; g = draws("dims_"+way, DIMS, tall, at=(.5, .7), subs=[]); bare = {k: {**q, "dims": [{**q["dims"][0], "text": "\u2063"}]} for k, q in DIMS.items()}; draws("line_"+way, bare, tall, at=(.5, .7), subs=[])
        def cut(k):                                       # how much of the line without words is covered by the words. A thin line is pale in a JPEG: covered is only where no red at all is left
            a, b_ = pic(f"line_{way}_{k}"), pic(f"dims_{way}_{k}"); red = lambda p, by=30: p[0] > 110 and p[0]-p[1] > by; xy = [(x, y) for x in range(a.width) for y in range(a.height) if red(a.getpixel((x, y)))]; mid = [(x, y) for x, y in xy if a.height*.05 < y]; gone = [p for p in mid if not any(red(b_.getpixel((min(b_.width-1, max(0, p[0]+i)), p[1])), 15) for i in (0, -2, 2))]; return len(gone)/max(1, len(mid))
        c = {k: round(cut(k), 3) for k in DIMS}; ok(f"no measuring line runs through its own words, {way}", max(c.values()) < .06 and not any(g.values()), (c, g))

    # --- titles, notes and letters
    wall = {"id": "wall", "shape": "box", "mat": "white", "size": [30, 30, .2], "pos": [0, 0, -3]}; H1 = [{"text": "Most likely a loose bolt", "at": 0}]; plate = lambda im: im.crop((int(im.width*.028), int(im.height*.05), int(im.width*.031), int(im.height*.11))).convert("L").resize((1, 1)).getpixel((0, 0))
    g = draws("title", {"bright": {**shot(scene([wall])), "heads": H1}, "quiet": {**shot(scene([BALL])), "heads": H1}}, at=(.3, .8)); a, b_ = [plate(pic("title_bright", j)) for j in (0, 1)], [plate(pic("title_quiet", j)) for j in (0, 1)]
    ok("a title on a bright part gets the dark plate by itself, one on the dark background does not", max(a) < 45 and not any(g.values()), (a, b_)); im = pic("title_quiet"); q = film.shift(film.plan("d", movie({**shot(scene([BALL]))}), quiet)); 
    N = {"own": {**shot(scene([BALL])), "note": "Drawing. The exact shape is not known."}, "usual": shot(scene([BALL]))}; m = movie(*N.values(), short={"shots": [2, 2], "title": "T", "description": "One bolt. #space"}, quick=True)
    g = draws("note", N, True, at=(.5,)); lit = lambda k: sum(v > 60 for v in pic("note_"+k, 0).convert("L").crop((20, 60, 520, 200)).tobytes()); ok("upright: no small note on the drawing, the text under the video says it", lit("own") < 20 and lit("usual") < 20 and film.noted(m) == "\n\nThe drawings are not to scale. The exact shape is not known." and film.noted(m, True) == "\n\nThe drawings are not to scale." and film.noted(m) in film.texts(m, film.plan("d", m, quiet))[0] and film.noted(movie({**shot(scene([BALL])), "note": "Drawing of the legend, not of what happened"})) == "\n\nDrawing of the legend, not of what happened.", (lit("own"), lit("usual"), film.noted(m)))
    def name(x, dx, file, **q):                           # a label near the break of the sign of the channel, and one at the edge
        p = {"n": 1, "at": 0, "dur": 4, "show": {"type": "scene", "camera": [{"eye": [0, 0, 10], "look": [0, 0, 0]}], "parts": [{"id": "a", "shape": "box", "mat": "black", "size": [.1, .1, .1], "pos": [0, -4, 0]}], "labels": [{"on": [x, 0, 0], "text": "Never happened", "at": 0, "dx": dx, "tone": "right"}]}, "heads": [], "words": [], "note": "", "chapter": "", "mood": "calm", "first": False, "last": False, **q}
        w = film.stills("d", [(p, 3, PICS/file)], film.TALL); im = Image.open(PICS/file).convert("L"); return w, im.crop((264, 870, 654, 930)), max(im.crop((1062, 300, 1080, 1400)).tobytes())
    a, b, c = name(1.2, -130, "slip.jpg", slip=1), name(1.2, -130, "whole.jpg"), name(2.2, 0, "edge.jpg"); far = max(ImageChops.difference(a[1], b[1]).tobytes()); ok("the sign of the channel and the edge never cut a label in two", a[0] == b[0] == c[0] == [] and far < 60 and c[2] < 120 < max(b[1].tobytes()), (a[0], far, c[0], c[2]))
    d = film.pics("d"); d.mkdir(parents=True, exist_ok=True); [Image.effect_noise((1200, 800), 60).convert("RGB").save(d/n, "JPEG") for n in "pq"]; ev = lambda w, t, x: {"when": w, "label": str(w), "text": t, "at": x}
    FLAT = {"photo": {"type": "photo", "img": "p", "marks": [{"at": 0, "x": .5, "y": .5, "text": "The bolt"}]}, "stripes": {"type": "stripes", "disks": [{"name": "Right", "says": "straight lines", "bend": 0, "at": -.5}, {"name": "Wrong", "says": "bent lines at the edge", "bend": 1, "at": 1}]}, "sizes": {"type": "sizes", "title": "How large", "items": [{"name": "Allowed", "value": 1, "label": "1", "at": -.5}, {"name": "Found", "value": 10, "label": "10", "at": 1}]},
            "graph": {"type": "graph", "title": "The wind", "x": {"name": "Hours", "range": [0, 10], "ticks": [0, 5, 10]}, "y": {"name": "Speed", "range": [0, 50]}, "lines": [{"name": "Wind", "pts": [[0, 5], [6, 40]], "at": 0}]}, "time": {"type": "time", "title": "Four months", "from": 1940, "to": 1950, "events": [ev(1940, "The bridge opens and falls", -.5), ev(1950, "The new one opens", 1)]}, "list": {"type": "list", "title": "Checked", "items": [{"text": "The cables", "at": -.5, "ok": True}, {"text": "The bolt", "at": 1, "ok": False}]},
            "number": {"type": "number", "value": 42, "unit": "miles", "text": "an hour", "at": .5}, "quote": {"type": "quote", "text": "One two three four five six", "who": "Said by nobody"}, "share": {"type": "share", "n": 50, "whole": "A hair", "big": "1/50", "small": "of a hair", "cut": 1, "lit": 2}}
    for tall in (False, True): g = draws("flat_"+("upright" if tall else "wide"), FLAT, tall); ok(f"all letters of the other pictures are large enough, {'upright' if tall else 'wide'}", not any(g.values()), {k: v for k, v in g.items() if v})
    # --- the looks, the screw, the sparks and the big words
    SCREW = [{"id": "s", "shape": "screw", "mat": "steel", "r": .6, "h": 2.2, "pitch": .36, "pos": [0, .6, 0]}, {"id": "p", "shape": "cyl", "mat": "steel", "paint": "orange", "r": 9, "hole": .6, "h": .9, "sweep": [180, 360]}]; near = [{"eye": [-1, .4, 8], "look": [0, .4, 0], "lens": 40}]
    TURN = [{"part": "s", "at": 0, "for": 3, "by": [0, -1.08, 0], "turn": [0, -1080, 0]}]; BIG = [{"text": "Killed a satellite", "big": True, "loud": "killed", "at": -.5, "until": 2.4}]
    ALL = {"old": {**shot(scene(SCREW, camera=near, moves=TURN)), "heads": BIG}, **{k: {**shot(scene(SCREW, camera=near, moves=TURN, look=k)), "heads": BIG} for k in film.LOOKS}, "dark": shot(scene(SCREW, camera=near, moves=TURN, look="bright", lamps=[{"at": 0, "for": .3, "to": .2}])), "flash": shot(scene(SCREW, camera=near, moves=TURN, sparks=[{"on": [0, -.5, .6], "at": .2, "for": 3, "r": 1.5}])), "calm": shot(scene(SCREW, camera=near, moves=TURN))}
    bad = film.check(movie(*ALL.values())); ok("looks, a screw, painted cuts, sparks, lamps and big words are right", [x for x in bad if "all" not in x] == [], bad); g = draws("look", ALL, True, at=(0, .3), size=(540, 960)); light = lambda k, j=0: sum(pic("look_"+k, j).convert("L").tobytes())/540/960
    ok("every look is brighter than before, and the bright one is a light picture", light("bright") > 150 and min(light("strong"), light("macro")) > light("old")+15, {k: round(light(k)) for k in ALL}); ok("the light can go out, and sparks give light", light("dark", 1) < .75*light("bright", 1) and light("flash", 1) > light("calm", 1)+8, {k: round(light(k, 1)) for k in ALL})
    a, b_ = (ImageChops.difference(pic("look_"+k, 0), pic("look_calm", 0)).convert("L").crop((30, 40, 510, 230)) for k in ("old", "flash")); ok("big words stand in the very first picture", sum(v > 60 for v in a.tobytes()) > 9000 > 200 > sum(v > 60 for v in b_.tobytes()) and not any(g.values()), (sum(v > 60 for v in a.tobytes()), g))
    w = movie(shot(scene(SCREW)), look="bright"); p = film.plan("d", w, quiet); ok("the look of a film is the look of its scenes, and a look that nobody can draw is refused", p[0]["show"]["look"] == "bright" and "look" not in film.plan("d", movie(shot(scene(SCREW))), quiet)[0]["show"] and any("look must be" in x for x in film.check(movie(shot(scene(SCREW)), look="pink"))) and any("lamps need" in x for x in film.check(movie(shot(scene(SCREW, lamps=[{"at": 0, "to": .2}]))))) and any("paint of b" in x for x in film.check(movie(shot(scene([{**BALL, "paint": "gold"}]))))))
    mix = lambda *l: film.check({**movie(*(shot(scene(SCREW, **({"look": x} if x else {}))) for x in l)), "look": "bright"}); ok("a film has one look, and one or two moments may be inside the thing", not any("look" in x for x in mix("", "macro", "macro")) and any(x.startswith("shot 4") and "macro" in x for x in mix("", "macro", "macro", "macro")) and any(x.startswith("shot 2") and "strong" in x for x in mix("", "strong")), (mix("", "macro", "macro", "macro"), mix("", "strong")))
    ok("every channel has the look its owner chose", (channel("history"), film.own_look())[1] == "paper" and (channel("space"), film.own_look())[1] == "bright")
    # --- the sky of outdoor scenes
    LANDS = [BALL, {"id": "sea", "shape": "box", "mat": "water", "size": [30, .2, 30], "pos": [0, -.6, 0]}, {"id": "cliff", "shape": "box", "mat": "rock", "size": [3, 5, 3], "pos": [-4, 1.5, -4]}]
    OUT = {"none": scene(LANDS), **{k: scene(LANDS, sky=k) for k in film.SKIES}, "grass": scene([BALL], sky="day", floor=.5, ground="grass", far="hills")}; ok("a sky is a right scene", [film.check(movie(shot(q))) for q in OUT.values()] == [[]]*5, [film.check(movie(shot(q))) for q in OUT.values()])
    g = draws("sky", OUT, True, at=(.5,), size=(540, 960)); top = {k: pic("sky_"+k, 0).crop((180, 60, 360, 200)).resize((1, 1)).getpixel((0, 0)) for k in OUT}; light = lambda k: sum(pic("sky_"+k, 0).convert("L").tobytes())/540/960
    ok("a day is bright and blue, a night is darker, and a dusk is warm", light("day") > 110 > light("night") > 50 and top["day"][2] > top["day"][0]+30 and top["day"][2] > 150 and top["dusk"][0] > top["night"][0]+40, ({k: round(light(k)) for k in OUT}, top))
    low = pic("sky_grass", 0).crop((60, 800, 200, 900)).resize((1, 1)).getpixel((0, 0)); ok("the ground of an outdoor scene is what it says", low[1] > low[2]+25 and not any(g.values()), (low, g))
    ok("a sky, a ground and a horizon that nobody can draw are refused in a new film", all(any(f"{k} must be one of" in x for x in film.check(movie(shot(scene([BALL], **{k: "pink"})), look="bright"))) for k in ("sky", "ground", "far")))
    # --- the raven, the ice and the pick
    PIPE = {"id": "pipe", "shape": "icepipe", "length": 4, "thick": .36, "pos": [0, 0, 0]}; RAVEN = {"id": "rv", "shape": "raven", "size": 1, "on": "pipe", "pos": [-.2, 0, 0], "turn": [0, 90, 0], "still": True}; MAN = {"id": "man", "shape": "person", "hold": "pick", "h": 2.7, "pos": [0, -1.45, -.8]}
    wild = lambda parts, moves, **k: {"type": "scene", "look": "bright", "sky": "day", "drift": 0, "parts": parts, "moves": moves, "camera": [{"eye": [.1, 1, 2.2], "look": [.1, .2, 0], "lens": 50}], **k}; do = lambda d, at=1, who="rv", **k: {"part": who, "do": d, "at": at, **k}; RED = lambda who: {"part": who, "spot": 1, "at": 0, "for": .05}
    right = wild([{**PIPE, "grow": .2, "marks": [{"x": .4, "a": 10}, {"x": .5, "at": "two"}]}, RAVEN, MAN], [{"part": "pipe", "grow": 1, "cone": 1, "at": 0, "for": 1}, do("back", .2), do("peck", "four", hard=True, n=2, every=.6), do("look", "eight"), {"part": "rv", "wings": [1, 0], "head": [20, 0, 0], "beak": .5, "at": "nine"}, do("peck", "three", "man", on="pipe", hit=[.1, 25]), RED("man")], labels=[{"on": {"part": "rv", "where": "beak"}, "text": "The beak", "at": 0}])
    ok("a raven, an icy pipe and a person with a pick are right", film.check(movie(shot(right))) == [], film.check(movie(shot(right)))); LOOK = [do("look")]
    WILDLY = {"a size in three numbers": ([PIPE, {**RAVEN, "size": [1, 1, 1]}], LOOK, "size of rv must be a number above 0"), "a deed that no raven knows": ([PIPE, RAVEN], [do("fly")], "rv can not fly: a raven can peck, back"), "a raven on a ball": ([BALL, {**RAVEN, "on": "b"}], LOOK, "must be an icepipe that comes before it"), "a material": ([PIPE, {**RAVEN, "mat": "dark"}], LOOK, "it has no mat"), "copies": ([PIPE, {**RAVEN, "copies": {"n": 3}}], LOOK, "can not have copies"),
              "a hit beside the pipe": ([PIPE, RAVEN], [do("peck", hit=[5, 0])], "hit of rv is not on the ice"), "two things in one move": ([PIPE, RAVEN], [do("look", scale=2)], "scale does not belong to that"), "pecks that are too fast": ([PIPE, RAVEN], [do("peck", n=3, every=.1)], "can not peck so fast"), "too many holes": ([PIPE, RAVEN], [do("peck", n=film.HOLES+1)], f"the ice can show {film.HOLES}"), "a bite without a snow cone": ([PIPE, RAVEN], [do("bite")], "and pipe has none"), "a beak without a hole": ([PIPE, RAVEN], [do("fit")], "has no hole for its beak"),
              "no pick": ([PIPE, {**MAN, "hold": None}], [do("peck", who="man")], "without a pick"), "a man who lands": ([PIPE, MAN], [do("land", who="man")], "can only peck"), "nothing to strike": ([MAN], [do("peck", who="man")], "needs an icepipe"), "a spear": ([PIPE, {**MAN, "hold": "spear"}], [do("peck", who="man")], "hold of man must be one of: pick"), "a ball that pecks": ([PIPE, BALL], [do("peck", who="b")], "only a raven can do something"), "a ball with wings": ([PIPE, BALL], [{"part": "b", "at": 1, "wings": 1}], "only a raven has wings"), "a raven with hands": ([PIPE, RAVEN], [{"part": "rv", "at": 1, "right": [0, 0, 0]}], "only a person has left"),
              "an eye of 3": ([PIPE, RAVEN], [{"part": "rv", "at": 1, "eye": 3}], "a number from 0 to 1"), "a thin pipe": ([{**PIPE, "thick": .1}, RAVEN], LOOK, "too thin for rv"), "a raven beside its pipe": ([PIPE, {**RAVEN, "pos": [3, 0, 0]}], LOOK, "stands beside pipe"), "a mark beside the pipe": ([{**PIPE, "marks": [{"x": 3}]}, RAVEN], LOOK, "a mark of pipe is not on its ice"), "a place that no raven has": ([PIPE, {**RAVEN, "look": {"part": "rv", "where": "toe"}}], LOOK, "where of rv must be one of"), "a word that nobody says": ([PIPE, RAVEN], [do("peck", "banana")], "banana")}
    for name, (parts, moves, word) in WILDLY.items(): b = film.check(movie(shot(wild(parts, moves)))); ok("raven and ice, refused: "+name, any(word in x for x in b), b)
    c = film.cues(film.plan("d", movie(shot(wild([{**PIPE, "grow": 0}, RAVEN], [{"part": "pipe", "grow": 1, "at": 0, "for": 1}, do("land", 1.5), do("peck", 2, n=2, every=.4), do("peck", 3.2, hard=True), do("look", 3.4), {**do("walk", 3.5), "sound": "none"}]))), quiet)); ok("what a raven does is heard: frost, wings, two pecks and a hard one", [x[:2] for x in c] == [[0, "frost"], [.55, "wings"], [2, "peck"], [2.4, "peck"], [3.2, "crack"]], c)
    known = {k: (film.KIT/k).read_text() for k in ("animals.js", "WRITE.md")}; ok("the program, the drawing and the text for the writer know the same deeds of a raven", all(re.search(rf"\b{d}\b", t) for d in film.DEEDS for t in known.values()) and all(f'"{k}"' in known["WRITE.md"] for k in ("cone", "grow", "marks", "hold", "head", "wings", "beak", "eye", "ruff", "spot", "where")) and f"MARKS = {film.HOLES}," in (film.KIT/"ice.js").read_text(), [d for d in film.DEEDS for t in known.values() if d not in t])
    a = film.plan("d", movie(shot(right), shot(scene([BALL]))), quiet); st = lambda: [film.stamp(json.dumps(x["show"])) for x in a]; before = st(); w_ = (film.KIT/"raven.js").read_text(); (film.KIT/"raven.js").write_text(w_+"\n// newer\n"); after_ = st(); (film.KIT/"raven.js").write_text(w_); ok("a newer raven draws only the films with a raven again", before[0] != after_[0] and before[1] == after_[1])
    HIT = {"bird": wild([PIPE, RAVEN], [RED("rv"), do("peck")]), "bird0": wild([PIPE, RAVEN], [RED("rv"), do("look", 9)]), "pick": wild([PIPE, MAN], [RED("man"), do("peck", who="man", hit=[.1, 25])]), "pick0": wild([PIPE, MAN], [RED("man")])}; p = film.shift(film.plan("d", movie(*map(shot, HIT.values())), quiet), True); [x.update(subs=[]) for x in p]
    w = film.stills("d", [(s, t, PICS/f"hit_{k}_{j}.jpg") for k, s in zip(HIT, p) for j, t in enumerate((1, 3.2))], (360, 640)); ok("nothing is wrong in a scene with a raven, and in one with a pick", w == [], w)
    for k in ("bird", "pick"):                            # the red light is at the tip in the picture of the strike. Later, when beak or pick are gone, the hole must be there, and nowhere else
        im = pic("hit_"+k, 0); xy = [(x, y) for x in range(360) for y in range(640) if (q := im.getpixel((x, y)))[0] > 190 and q[1] < 110 and q[2] < 110]; mid = [sum(v[i] for v in xy)/max(1, len(xy)) for i in (0, 1)]; d = ImageChops.difference(pic("hit_"+k), pic(f"hit_{k}0")).convert("L"); new_ = [(x, y, v) for x in range(360) for y in range(400) if (v := d.getpixel((x, y))) > 30]; near = sum(v for x, y, v in new_ if math.hypot(x-mid[0], y-mid[1]) < 30)
        ok(f"the hole is where the {'beak' if k == 'bird' else 'pick'} struck", len(xy) > 8 and len(new_) > 12 and near > .8*sum(v for _, _, v in new_), (len(xy), mid, len(new_), near, sum(v for _, _, v in new_), new_[:5]))
    WANDER = wild([PIPE, RAVEN, MAN], [{"part": "pipe", "at": .2, "for": .8, "by": [.1, .12, 0]}, do("walk", 0, n=1), do("peck", 1.5, hard=True), do("peck", 1.2, "man", n=2)]); p = film.shift(film.plan("d", movie(shot(WANDER)), quiet), True); one = lambda ts, f: (film.stills("d", [(p[0], t, PICS/f"{f}_{t}.jpg") for t in ts], (360, 640), check=False), (PICS/f"{f}_{ts[-1]}.jpg").read_bytes())[1]
    ok("a picture with a raven is the same, drawn alone or after others", one((1.533,), "alone") == one((.1, .9, 1.5, 1.533), "row"))
    ball = lambda f: (film.stills("d", [(film.shift(film.plan("d", movie(shot(scene([BALL], sky="day"))), quiet), True)[0], 1, PICS/f)], (360, 640)), (PICS/f).read_bytes()); a = ball("ball_with.jpg"); [(film.KIT/k).rename(film.KIT/(k+".away")) for k in film.WILD]; b_ = ball("ball_without.jpg"); [(film.KIT/(k+".away")).rename(film.KIT/k) for k in film.WILD]; ok("a film without a raven never asks for one", a == b_ and a[0] == [])
    # --- the first picture of a film: YouTube shows exactly this one at the moment the video opens
    for who, q in (("space", scene([BALL])), ("history", stage("hills"))):
        channel(who); p = film.shift(film.plan("d", movie(shot(q), shot(q)), quiet), True); at = lambda k, t: (film.stills("d", [(p[k], t, PICS/f"first_{who}_{k}_{t}.jpg")], (540, 960)), Image.open(PICS/f"first_{who}_{k}_{t}.jpg").convert("L"))[1]
        mean = lambda im: sum(im.tobytes())/len(im.tobytes()); a, b, c, end = at(0, 0), at(0, .1), at(0, .5), at(1, p[1]["dur"]); ok(f"the very first picture is there at once, without a fade from black: {who}", min(mean(a), mean(b)) > .93*mean(c) > 10, [mean(x) for x in (a, b, c)])
        ok(f"the end of a film still goes dark: {who}", mean(end) < .4*mean(c), (mean(end), mean(c)))
    channel("space")
    x = shot(scene([BALL, {"id": "c", "shape": "cyl", "mat": "steel", "r": .5, "h": 1, "pos": [2, 0, 0]}])); p = film.plan("d", movie(x), quiet); p[0]["show"]["parts"][1]["r"] = 1; p[0]["show"]["parts"].append({"id": "z", "shape": "lathe", "mat": "brass", "profile": "round"})
    e = fails(film.stills, "d", [(p[0], 1, T/"x.jpg")]); ok("a shot that the browser can not draw is named, so only this one goes back", isinstance(e, film.Broken) and e.shot == 1 and "TypeError" in str(e), (type(e), e))
except StopIteration: pass
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
