#!/usr/bin/env python3
"""Tests the Growth page's logic in a temporary copy: schedule, lists, buttons, kits."""
import datetime, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="growtest_")); S = T/"studio/memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "__pycache__", ".film", ".hear", ".app-venv", "hubble-whole*"))
sys.path.insert(0, str(S)); os.chdir(S); os.environ.pop("MEME_CHANNEL", None)
import channels, film, growth, meme
res = []
def ok(name, cond, info=""): res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[-600:]}"))
def fails(f, *a, **k):
    try: f(*a, **k)
    except ValueError: return True
real = datetime.datetime
def on(d): growth.now = lambda: real.fromisoformat(d+"T10:00:00")
V = lambda i, state, at=None: {"id": i, "state": state, "title": i, "caption": i, "plan": {"at": at+"T17:00:00-06:00"} if at else {}}
C = lambda n, *v: {"id": n, "videos": list(v), "views": [], "numbers": [], "paused": False}
get = lambda chans, i: next(c for c in growth.data(chans)["channels"] if c["id"] == i)
try:
    import brands
    ks = brands.built(); on("2026-12-23")
    ok("three channels run, three wait for later", [k["id"] for k in growth.kits()] == ["space", "history", "springs"] and [k["id"] for k in growth.data([])["later"]] == ["rope", "fathoms", "mistake"])
    ok("two film channels never share a day", not set.intersection(*({d for d, _, f, _ in growth.slots(k, {}, [], growth.day("2027-03-24")) if f == "film"} for k in growth.kits() if k["format"] == "film")))
    first = lambda i, h, *v: (on("2026-12-24"), setattr(growth, "now", lambda: real.fromisoformat("2026-12-24T"+h)), {i_: x[:16] for i_, x in growth.due(i, list(v)).items()})[2]
    HB, SC = V("hubble", "waiting"), {**V("scotland", "waiting"), "quick": True}
    ok("both channels start tonight: the space film and the first history video", first("space", "09:00:00", HB) == {"hubble": "2026-12-24T17:00"} and first("history", "09:00:00", SC) == {"scotland": "2026-12-24T20:00"})
    ok("a late yes tonight still goes out tonight, not days later", first("space", "21:40:30", HB) == {"hubble": "2026-12-24T21:55"} and first("history", "20:05:00", SC) == {"scotland": "2026-12-24T20:20"} and first("space", "23:50:00", HB) == {})
    on("2026-12-24"); c = get([C("space", HB)], "space"); ok("on the first day everything is due today, nothing is called late", {x["by"] for x in c["todo"] if x["kind"] == "setup"} == {"2026-12-24"} and not any(m["late"] for m in c["moments"]) and c["phase"]["days"] == 0, (c["todo"][:3], c["phase"]))
    q = [x["text"] for x in c["todo"] if x["kind"] == "video"]; ok("many free dates are one line, not ten", len(q) == 2 and any(x.startswith("Choose ") and x.endswith(" ideas") for x in q), q)
    on("2026-12-23"); growth.do("start", {"kit": "space", "date": "2027-01-08"}); growth.do("start", {"kit": "history", "date": "2027-01-12"})      # the tests below count from their own dates
    ok("six kits, each with its own name, sign, voice and colours", len(ks) == 6 and all(len({json.dumps(k[q]) for k in ks}) == 6 for q in ("id", "name", "handle", "sign", "voice", "colors", "key")))
    ok("texts fit YouTube and TikTok", all(len(k["bio"]) <= 80 and len(k["about"]) <= 1000 and len(k["handle"]) <= 24 and len(k["ideas"]) == 10 for k in ks))
    ok("what the channel text promises is what the plan does", all(("Two new films a week" in k["about"]) == (k["every"] == 4) and ("every two weeks" in k["about"]) <= (k["every"] == 14) for k in ks))
    ok("every sign has pictures and sounds", all(k["sign"] == "ring" or k["sign"] in film.OPEN and (k["sign"] == "goose" or f"  {k['sign']}: {{ hit:" in (film.KIT/"kit.js").read_text()) for k in ks))
    on("2026-12-23"); c = get([C("space", V("hubble", "waiting"))], "space"); f = [m for m in c["moments"] if m["kind"] == "film"]
    ok("the finished film gets the first date, the team waits for the yes", f[0]["date"] == "2027-01-08" and f[0]["video"] == "hubble" and f[0]["next"] == "Watch it and say yes", f[:2])
    week = lambda ms, a: [(m["date"][5:], m["kind"], m["time"]) for m in ms if a <= m["date"] <= str(growth.day(a)+datetime.timedelta(days=6))]; w = week(c["moments"], "2027-01-08"); ok("space: two long films a week and a one minute video every day", len(w) == 9 and [x for x in w if x[1] == "film"] == [("01-08", "film", "17:00"), ("01-11", "film", "17:00")] and [x[0] for x in w if x[1] == "short"] == [f"01-{n:02d}" for n in range(8, 15)] and [x[2] for x in w if x[1] == "short"] == ["20:00"]+["12:00"]*6, w)
    h = week(get([], "history")["moments"], "2027-01-12"); ok("history: the same, on other days than space", len(h) == 9 and [x[0] for x in h if x[1] == "film"] == ["01-14", "01-17"] and h[0] == ("01-12", "short", "20:00"), h)
    ok("the two channels never bring a film on the same day", not {m["date"] for m in c["moments"] if m["kind"] == "film"} & {m["date"] for m in get([], "history")["moments"] if m["kind"] == "film"})
    K2 = {**growth.kit("space"), "start": "2027-01-08", "mini": 12}; q = growth.slots(K2, {}, [{**V(f"m{n}", "waiting"), "quick": True} for n in range(4)], growth.day("2027-01-10")); ok("twice a day: noon and evening, but only one beside a film, which brings its own Short", [(str(d)[5:], x and x["id"], h_) for d, x, f_, h_ in q if f_ == "short"] == [("01-08", "m0", "20:00"), ("01-09", "m1", "12:00"), ("01-09", "m2", "20:00"), ("01-10", "m3", "12:00"), ("01-10", None, "20:00")], q)
    K3 = {**growth.kit("space"), "start": "2027-01-08", "mini": 2}; ok("every two days still means the days between the films", [str(d)[5:] for d, _, f_, _ in growth.slots(K3, {}, [], growth.day("2027-01-15")) if f_ == "short"] == ["01-10", "01-13"])
    m = {x["video"]: x for x in get([C("space", {**V("m", "waiting"), "quick": True}, V("f", "new"))], "space")["moments"] if x["video"]}; ok("a one minute video never takes the date of a film, and each has its own time to be made", m["f"]["kind"] == "film" and m["m"]["kind"] == "short" and [q["by"] for q in m["m"]["steps"]] == ["2027-01-08"]*4 and [q["by"] for q in m["f"]["steps"]] == ["2027-01-08"]*4, m)
    on("2027-01-02"); w = growth.missing("space", [], 10); ok("the team starts a film before the one minute videos around it", w[0] == "film" and w.index("short") < 3 and w.count("film") == 2 and w.count("short") == 5, w); on("2026-12-23")
    ok("an idea that is already a film is not offered again", "Why was Hubble blurry?" not in get([C("space", {**V("hubble", "waiting"), "title": "Why Was Hubble Blurry? The 1.3 mm Mistake"})], "space")["ideas"])
    w = growth.due("space", [V("f", "waiting"), {**V("m", "waiting"), "quick": True}, {**V("n", "waiting"), "quick": True}, V("p", "approved", "2027-01-15"), V("q", "posted")]); ok("a yes puts each video on its own planned day and hour", {i: x[:16] for i, x in w.items()} == {"f": "2027-01-11T17:00", "m": "2027-01-08T20:00", "n": "2027-01-09T12:00"}, w)
    ok("a channel without a plan has no planned day", growth.due("cats", [V("a", "waiting")]) == {})
    growth.do("begin", {"kit": "fathoms"}); growth.do("begin", {"kit": "rope"}); ok("a channel from later comes into the plan", [k["id"] for k in growth.kits()] == ["space", "history", "springs", "rope", "fathoms"])
    ok("a channel that starts in March does not ask for anything in December", get([], "fathoms")["todo"] == [])
    c = get([C("space", V("a", "posted", "2027-01-08"), V("b", "waiting"))], "space"); ok("an upload time wins over the plan", [m["video"] for m in c["moments"] if m["kind"] == "film"][:3] == ["a", "b", None], c["moments"][:5])
    on("2027-01-16"); c = get([C("space", V("a", "posted", "2027-01-08"))], "space"); ok("with two films a week only the comments after a week are the owner's, the app reads the numbers", any(x["id"] == "a-d7" for x in c["todo"]) and not any(x["id"] in ("a-d2", "a-d28") for x in c["todo"]), c["todo"])
    c = get([C("space", {**V("m", "posted", "2027-01-10"), "quick": True})], "space"); on("2027-01-20"); ok("many small videos do not bring three questions each", not any(x["id"].startswith("m-") for x in get([C("space", {**V("m", "posted", "2027-01-10"), "quick": True})], "space")["todo"])); on("2027-01-11")
    growth.do("tick", {"kit": "space", "id": "a-d7"}); ok("a tick takes it away, and it stays away", not any(x["id"] == "a-d7" for x in get([C("space", V("a", "posted", "2027-01-08"))], "space")["todo"]))
    ok("it never asks the owner to type numbers", not any(x["kind"] == "count" or "Write in" in x["text"] for d in ("2027-01-11", "2027-03-01") for x in (on(d), get([C("space")], "space"))[1]["todo"]) and fails(growth.do, "count", {"kit": "space", "yt_subs": "5"})); on("2027-01-11")
    ok("wrong input is refused", fails(growth.do, "tick", {"kit": "space", "id": "../x"}) and fails(growth.do, "start", {"kit": "space", "date": "soon"}) and fails(growth.do, "open", {"kit": "zz"}))
    on("2027-03-20"); c = get([C("space")], "space"); ok("empty dates that went by do not nag", all(m["date"] >= "2027-03-20" for m in c["moments"]) and c["phase"]["now"] == "repeat", c["moments"][:2])
    growth.do("start", {"kit": "rope", "date": "2027-04-02"}); ok("a new first date moves the plan", get([], "rope")["moments"][0]["date"] == "2027-04-02")
    growth.do("open", {"kit": "springs"}); i = channels.info("springs"); ok("a kit opens as a channel, once and again", i["kind"] == "film" and i["format"] == "short" and i["name"] == "Springs and Screws" and growth.do("open", {"kit": "springs"}) == {}, i)
    growth.do("open", {"kit": "history"}); H = meme.channel_dir("history")/"queue/scotland.json"; m = json.loads(H.read_text()) if H.exists() else {}
    ok("the history channel opens with its first video", m.get("quick") is True and len(m["sources"]) >= 5, m.get("title"))
    ok("a channel can be put aside and taken back, but not one with videos", growth.do("aside", {"kit": "rope"}) == {} and "rope" not in [k["id"] for k in growth.kits()] and fails(growth.do, "aside", {"kit": "history"}) and growth.do("begin", {"kit": "rope"}) == {})
    on("2027-04-10"); st = growth.state(); st["space"]["counts"] = [{"date": f"2027-03-{d:02d}", "yt_subs": n} for d, n in ((6, 100), (13, 200), (20, 300), (27, 400))]; growth.brain.write(growth.FILE, st)
    c = get([C("space")], "space"); ok("the speed and the day of the goal come from the entries", c["pace"]["yt_subs"] == {"last": 100, "since": "2027-03-20", "week": 100.0} and c["reach"]["yt_subs"] == "2027-05-22" and c["reach"]["tt_fans"] is None, (c["pace"], c["reach"]))
    P = lambda i, w: ({**V(i, "posted", "2027-01-08")}, {"meme": i, "site": "youtube", "views": 100, "watched": w})
    vs = [P("a", 40.0), P("b", 42.0), P("lock", 70.0), P("d", 20.0)]; ch = {**C("space", *[v for v, _ in vs]), "numbers": [n for _, n in vs]}; c = get([ch], "space"); t = " ".join(x["text"] for x in c["advice"])
    ok("it names the strong and the weak video with their numbers", 'more like "lock"' in t and "70%" in t and 'left "d" early' in t and [x["word"] for x in c["videos"]] == ["strong", "usual", "usual", "weak"], t)
    ch["numbers"] = ch["numbers"][:2]; t = " ".join(x["text"] for x in get([ch], "space")["advice"]); ok("two videos are too few to judge, and it says so", "2 of 3 videos" in t and "more like" not in t, t)
    c = get([{**C("space"), "ideas": [{"id": "x1", "caption": "low", "judge": {"average": 7.0}}, {"id": "x2", "caption": "high", "judge": {"average": 8.5}}]}], "space"); ok("checked ideas come first, the best on top", [o["text"] for o in c["offers"][:2]] == ["high", "low"] and c["offers"][2]["from"] == "kit" and len(c["offers"]) == 4, c["offers"])
    vs = [({**V(i, "new"), "posted": {"film": "2027-01-08", "tiktok": "2027-01-08"}}) for i in "abc"]; ch = {**C("space", *vs), "numbers": [{"meme": i, "site": s, "views": 9, "watched": w} for i, w in zip("abc", (30, 40, 50)) for s in ("film",)]+[{"meme": "a", "site": "tiktok", "views": 9, "watched": 95}]}; c = get([ch], "space")
    ok("a long film is never compared with a Short", next(x for x in c["videos"] if x["site"] == "film" and x["video"] == "a")["usual"]["watched"] == 40 and not any(x.get("word") for x in c["videos"] if x["site"] == "tiktok") and [(x["video"], x["site"]) for x in c["unmeasured"]] == [("b", "tiktok"), ("c", "tiktok")], c["unmeasured"])
    on("2027-04-10"); at = growth.now().timestamp(); ch = {**C("space", V("a", "waiting"), {**V("b", "new")}, {**V("c", "new"), "stuck": True}, V("d", "new")), "name": "A", "ideas": []}
    t = growth.team([ch], {"open": True, "beat": at, "now": {"who": "Maker", "what": "Drawing: 10 of 40 pieces.", "channel": "space", "video": "b", "since": at, "began": at-600}, "diary": [{"at": 1, "who": "Writer", "what": "x", "channel": "space", "video": "a"}, {"at": 2, "who": "Writer", "what": "y", "channel": "gone"}]}, [])
    ok("the live view knows step, percent and time left", t["run"][0]["step"] == 5 and t["run"][0]["percent"] == 25 and t["run"][0]["left"] == 30 and not t["late"], t["run"])
    T9 = lambda q, h, ch_="space": {"quick": q, "done": True, "3": h*3600.0, "last": 1}
    L = growth.load([C("space"), {**C("history"), "paused": True}], {"space/x": T9(False, 3)}); ok("the plan of a week counts only running channels, and gives no hours before both kinds were made", L == {"films": 2, "minis": 7}, L)
    L = growth.load([C("space"), C("history")], {"space/x": T9(False, 3), "history/y": T9(True, 1), "history/z": T9(True, 1), "space/half": {"quick": True, "3": 9e9}}); ok("then it says how many hours a week the plan takes", L == {"films": 4, "minis": 14, "hours": 26}, L)
    two = [{"who": "Maker", "what": "Drawing: 10 of 40 pieces.", "channel": "space", "video": "b", "since": at, "began": at-600}, {"who": "Maker", "what": "Waits for its turn to draw. The Mac draws another video.", "channel": "history", "video": "h", "since": at, "began": at}]
    t2 = growth.team([ch, {**C("history", V("h", "new")), "name": "H"}], {"open": True, "beat": at, "now": two[0], "all": two}, []); ok("both workers are on the page, and the waiting one has no made-up progress", [x["channel"] for x in t2["run"]] == ["space", "history"] and "all" in t2["run"][0] and "all" not in t2["run"][1] and not t2["line"][0]["id"] == "h", t2["run"])
    ok("each video is in one place only", [x["id"] for x in t["wait"]] == ["a", "c"] and [x["id"] for x in t["line"]] == ["d"] and len(t["diary"]) == 1, t)
    ok("every message of the makers finds its step", [growth.step(x) for x in ("Looking for true stories with good sources.", "collecting the facts with their sources.", "writing the script.", "comparing every sentence with the sources.", "drawing plan of chapter 2 of 6.", "looking at test pictures of every shot.", "Recording the voice: 90 pieces.", "Drawing 9000 pictures.", "Making the music and the sounds.", "Checking the finished film.", "The film is ready. It waits for you.")] == [0, 1, 2, 2, 3, 3, 4, 5, 6, 7, 8])
    parts = [growth.inside({"what": w}) for w in ("writing the script.", "comparing every sentence with the sources.", "repairing 5 sentences, repair 1 of at most 5.", "comparing every sentence with the sources, check 2 of at most 6.", "comparing every sentence with the sources, check 6 of at most 6.")]; ok("the bar moves while the script is checked, and never reaches the end too early", parts[0] == 0 and all(0 < p < 1 for p in parts[1:]) and parts[1] < parts[2] < parts[3] < parts[4] and growth.inside({"what": "drawing plan of chapter 3 of 7."}) < growth.inside({"what": "looking at test pictures of every shot."}) < growth.inside({"what": "looking at test pictures of 2 repaired shots."}) < 1, parts)
    linked = {**C("space"), "upload": {"ready": True, "to": {"youtube": "A"}}}; c = get([linked], "space"); ok("what the connected account proves does not have to be ticked", not {"yt", "connect"} & {x["id"] for x in c["todo"]} and {"yt", "connect"} <= set(c["done"]) and "tt" not in c["done"] and "yt" not in growth.state().get("space", {}).get("done", {}), c["done"])
    t3 = growth.team([C("space", {**V("a", "new"), "stuck": True, "stuck_why": "2 pictures are still not clear enough."})|{"name": "A"}], {"open": True, "beat": at}, []); ok("the owner reads why the team could not make a video", t3["wait"][0]["why"].startswith("2 pictures"), t3["wait"])
    import company, meme; company.HOME.mkdir(parents=True, exist_ok=True)
    company.doing("Maker", "Drawing: 1 of 9 pieces.", "a"); b = company.state()["now"]["began"]; company.doing("Maker", "Drawing: 2 of 9 pieces.", "a"); company.doing("Maker", "Checking the finished film.", "a"); n = growth.brain.read(company.DIARY, [])
    ok("the diary keeps a counter in one line", [x["what"] for x in n] == ["Drawing: 2 of 9 pieces.", "Checking the finished film."] and company.state()["now"]["began"] >= b, n)
    company.doing("Writer", "Fact checker: comparing every sentence with the sources."); n = company.state()["now"]; ok("a worker who names itself does not stop the team", (n["who"], n["what"]) == ("Fact checker", "comparing every sentence with the sources."), n)
    import machine
    x = {"step": 5, "percent": 50, "left": 30, "channel": "space", "video": "b", "said": at-60}; T_ = {"space/b": {"1": 600, "2": 600, "5": 1740, "at": 5}, "rope/z": {"done": True, "at": 7, **{str(q): 600 for q in range(1, 8)}}, "springs/y": {"done": True, "at": 7, "6": 9}}
    f = {"space": "film", "rope": "film", "springs": "short"}; w = growth.whole(x, T_, f); ok("the bar of the whole video learns from finished videos of the same kind", w == {"worked": 3000, "all": 50, "togo": 3000, "basis": 1}, w)
    w = growth.whole(x, {"space/b": T_["space/b"]}, f); ok("before the first finished video it counts steps and gives no time", w["basis"] == "steps" and "togo" not in w and w["all"] == 64, w)
    t = growth.brain.read(company.TIMES, {}); ok("the time of each step is written down", "5" in t.get("cats/a", {}), t)
    ok("the numbers of a Mac are read right", machine.mac_cpu("CPU usage: 5.0% user, 5.0% sys, 90.0% idle\nCPU usage: 60.1% user, 12.4% sys, 27.5% idle") == 72 and machine.mac_gpu('"PerformanceStatistics" = {"Device Utilization %"=87,"Tiler Utilization %"=12}') == 87 and machine.mac_gpu("") is None
       and machine.mac_memory("Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:   100.\nPages wired down:   300.\nPages purgeable:   50.\nAnonymous pages:   1000.\nPages occupied by compressor:   200.\n", 1e9) == 1450*16384 and machine.mac_power("Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t81%; charging") == {"plugged": True, "percent": 81})
    ps = machine.table("1 0 0 10 init\n50 1 5 100 python3 company.py one\n60 50 200 1000 /Applications/Google Chrome --headless=new\n61 60 100 500 Chrome Helper --type=gpu\n70 1 90 900 /Applications/Google Chrome\n80 50 40 300 /opt/homebrew/bin/ffmpeg -v error")
    u = {x["name"]: x for x in machine.tools(ps, {50}, 10)}; ok("only the team's own tools count, helpers included, not the owner's Chrome", u["Chrome"]["cpu"] == 30 and u["Chrome"]["count"] == 2 and u["ffmpeg"]["cpu"] == 4 and not u["Claude"]["on"], u)
    m = machine.look([os.getpid()]); ok("a real look at this computer gives real numbers", 0 <= m["cpu"] <= 100 and 0 < m["memory"]["used"] < m["memory"]["total"], m)
    (S/"drive.py").write_text("""
import json, sys, datetime
import brain, company, growth, meme, auto, story, helper, channels
growth.now = lambda: datetime.datetime(2026, 12, 23, 10); story.locked = lambda wait=False: type("L", (), {"close": lambda s: None})(); company.lessons = lambda: None; brain.fresh_research = lambda: True
told, wishes, made = [], [], []; helper.tell = lambda t, *a: told.append(t)
n = [0]
def think(wish="", say=print, **k):
    wishes.append(wish); out = []
    for a in (6.0, 8.4, 7.6): n[0] += 1; out.append({"kind": "film", "caption": f"Idea {n[0]}", "title": f"Idea {n[0]}", "logline": "l", "action": "a", "judge": {"average": a, "marks": {"x": int(a)}}})
    brain.write(meme.WORK/"ideas.json", brain.read(meme.WORK/"ideas.json", [])+[x for x in out if brain.good(x["judge"])] )
def finish(i, say):
    made.append(i); 
    if sys.argv[1] == "weak": (meme.WORK/i).mkdir(parents=True, exist_ok=True); (meme.WORK/i/"needs-you").touch(); return False
    (meme.WORK/i).mkdir(parents=True, exist_ok=True); (meme.WORK/i/"final.mp4").write_bytes(b"x"); return True
brain.think, story.finish, story.fresh, meme.problems = think, finish, (lambda i, m: True), lambda i: []
if sys.argv[1] == "owner": brain.write(company.SET, {"choose": "owner"})
for _ in range(6): (meme.WORK/"rest.json").unlink(missing_ok=True); company.one()
print("OUT "+json.dumps({"made": made, "queue": meme.ids(), "approved": [i for i in meme.ids() if meme.approved(i)], "ideas": [x["caption"] for x in brain.read(meme.WORK/"ideas.json", [])], "wishes": len(wishes), "wish": wishes[:1], "liked": brain.learned()["liked"], "told": told, "places": meme.places(meme.ids()[0]) if meme.ids() else [], "quick": [i for i in made if meme.load(i).get("quick")], "small": [meme.places(i) for i in made if meme.load(i).get("quick")][:1], "left": growth.missing(meme.CHANNEL, [{"id": i, "state": "waiting", "quick": bool(meme.load(i).get("quick"))} for i in meme.ids()])}))
""")
    def drive(how, ch="space"):
        shutil.rmtree(meme.HERE.parent/"channels"/ch, ignore_errors=True); company.SET.unlink(missing_ok=True); growth.FILE.unlink(missing_ok=True); growth.do("open", {"kit": ch})
        r = subprocess.run([sys.executable, "drive.py", how], cwd=S, env={**os.environ, "MEME_CHANNEL": ch}, capture_output=True, text=True)
        return json.loads(r.stdout.split("OUT ")[-1]) if "OUT " in r.stdout else {"error": r.stdout[-300:]+r.stderr[-500:]}
    a = drive("team"); ok("the team fills the plan by itself: films first, the best idea first, and one minute videos", len(a.get("made", [])) == 10 and a["made"][0] == "idea-2" and "idea-2" not in a["quick"] and 1 <= len(a["made"])-len(a["quick"]) <= 4, a)
    ok("then a week is in store, and it rests although dates are still free", len(a.get("left") or []) > 5, a.get("left")); ok("a one minute video has no long film to upload", a.get("small") == [["youtube", "tiktok"]], a.get("small"))
    ok("it approves nothing, and does not call its own choice the owner's taste", a.get("approved") == [] and a["liked"] == [] and any("Yes or no?" in x for x in a["told"]), a)
    ok("it looks only for as many ideas as it needs", a.get("wishes") <= 6 and "How" in a["wish"][0]+"How" and "questions" in a["wish"][0], a)
    b = drive("team", "springs"); ok("a channel of one minute videos fills its dates, and only as a Short", len(b.get("made", [])) == 4 and b["left"] == [] and b["quick"] == [] and b["places"] == ["youtube", "tiktok"], b)
    c = drive("weak"); ok("two weak videos go on by themselves twice, then it waits for the owner instead of trying for ever", len(set(c.get("made", []))) == 2 and len(c["made"]) == 6, c)
    c = drive("owner"); ok("the owner can take the choice back", c.get("made") == [] and len(c["ideas"]) >= 3, c); company.SET.unlink()
    # add and edit
    import brands; real_draw, drawn = brands.draw, []; brands.draw = drawn.append
    K = lambda i: next(k for k in brands.kits() if k["id"] == i); E = lambda i, **q: growth.do("edit", {"kit": i, "fields": q})
    if "springs" not in channels.names(): growth.do("open", {"kit": "springs"})
    E("springs", bio="A new bio for this channel.", every="14", tags="#One, two , two"); k = K("springs"); ok("an edit is kept, and only the change is stored", (k["bio"], k["every"], k["tags"]) == ("A new bio for this channel.", 14, ["one", "two"]) and set(brands.read(brands.OWN, {})["springs"]) == {"bio", "every", "tags"} and not drawn, k)
    ok("the makers see the change", channels.info("springs")["tags"] == ["one", "two"])
    E("springs", name="Cogs and Screws"); ok("a new name draws new pictures and reaches the opening", drawn == ["springs"] and channels.info("springs")["name"] == "Cogs and Screws" and K("springs")["name"] == "Cogs and Screws")
    ok("impossible texts are refused, and nothing is saved", all(fails(E, "springs", **{f: v}) for f, v in (("name", "x"), ("bio", "b"*81), ("handle", "no spaces"), ("time", "25:00"), ("every", "5"), ("mini", "9"), ("voice", "me"), ("sign", "../x"), ("look", "It looks like a YouTube video on a phone."), ("ideas", " \n "), ("name", "Rope and Stone"))) and K("springs")["name"] == "Cogs and Screws")
    E("springs", colors={"base": "#ffffff", "right": "#111111", "wrong": "#ff0000", "gold": "#884400"}); c = K("springs")["colors"]; ok("bad colours are made readable", brands.contrast(c["back"][0], "#f4efe6") >= 7 and all(brands.contrast(c[q], c["back"][0]) >= 4.4 for q in ("right", "wrong", "gold")), c)
    ok("an own channel cannot be thrown away once it has videos, a built-in one never", fails(growth.do, "remove", {"kit": "springs"}))
    def said(f, *a, **k):
        try: f(*a, **k); return ""
        except ValueError as e: return str(e)
    ok("the own voice can only be chosen when it is installed", "Install the own voice" in said(E, "springs", voice="own")); import film; film.own_ready = lambda: True
    E("springs", voice="own", sound="A cheerful old sailor with a soft voice"); ok("then it is kept with its description", (K("springs")["voice"], K("springs")["sound"][:10]) == ("own", "A cheerful"))
    growth.do("reset", {"kit": "springs"}); ok("back to the original", K("springs")["name"] == "Springs and Screws" and channels.info("springs")["name"] == "Springs and Screws")
    good = {"name": "Storm Glass", "handle": "stormglass", "line": "True stories of great storms", "bio": "Storms, and what people learned.", "about": "What does a storm teach?\n\nEvery video shows one storm.\n\nSources are under every video.", "tags": ["weather", "history", "storm"], "words": ["storm"], "sound": "A woman of sixty, Scottish, dry and calm, medium pace.", "look": "Dark slate background and white cloud drawings.", "idea": "One storm, one decision, one lesson with sources.", "sign": "ring", "voice": "bf_emma", "colors": {"base": "#26364a", "right": "#a5d8ff", "wrong": "#ff8f70", "gold": "#e8c98a"}, "ideas": ["Why did the sky turn green?"]*2+["How is a storm named?"], "plan": ["One storm in each video."]}
    asked, answers = [], [{**good, "name": "Rope and Stone"}, {**good, "bio": ""}, good]; growth.brain.ask = lambda p, *a: asked.append(p) or answers[len(asked)-1]
    i = brands.plan("storms", "short", lambda t: None); k = K(i); ok("a new channel from one sentence: a bad plan is refused with the reason, a good one becomes a kit", i == "stormglass" and len(asked) == 3 and "already used" in asked[1] and "missing: bio" in asked[2] and k["format"] == "short" and k["every"] == 2 and "mini" not in k and len(k["ideas"]) == 2, asked[-1][-300:])
    c = get([], "stormglass"); ok("the new channel is in the dashboard with its schedule", c["mine"] and not c["made"] and c["moments"] and c["name"] == "Storm Glass")
    brands.draw = real_draw; brands.draw(i); from subprocess import run as sh
    size = lambda f: sh(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip()
    ok("its pictures have the right size", size(brands.art(i, "profile")) == "800,800" and size(brands.art(i, "banner")) == "2560,1440" and brands.art(i, "banner").stat().st_size < 6e6)
    if os.environ.get("KEEP_PICTURE"): shutil.copy(brands.art(i, "banner"), os.environ["KEEP_PICTURE"])
    meme_channel = meme.CHANNEL; meme.CHANNEL = i; pl = film.paint([{}]); meme.CHANNEL = "space"; ok("an own colour reaches the film, and the first channel stays as it was", pl[0].get("colors") == k["colors"] and film.paint([{}]) == [{}]); meme.CHANNEL = meme_channel
    growth.do("remove", {"kit": i}); ok("a channel that was only planned can be removed", all(x["id"] != i for x in brands.kits()))
    # the owner deletes a channel, and takes it back
    import app; app.LINE = T/"line.json"; ks = lambda: [k["id"] for k in growth.kits()]; press = lambda n, w="delete_channel", **q: (app.use(n), app.do(w, n, q))[1]
    def why(n):
        try: press(n, sure=True); return ""
        except ValueError as e: return str(e)
    hq = meme.channel_dir("history"); (hq/"work/ideas.json").parent.mkdir(exist_ok=True); (hq/"work/ideas.json").write_text('[{"caption": "keep me"}]'); growth.do("tick", {"kit": "history", "id": "yt"}); n0 = len(list((hq/"queue").glob("*.json"))); done0 = growth.state()["history"]["done"]
    ok("a remark that names the voice or a chapter does not move the bar", [growth.step(w) for w in ("Fact checker: 'He joined the voice in chapter 1' is not right: it was later.", "Animator: shot 3 can not be drawn. Its voice line is empty.", "Checker: the picture of chapter 1 is too dark.")] == [3]*3 and growth.step("Fact checker: comparing every sentence with the sources.") == growth.step("comparing every sentence with the sources."))
    ok("loading the photos belongs to the drawing plan, so the bar never goes back", [growth.step(w) for w in ("drawing plan of chapter 9 of 9.", "Loaded picture map-1804.", "The picture site wants a pause. I ask again in 15 seconds.", "looking at test pictures of every shot.", "Comparing the words in the pictures with the sources.")] == [3]*5 and growth.inside({"what": "drawing plan of chapter 9 of 9."}) <= growth.inside({"what": "Loaded picture x."}) <= growth.inside({"what": "looking at test pictures of every shot."}))
    ok("the question before a channel is deleted is closed until the button is pressed", "\n[hidden] { display: none !important; }" in (S/"app/growth.css").read_text() and 'className: "stack", hidden: true }, el("p", {}, `This takes' in (S/"app/growth.js").read_text())
    ok("one press alone deletes nothing", fails(press, "history") and hq.exists() and "history" in ks())
    (hq/"work/scotland").mkdir(exist_ok=True); growth.brain.write(hq/"work/scotland/publish.json", {"at": "2027-05-01T17:00:00-05:00", "sites": {"tiktok": {"state": "planned", "post": "P"}}}); ok("a channel with a video that still goes out is not deleted", "Stop the upload" in why("history") and hq.exists() and not (hq/"work/paused").exists()); (hq/"work/scotland/publish.json").unlink()
    real_ = app.company.state; app.company.state = lambda: {**real_(), "all": [{"channel": "history", "video": "scotland"}]}; ok("nor one that the team works on right now", "right now" in why("history") and hq.exists() and "history" in ks()); app.company.state = real_
    app.WAIT["make"].append({"id": "w1", "channel": "history", "label": "x", "about": "scotland", "cmd": ["story.py", "finish", "scotland"], "state": "waiting", "lane": "make", "tell": False, "again": 0}); r = press("history", sure=True); g = channels.deleted("history")
    ok("deleted: gone from the plan, the list, the team and the line, and every file is kept", "history" not in ks() and "history" not in channels.names() and "history" not in channels.active() and not hq.exists() and not app.WAIT["make"] and len(g) == 1 and len(list((g[0]/"queue").glob("*.json"))) == n0 and "history" not in growth.state(), (ks(), g, r))
    l_ = next(x for x in growth.data([])["later"] if x["id"] == "history"); ok("the page offers to bring it back, with its videos", l_["deleted"] == n0, l_)
    growth.do("begin", {"kit": "history"}); ok("brought back: videos, ideas and ticks are there again", "history" in ks() and "history" in channels.names() and "keep me" in (hq/"work/ideas.json").read_text() and len(list((hq/"queue").glob("*.json"))) == n0 and growth.state()["history"]["done"] == done0 and channels.deleted("history") == [], growth.state().get("history"))
    ok("the first channel with the cats is only paused, never deleted", "only be paused" in why("cats")); app.use("cats")
    d = growth.pack(T/"kit"); ok("the kit folder is complete", all({"profile_picture.png", "youtube_banner.jpg", "channel_texts_and_plan.txt"} == {f.name for f in x.iterdir()} for x in d.iterdir()) and len(list(d.iterdir())) == len(growth.kits()))
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)} of {len(res)} passed"); sys.exit(not all(res))
