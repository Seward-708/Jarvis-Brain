#!/usr/bin/env python3
"""Tests the uploader and the company with a stand-in Buffer. Nothing leaves this computer."""
import base64, datetime, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="companytest_")); S = T/"studio/memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
shutil.copy(S/"fixtures/job-interview.json", S/"queue/job-interview.json")      # a fixed story; the owner may change the real one
B = {"posts": {}, "files": 0, "mode": "ok", "calls": [], "meta": ""}


class Buffer(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"]))
        B["asked"] = B.get("asked", 0)+1
        if B["mode"] == "full": return self.out(429, {})
        if self.headers["Authorization"] != "Bearer "+"k"*30: return self.out(401, {})
        if self.path == "/uploads":
            B["files"] += 1; B["meta"] = self.headers["Upload-Metadata"]; B["bytes"] = len(b); B["head"] = (self.headers["Tus-Resumable"], self.headers["Upload-Length"])
            return self.out(201, {"id": f"asset{B['files']}", "status": "processing" if B["mode"] == "slow file" else "ready"})
        q = json.loads(b); v = q["variables"].get("i"); Q = q["query"]
        if "account {" in Q: d = {"account": {"organizations": [{"id": "org1"}]}}
        elif "channels(" in Q: d = {"channels": [{"id": "yt", "name": "cats", "displayName": "Cat, many jobs", "service": "youtube", "isDisconnected": False}, {"id": "tt", "name": "catjobs", "displayName": None, "service": "tiktok", "isDisconnected": False}, {"id": "x", "name": "x", "displayName": "x", "service": "twitter", "isDisconnected": False}]}
        elif "createPost" in Q:
            B["calls"].append(v)
            if B["mode"] == "limit" and v["channelId"] == "yt": d = {"createPost": {"__typename": "LimitReachedError", "message": "One a day"}}
            elif B["mode"] == "down": return self.out(502, {})
            else:
                k = f"p{len(B['calls'])}"; B["posts"][k] = {"id": k, "text": v["text"], "due": v["dueAt"], "ch": v["channelId"], "status": "scheduled", "externalLink": None, "error": None, "metrics": []}
                if B["mode"] == "lost": return self.out(504, {})       # it arrived, but the answer got lost
                d = {"createPost": {"__typename": "PostActionSuccess", "post": {"id": k, "status": "scheduled"}}}
        elif "deletePost" in Q: d = {"deletePost": {"__typename": "DeletePostSuccess"} if B["posts"].pop(v["id"], None) else {"__typename": "NotFoundError", "message": "no"}}
        elif "posts(" in Q:
            f = v["filter"]; t = datetime.datetime.fromisoformat
            d = {"posts": {"edges": [{"node": p} for p in B["posts"].values() if p["ch"] in f["channelIds"] and t(f["dueAt"]["start"]) <= t(p["due"]) <= t(f["dueAt"]["end"])]}}
        elif "assets(" in Q: d = {"assets": {"edges": [{"node": {"id": "asset1", "status": "ready"}}]}}
        else: d = {"post": B["posts"][v["id"]]}
        self.out(200, {"data": d})
    def out(self, code, x):
        b = json.dumps(x).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Buffer); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(HOME=str(T), HERMES_HOME=str(T/".hermes"), STUDIO_KEYS=str(T/"keys"), STUDIO_TEST_BUFFER=f"http://127.0.0.1:{srv.server_port}", PATH=f"{T/'bin'}:"+os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1")
os.environ.pop("MEME_CHANNEL", None)
(T/"bin").mkdir()
for n, code in {"ltx": '''import subprocess
g=lambda k:a[a.index(k)+1]; d=int(g("-f"))/24
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"testsrc2=s=704x1280:r=24:d={d}","-f","lavfi","-i",f"sine=d={d}","-shortest","-pix_fmt","yuv420p","-preset","ultrafast",g("-o")],check=True)''',
    "claude": '''print('{"proof_visible": true, "ok": true, "why": "good", "lessons": ["More bosses"], "for_the_owner": "Bosses work."}')'''}.items():
    (T/"bin"/n).write_text(f"#!{sys.executable}\nimport sys; a=sys.argv\n{code}\n"); (T/"bin"/n).chmod(0o755)
(S/"config.local.json").write_text(json.dumps({"ltx": str(T/"bin/ltx"), "reviewer": str(T/"bin/claude"), "model": "/m"}))
sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; os.chdir(S)
import auto, brain, channels, company, helper, meme, publisher as P, story
res, told = [], []
helper.tell = lambda t, *v: told.append(t)
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:600]}"), flush=True)
def fails(f, *a):
    try: f(*a)
    except (Exception, SystemExit) as e: return str(e) or "failed"
