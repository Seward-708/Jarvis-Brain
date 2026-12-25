#!/usr/bin/env python3
"""Tests the team, the writer and the waiting for Claude with stand-ins. Nothing leaves this computer, and the real Claude is never asked.

  test_team.py              everything
  test_team.py 12 pause     only the parts that have one of these words in their name
"""
import datetime, fcntl, json, os, plistlib, shutil, signal, subprocess, sys, tempfile, textwrap, time
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="teamtest_")).resolve(); S = T/"studio/memes"; B = T/"bin"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "brain", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
B.mkdir(); STORY = json.loads((S/"fixtures/job-interview.json").read_text()); (T/"story.json").write_text(json.dumps(STORY))
FILM = {"kind": "film", "caption": "The bolt", "title": "The bolt", "description": "A true story.", "logline": "One bolt was loose.", "sources": [{"title": "Report", "url": "https://a.org/1"}, {"title": "Report 2", "url": "https://a.org/2"}]}


def tool(name, code):
    (B/name).write_text(f"#!{sys.executable}\nimport json, os, subprocess, sys, time\nT = {str(T)!r}; a = sys.argv\n{code}"); (B/name).chmod(0o755)


# down: what Claude prints instead of an answer, "times" often. replies: the exact answers, one after the other. Else it answers like a good writer
tool("claude", r'''
def keep(f, x): open(f+".new", "w").write(json.dumps(x)); os.replace(f+".new", f)      # it can be stopped at any moment
k = a.index("-p")+1; p = a[k] if k < len(a) and not a[k].startswith("--") else sys.stdin.read()
open(T+"/asked", "a").write(json.dumps(p)+"\n")
if os.path.exists(T+"/down") and json.load(open(T+"/down")).get("only", "") in p:
    d = json.load(open(T+"/down")); d["times"] = d.get("times", 10**6)-1
    keep(T+"/down", d) if d["times"] > 0 else os.unlink(T+"/down")
    if d.get("kill"): os.kill(os.getpid(), d["kill"])
    time.sleep(d.get("sleep", 0)); sys.stdout.write(d.get("out", "")); sys.stderr.write(d.get("err", "")); sys.exit(d.get("code", 1))
if os.path.exists(T+"/replies"):
    r = json.load(open(T+"/replies")); x = r.pop(0)
    keep(T+"/replies", r) if r else os.unlink(T+"/replies")
    print(x if isinstance(x, str) else json.dumps(x)); sys.exit()
S = {**json.load(open(T+"/story.json")), "truth": "it is true", "share": "to a friend"}
say = lambda x: print(json.dumps(x))
if "It shows 12 moments" in p: say({"proof_visible": True, "ok": True, "why": "All there."})
elif "16 moments" in p: say({"happens": "A cat gets a job.", "ok": True, "bad_scene": None, "why": ""})
elif "JUDGE of film ideas" in p: say([{"n": 0, "marks": {x: 8 for x in ("question", "cause", "turn", "people", "sources", "draw", "fresh")}, "problem": "p", "fix": "f"}])
elif "You are the JUDGE" in p: say([{"n": n, "marks": {x: 8 for x in ("story", "turn", "true", "talk", "clear", "share", "makeable", "fresh")}, "problem": "p", "fix": "f"} for n in range(8)])
elif "RESEARCHER of a film channel" in p: say([{**{x: "words about "+x for x in ("title", "description", "logline", "question", "cause", "turn", "belief", "next")}, "caption": "Why did the bolt sing?", "links": ["https://a.org/1", "https://a.org/2"]}])
elif "RESEARCHER of a film" in p: say({"sources": [], "facts": []})
elif "Use web search" in p: say({"moments": [{"moment": "m"}]})
elif "THE OWNER SAYS" in p:
    if "Only the place" in p: S["place"] = "A large office with dark wood and a good heavy table. The camera stands in front of the table and sees everything."
    say({**S, "caption": "Changed story"})
elif "new upload title" in p: say({"title": "New title", "description": "New words. #cat"})
else: say([{**S, "caption": x} for x in ("Doctor cat", "Judge meow", "Taxi driver")])
''')
tool("ltx", '''g = lambda k: a[a.index(k)+1]; d = int(g("-f"))/24
open(T+"/ltx.log", "a").write(json.dumps(a)+"\\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=176x320:r=24:d={d}", "-f", "lavfi", "-i", f"sine=d={d}", "-shortest", "-pix_fmt", "yuv420p", "-preset", "ultrafast", g("-o")], check=True)''')
tool("guard", '''if not os.path.exists(T+"/guarded"): open(T+"/guarded", "w").close(); print("gpu_guard: STOPPED the render: only 18 GB free"); sys.exit(75)
os.execv(a[2], a[2:])''')
tool("ffmpeg", f'''real = {shutil.which("ffmpeg")!r}; os.execv(real, [real]+["ultrafast" if x == "slow" else x for x in a[1:]])''')
tool("launchctl", '''open(T+"/launch", "a").write(" ".join(a[1:])+"\\n")
if a[1] == "print": print(open(T+"/loaded").read()) if os.path.exists(T+"/loaded") else sys.exit(113)''')
# the main part of a program with a clock that runs quickly: a nap of five minutes takes a moment, and is written down
(T/"fast.py").write_text(f'''import os, runpy, sys, time
sys.path.insert(0, "."); import meme
off, nap_, time_, ff = [0], time.sleep, time.time, meme.ff
def nap(s):
    if s >= 1: open({str(T/"naps")!r}, "a").write(f"{{s:.0f}}\\n"); off[0] += s
    nap_(min(s, .04))
time.sleep, time.time, meme.ff = nap, lambda: time_()+off[0], lambda *x: ff(*["ultrafast" if q == "slow" else q for q in x])
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")
''')
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("MEME_")}, "HOME": str(T), "HERMES_HOME": str(T/".hermes"), "STUDIO_KEYS": str(T/"keys"), "PATH": f"{B}:{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}
PRE = '''import datetime, fcntl, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, ".")
import auto, brain, channels, company, filmbrain, growth, helper, meme, publisher, story, youtube
T = Path(%r); told = []; helper.tell = lambda t, *v: told.append(t)
company.lessons_, company.lessons = company.lessons, lambda: None; quiet = lambda *a: None
def out(x): print("@OUT@"+json.dumps(x), flush=True)
def fails(f, *a, **k):
    try: f(*a, **k)
    except BaseException as e: return [type(e).__name__, str(e)]
def ready(i): (meme.WORK/i).mkdir(parents=True, exist_ok=True); (meme.WORK/i/"final.mp4").write_bytes(b"x"); return True
''' % str(T)
signal.signal(signal.SIGINT, signal.default_int_handler)      # started in the background of a shell, the parts of the test would not hear a stop from the keyboard
res, WANT = [], sys.argv[1:]


def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[-900:]}"), flush=True)


def part(name):
    """One part of the test. A part that breaks is a failed test, and the others still run."""
    def go(f):
        if WANT and not any(w in name.split() for w in WANT): return
        try: fresh(); f()
        except Exception as e: ok(f"{name}: it ran to its end", False, f"{type(e).__name__}: {e}")
    return go


