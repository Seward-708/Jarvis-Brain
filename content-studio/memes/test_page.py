#!/usr/bin/env python3
"""Tests the page and its buttons in a temporary copy: one press does one thing, an old window changes nothing, the page never waits, and every button gets an answer.

  test_page.py            the program, then the page in Chrome (needs node with Playwright; without it that part is left out and it says so)
  test_page.py --look DIR also puts pictures of every page into DIR
"""
import datetime, fcntl, http.client, json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
T = Path(tempfile.mkdtemp(prefix="pagetest_")); S = T/"studio/memes"
shutil.copytree(HERE, S, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
for f in (S/"queue").glob("*.json"):
    if f.stem not in {"last-day", "meeting", "job-interview"}: f.unlink()
(S/"work").mkdir(exist_ok=True); (S/"films.json").write_text('{"films": []}'); B = T/"bin"; B.mkdir()
for n, t in (("open", "exit 0"), ("hermes", "exit 0"), ("launchctl", "exit 0"), ("claude", "echo '{\"ok\": true}'"), ("git", f'case "$*" in *fetch*) [ -f "{T}/slow" ] && sleep 6;; *rev-list*) echo 0;; esac; exit 0')): (B/n).write_text(f"#!/bin/sh\n{t}\n"); (B/n).chmod(0o755)
(S/"config.local.json").write_text(json.dumps({"reviewer": str(B/"claude"), "ltx": "/bin/false", "model": "/m"}))
os.environ.update(HOME=str(T), STUDIO_KEYS=str(T/"keys"), PATH=f"{B}:{os.environ['PATH']}", PYTHONDONTWRITEBYTECODE="1"); os.environ.pop("MEME_CHANNEL", None)
sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; os.chdir(S)
import app, brain, channels, company, counts, film, growth, helper, meme, publisher, youtube
res = []; BUSY = max(1, os.getloadavg()[0]/(os.cpu_count() or 1))      # one second, and more only where other programs take the computer
def ok(name, cond, info=""): res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:700]}"), flush=True)
def clip(size, to): subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=24:d=4", "-f", "lavfi", "-i", "sine=d=4", "-shortest", "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-movflags", "+faststart", str(to)], check=True)
clip("1920x1080", T/"wide.mp4"); clip("1080x1920", T/"tall.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(T/"wide.mp4"), "-frames:v", "1", str(T/"thumb.jpg")], check=True)
app.send_soon = lambda: SENT.append(1); SENT = []; app.tube_soon = lambda: None
N = "history"; growth.open_channel(N); app.use(N); STORY = json.loads((S/"film/first-history/scotland.json").read_text()); (meme.QUEUE/"scotland.json").unlink()
def ours(f):
    """The server changes the channel for each look, so the test takes its turn like a button."""
    def g(*a, **k):
        with app.LOCK: app.use(N); return f(*a, **k)
    return g
@ours
def made(i, title, long=False, again=False, **more):
    """A finished film with a real script, as the makers leave it."""
    if not again: brain.write(meme.QUEUE/f"{i}.json", {**STORY, "title": title, "caption": title, **({"quick": True} if not long else {"quick": False}), **more})
    d = meme.WORK/i; d.mkdir(parents=True, exist_ok=True)
    for a, b in (("wide.mp4", "final.mp4"), ("tall.mp4", "short.mp4"), ("thumb.jpg", "thumbnail.jpg")): shutil.copyfile(T/a, d/b)
    if again: open(d/"final.mp4", "ab").write(b"\0\0\0\x0dfreeagain")      # one more empty box: another file, still whole
    (d/"plan.json").write_text(json.dumps([{"at": 0, "chapter": "", "say": "x", "dur": 1, "words": [["x", 0, .3]]}])); (d/"joined.txt").write_text(film.words_of(i)); return i
@ours
def clear():
    for f in list(meme.QUEUE.glob("*.json")): f.unlink()
    for d in (meme.WORK, meme.READY):
        for x in (d.iterdir() if d.exists() else []): shutil.rmtree(x) if x.is_dir() else x.unlink()
def press(what, i="", n=N, **q):
    """One button, as do_POST does it: the answer, or the reason why not."""
    with app.LOCK:
        app.use(n)
        try: return True, app.do(what, n, {"id": i, **q}) or {}
        except (ValueError, RuntimeError, SystemExit) as e: return False, str(e)
        finally: app.use(N)
W, Q = meme.WORK, meme.QUEUE
class R(dict): __missing__ = lambda s, k: ""
rows = ours(lambda: R({v["id"]: R(v) for v in app.channel(N).get("videos", [])})); row = lambda i: rows()[i] or R()
@ours
def whole(): c = [app.channel(n) for n in channels.names()]; app.more({"channels": c, "jobs": []}, c); return c
def buffer(on=True):
    (T/"keys").mkdir(exist_ok=True); publisher.PAUSE.write_text(str(time.time()+9e5))      # nothing ever leaves this computer
    if on: publisher.KEY.write_text("k"); brain.write(publisher.ACCOUNTS, [{"id": "a1", "site": "tiktok", "name": "TT", "org": "o"}, {"id": "a2", "site": "youtube", "name": "YT", "org": "o"}]); publisher.choose(N, "tiktok", "a1"); publisher.choose(N, "youtube", "a2")
    else: publisher.KEY.unlink(missing_ok=True); publisher.ACCOUNTS.unlink(missing_ok=True)
try:
    # --- one press, and an old window
    buffer(); made("one", "One"); v = row("one"); made("one", "One", again=True)
    r = press("approve", "one", when="next", print=v["print"], seen=v["seen"]); ok("a yes for a version that nobody watched is refused, and nothing is planned", not r[0] and "made again. Watch it first" in r[1] and not (W/"one/approval.json").exists() and not publisher.plan("one"), r)
    r = press("reject", "one", print=v["print"], seen=v["seen"]), press("better", "one", wish="shorter", print="", seen=v["seen"]); ok("the same for Throw it away and Send to the team", all(not x[0] and "made again" in x[1] for x in r) and not (W/"one/dropped.txt").exists(), r)
    v = row("one"); r = press("approve", "one", when="next", print=v["print"], seen=v["seen"]); ok("the version that was watched gets its yes", r[0] and meme.approved("one") and publisher.plan("one").get("at"), r)
    was = json.dumps(publisher.plan("one")); r = [press(w, "one", **q) for w, q in (("reject", {}), ("better", {"wish": "x"}), ("save", {"story": {"title": "New", "description": "d"}}), ("finish", {}))]
    ok("from an old window: a video with a yes is not thrown away, changed or made again, and its upload stays", all(not x[0] and "Take back your yes first" in x[1] for x in r) and json.dumps(publisher.plan("one")) == was and meme.approved("one"), r)
    r = press("approve", "one", when="next"); ok("a second yes changes nothing", r[0] and "planned already" in r[1]["said"] and json.dumps(publisher.plan("one")) == was, r)
    made("two", "Two"); a = press("reject", "two", why="dull"); r = press("approve", "two", when="next"), press("posted", "two", site="tiktok"), press("finish", "two"); ok("a yes to a video that was thrown away is refused with a clear sentence", a[0] and all(not x[0] and x[1] == "You threw this video away. Bring it back first." for x in r) and not publisher.plan("two") and not (W/"two/approval.json").exists(), r)
    press("bring_back", "two"); r = press("approve", "two", when="next"); ok("after bringing it back the yes works", r[0], r)
    made("three", "Three"); brain.write(W/"three/publish.json", {"at": "2027-01-30T12:00:00-06:00", "print": "x", "sites": {"tiktok": {"state": "planned", "channel": "a1", "post": "p1"}}}); was = json.dumps(publisher.plan("three"))
    r = press("better", "three", wish=" "); ok("an empty wish is refused before anything is taken back", not r[0] and json.dumps(publisher.plan("three")) == was, r)
    h = open(S/"work/publish.lock", "w"); fcntl.flock(h, fcntl.LOCK_EX); t = time.time(); SENT.clear(); st = app.start; app.start = lambda *a, **k: None
    box = []; th = threading.Thread(target=lambda: box.append(press("better", "three", wish="shorter")), daemon=True); th.start(); th.join(5); t = time.time()-t; late = th.is_alive(); h.close(); th.join(); late = late or not box; app.start = st
    ok("Send to the team does not wait for an upload that runs, and says what is still open", not late and t < 3 and box[0][0] and "takes it back" in box[0][1].get("said", "") and SENT, (t, box))
    (W/"three/publish.json").unlink()
    # --- one broken file is one row
    made("half", "Half"); (W/"half/approval.json").write_text('{"words": "app'); V = rows()
    ok("half an approval: one row says why, the other videos stay", set(V) == {"one", "two", "three", "half"} and "This video has a broken file" in V["half"]["problem"] and V["one"]["state"] == "upload", (ours(app.channel)(N).get("error"), {i: (x["state"], x["problem"]) for i, x in V.items()}))
    r = press("mend", "half"); ok("one button puts it right, and it waits for the yes again", r[0] and row("half")["state"] == "waiting" and (W/"half/approval.json.broken").exists() and not press("mend", "half")[0], r)
    (W/"half/posted.json").write_text('{"film": "20'); a = row("half")["problem"]; press("mend", "half"); (Q/"half.json").write_text('{"kind": "fi'); b = row("half")["problem"]; r = press("reject", "half"); ok("also half a note where it is online, and half a script, which can be thrown away", "online" in a and "script" in b and r[0] and row("half")["state"] == "dropped", (a, b, r))
    (Q/"half.json").unlink(missing_ok=True); shutil.rmtree(W/"half")
    # --- what the page reads
    (T/"studio/memes/queue/last-day.json").exists() and (S/"work/last-day").mkdir(parents=True, exist_ok=True); shutil.copyfile(T/"tall.mp4", S/"work/last-day/final.mp4"); r = press("better", "last-day", n="cats", wish="shorter"), press("change", "last-day", n="cats", wish="shorter")
    ok("an old video of one clip can only be thrown away, and no job begins", all(x == (False, "This old video is one clip. It can only be thrown away.") for x in r) and not app.jobs(), r)
    made("why", "Why should we hire you?"); time.sleep(.02); made("why-2", "Why should we hire you?"); V = [x for i, x in rows().items() if i.startswith("why")]; ok("two videos with one title have two names, and the titles for YouTube stay", sorted(x.get("name", "") for x in V) == ["Why should we hire you?", "Why should we hire you? (version 2)"] and {x["title"] for x in V} == {"Why should we hire you?"}, V)
    made("note", "Note", sources=[{"title": "A", "url": "https://a.org", "opened": False}, {"title": "B", "url": "https://b.org"}]); brain.write(W/"note/look.json", [{"at": 42.0, "say": "The hose is thin."}, {"x": 1}, "y"]); v = row("note"); ok("the remarks of the checker and the sources that did not open come with the video", v.get("look") == [{"at": 42.0, "say": "The hose is thin."}] and v.get("unread") == 1, v)
    made("stuck", "Stuck"); (W/"stuck/final.mp4").unlink(); (W/"stuck/needs-you").write_text("6 pictures are still not clear enough. The first one: In the upright version: begin earlier, end later"); v = row("stuck"); ok("why a film failed is no order for the Animator", v["stuck"] and "6 moments of this film are not clear enough yet" in v["stuck_why"] and "begin earlier" not in v["stuck_why"], v)
    chans = app.chans() if hasattr(app, "chans") else whole(); J = [{"id": "j", "lane": "make", "channel": N, "about": "typed:why is glass clear", "state": "failed", "label": "x", "lines": ["STOP: The internet is away."], "since": 1, "ended": 2}]; next(c for c in chans if c["id"] == N)["typed"] = ["why is glass clear", "a new one"]
    t = growth.team(chans, {"open": True}, J); w = R({x["title"]: R(x) for x in t["wait"]}); ok("an idea of the owner that stopped is shown with its reason, and a quick one goes on as a quick one", (w["why is glass clear"] or R())["why"] == "The internet is away." and (w["why is glass clear"] or R())["fast"] is True and (w["a new one"] or R())["kind"] == "idea" and [x["kind"] for x in t["wait"]] == sorted((x["kind"] for x in t["wait"]), key=lambda k: k != "video"), t["wait"])
    o = growth.offers(growth.kit(N), {"ideas": [{"id": "a", "title": "Camels", "missing": ["camel"], "judge": {"average": 9}}, {"id": "b", "title": "Sheep", "judge": {"average": 7}}]}); ok("an idea that nobody can draw yet stands last and says what is missing", [x["id"] for x in o[:2]] == ["b", "a"] and o[1].get("missing") == ["camel"], o)
    ok("comparing the words in the pictures belongs to the drawing plan", growth.step("Comparing the words in the pictures with the sources.") == 3)
    made("once", "Once"); brain.write(W/"once/publish.json", {"sites": {"youtube": {"state": "out", "at": "2026-12-24"}}}); (W/"once/posted.json").write_text("{"); known = meme.posted("once"); (W/"once/posted.json").write_text('{"film": "20'); r = press("mend", "once"); ok("half a note where it is online is put right with what the plan knows, so nothing goes up twice", r[0] and known and meme.posted("once") == known and json.loads((W/"once/posted.json").read_text()) == known, (r, known)); shutil.rmtree(W/"once"); (Q/"once.json").unlink()
    was = publisher.ACCOUNTS.read_text() if publisher.ACCOUNTS.exists() else None; brain.write(publisher.ACCOUNTS, [{"id": "a", "site": "youtube", "name": "One"}, {"id": "b", "site": "tiktok", "name": "Two", "off": True}]); got = [ours(f)(N) if f is app.channel else f() for f in (app.data,)]; ok("the page hears which account Buffer has lost", [a.get("off") for a in got[0]["accounts"]] == [None, True], got[0].get("accounts")); publisher.ACCOUNTS.unlink() if was is None else publisher.ACCOUNTS.write_text(was)
    # --- the server: it never waits, and every button gets an answer
    srv = app.Server(("127.0.0.1", 0), app.Handler); srv.daemon_threads = True; P = srv.server_port; threading.Thread(target=srv.serve_forever, daemon=True).start()
    def get(path):
        c = http.client.HTTPConnection("127.0.0.1", P, timeout=20); t = time.time()
        try: c.request("GET", path, headers={"X-Key": app.KEY}); r = c.getresponse(); b = r.read(); return time.time()-t, r.status, json.loads(b)
        except (OSError, http.client.HTTPException, ValueError): return time.time()-t, 0, {}
    def post(what, **q):
        c = http.client.HTTPConnection("127.0.0.1", P, timeout=60); t = time.time()
        try: c.request("POST", "/do", json.dumps({"do": what, "channel": N, **q}), {"X-Key": app.KEY}); r = c.getresponse(); return time.time()-t, r.status, json.loads(r.read())
        except (OSError, http.client.HTTPException, ValueError) as e: return time.time()-t, 0, {"why": f"no answer: {type(e).__name__}"}
    get("/growth-data"); (T/"slow").touch(); th = threading.Thread(target=post, args=("update",)); th.start(); time.sleep(.5); a = get("/growth-data"), post("bring_back", id="two"); th.join(); (T/"slow").unlink(); ok("GitHub is slow: the page and the other buttons answer in under a second", all(x[0] < 1 and x[1] == 200 for x in a), [x[:2] for x in a])
    get("/growth-data")
    with app.LOCK: a = get("/growth-data"), get("/data")
    ok("a button works for long: the page gets the last look at once", all(x[0] < 1 and x[1] == 200 for x in a), [x[:2] for x in a])
    # what a press did is on the next look, also when another window is looking at that moment
    get("/growth-data"); app.LOCK.acquire(); app.LOOK["press"] = time.monotonic(); box = []; clips = lambda x: {v["id"]: v["state"] for c in x[2].get("channels", []) if c["id"] == N for v in c["clips"]}; (W/"two/dropped.txt").write_text("owner said no: too boring"); th = threading.Thread(target=lambda: box.append(get("/growth-data"))); th.start(); time.sleep(1.2); app.LOCK.release(); th.join()
    ok("a look right after a press waits for the new state, it does not show the one before", clips(box[0]).get("two") == "dropped", clips(box[0])); ok("a video that got a no says who said it", row("two")["why"] == "You said no: too boring", row("two")["why"]); (W/"two/dropped.txt").unlink()
    do = app.do; out = []
    for e in (subprocess.TimeoutExpired("git", 90), SystemExit("STOP: Not now."), KeyError("site"), OSError(2, "No such file"), AssertionError(), ZeroDivisionError("x"), ValueError("Say this to the owner.")):
        app.do = lambda *a, e=e: (_ for _ in ()).throw(e); out.append(post("show_file", id="two"))
    app.do = do; ok("whatever happens, the button gets an answer in plain words", [x[1] for x in out] == [400]*7 and [x[2]["why"] for x in out] == ["That did not work. Try again in a minute.", "Not now.", *["That did not work. Try again in a minute."]*4, "Say this to the owner."], out)
    publisher.look_again = lambda: [{"id": "z", "site": "tiktok", "name": "History", "org": "o"}]; r = post("buffer_again"); ok("Read my accounts again: the page gets the names", r[1] == 200 and r[2].get("found") == [{"site": "tiktok", "name": "History"}], r)
    # --- forty finished films
    clear(); buffer(False); shutil.rmtree(S/"work/last-day")
    for k in range(40):
        i = f"done-{k}"; brain.write(Q/f"{i}.json", {"kind": "film", "caption": f"Video {k}", "title": f"Video {k}", "description": "x"*30, "logline": "y"*30}); d = W/i; d.mkdir(parents=True)
        for f, n in (("final.mp4", 55_000_000), ("short.mp4", 60_000_000)):
            with open(d/f, "wb") as h: h.truncate(n)
        if k < 30: brain.write(d/"approval.json", {"fingerprint": "?" if k else ours(meme.fingerprint)(i)})
    times = [(get("/growth-data")[0], time.process_time()-c) for c in (time.process_time() for _ in range(3))]; ok("forty finished films: every look at the page takes under a second, also the first one", min(t for t, c in times) < BUSY and max(c for t, c in times) < 1, times)
    for _ in range(400):
        if not getattr(app, "UNREAD", 0): break
        time.sleep(.2)
    v = row("done-0"), row("done-1"), row("done-39"); ok("the films are read beside the page: the real yes stays, a wrong one does not count, and a waiting film has its print", v[0]["state"] == "approved" and v[1]["state"] == "waiting" and v[2].get("print") == ours(meme.fingerprint)("done-39"), [(x["state"], x.get("print")) for x in v])
    n = []; run_ = subprocess.run; subprocess.run = lambda c, *a, **k: (n.append(c), run_(c, *a, **k))[1]; check = film.check; film.check = lambda m: (n.append("check"), check(m))[1]; [made(f"s{k}", f"Script {k}") for k in range(3)]; get("/growth-data"); first = n[:]; n.clear(); get("/growth-data"); get("/growth-data"); subprocess.run = run_; film.check = check
    ok("a look at the page starts no program and does not check a script again that has not changed", first.count("check") == 3 and n == [], (first[:6], n[:6])); brain.write(Q/"s1.json", {**brain.read(Q/"s1.json", {}), "title": ""}); ok("a script that changed is checked again", row("s1")["problem"] and not row("s2")["problem"], (row("s1")["problem"], row("s2")["problem"])); [((Q/f"s{k}.json").unlink(), shutil.rmtree(W/f"s{k}")) for k in range(3)]
    with open(W/"done-0/final.mp4", "r+b") as h: h.write(b"new")
    row("done-0"); time.sleep(3); ok("one changed byte ends the yes on the page too", row("done-0")["state"] == "waiting", row("done-0"))
    # --- words
    made("weak", "Weak"); brain.write(Q/"weak.json", {**brain.read(Q/"weak.json", {}), "title": ""}); c = whole(); t = growth.team(c, {"open": True}, []); w = [x for x in t["wait"] if x["id"] == "weak"]; ok("a video whose script would be refused does not ask for a yes, it says what it needs", [x["kind"] for x in w] == ["stuck"] and "needs more work" in w[0]["why"], w); (Q/"weak.json").unlink(); shutil.rmtree(W/"weak")
    company_ = (S/"company.py").read_text(); ok("the team is on or off, nobody calls it a company", "The company is" not in company_ and "Your team is off" in company_)
    was = counts.tiktok, counts.due, growth.reads; growth.reads = lambda *a: {"tt": True, "yt": True}; s = growth.state(); s.setdefault(N, {})["auto"] = {k: {"tried": time.time()} for k in ("tt", "yt")}; st = growth.state; growth.state = lambda: s; r = app.read_numbers(N); growth.state = st; counts.tiktok, counts.due, growth.reads = was; ok("Read them now, twice: the same sentence stands there once", r == ["Read a moment ago. Wait two minutes."], r)
    d = [growth.drawn(x, time.time()-60) for x in ("Drawing part 12 of 40.", "Drawing: 12 of 40 pieces.")]; ok("the progress of the drawing is read from the new words and from the old ones", d[0] == d[1] and d[0], d)
    # --- the page in Chrome
    node, root = shutil.which("node"), next((p for p in (os.environ.get("NODE_PATH", ""), "/opt/node22/lib/node_modules", "/usr/local/lib/node_modules", "/opt/homebrew/lib/node_modules") if p and (Path(p)/"playwright").exists()), "")
    if not node or not root: print("LEFT OUT  the page in Chrome: node with Playwright is not here", flush=True)
    else:
        LOOK = sys.argv[sys.argv.index("--look")+1] if "--look" in sys.argv else ""
        def chrome(name, *a, size="1440x900"):
            r = subprocess.run([node, str(HERE/"test_page.js"), root, str(P), app.KEY, size, name, *map(str, a)], capture_output=True, text=True, timeout=280, env={**os.environ, "LOOK": LOOK, "HOME": os.environ.get("REAL_HOME", str(Path("~").expanduser()))})
            try: return json.loads(r.stdout.strip().splitlines()[-1])
            except (IndexError, ValueError): return {"error": (r.stdout+r.stderr)[-600:]}
        yes = lambda: sorted(d.name for d in W.iterdir() if (d/"approval.json").exists())
        clear(); [made(f"f{k}", f"Film number {k}") for k in range(9)]; got = []
        for gap in (80, 200, 350, 700, 1000, "swap", "swap"): r = chrome("double", gap); got.append((gap, len(yes()), r.get("errors", r), r.get("told")))
        ok("two quick presses on Yes give exactly one yes, whatever the time between them", [g[1] for g in got] == [1, 2, 3, 4, 5, 6, 7] and all(g[2] == [] for g in got), got)
        r = chrome("team"); ok("two quick presses on the switch of the team switch it once", r.get("company") == 1, r)
        clear(); made("old", "Old window"); r = chrome("old", W/"old/final.mp4"); ok("the video is made again while its page is open: the yes is refused and says why, then the new one asks whether it was watched", "made again" in r.get("said", "") and yes() == [] and "new version" in r.get("then", ""), r)
        made("old", "Old window"); r = chrome("away", W/"old"); ok("a window that was away for long looks first what is new, before a press does anything", yes() == [] and r.get("posts") == [], r)
        clear(); made("up", "Hubble", long=True); press("approve", "up"); r = chrome("online"); ok("It is online asks once more: the first press and a quick second one mark nothing, the yes marks only this place", r.get("before") == [] and "really online" in r.get("asked", "") and set(json.loads((W/"up/posted.json").read_text())) == {"film"} if (W/"up/posted.json").exists() else False, r)
        clear(); made("b", "Napoleon", long=True); brain.write(W/"b/look.json", [{"at": 2, "say": "The hose is thin."}]); made("up", "Hubble", long=True); press("approve", "up"); r = chrome("both"); F, S_ = [x[0].split()[1] if x else "" for x in (r.get("page") or [[], []])[:2]]; kind = lambda k: ["".join("F" if v.endswith(F) else "S" for v in x) for x in r.get(k, [])]
        ok("the full film and the Short have one switch, it stays when the page is drawn again, and a remark goes back to the film", F and S_ and F != S_ and kind("yes") == ["F", "S", "S", "F"] and kind("page") == ["F", "S", "F"], r)
        ok("a click on TikTok or on YouTube Short shows the Short, a click on the long film shows the film", len(kind("up")) == 4 and kind("up")[1:] == ["S", "F", "S"], r); ok("the switch is not cut off and lies on nothing", r.get("errors") == [] and r.get("wide") == [] and r.get("over") == [], r)
        clear(); made("w", "Waits"); [((W/made(i, i)/"final.mp4").unlink(), (W/i/"needs-you").write_text("The sheep is too small.")) for i in ("s1", "s2")]
        brain.write(W/"w/look.json", [{"at": 2, "say": "The hose is thin."}]); youtube.ends = lambda n: "Sign in to YouTube again before Friday." if n == N else ""; app.HERMES["messages"] = {"on": False, "why": "Messages to your phone are off. Telegram is not set up in Hermes."}
        r = chrome("words"); ok("what waits for a yes and what needs help are counted apart, with the reason and one button", "1 waits for your yes" in r.get("home", "") and "2 need your help" in r.get("home", "") and "The sheep is too small." in r.get("yes", "") and "Try again" in r.get("yes", ""), r)
        ok("the sentence about the YouTube sign-in stands on Home with its button", "Sign in to YouTube again before Friday." in r.get("home", "") and "Sign in again" in r.get("home", ""), r.get("home"))
        ok("the remark of the checker stands above the yes, and its button shows that moment", "Look at 0:02: The hose is thin." in r.get("yes", "") and r.get("at") == 2, r)
        ok("Settings say in one line that the messages to the phone are off", "Messages to your phone are off. Telegram is not set up in Hermes." in r.get("set", ""), r.get("set"))
        ok("the steps for YouTube are right: test users, and no grey button", "test user" in r.get("set", "") and "Publish app" not in r.get("set", "")+(S/"app/app.js").read_text()+(S/"app/growth.js").read_text(), r.get("set"))
        r = chrome("chat"); ok("What is running? is answered at once from the page, and other questions carry the facts", r.get("quick") == [] and "running" in r.get("answer", "") and len(r.get("facts") or "") > 100 and "1 waits for your yes" in r["facts"], r)
        r = chrome("gone"); ok("the Mac goes away: a line says since when, it stays, and it goes when an answer comes", "This is the last state." in r.get("away", "") and "since" in r["away"] and r.get("stays") == 1 and r.get("back") and not r["wide"]+r["over"], r)
        ok("the assistant never answers from an old state as if it were now", "do not know" in r.get("answer", "") and "Nothing is running" not in r.get("answer", ""), r.get("answer", r))
        ok("a phone that is not linked any more reads that, on every page, and goes on when it is linked again", all("not linked any more" in r.get(k, "") for k in ("no", "no2")) and r.get("again") is True, r)
        r = chrome("back"); ok("Back in the browser goes to the page before, and forward again", [r.get(k) for k in ("one", "two", "three")] == ["history", "", "history"] and r.get("url", "").endswith("/growth"), r)
        ok("New account or new key has a way back, and is not still open later", "Paste it here" in r.get("form", "") and all("Read my accounts again" in r.get(k, "") for k in ("kept", "left")), r)
        ok("Sign out asks first and says what it means, and a slow button shows that it works", "do not go up" in r.get("asked", "") and r.get("posts") == [] and "Working..." in r.get("working", "") and r.get("then") == ["tube_forget"], r)
        r = chrome("back", size="390x844"); ok("on a phone the name of an account stands there whole", any("very long" in x[0] for x in r.get("widths", [])) and all(x[1] >= 0 for x in r["widths"]), r.get("widths", r))
        r = chrome("words2", size="390x844"); ok("one place refused it, the other one goes out: the line under the title says both", "TikTok: refused" in r.get("row", "") and "YouTube Short: goes out" in r["row"], r); ok("the phone shows no button that only the Mac can do", "Sign out on your Mac." in r.get("tube", ""), r.get("tube", r))
        r = chrome("late"); ok("a video whose time passed while the Mac was away says what happens next, with the team on and off", "Its time passed. Switch the team on" in r.get("off", "") and "Its time passed. It goes out at the next free time" in r.get("on", "") and "Going out now" not in r.get("off", "")+r.get("on", ""), r)
        r = chrome("phone"); ok("the page of the phone link asks for a new code before the old one ends", r.get("codes", 0) >= 2, r)
        made("long", "The 1.3 mm mistake that blurred Hubble", long=True); getattr(app, "LOOK", {}).clear()
        made("up", "Hubble", long=True); press("approve", "up"); n0 = len(yes()); r = chrome("first", 200); ok("the old pages: It is online asks once more, two quick presses on Yes are one yes, and the upright file is the one to watch", r.get("before") == [] and "really online" in r.get("asked", "") and r.get("posts") == 1 and len(yes()) == n0+1 and "short" in (r.get("up") or ""), r)
        for k in yes(): (W/k/"approval.json").unlink(); shutil.rmtree(meme.READY/k, ignore_errors=True)
        r = chrome("sweepold"); ok("every button of the old pages: no error, nothing cut off, nothing on top of something else", r.get("errors") == [] and r.get("wide") == [] and r.get("over") == [] and r.get("pressed", 0) > 60, r); print("      buttons pressed:", r.get("pressed"), flush=True)
        for size in ("1440x900", "390x844"):
            r = chrome("sweep", size=size); ok(f"every button of every page at {size}: no error, nothing cut off, nothing on top of something else", r.get("errors") == [] and r.get("wide") == [] and r.get("over") == [] and r.get("pressed", 0) > 60, r); print("      buttons pressed:", r.get("pressed"), flush=True)
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