story_ = json.loads((S/"queue/job-interview.json").read_text())
def video(i, words=True):
    (meme.QUEUE/f"{i}.json").write_text(json.dumps({**story_, "title": f"The <{i}> cat", "description": f"About {i}. #cat"}))
    d = meme.WORK/i; d.mkdir(parents=True, exist_ok=True); (d/"final.mp4").write_bytes(i.encode()*50)
    if words:
        (d/"approval.json").write_text(json.dumps({"fingerprint": meme.fingerprint(i), "sha256": meme.fingerprint(i), "words": f"approve {i}"})); (meme.READY/i).mkdir(parents=True, exist_ok=True); shutil.copy(d/"final.mp4", meme.READY/i/f"{i}.mp4")
def past(i, m=5):
    p = P.plan(i); p["at"] = (P.now()-datetime.timedelta(minutes=m)).isoformat(); P.save(i, p)
def later(i):
    p = P.plan(i); [s.update(tried=0) for s in p["sites"].values()]; P.save(i, p)
R = lambda: P.run(told.append)
try:
    L = {"busy": True, "off": []}
    class Local(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): Buffer.out(self, 200, {"data": [{"id": "Qwen", "status": {"value": "loaded"}}, {"id": "Old", "status": {"value": "unloaded"}}]} if self.path == "/models" else [{"is_processing": L["busy"]}])
        def do_POST(self): L["off"].append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))["model"]); Buffer.out(self, 200, {"success": True})
    story.free_memory(); eng = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Local); threading.Thread(target=eng.serve_forever, daemon=True).start()
    os.environ["HERMES_HOME"] = str(T/"hermes"); (T/"hermes/runtimes/llamacpp").mkdir(parents=True); (T/"hermes/runtimes/llamacpp/server.json").write_text(json.dumps({"base_url": f"http://127.0.0.1:{eng.server_port}/v1", "api_key": "x"}))
    story.free_memory(); a = list(L["off"]); L["busy"] = False; story.free_memory(); ok("Hermes gives its memory back before a clip, but not in the middle of an answer", a == [] and L["off"] == ["Qwen"], L)
    P.use("cats")
    video("one"); ok("the fake approval is accepted by the studio itself", meme.approved("one"))
    ok("without Buffer nothing can be planned", "not connected" in fails(P.schedule, "one", P.next_time())); R()
    ok("a wrong key is refused and not saved", "key" in fails(P.connect, "z"*30) and not P.KEY.exists())
    ok("connecting finds both accounts and picks them", len(P.connect("k"*30)) == 2 and P.targets("cats") == {"youtube": "yt", "tiktok": "tt"} and P.ready("cats"))
    ok("the key is private and outside the project", oct(P.KEY.stat().st_mode)[-3:] == "600" and not list(S.rglob("*.key")))
    video("no-yes", False); ok("a video without a yes can never be planned", "Not approved" in fails(P.schedule, "no-yes", P.next_time())); R()
    ok("connecting uploads nothing that was approved before", not B["files"] and not B["posts"])
    ok("a time in the past or far away is refused", all(fails(P.time_of, t) for t in ("2020-01-01 10:00", "2099-01-01 10:00", "tomorrow")))
    P.set_times("cats", "18:00, 9.30"); a, b = P.times("cats"), P.when(P.next_time()); ok("the owner chooses the times", a == ["09:30", "18:00"] and b > P.now() and f"{b:%H:%M}" in a)

    at = P.next_time(); P.schedule("one", at); R(); y, t = (next(c for c in B["calls"] if c["channelId"] == x) for x in ("yt", "tt"))
    ok("a yes puts it on both, at the time, as a public Short with the AI label", len(B["calls"]) == 2 and y["dueAt"] == t["dueAt"] == at and y["mode"] == "customScheduled" and y["metadata"]["youtube"]["privacy"] == "public" and y["metadata"]["youtube"]["isAiGenerated"] and t["metadata"]["tiktok"]["isAiGenerated"] and y["metadata"]["youtube"]["madeForKids"] is False, y)
    ok("the exact file goes up once, and signs YouTube refuses are gone from the title", B["files"] == 1 and B["bytes"] == 150 and B["head"] == ("1.0.0", "150") and y["assets"] == [{"video": {"id": "asset1"}}] and y["metadata"]["youtube"]["title"] == "The one cat" and base64.b64encode(b"org1").decode() in B["meta"])
    ok("the next video gets the next free time", P.next_time() != at)
    R(); R(); ok("looking again sends nothing twice", len(B["calls"]) == 2 and any("with Buffer" in x for x in told))
    past("one"); [p.update(status="sent", externalLink="https://youtu.be/x" if p["ch"] == "yt" else "https://tiktok.com/x", metrics=[{"type": "views", "value": 900}]) for p in B["posts"].values()]; R()
    ok("when it is out, the owner gets both links", set(meme.posted("one")) == {"youtube", "tiktok"} and sum("is out on" in x for x in told) == 2 and any("youtu.be" in x for x in told), told)
    ok("views come back by themselves", {(v["site"], v["views"]) for v in brain.views()} == {("youtube", 900), ("tiktok", 900)})
    ok("what is out cannot be stopped here, and it says so", "already out" in fails(P.stop, "one")); (meme.WORK/"one/final.mp4").write_bytes(b"new"); n = len(told); R(); ok("a later change to a video that is out disturbs nobody", len(told) == n)

    video("two"); P.schedule("two", P.next_time()); R(); k = len(B["posts"]); P.stop("two"); ok("stopping takes it back from both", len(B["posts"]) == k-2 and not P.plan("two"))
    video("three"); P.schedule("three", P.next_time()); R(); (meme.WORK/"three/final.mp4").write_bytes(b"other"); R(); ok("a video that changes after the yes is taken back", not P.plan("three") and "changed after your yes" in told[-1] and len(B["posts"]) == k-2)

    video("four"); B["mode"] = "lost"; P.schedule("four", P.next_time()); c = len(B["calls"]); R(); R(); ok("a lost answer: it does not send again at once", len(B["calls"]) == c+2 and {s["state"] for s in P.plan("four")["sites"].values()} == {"sending"}, P.plan("four"))
    B["mode"] = "ok"; later("four"); R(); ok("and finds what already arrived, so nothing is posted twice", len(B["calls"]) == c+2 and {s["state"] for s in P.plan("four")["sites"].values()} == {"planned"}, P.plan("four"))
    video("five"); B["mode"] = "down"; P.schedule("five", P.next_time()); R(); B["mode"] = "ok"; later("five"); c = len(B["calls"]); R(); ok("when nothing arrived it is sent again", len(B["calls"]) == c+2 and all(s["state"] == "planned" for s in P.plan("five")["sites"].values()))
    video("six"); B["mode"] = "lost"; P.schedule("six", P.next_time()); R(); B["mode"] = "ok"; later("six"); [p.update(text="something else") for p in B["posts"].values() if "six" in p["text"]]; c = len(B["calls"]); R()
    ok("when it cannot tell, it asks the owner instead of guessing", len(B["calls"]) == c and "Look in Buffer" in P.plan("six")["sites"]["youtube"]["why"], P.plan("six"))
    video("seven"); B["mode"] = "limit"; P.schedule("seven", P.next_time()); R(); s = P.plan("seven")["sites"]; ok("one place refuses: the other still goes, and the owner hears why", s["youtube"]["state"] == "error" and s["tiktok"]["state"] == "planned" and any("YouTube did not take seven: One a day" in x for x in told), s)
    B["mode"] = "ok"; c = len(B["calls"]); P.again("seven"); R(); ok("Try again sends only the one that failed", [x["channelId"] for x in B["calls"][c:]] == ["yt"])
    video("eight"); P.schedule("eight", P.next_time()); past("eight", 90); R(); ok("the Mac was off at the time: it moves to the next time and says so", P.when(P.plan("eight")["at"]) > P.now() and any("New time" in x for x in told))
    video("nine"); P.schedule("nine", P.next_time()); R(); past("nine"); [p.update(status="error", error={"message": "Bad video"}) for p in B["posts"].values() if "nine" in p["text"]]; R(); ok("a refusal at posting time is told", any("TikTok refused nine: Bad video" in x for x in told))
    ok("more than two times a day is refused, because YouTube gets two from the free plan", "at most 2" in fails(P.set_times, "cats", "9:00, 12:00, 18:00"))
    video("ten"); B["mode"] = "full"; P.schedule("ten", P.next_time()); R(); a = B["asked"]; R(); R()
    ok("Buffer's daily limit: it goes quiet and calls nothing a refusal", B["asked"] == a and {x["state"] for x in P.plan("ten")["sites"].values()} == {"new"} and P.PAUSE.exists(), P.plan("ten"))
    B["mode"] = "ok"; P.PAUSE.write_text("0"); R(); ok("and goes on by itself later", {x["state"] for x in P.plan("ten")["sites"].values()} == {"planned"}, P.plan("ten"))
    real_now, real_time, asked, t0 = P.now, P.time, [], time.time(); P.save("count", {"at": P.now().isoformat(), "sites": {x: {"state": "out", "post": "p1"} for x in ("youtube", "tiktok")}}) if (meme.WORK/"count").mkdir() is None else 0
    real_gql, P.gql = P.gql, lambda *a: asked.append(1) or {"post": {"status": "sent"}}
    for h in range(0, 40*24):
        P.now = lambda: real_now()+datetime.timedelta(hours=h); P.time = type("x", (), {"time": staticmethod(lambda: t0+h*3600)}); P.check("count", print)
    P.now, P.time, P.gql = real_now, real_time, real_gql; shutil.rmtree(meme.WORK/"count")
    ok("two videos a day for 40 days stay far below 250 questions a day", 2*len(asked) < 125, len(asked))
    ok("an account cannot serve two channels, or be made up", "not in Buffer" in fails(P.choose, "cats", "youtube", "other"))

    P.choose("cats", "youtube", ""); ok("one account is enough to start", P.ready("cats") and P.targets("cats") == {"tiktok": "tt"})
    video("eleven"); c = len(B["calls"]); P.schedule("eleven", P.next_time()); R(); ok("only the connected place gets it, and YouTube stays open for the owner", [x["channelId"] for x in B["calls"][c:]] == ["tt"] and set(P.plan("eleven")["sites"]) == {"tiktok"} and "youtube" not in meme.posted("eleven"), P.plan("eleven"))
    meme.mark_posted("eleven", "tiktok"); P.save("eleven", {}); ok("nothing left for Buffer is said, not planned empty", "already out" in fails(P.schedule, "eleven", P.next_time()) and not P.plan("eleven"))
    P.choose("cats", "tiktok", ""); ok("no account, no upload", not P.ready("cats")); P.choose("cats", "youtube", "yt"); P.choose("cats", "tiktok", "tt")

    # the team
    for i in meme.ids():
        if i not in ("job-interview",): (meme.WORK/i).mkdir(parents=True, exist_ok=True); (meme.WORK/i/"dropped.txt").write_text("test")
    made = []
    def think(wish="", say=print, **k): brain.write(meme.WORK/"ideas.json", brain.read(meme.WORK/"ideas.json", [])+[{**story_, "caption": f"Idea {len(made)}", "action": "a"}]); made.append(1)
    brain.think, brain.research, told[:] = think, lambda say: None, []
    company.one(); ok("the team writes ideas and makes the approved story, down to the finished video", len(brain.read(meme.WORK/"ideas.json", [])) == 1 and auto.state("job-interview") == "waiting" and any("Idea 0" in x for x in told) and any("video is ready" in x for x in told), told)
    ok("it approved and planned nothing itself", not meme.approved("job-interview") and not P.plan("job-interview"))
    stamp = (meme.WORK/"job-interview/final.mp4").stat().st_mtime_ns; company.one(); ok("the next round does not make it again, and rests between ideas", (meme.WORK/"job-interview/final.mp4").stat().st_mtime_ns == stamp and len(made) == 1)
    ok("finishing a finished video twice changes nothing", story.finish("job-interview", lambda t: None) and (meme.WORK/"job-interview/final.mp4").stat().st_mtime_ns == stamp)
    (meme.QUEUE/"next.json").write_text(json.dumps(story_)); company.VIDEOS_READY = 1; company.one(); ok("it stops making videos while enough wait for a yes", auto.state("next") == "new")
    company.VIDEOS_READY = 3; brain.write(company.SET, {"make": "night"}); real = company.datetime
    class D(datetime.datetime): now = classmethod(lambda c, tz=None: datetime.datetime(2026, 12, 22, 12, 0))
    company.datetime = type("x", (), {"datetime": D, "date": datetime.date}); company.one(); ok("only at night means only at night", auto.state("next") == "new"); company.datetime = real; company.SET.unlink()
    brain.think = lambda **k: (_ for _ in ()).throw(RuntimeError("no plan left")); (meme.WORK/"rest.json").unlink(); brain.write(meme.WORK/"ideas.json", []); company.one(); ok("a writer that fails rests and the maker still works", company.resting("ideas") and auto.state("next") == "waiting")
    for k in range(4): video(f"v{k}"); P.save(f"v{k}", {"at": P.now().isoformat(), "sites": {"youtube": {"state": "out", "stats": {"views": 10*k}, "post": "p1", "read": time.time()}}})
    (meme.WORK/"rest.json").unlink(); company.lessons(); ok("the analyst learns only from real numbers", brain.read(brain.file("lessons.json"), {}).get("lessons") == ["More bosses"] and "Bosses work." in told[-1], told[-2:])
    company.clear(); brain.write(company.NOW, {"pid": 99999999, "who": "Maker"}); ok("a crash does not look like work", company.state()["now"] == {} and company.state()["all"] == [])

    # two channels at once
    import filmbrain, threading
    seen, most, real_run = [], [0], company.subprocess.run; names = ["cats", "space", "history"]
    def slow(cmd, env=None, **k): seen.append(env["MEME_CHANNEL"]); most[0] = max(most[0], len(seen)-len(done)); time.sleep(.4); done.append(1); return type("r", (), {"returncode": 0})
    done, real_active = [], channels.active; channels.active = lambda: names; company.subprocess = type("s", (), {**vars(subprocess), "run": staticmethod(slow)})
    company.work(); company.subprocess, channels.active = subprocess, real_active; ok("two channels are worked on at the same time, never three, and none is forgotten", sorted(seen) == sorted(names) and most[0] == 2, (seen, most))
    (meme.QUEUE/"fake-film.json").write_text(json.dumps({"kind": "film", "caption": "x"})); a_ = story.hold("fake-film"); said, got = [], []; ok("a film that somebody else is making is not made twice", a_ and story.claim("fake-film") is None)
    t_ = threading.Thread(target=lambda: got.append(story.hold("fake-film", said.append))); t_.start(); time.sleep(.3); early = list(got); a_.close(); t_.join(5); ok("the app waits for the team's film and goes on after it", early == [] and got[0] and "Waits for the team" in said[0], (early, said))
    r = subprocess.run([sys.executable, "-B", "story.py", "finish", "fake-film"], capture_output=True, text=True, timeout=60); ok("a video that the team makes does not hold up the others in the line", r.returncode == 0 and "already" in r.stdout, (r.returncode, r.stdout, r.stderr)); got[0].close(); (meme.QUEUE/"fake-film.json").unlink()
    order, words = [], []
    def draw(n, wait):
        time.sleep(wait)
        with filmbrain.drawing(words.append): order.append(n+" on"); time.sleep(.4); order.append(n+" off")
    ts = [threading.Thread(target=draw, args=x) for x in (("a", 0), ("b", .1))]; [x.start() for x in ts]; [x.join() for x in ts]
    ok("the Mac draws one at a time, and the second one says that it waits", order == ["a on", "a off", "b on", "b off"] and len(words) == 1 and words[0].startswith("Waits for"), (order, words))
    os.environ["MEME_HAS_MAC"] = "1"; h = story.locked()
    with filmbrain.drawing(words.append): ok("the night job, which holds the Mac already, does not wait for itself", len(words) == 1)
    h.close(); del os.environ["MEME_HAS_MAC"]
    (meme.WORK/"next2").mkdir(exist_ok=True); (meme.QUEUE/"next2.json").write_text(json.dumps(story_)); f_ = story.finish; (meme.WORK/"rest.json").unlink(missing_ok=True); [(meme.WORK/i/"dropped.txt").write_text("x") for i in auto.by("waiting")]; brain.think = lambda **k: None
    story.finish = lambda i, say: (_ for _ in ()).throw(brain.Tired("The Claude plan is used up for now.")); company.one(); story.finish = f_
    ok("when the Claude plan is used up, no video is called bad and the team waits an hour", company.resting("claude") and not (meme.WORK/"next2/needs-you").exists() and auto.state("next2") in ("new", "takes"))
    # a film that stops on its way goes on by itself, twice; only then the owner is asked
    (meme.QUEUE/"next2.json").unlink(); (meme.QUEUE/"film9.json").write_text(json.dumps({"kind": "film", "caption": "The bolt", "title": "The bolt", "description": "A true story.", "logline": "One bolt was loose.", "sources": [{"title": "Report", "url": "https://a.org/1"}, {"title": "Report 2", "url": "https://a.org/2"}]}))
    need, tried, seen_ = meme.WORK/"film9/needs-you", [], []; ok("the film of this test can be made", meme.problems("film9") == [] and auto.state("film9") == "new", (meme.problems("film9"), auto.state("film9")))
    def stops(i, say): tried.append(i); raise RuntimeError("the web page did not answer")
    story.finish = stops
    for r_ in range(4):
        (meme.WORK/"rest.json").unlink(missing_ok=True); company.rest("ideas", 9); company.rest("lessons", 9); del told[:]; company.one(); company.one(); seen_.append((len(tried), need.exists(), sum("could not make" in x for x in told)))
    ok("a film that stops goes on by itself after a pause, twice, and then the owner reads why", seen_ == [(1, False, 0), (2, False, 0), (3, True, 1), (3, True, 0)] and need.read_text() == "the web page did not answer" and not (meme.WORK/"film9/tries.json").exists(), seen_)
    need.unlink(); (meme.WORK/"rest.json").unlink(); company.rest("ideas", 9); company.rest("lessons", 9); brain.write(meme.WORK/"film9/tries.json", {"n": 2}); story.finish = lambda i, say: bool((meme.WORK/i/"dropped.txt").write_text("x")); company.one(); story.finish = f_
    ok("a film that got ready starts with all its tries next time", not (meme.WORK/"film9/tries.json").exists() and not need.exists())
    # the line of the app: a used up plan or too little memory is no fault of the video
    naps, says, n_ = [], [], [0]; real_nap, story.time.sleep = story.time.sleep, naps.append
    def tired():
        n_[0] += 1
        if n_[0] < 3: raise (brain.Tired("The Claude plan is used up for now.") if n_[0] == 1 else meme.Later("too little memory is free to draw"))
        return "made"
    try: got_ = story.patient(tired, says.append)
    finally: story.time.sleep = real_nap
    ok("the line waits half an hour and goes on when the Claude plan is used up or the memory is full", got_ == "made" and naps == [1800, 1800] and says == ["The Claude plan is used up for now. I go on by myself in 30 minutes.", "too little memory is free to draw. I go on by myself in 30 minutes."], (got_, naps, says))
finally:
    srv.shutdown(); shutil.rmtree(T)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