def fresh():
    for f in ("down", "replies", "asked", "naps", "launch", "loaded", "guarded", "ltx.log", "visits"): (T/f).unlink(missing_ok=True)
    for d in (S/"work", S/"brain", T/"studio/channels", T/"Library"): shutil.rmtree(d, ignore_errors=True)
    for f in (S/"queue").glob("*.json"): f.unlink()
    if (T/"channels").exists(): shutil.copytree(T/"channels", T/"studio/channels")
    config()


def config(**more): (S/"config.local.json").write_text(json.dumps({"ltx": str(B/"ltx"), "reviewer": str(B/"claude"), "model": "/m", **more}))
def down(out="", code=1, **k): (T/"down").write_text(json.dumps({"out": out, "code": code, **k}))
def replies(*x): (T/"replies").write_text(json.dumps(x))
def asked(): return [json.loads(l) for l in (T/"asked").read_text().splitlines()] if (T/"asked").exists() else []
def naps(): return [int(x) for x in (T/"naps").read_text().split()] if (T/"naps").exists() else []
def load(f, empty=None): return json.loads(f.read_text()) if f.exists() else empty


def begin(*a, ch="cats", fast=False): return subprocess.Popen([sys.executable, *([str(T/"fast.py")] if fast else []), *a], cwd=S, env={**ENV, "MEME_CHANNEL": ch}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
def end(p, sec=60):
    try: o = p.communicate(timeout=sec)[0].strip()
    except subprocess.TimeoutExpired: os.killpg(p.pid, 9); o = "TOO LONG "+p.communicate()[0].strip()
    return p.returncode, o
def run(*a, **k): return end(begin(*a, **k))
def drive(code, ch="history"):
    c, o = run("-c", PRE+textwrap.dedent(code), ch=ch)
    if "@OUT@" not in o: raise RuntimeError(o[-700:])
    return json.loads(o.split("@OUT@")[-1].splitlines()[0])


HQ, HW = T/"studio/channels/history/queue", T/"studio/channels/history/work"
def films(*names, **more):
    HQ.mkdir(parents=True, exist_ok=True)
    for n in names: (HQ/f"{n}.json").write_text(json.dumps({**FILM, "caption": n, "title": n, **more}))
def cat(i="job-interview"): (S/"queue"/f"{i}.json").write_text(json.dumps(STORY))


try:
    fresh(); r = drive('growth.do("open", {"kit": "history"}); (meme.channel_dir("history")/"work").mkdir(exist_ok=True); [f.unlink() for f in (meme.channel_dir("history")/"queue").glob("*.json")]; out(channels.info("history")["kind"])', "cats")
    if r != "film": sys.exit(f"the test could not begin: {r}")
    shutil.copytree(T/"studio/channels", T/"channels")

    # --- what Claude says when it can not answer ---
    @part("1 12 words of claude")
    def _():
        five, full = '{"type":"error","error":{"type":"api_error","message":"Internal server error"}}', '{"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}'
        away = ["API Error: Connection error.", "API Error: Unable to connect to API (ENOTFOUND)", "Could not connect to the server", "connect ECONNREFUSED 127.0.0.1:443", "connect ETIMEDOUT 1.2.3.4:443", "getaddrinfo EAI_AGAIN api.example.com", "TypeError: fetch failed", "A network error occurred",
                "socket hang up", "API Error: Request timed out.", f"API Error: 500 {five}", f"API Error: 529 {full}", "API Error: 502 Bad Gateway", "Server is temporarily limiting requests (not your usage limit)", "Not logged in · Please run /login", "OAuth token has expired · Please run /login", "Invalid API key · Please run /login"]
        tired = ["You've hit your 5-hour limit · resets 2:40am", "You're out of extra usage · resets 3pm", "API Error: Rate limit reached", "usage limit reached"]
        plain = ['API Error: 400 {"type":"error","error":{"type":"invalid_request_error","message":"Prompt is too long"}}', "Execution error", "Traceback (most recent call last): KeyError: 'network_name'", "API Error: 404 no such model", "There's an issue with the selected model. It may not exist or you may not have access to it."]
        (T/"rows.json").write_text(json.dumps([[t, out, code] for ts, code in ((away+tired+plain, 1), ([away[0], away[10], away[14], tired[0]], 0)) for t in ts for out in ((1, 0) if code else (1,))]))
        r = drive('''
            got = []
            for t, o, code in json.loads((T/"rows.json").read_text()):
                (T/"down").write_text(json.dumps({"out" if o else "err": t, "code": code, "times": 1})); got.append([t, *fails(brain.ask, "q")])
            (T/"replies").write_text(json.dumps(["I am sorry. The railway network has no internet connection."])); out({"got": got, "wrong": fails(brain.ask, "q"), "kin": issubclass(brain.Away, brain.Tired) and issubclass(brain.Tired, RuntimeError)})''')
        kind = lambda ts, k: [x for x in r["got"] if x[0] in ts and x[1] != k]
        ok("no internet, a fault of Claude's server and signed out are something to wait for", not kind(away, "Away") and r["kin"], kind(away, "Away"))
        ok("a used up plan too", not kind(tired, "Tired"), kind(tired, "Tired")); ok("a real fault is not", not kind(plain, "RuntimeError") and r["wrong"][0] == "RuntimeError", (kind(plain, "RuntimeError"), r["wrong"]))
        said = {x[0]: x[2] for x in r["got"]}; ok("the owner reads plain English and no code", all(not any(w in said[t] for w in ("API", "ECONN", "ENOTFOUND", "OAuth", "{", "/login")) for t in away) and "sign in" in said[away[14]] and "internet" in said[away[0]], [said[t] for t in away])

    @part("12 resets")
    def _():
        r = drive('''
            t = datetime.datetime(2026, 12, 24, 2, 11); now = t.timestamp(); L = lambda *a: datetime.datetime(*a).timestamp()
            import zoneinfo; Z = lambda *a: datetime.datetime(*a, tzinfo=zoneinfo.ZoneInfo("Asia/Tokyo")).timestamp()
            rows = [("resets 2:40am", L(2026, 12, 24, 2, 42)), ("resets 11pm", L(2026, 12, 24, 23, 2)), ("resets 1am", L(2026, 12, 25, 1, 2)), ("resets 12:30am", L(2026, 12, 25, 0, 32)), ("resets Dec 28 at 3pm", L(2026, 12, 28, 15, 2)), ("resets Dec 28, 3pm", L(2026, 12, 28, 15, 2)),
                    ("resets Jan 2, 2027, 3pm", L(2027, 1, 2, 15, 2)), ("resets Jan 2 at 3:30 PM", L(2027, 1, 2, 15, 32)), ("resets at 2:40\\u202fAM", L(2026, 12, 24, 2, 42)), ("resets Dec 26 at 2:40 PM (Asia/Tokyo)", Z(2026, 12, 26, 14, 42)), ("resets soon", None), ("resets 99:99am", None), ("resets in 14 days", None), ("the train resets 5 clocks", None)]
            got = [[w, brain.resets("You've hit your limit \\u00b7 "+w, now), x] for w, x in rows]
            out({"bad": [g for g in got if g[1] != g[2]], "just": brain.resets("resets 2:10am", now)-now, "zone": brain.resets("resets 2:40 PM (Asia/Tokyo)", now)-now})''')
        ok("the time behind resets is read, with two minutes more, and what can not be read gives none", r["bad"] == [], r); ok("a time that has just passed does not mean tomorrow", 0 < r["just"] < 600 and 0 < r["zone"] <= 86400+120, r)

    @part("12 naps")
    def _():
        r = drive('''
            t = time.time(); late = brain.Tired("x"); late.until = t+600; old = brain.Tired("x"); old.until = t-50
            out([brain.nap(brain.Away("x"), 1800), round(brain.nap(late, 1800), -1), brain.nap(old, 1800), brain.nap(brain.Tired("x"), 1800), brain.nap(meme.Later("x"), 1800), brain.Tired("x").until])''')
        ok("the time to the next try: five minutes, until the plan is new, or the usual pause", r == [300, 600, 30, 1800, 1800, None], r)

    @part("0002 thrown away")
    def _():
        films("a-film"); r = drive('''
            (meme.WORK/"a-film").mkdir(parents=True, exist_ok=True); story.became("a thought", "a-film"); filmbrain.quick = lambda *a: "b-film"; a = story.idea("a thought", str)
            story.became("a thought", "a-film"); (meme.WORK/"a-film/dropped.txt").write_text("no"); out([a, story.idea("a thought", str)])''')
        ok("a thought whose video the owner threw away is a new wish", r == ["a-film", "b-film"], r)

    @part("1 no message")
    def _():
        down("API Error: Connection error."); r = drive('''
            brain.helper.tell = lambda t: 1/0; now = time.time(); brain.AWAY.parent.mkdir(exist_ok=True)
            brain.write(brain.AWAY, {"told": [], "kind": "away", "since": now-4000, "text": "x", "until": None, "sure": now+60, "ends": now+9999}); out([fails(brain.ask, "q"), brain.read(brain.AWAY, {})["told"]])''')
        ok("a message that can not be sent does not turn the waiting into a fault", r[0] and r[0][0] == "Away" and r[1] == ["away"], r)

    @part("12 replies")
    def _():
        r = drive('''
            import youtube
            box = {"read": time.time(), "later": 0, "why": "", "list": {}}
            youtube.ready = lambda n: True; youtube.comments = lambda n: box; youtube.keep = lambda n, f: f(box)
            def write(n): e = brain.Tired("The Claude plan is used up for now"); e.until = time.time()+7200; raise e
            youtube.write = write; youtube.talk("history", print); out([box["why"], round((box["later"]-time.time())/3600)])''')
        ok("replies to comments wait for the plan too, and the owner reads of no fault", r == ["", 2], r)

    @part("49 lists")
    def _():
        x = {"a": 1}; replies([x, x], x, [x], [x, {"b": 2}], [x, x], [x, x], [x, x], ["no object"])
        r = drive('''
            a = brain.ask("one"); b = brain.ask("two"); c = brain.ask("three", many=True); d = fails(brain.ask, "four"); e = brain.ask("list", many=True); out([a, b, c, d, e, fails(brain.ask, "five")])'''); q = asked()
        ok("a list is asked again, a list with one object is that object, and who wants a list gets it", r[:3] == [x, x, [x, {"b": 2}]] and "Answer with only one JSON object" in q[1] and q[1].startswith("one") and q[2] == "two", (r, q))
        ok("two lists in a row are a clear reason, not a word of Python", r[3] == r[5] == ["RuntimeError", "Claude gave no usable answer"] and len(q) == 8, r)
        ok("two objects are a list that nobody asks for again, when the caller wants one", r[4] == [x, x], r)

    @part("0004 what it costs")
    def _():
        env = lambda t, **k: json.dumps({"type": "result", "result": t, "num_turns": 1, "usage": {"input_tokens": 10, "cache_creation_input_tokens": 90, "cache_read_input_tokens": 1000, "output_tokens": 40}, **k})
        r = drive(f"""
            a = brain.opened({env('{"a": 1}')!r}, "You are the FACT CHECKER of a film.", 3); b = brain.opened('{{"a": 2}}', "x", 1); c = brain.opened({env("You've hit your limit", is_error=True)!r}, "Read the picture x", 1)
            out([a, b, c, brain.used()])""")
        ok("the words of Claude come out of the envelope, also a refusal, and an answer without one stays", r[:3] == ['{"a": 1}', '{"a": 2}', "You've hit your limit"], r)
        ok("what each job of the team took is written down", [(x["who"], x["questions"], x["weight"], x["share"]) for x in r[3]] == [("Fact checker", 1, 400, 50), ("Look at pictures", 1, 400, 50)], r[3])

    @part("0005 long question")
    def _():
        replies({"a": 1}, {"a": 2}); r = drive('out([brain.ask("x"*200000), brain.ask("short")])'); q = asked(); ok("a very long question goes in as typed text, a short one as before", r == [{"a": 1}, {"a": 2}] and len(q[0]) == 200000 and q[1] == "short", (r, [len(x) for x in q]))

    @part("1 time-out")
    def _():
        down("", 0, sleep=5, only="slow"); r = drive('out([fails(brain.ask, "slow", timeout=.3) for _ in range(3)]+[fails(brain.ask, "slow other", timeout=.3)])')
        ok("no answer in time is something to wait for, but a question that never gets one, while others do, ends with a reason", [x[0] for x in r] == ["Away", "Away", "RuntimeError", "Away"] and all("Claude" in x[1] and "timed out after" not in x[1] for x in r), r)
        down("", 0, sleep=1.5); r = drive('real = subprocess.run; subprocess.run = lambda *a, **k: real(*a, **{**k, "timeout": min(.3, k.get("timeout") or 9)}); out([fails(brain.ask, "slow2") for _ in range(5)])')
        ok("an internet that is silent for everybody is no fault of the question: it waits as long as it takes", [x[0] for x in r] == ["Away"]*5, r)

    @part("1 shutdown")
    def _():
        got = {}
        for s in (1, 2, 15, 9): (S/"work/claude-late.json").unlink(missing_ok=True); down(kill=s, only="slow"); got[s] = [x[0] for x in drive('out([fails(brain.ask, "slow") for _ in range(4)])')]
        ok("a Mac that is shut down during the same question again and again does not make it a fault", all(got[s] == ["Away"]*4 for s in (1, 2, 15)), got); ok("a question that has no room in the memory three times still ends", got[9][:3] == ["Away", "Away", "RuntimeError"], got)

    @part("6 disk full")
    def _():
        films("a-film"); r = drive('''
            import film; n = []; (meme.WORK/"a-film").mkdir(parents=True, exist_ok=True); full_ = lambda: OSError(28, "No space left on device"); said = []; naps_ = []
            faults_ = [full_(), RuntimeError("ffmpeg failed: av_interleaved_write_frame(): No space left on device"), subprocess.CalledProcessError(1, "x", stderr="")]
            filmbrain.write, filmbrain.true_words, filmbrain.look, film.make = lambda *a: None, lambda *a: [], lambda *a: True, lambda *a, **k: (_ for _ in ()).throw(faults_[0])
            a = fails(story.finish, "a-film", quiet); b = fails(filmbrain.finish, "a-film", quiet); faults_.pop(0); c = fails(filmbrain.finish, "a-film", quiet)
            box = [full_(), full_()]; nap_ = time.sleep; clock = [0]; real_time = time.time; time.sleep = lambda s: clock.__setitem__(0, clock[0]+s); time.time = lambda: real_time()+clock[0]
            def work():
                if box: raise box.pop()
                return "done"
            d = fails(lambda: said.append(story.patient(work, said.append))); time.time, time.sleep = real_time, nap_
            free = meme.shutil.disk_usage; import types; meme.shutil.disk_usage = lambda p: types.SimpleNamespace(free=5e6); e = meme.full(RuntimeError("the browser closed by itself")); meme.shutil.disk_usage = free
            out([a, b, c, d, said, e, meme.full(RuntimeError("the browser closed by itself")), meme.full(brain.Away("x")), (meme.WORK/"a-film/stopped.txt").exists()])''')
        ok("a full disk makes a film wait, with a sentence that says what to do, and is no fault of the film", all(x and x[0] == "Later" and "disk" in x[1] and "Free 10 GB" in x[1] for x in r[:3]) and not r[8], r)
        ok("the job in the line goes on by itself when there is room again", r[3] is None and r[4][-1] == "done" and any("disk" in str(x) for x in r[4][:-1]), r); ok("a browser that ends because the disk is full counts too, and only then", r[5:8] == [True, False, False], r)

    @part("1 12 one message")
    def _():
        down("API Error: Connection error."); r = drive('''
            t = [time.time()]; time.time = lambda: t[0]; n = []
            def go(m): t[0] += m*60; fails(brain.ask, "q"); n.append(len(told))
            for m in (0, 10, 10, 9, 2, 30, 60): go(m)
            (T/"down").unlink(); (T/"replies").write_text(json.dumps([{"a": 1}])); go(5); (T/"down").write_text(json.dumps({"out": "You've hit your limit \\u00b7 resets "+time.strftime("%I:%M%p", time.localtime(t[0]+7200)), "code": 1})); go(1)
            quiet_ = len(told); t[0] += 1900; brain.news(); brain.news(); out({"n": n, "told": told, "quiet": quiet_, "ideas": 0})''')
        ok("after half an hour without Claude the owner gets one message, not one for each try", r["n"] == [0, 0, 0, 0, 1, 1, 1, 1, 1] and "internet" in r["told"][0], r)
        ok("a used up plan is told once too, with the time, also when nobody asks in between", r["quiet"] == 1 and len(r["told"]) == 2 and "plan" in r["told"][1] and ":" in r["told"][1], r)

    # --- the owner's own questions ---
    @part("12 questions wait")
    def _():
        far = lambda m: (datetime.datetime.now()+datetime.timedelta(minutes=m)).strftime("%-I:%M%p").lower(); limit = f"You've hit your 5-hour limit · resets {far(20)}"
        down(limit, times=1); c, o = run("brain.py", "complete", "--", "a cat drives a taxi", fast=True); x = load(S/"work/ideas.json", [])
        ok("a typed question waits until the plan is new and is answered without a new press", c == 0 and len(x) == 1 and x[0].get("yours") and 1100 <= sum(naps()) <= 1500 and max(naps()) <= 60 and "I go on by myself at" in o, (c, o, naps()))
        k = drive('out(brain.key(brain.read(meme.WORK/"ideas.json", [])[0]))', "cats"); (T/"naps").unlink(missing_ok=True); down("API Error: Connection error.", times=1); c, o = run("brain.py", "change", "--", "idea", k, "end on Monday", fast=True); m = load(S/"brain/memory.json", {})
        ok("so does a change of a story", c == 0 and load(S/"work/ideas.json")[0]["caption"] == "Changed story" and naps() == [300] and "as soon as it works again" in o and len(m.get("changes", [])) == 1, (c, o, naps(), m))
        cat(); down("Not logged in · Please run /login", times=2); c, o = run("brain.py", "describe", "job-interview", fast=True); ok("so does a new title", c == 0 and load(S/"queue/job-interview.json")["title"] == "New title" and "sign in" in o, (c, o))
        down("API Error: 500 Internal server error", times=1); c, o = run("brain.py", "research", fast=True); ok("so does the look for real moments", c == 0 and len(load(S/"brain/research.json", {}).get("moments", [])) == 1, (c, o))
        (S/"brain/research.json").unlink(missing_ok=True); down("API Error: Connection error.", times=1); c, o = run("brain.py", "think", fast=True); ok("and new stories, with their research", c == 0 and "did not work" not in o and (S/"brain/research.json").exists() and len(load(S/"work/ideas.json")) > 1, (c, o))
        down("API Error: Connection error.", times=1); c, o = run("brain.py", "complete", "--", "a bolt that sang", ch="history", fast=True); ok("on a film channel too", c == 0 and len(load(HW/"ideas.json", [])) == 1, (c, o))
        down("API Error: Connection error."); p = begin("brands.py", "plan", "--format", "short", "--", "a channel about bolts"); time.sleep(3); alive = p.poll() is None; os.killpg(p.pid, 9); c, o = end(p); (T/"down").unlink(); ok("so does a new channel from one sentence", alive and "I go on by myself" in o, o)
        replies("I can not do that."); n = len(naps()); c, o = run("brain.py", "complete", "--", "x", fast=True); ok("a wrong answer is not waited for, the reason is said at once", c == 1 and "no usable answer" in o and len(naps()) == n, (c, o))

    @part("7 stop")
    def _():
        films("a-film"); cat(); down("", sleep=30); bad = []
        for sig, a, ch in ((signal.SIGTERM, ("brain.py", "complete", "--", "x"), "cats"), (signal.SIGTERM, ("story.py", "finish", "a-film"), "history"), (signal.SIGINT, ("story.py", "finish", "a-film"), "history"), (signal.SIGTERM, ("story.py", "make", "job-interview", "--takes", "1"), "cats")):
            p = begin(*a, ch=ch, fast=a[1] == "make"); n = len(asked()); t = time.time()
            while len(asked()) == n and time.time()-t < 20: time.sleep(.1)
            os.killpg(p.pid, sig) if sig == signal.SIGTERM else os.kill(p.pid, sig); c, o = end(p, 15)
            if c != 130 or o.splitlines()[-1:] != ["Stopped. What is finished stays."] or "KeyboardInterrupt" in o or "Traceback" in o: bad.append((a, c, o[-400:]))
        ok("a job that is stopped says so in plain words, and ends as stopped, not as failed", bad == [], bad)

    # --- making a video ---
    @part("0002 twice typed")
    def _():
        t = "a bolt that sang"; p = begin("story.py", "idea", "--", t, ch="history"); lines = []
        for l in p.stdout:
            lines.append(l.strip())
            if l.startswith("STORY "): down("API Error: Connection error."); break
        ids = [f.stem for f in HQ.glob("*.json")]; time.sleep(.5); os.killpg(p.pid, 9); end(p); ok("the app hears which video a typed film idea became", lines[-1:] == [f"STORY {ids[0]}"] if ids else False, (lines, ids))
        p = begin("story.py", "idea", "--", t, ch="history"); time.sleep(3); os.killpg(p.pid, signal.SIGTERM); c, o = end(p); ok("a job that begins again goes on with this video and makes no second one", ids and [f.stem for f in HQ.glob("*.json")] == ids and f"STORY {ids[0]}" in o, (o, [f.stem for f in HQ.glob("*.json")]))
        (T/"down").unlink(); c, o = run("story.py", "idea", "--", t, ch="history"); n = len(list(HQ.glob("*.json"))); c, o = run("story.py", "idea", "--", t, ch="history"); ok("the same words typed again after its end are a new wish", n == 1 and len(list(HQ.glob("*.json"))) == 2, (n, [f.name for f in HQ.glob("*.json")], o))

    @part("12 typed film")
    def _():
        down("You've hit your limit · resets 3pm"); p = begin("story.py", "idea", "--", "a bolt that sang", ch="history"); time.sleep(3); alive = p.poll() is None; os.killpg(p.pid, 9); c, o = end(p)
        ok("a typed film idea waits for the plan and is not called untrue", alive and "no true story" not in o and "I go on by myself" in o, o)

    @part("38 47 other video")
    def _():
        cat(); (S/"work").mkdir(exist_ok=True); h = open(S/"work/auto.lock", "w"); fcntl.flock(h, fcntl.LOCK_EX); p = begin("story.py", "make", "job-interview", "--takes", "1", fast=True); time.sleep(2); early = p.poll(); h.close(); c, o = end(p)
        ok("new clips wait while another video is made, say so, and then are made", early is None and c == 0 and o.splitlines()[0] == "Waits for the other video." and (S/"work/job-interview/final.mp4").exists(), (early, c, o))

    @part("39 memory")
    def _():
        cat(); config(gpu_lock=str(B/"guard")); p = begin("story.py", "finish", "job-interview", fast=True); lines = []
        for l in p.stdout:
            lines.append(l.strip())
            if "I go on by myself" in l: down("API Error: Connection error.", times=1)
            if "making clip 1" in l and "Scene 1" in l and len(lines) > 2: break
        c, o = end(p, 200); o = "\n".join(lines+[o]); n = len((T/"ltx.log").read_text().splitlines())
        ok("a clip that was stopped for low memory waits and goes on, and nobody has to look at it", c == 0 and naps()[:1] == [1800] and "memory" in o and not (S/"work/job-interview/needs-you").exists() and "The video is joined" in o, (c, naps(), o))
        ok("a clip that nobody could look at is kept, not called bad and not made twice", n == 4 and "needs your eyes" not in o and naps() == [1800, 300], (n, naps(), o))

    @part("40 cheap table")
    def _():
        cat(); run("brain.py", "think", fast=True); w = [q for q in asked() if "You are the WRITER" in q]; ok("the writer hears that the room must fit the people and the joke", w and all("an important boss has a good heavy table" in q for q in w), w[:1])
        r = drive('''
            n, real = [0], brain.ask
            def eyes(p, *a, **k):
                if "16 moments" not in p: return real(p, *a, **k)
                n[0] += 1; (T/"whole").write_text(p); return {"happens": "x", "ok": n[0] > 1, "bad_scene": 1 if n[0] == 1 else None, "room": n[0] == 1, "why": "The table looks cheap." if n[0] == 1 else ""}
            def join(i): shutil.copy(sorted((meme.WORK/i/"s1").glob("take_t*.mp4"))[-1], meme.WORK/i/"final.mp4"); (meme.WORK/i/"joined.txt").write_text(story.joined_from(i, meme.load(i)))
            brain.ask, story.join, story.look_at, said = eyes, join, lambda *a: (True, "All there.", None), []
            good = story.finish("job-interview", said.append); m = meme.load("job-interview"); out({"good": good, "said": said, "place": m["place"], "clips": len(list((meme.WORK/"job-interview/s1").glob("take_t*.mp4"))), "q": (T/"whole").read_text()})''', "cats")
        ok("a table that looks cheap in the finished video leads to a better room and a new version of the scene", r["good"] and "heavy table" in r["place"] and r["clips"] == 2 and any("looks cheap" in x for x in r["said"]), r); ok("the finished video is asked the same", "heavy table" in r["q"], r["q"])

    # --- what the channels have told already ---
    @part("told already")
    def _():
        cat(); films("sang", caption="The cat sells umbrellas in the desert", title="Sunny Business", logline="Nobody buys one until the cat makes it rain."); r = drive('''
            S = {**json.loads((T/"story.json").read_text()), "truth": "it is true", "share": "to a friend"}; said, asked, W = [], [], meme.WORK/"ideas.json"
            def find(*got, f=lambda: brain.think(say=said.append), fixed=()):
                for x in (said, asked, told): x.clear()
                W.unlink(missing_ok=True)
                def ask(p, *a, **k):
                    asked.append(p); now = fixed if "STORIES TO FIX" in p or "JUDGE" in p and "Mended" in p.split("IDEAS\\n")[-1] else got
                    if "You are the JUDGE" in p: return [{"n": n, "marks": {x: m for x in brain.TESTS}, "problem": "p", "fix": "f", **more} for n, (_, m, more) in enumerate(now)]
                    return {"best": [0, 1, 2]} if "hard to amuse" in p else {"scene": 4, "line": "Fine."} if "LAST spoken line" in p else [{**S, "caption": c} for c, *_ in now]
                brain.ask = ask; f(); return [x["caption"] for x in brain.read(W, [])]
            same = {"repeats": ["The cat sells umbrellas in the desert"]}; r = {}
            r["title"] = [find(("The cat has a dry shop", 8, same), ("The cat sells sand in the desert", 8, {"repeats": []})), said[:], ["- \\"The cat sells umbrellas in the desert\\" (" in p for p in asked]]
            r["silent"] = [find(("The cat sells umbrellas in the desert!", 8, {}), ("The cat is a nurse", 8, {}), ("The cat is a pilot", 8, {"repeats": "The cat is a king"})), said[:]]
            r["twice"] = [find(("The cat has a bakery", 8, {}), ("Bread is boring", 9, {"repeats": ["The cat has a bakery"]}))]
            r["weak"] = [find(("The cat has a dry shop", 4, same), ("The cat is a nurse", 4, {}), fixed=(("Mended nurse", 9, {}), ("Mended shop", 9, same))), sum("STORIES TO FIX" in p for p in asked), [p.split("STORIES TO FIX")[1].count("dry shop") for p in asked if "STORIES TO FIX" in p]]
            r["mine"] = [find(("The cat has a dry shop", 8, same), f=lambda: brain.complete("a cat with umbrellas", said.append)), told[:], said[:], "make it all the same" in asked[0] and "Do not bring them again" not in asked[0]]
            find(("The cat has a dry shop", 4, same), fixed=(("Mended", 9, same),), f=lambda: story.idea("a cat with umbrellas", said.append)); r["quick"] = ["mended" in meme.ids(), told[:], said[-3:], [w for p in asked for w in ("Do not bring them again", "make it all the same") if w in p]]
            def gone(): W.write_text(json.dumps([{**S, "caption": "The cat is a king"}])); a = brain.ask; brain.ask = lambda p, *x, **k: (W.write_text("[]"), a(p, *x, **k))[1]; brain.think(say=said.append)
            r["gone"] = find(("The cat is a nurse", 8, {}), f=gone)
            r["new"] = [find(("The cat is a nurse", 8, {}), f=lambda: brain.complete("a cat in a hospital", said.append)), told[:]]; out(r)''', "cats")
        name = json.loads((T/"studio/channels/history/channel.json").read_text())["name"]; line = f'Judge: left out "The cat has a dry shop". It is the same story as "The cat sells umbrellas in the desert" on {name}.'; sent = f'Your idea "a cat with umbrellas" goes on, but there is a video about it already: "Sunny Business" on {name}.'
        ok("a funny story that another channel told under another title is left out, one in the same place stays", r["title"][0] == ["The cat sells sand in the desert"] and line in r["title"][1] and all(r["title"][2]), r["title"])
        ok("the same title is left out also when the judge says nothing, and an unknown name throws nothing away", r["silent"][0] == ["The cat is a nurse", "The cat is a pilot"], r["silent"])
        ok("of two stories with one joke only the better one stays", r["twice"][0] == ["Bread is boring"], r["twice"])
        ok("a story that was told is not repaired, and a repaired one is looked at again", r["weak"] == [["Mended nurse"], 1, [0]], r["weak"])
        ok("the owner's own story is made all the same, and the owner reads once that there is a video", r["mine"][0] == ["The cat has a dry shop"] and r["mine"][1] == [sent] and sent in r["mine"][2] and r["quick"][:2] == [True, [sent]] and r["quick"][2][:2] == [sent, "STORY mended"], (r["mine"], r["quick"]))
        ok("its writers hear that they may tell it again, only the judges read the usual words", r["mine"][3] and r["quick"][3] == ["make it all the same"]*3+["Do not bring them again", "make it all the same", "Do not bring them again"], r["quick"][3])
        ok("an idea that the owner takes away while the writer works does not come back", r["gone"] == ["The cat is a nurse"], r["gone"])
        ok("a new story of the owner brings no such message", r["new"] == [["The cat is a nurse"], []], r["new"])
        (S/"queue/doctor-cat.json").write_text(json.dumps({**STORY, "caption": "Doctor cat", "title": "Next, please"})); c, o = run("brain.py", "complete", "--", "a cat is a doctor"); x = load(S/"work/chat.json", {"said": []})["said"]
        ok("the message stands in the chat of the app", c == 0 and len(x) == 1 and f'"Next, please" on {load(S/"channel.json")["name"]}.' in x[0]["text"] and x[0]["text"] in o, (c, o, x))

    # --- the team ---
    TEAM = "brain.think = lambda **k: None; company.planned = lambda: []; story.fresh = lambda i, m: True\n"
    AGAIN = '(meme.WORK/"rest.json").unlink(missing_ok=True); '
    @part("0 weak film")
    def _():
        films("a-film"); r = drive(TEAM+f'''
n, seen = [], []
def weak(i, say): n.append(i); meme.needs_owner(i, "2 pictures are still not clear enough. The first one: the hose is thin"); return False
story.finish = weak; need = meme.WORK/"a-film/needs-you"
for _ in range(4): {AGAIN}company.one(); company.one(); seen.append([len(n), need.exists(), sum("could not make" in t for t in told)])
out({{"seen": seen, "need": need.read_text() if need.exists() else "", "said": [x["what"] for x in brain.read(company.DIARY, [])], "left": (meme.WORK/"a-film/tries.json").exists()}})''')
        ok("a film that the checker does not pass goes on by itself, twice, and only then the owner is asked", r["seen"] == [[1, False, 0], [2, False, 0], [3, True, 1], [3, True, 1]] and "hose is thin" in r["need"] and not r["left"], r)
        ok("the diary says that it goes on by itself", any("goes on by itself" in x and "hose" in x for x in r["said"]), r["said"])

    @part("1 team offline")
    def _():
        films("a-film", "b-film", "c-film"); down("API Error: Connection error."); r = drive(TEAM+f'''
for _ in range(5): {AGAIN}company.one()
bad = [f.name for i in meme.ids() for f in (meme.WORK/i).glob("*") if f.name in ("needs-you", "tries.json")]; d = [x["what"] for x in brain.read(company.DIARY, [])]; rest = brain.read(meme.WORK/"rest.json", {{}}).get("claude", 0)-time.time()
(T/"down").unlink(); {AGAIN}company.one(); out({{"bad": bad, "diary": d, "rest": rest, "told": told, "q": len((T/"asked").read_text().splitlines())}})''')
        ok("without internet the team loses no film and asks for nothing", r["bad"] == [] and 200 <= r["rest"] <= 330 and r["told"] == [], r); ok("the diary says it once, not at every try", len(r["diary"]) <= 3 and sum("internet" in x for x in r["diary"]) == 1, r["diary"])
        ok("and it goes on when Claude answers again", r["q"] > 6, r["q"])

    @part("1 line of the app")
    def _():
        films("a-film", "b-film", "c-film"); down("API Error: Connection error."); r = drive('''
            import app
            for i in ("a-film", "b-film", "c-film"): app.start("make", "history", i, ["story.py", "finish", i], i)
            time.sleep(4); x = [[j["about"], j["state"], (j["lines"] or [""])[-1]] for j in app.jobs()]; line = [j["about"] for j in brain.read(app.LINE, [])]
            [app.stop(j["id"]) for l in ("a", "b") for j in app.jobs() if j["state"] in ("waiting", "working")]; time.sleep(1); out({"jobs": x, "line": line})''')
        ok("without internet the line of the app keeps all its films, the first one says that it waits", r["line"] == ["a-film", "b-film", "c-film"] and [x[1] for x in r["jobs"]] == ["working", "waiting", "waiting"] and "I go on by myself" in r["jobs"][0][2], r)

    @part("12 team plan")
    def _():
        down("You've hit your 5-hour limit · resets 2:40am"); r = drive('''
            real, base = time.time, datetime.datetime.combine(datetime.date.today()+datetime.timedelta(days=1), datetime.time(2, 11)).timestamp(); t = [base]; time.time = lambda: t[0]
            n = lambda: len((T/"asked").read_text().splitlines()); at = lambda h, m: t.__setitem__(0, base+((h-2)*60+m-11)*60)
            company.one(); rest = brain.read(meme.WORK/"rest.json", {}); a = n(); at(2, 41); company.one(); b = n(); at(2, 43); (T/"down").unlink(); company.one()
            out({"claude": (rest.get("claude", 0)-base)/60, "others": [k for k, v in rest.items() if k != "claude" and v > base], "n": [a, b, n()], "found": (meme.ROOT/"brain/research.json").exists(), "ideas": len(brain.read(meme.WORK/"ideas.json", [])), "said": [x["what"] for x in brain.read(company.DIARY, [])]})''', "cats")
        ok("the team rests until the plan is new, not an hour and not a day", abs(r["claude"]-31) < 1.1 and r["others"] == [] and r["n"][0] == r["n"][1] == 1, r); ok("then the research is tried again and stories are written", r["found"] and r["ideas"] > 0, r); ok("the diary says when it goes on", any("at 2:4" in x for x in r["said"]), r["said"])

    @part("12 picked")
    def _():
        (S/"work").mkdir(exist_ok=True); (S/"work/picked.json").write_text(json.dumps([{"caption": "Rough one", "action": "The cat sits on the form."}, {"caption": "Rough two", "action": "The cat eats the form."}])); down("API Error: Connection error.")
        r = drive('company.one(); a = brain.read(auto.PICKED, []); x = company.resting("picked"); (T/"down").unlink(); (meme.WORK/"rest.json").unlink(missing_ok=True); company.one(); out([[y["caption"] for y in a], x, auto.PICKED.exists(), len(brain.read(meme.WORK/"ideas.json", []))])', "cats")
        ok("what the owner picked stays when Claude gives no answer, and is written later", r[:3] == [["Rough one", "Rough two"], False, False] and r[3] >= 2, r)

    @part("9 line after a restart")
    def _():
        real = (S/"app.py").read_text(); (S/"app.py").write_text(f'''import fcntl, sys, time
h = open("work/app.lock", "w"); fcntl.flock(h, fcntl.LOCK_EX); open({str(T/"visits")!r}, "a").write(" ".join(sys.argv[1:])+"\\n"); print("the app says hello", flush=True); time.sleep(3)''')
        try:
            r = drive('''
                n = lambda: len((T/"visits").read_text().splitlines()) if (T/"visits").exists() else 0
                company.wake = lambda: None; company.tick(); time.sleep(.5); a = n(); brain.write(company.HOME/"line.json", []); company.tick(); time.sleep(.5); b = n()
                brain.write(company.HOME/"line.json", [{"lane": "make", "about": "x"}, {"lane": "make", "about": "y"}]); company.tick(); time.sleep(1); c = n(); company.tick(); time.sleep(.7); out([a, b, c, n(), (T/"visits").read_text(), (company.HOME/"app.log").read_text()])''')
        finally: (S/"app.py").write_text(real)
        ok("one look of the team starts the waiting line of the app, once, and nothing when it is empty", r[:4] == [0, 0, 1, 1] and r[4] == "--serve\n" and "hello" in r[5], r)

    @part("16 new program")
    def _():
        films("a-film", "b-film", "c-film"); code = TEAM+'''
made = []; story.finish = lambda i, say: made.append(i) or (len(made) == 1 and TOUCH and Path("zz_new.py").write_text("x = 1")) and False or ready(i)
company.one(); out(made)'''
        a = drive(code.replace("TOUCH", "True")); b = drive(code.replace("TOUCH", "False")); (S/"zz_new.py").unlink(missing_ok=True); ok("a worker with an old program ends after its video, and the next one goes on", (a, b) == (["a-film"], ["b-film", "c-film"]), (a, b))

    @part("19 nearest day")
    def _():
        films("a-long-film-1", "a-long-film-2", "b-long-film-3"); films("x-short-1", "y-short-2", "z-short-3", quick=True)
        r = drive('''
            real = growth.now(); growth.now = lambda: real.replace(hour=8, minute=0); story.fresh = lambda i, m: True
            vs = [{"id": i, "state": auto.state(i), "plan": {}, "yt": {}, "ys": {}, "quick": meme.load(i).get("quick") is True} for i in meme.ids()]; due = growth.due("history", vs); a = company.to_make()
            same = [k for k in due if sum(v[:10] == due[k][:10] for v in due.values()) > 1]; begun = [i for i in a if i in same][-1] if same else a[0]
            (meme.WORK/begun).mkdir(parents=True, exist_ok=True); (meme.WORK/begun/"facts.json").write_text("{}"); b = company.to_make(); last = b[-1]; (meme.WORK/last).mkdir(parents=True, exist_ok=True); (meme.WORK/last/"facts.json").write_text("{}")
            out({"a": a, "due": due, "begun": begun, "b": b, "c": company.to_make(), "last": last})'''); day = lambda i: r["due"][i][:10]
        ok("the video with the nearest planned day is made first", [day(i) for i in r["a"]] == sorted(day(i) for i in r["a"]) and r["a"] != sorted(r["a"]) and len(r["a"]) == 6, r)
        ok("a half finished one goes first only within its own day", next(i for i in r["b"] if day(i) == day(r["begun"])) == r["begun"] and r["c"][0] != r["last"] and [day(i) for i in r["c"]] == [day(i) for i in r["b"]], r)

    @part("20 slow channel")
    def _():
        (T/"one.py").write_text(f'''import json, os, time
n = os.environ["MEME_CHANNEL"]
def note(w): open({str(T/"visits")!r}, "a").write(json.dumps([n, w, time.time()])+"\\n")
note("in"); time.sleep(3.2 if n == "slow" else .3); note("out")''')
        code = PRE+f'''
channels.active = lambda: ["slow", "quick", "third"]; real = subprocess.run
company.subprocess = type("s", (), {{**vars(subprocess), "run": staticmethod(lambda cmd, **k: real([sys.executable, {str(T/"one.py")!r}] if cmd[-1] == "one" else cmd, **k))}}); company.work()'''
        def look():
            v = [json.loads(l) for l in (T/"visits").read_text().splitlines()]; now, most, twice = [], 0, False
            for n, w, t in sorted(v, key=lambda x: x[2]):
                if w == "in": twice |= n in now; now.append(n); most = max(most, len(now))
                elif n in now: now.remove(n)
            slow = next(x[2] for x in v if x[:2] == ["slow", "out"]); return most, twice, sum(x[0] == "quick" and x[1] == "in" and x[2] < slow for x in v), sum(x[0] == "third" and x[1] == "in" and x[2] < slow for x in v), v
        ps = []
        for _ in range(4): ps.append(begin("-c", code)); time.sleep(.75)
        errs = [end(p)[1] for p in ps]; most, twice, quick, third, v = look(); ok("a quick channel is visited at the next tick, while a slow one still works", quick >= 2 and third >= 2, (quick, third, v, errs)); ok("never two workers for one channel, never three at once", most == 2 and not twice, (most, twice, v))
        (T/"visits").unlink(); p = begin("-c", code); time.sleep(1.3); os.kill(p.pid, 9); q = begin("-c", code); end(p); end(q); time.sleep(2.2); most, twice, *_, v = look(); ok("also when only the starter is stopped, and its worker goes on", most <= 2 and not twice, v)

    @part("21 pause")
    def _():
        films("a-film", "b-film", "c-film"); r = drive(TEAM+'''
made = []; story.finish = lambda i, say: made.append(i) or (meme.WORK/"paused").touch() or ready(i); company.one(); a = len(made); company.one(); (meme.WORK/"paused").unlink(); company.one(); out([a, len(made)])''')
        ok("a paused channel gets no new video, also not in the middle of a round, and goes on after the pause", r == [1, 2], r)

    @part("24 tick")
    def _():
        r = drive('''
            real, did = brain.write, []
            def full(f, x):
                if f.name == "company-beat.json": raise OSError(28, "No space left on device")
                return real(f, x)
            def bad(*a): did.append("team"); raise OSError(28, "No space left on device")
            brain.write, company.wake, publisher.run, youtube.APP, company.tube = full, bad, lambda *a: did.append("buffer") or sys.exit("STOP: a broken file"), Path("company.py"), lambda: did.append("youtube"); why = fails(company.tick); out([did, why])''')
        ok("a look does all its parts, also on a full disk or with a broken file", r == [["team", "buffer", "youtube"], None], r)
        r = drive('f = meme.WORK/"x.json"; brain.write(f, [1]); real = os.fsync\ndef full(*a): raise OSError(28, "No space left on device")\nos.fsync = full; e = fails(brain.write, f, [2]); os.fsync = real; out([e[0], brain.read(f, []), [x.name for x in meme.WORK.glob(".x.json*")]])')
        ok("a full disk leaves the old file whole and no half one beside it", r == ["OSError", [1], []], r)

    @part("24 broken file")
    def _():
        films("b-film"); (HQ/"a-broken.json").write_text("{"); r = drive(TEAM.replace("company.planned = lambda: []; ", "")+"made = []; story.finish = lambda i, say: made.append(i) or ready(i); company.one(); out(made)")
        ok("a broken file of one video does not stop the others of its channel", r == ["b-film"], r)
        films("c-film"); r = drive(TEAM+"there = meme.ids; meme.ids = lambda *a: there(*a) if a else ['gone', *there()]; out(company.to_make())"); ok("neither does one that is thrown away at this moment", r == ["c-film"], r)

    @part("36 camel")
    def _():
        r = drive('''
            j = {"average": 9.0, "marks": {"x": 9}}; x = lambda c, a, **k: {"kind": "film", "caption": c, "title": c, "logline": "l", "action": "a", "judge": {**j, "average": a}, **k}
            company.planned = lambda: ["film", "film"]; brain.write(meme.WORK/"ideas.json", [x("The camel", 9.5, missing=["camel"]), x("The sheep", 8.0, missing=[])]); company.choose(); a = meme.ids(); b = [y["caption"] for y in brain.read(meme.WORK/"ideas.json", [])]
            n = []; brain.think = lambda **k: n.append(1); story.finish = lambda i, say: ready(i); story.fresh = lambda i, m: True; company.one(); out([a, b, len(n)])''')
        ok("an idea that the program can not draw is not chosen, another one is, and the team looks for more", r == [["the-sheep"], ["The camel"], 1], r)

    @part("47 old step")
    def _():
        other, worker = subprocess.Popen(["sleep", "30"]), subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "company.py", "one"])
        r = drive(f'''
            f = company.HOME/"company-now-history.json"; seen = []
            for p in ({other.pid}, {worker.pid}): brain.write(f, {{"pid": p, "who": "Judge", "what": "2 of 8 stories passed the judge.", "channel": "history", "since": 1}}); seen.append(len(company.state()["all"]))
            out(seen)'''); other.kill(); worker.kill(); other.wait(); worker.wait(); ok("the step of a dead worker is not shown when another program has its number now", r == [0, 1], r)
        cat(); (S/"work").mkdir(exist_ok=True); h = open(S/"work/auto.lock", "w"); fcntl.flock(h, fcntl.LOCK_EX)
        p = begin("-c", PRE+'company.doing("Judge", "2 of 8 stories passed the judge."); print("on", flush=True); i, h = company.grab(); print(i, flush=True)', ch="cats"); p.stdout.readline(); p.stdout.readline(); time.sleep(1); x = load(S/"work/company-now-cats.json", {}); h.close(); c, o = end(p)
        ok("the team says that it waits for another video", x.get("what") == "Waits for the other video." and "job-interview" in o, (x, o))

    @part("48 other copy")
    def _():
        L = T/"Library/LaunchAgents"; L.mkdir(parents=True); o_ = T/"other/memes"; o_.mkdir(parents=True, exist_ok=True); [(o_/x).touch() for x in ("company.py", "auto.py")]; bad = []
        for prog, label in (("company.py", "local.meme-studio.company"), ("auto.py", "local.meme-studio.nightly")):
            f = L/f"{label}.plist"; mine = plistlib.dumps({"Label": label, "WorkingDirectory": str(o_), "ProgramArguments": [sys.executable, str(o_/prog), "tick"]})
            for loaded in (False, True):          # the start file is here, or only the scheduler of the Mac knows it (a copy with another home folder)
                f.unlink(missing_ok=True); (T/"loaded").unlink(missing_ok=True); (T/"launch").unlink(missing_ok=True)
                (T/"loaded").write_text(f"gui/501/{label} = {{\n\tpath = {f}\n\targuments = {{\n\t\t{sys.executable}\n\t\t{o_/prog}\n\t\ttick\n\t}}\n\tworking directory = {o_}\n}}") if loaded else f.write_bytes(mine)
                for a in ("on", "off"):
                    c, o = run(prog, a); did = (T/"launch").read_text() if (T/"launch").exists() else ""
                    if not c or "another copy" not in o or "boot" in did or "kick" in did or not loaded and (not f.exists() or f.read_bytes() != mine): bad.append((prog, loaded, a, c, o[-200:], did))
        ok("a second copy can not switch the real team or the night job on or off, and says why", bad == [], bad); (T/"loaded").unlink(missing_ok=True)
        f = L/"local.meme-studio.company.plist"; f.write_bytes(plistlib.dumps({"WorkingDirectory": str(o_), "ProgramArguments": [sys.executable, str(o_/"company.py"), "tick"]})); a = drive("out(company.open_())")
        f.write_bytes(plistlib.dumps({"WorkingDirectory": str(T/"gone"), "ProgramArguments": [sys.executable, str(T/"gone/company.py"), "tick"]})); c, o = run("company.py", "off"); gone = c == 0 and not f.exists()
        f.write_bytes(plistlib.dumps({"WorkingDirectory": str(S), "ProgramArguments": [sys.executable, str(S/"company.py"), "tick"]})); b = drive("out(company.open_())"); c, o = run("company.py", "off")
        ok("the own team can be switched off, and one whose folder is gone too", gone and c == 0 and not f.exists() and (a, b) == (False, True), (gone, c, o, a, b))
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res) or not res)
