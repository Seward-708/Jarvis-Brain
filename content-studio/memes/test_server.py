#!/usr/bin/env python3
"""Tests the server of Channel Studio with real servers in temporary copies: there is always one, nothing in the line gets lost, every end has its reason, and after an update the new program runs."""
import ast, concurrent.futures, fcntl, http.client, json, os, re, shutil, signal, socket, subprocess, sys, tempfile, threading, time, traceback
from pathlib import Path
for x in (signal.SIGINT, signal.SIGHUP): signal.signal(x, signal.default_int_handler if x == signal.SIGINT else signal.SIG_DFL)      # also when this test runs in the background: the servers must feel both
SRC, T, PY = Path(__file__).resolve().parent, Path(tempfile.mkdtemp(prefix="servertest_")).resolve(), sys.executable

# --- one copy with stand-ins. The maker of a film holds it like the real one, ends like a real drawing, and otherwise does what the file act/FILM says
MAKER = """
if __name__ == "__main__":
    import signal
    i, D = sys.argv[-1], Path(os.environ["ACT"])
    def act():
        if not D.exists(): sys.exit(1)            # the test is over
        return (D/i).read_text() if (D/i).exists() else "wait"
    def off(*a): signal.signal(signal.SIGTERM, signal.SIG_IGN); raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, off)
    lock = claim(i)
    if not lock: print("The team is making this video already."); sys.exit(0)
    with open(D/"made", "a") as h: h.write(f"{i} {os.getpid()}\\n")
    try:
        print(f"Animator: drawing {i}.", flush=True)
        if act() == "deaf": signal.signal(signal.SIGTERM, signal.SIG_IGN)
        while act() in ("wait", "slow", "deaf"): time.sleep(.02)
        if act() == "killed": subprocess.Popen(["sleep", "40"]); os.kill(os.getpid(), 9)      # a helper stays behind and holds the pipe
        if act() == "fault": raise KeyError("shots")
        if act() == "asks": meme.needs_owner(i, "One picture is not right yet. Look at it at 0:21, then press Try again."); meme.die("shot 4: scale 0.92 differs from the claim, redraw with arc(40)")
        if act() == "bad": meme.die("Six moments are not clear enough yet, the first one at 0:21.")
        print("The video is ready.", flush=True)
    except KeyboardInterrupt:
        if act() == "slow": time.sleep(3)
        raise
"""
FIRST, FILMS = T/"first", ("film-0", "film-1", "film-2"); S0 = FIRST/"studio/memes"
shutil.copytree(SRC, S0, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*", "three.js", "test_*", "history"))
for f in (S0/"queue").glob("*.json"):
    if f.stem not in {"last-day", "meeting"}: f.unlink()
(S0/"story.py").write_text((S0/"story.py").read_text().split('\nif __name__ == "__main__":')[0]+"\n"+MAKER)
(FIRST/"bin").mkdir(); (FIRST/"act").mkdir(); (FIRST/"lame").mkdir()
for x, body in (("open", "exit 0"), ("claude", "exit 1"), ("hermes", "exit 0"), ("caffeinate", 'echo "$@" >> "$ACT/awake"'), ("browser", 'echo "$@" >> "$ACT/shown"')):
    (FIRST/"bin"/x).write_text(f"#!/bin/sh\n{body}\n"); (FIRST/"bin"/x).chmod(0o755)
# a Mac that answers as it did in the log, a Mac that slept, and the window of the app
(FIRST/"lame/sitecustomize.py").write_text("import os, time\nreal, A = time.time, os.environ.get('ACT', '')+'/'\ndef no(*a): raise PermissionError(1, 'Operation not permitted')\nif os.environ.get('LAME') == 'kill': os.killpg = no\nif os.environ.get('LAME') == 'slept': time.time = lambda: real()+(600 if os.path.exists(A+'slept') else 0)\n")
(FIRST/"lame/webview.py").write_text("import os, time\ndef create_window(name, url, **k): open(os.environ['ACT']+'/shown', 'a').write(url+'\\n')\ndef start():\n    while os.path.isdir(os.environ['ACT']) and not os.path.exists(os.environ['ACT']+'/closed'): time.sleep(.05)\n")
(S0/"config.local.json").write_text(json.dumps({"reviewer": "claude", "ltx": "/bin/false", "model": "/m"}))
subprocess.run([PY, "-B", "-c", "import growth; growth.open_channel('history')"], cwd=S0, env={**os.environ, "HOME": str(FIRST)}, check=True, stdout=subprocess.DEVNULL)
Q0 = FIRST/"studio/channels/history/queue"; [f.unlink() for f in Q0.glob("*.json")]
NEW = {"kind": "film", "description": "x"*30, "logline": "y"*30}
for k, i in enumerate(FILMS): (Q0/f"{i}.json").write_text(json.dumps({**NEW, "caption": f"Film number {k}", "title": f"Film number {k}"}))
BOXES, TIME = [], r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d"


def until(f, s=20):
    """The first true answer of f, asked again and again for some seconds."""
    end = time.monotonic()+s
    while True:
        try: x = f()
        except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration, http.client.HTTPException): x = None
        if x or time.monotonic() > end: return x
        time.sleep(.03)


def living(pid):
    """Runs, and is not only a name in the list of dead programs."""
    s = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip(); return bool(s) and s[0] != "Z"


class Box:
    """A copy of its own, with its own entrance and its own servers. The films given are put into the line, the first one runs.
    pace makes the waits of the server shorter: with .02 it ends by itself after 3 seconds without a job and without a question."""
    def __init__(self, name, *films, pace=".1", **env):
        self.t = T/name; shutil.copytree(FIRST, self.t); self.s, self.act, self.srv, self.key = self.t/"studio/memes", self.t/"act", [], ""; self.work, self.film = self.s/"work", self.t/"studio/channels/history/work"; BOXES.append(self); self.work.mkdir(exist_ok=True)
        with socket.socket() as x: x.bind(("127.0.0.1", 0)); self.port = x.getsockname()[1]
        self.env = {**os.environ, "HOME": str(self.t), "ACT": str(self.act), "PATH": f"{self.t}/bin:{os.environ['PATH']}", "TMPDIR": str(self.t), "BROWSER": f"{self.t}/bin/browser %s", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(self.t/"lame"), "STUDIO_PACE": pace, **env}
        if films: self.start(); self.ask(*films)
    def ask(self, *films): [self.do("finish", id=i) for i in films]; until(lambda: self.running(films[0]) and self.made(films[0]))
    def run(self, *a, **env): return subprocess.Popen([PY, "-B", "app.py", "--port", str(self.port), *a], cwd=self.s, stdin=subprocess.DEVNULL, stdout=open(self.work/"app.log", "a"), stderr=subprocess.STDOUT, env={**self.env, **env}, start_new_session=True)
    def start(self, wait=True, **env):
        p = self.run("--serve", **env); self.srv.append(p)
        if wait: until(self.ready)
        return p
    def ready(self): self.key = json.loads((self.work/"app.json").read_text())["key"]; return self.get("/data")
    def get(self, path, key=None, timeout=20):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout); c.request("GET", path, headers={"X-Key": self.key if key is None else key}); r = c.getresponse(); b = r.read(); c.close()
        return json.loads(b) if r.status == 200 and b[:1] in b"{[" else b if r.status == 200 else r.status
    def do(self, what, **q):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60); c.request("POST", "/do", json.dumps({"do": what, "channel": "history", **q}), {"X-Key": self.key}); r = c.getresponse(); b = r.read(); c.close(); return json.loads(b) if b[:1] == b"{" else {"ok": False, "why": b.decode()}
    def end(self, sig=signal.SIGTERM):
        p = self.srv[-1]; p.send_signal(sig)
        try: return p.wait(15)
        except subprocess.TimeoutExpired: p.kill(); return "did not end"
    def says(self, i, what): (self.act/i).write_text(what)
    def line(self): return json.loads((self.work/"line.json").read_text())
    def names(self): return [j["about"] for j in self.line()]
    def jobs(self, state=None): return [j for j in self.get("/data")["jobs"] if state in (None, j["state"])]
    def row(self, i, *state): return next((j for j in self.jobs() if j["about"] == i and j["state"] in state), None)
    def running(self, i): return next((j["pid"] for j in self.line() if j["about"] == i and j["pid"] and living(j["pid"])), 0)
    def made(self, i=None): f = self.act/"made"; return [l.split()[0] for l in f.read_text().splitlines() if i in (None, l.split()[0])] if f.exists() else []
    def log(self): return (self.work/"app.log").read_text()
    def told(self): f = self.work/"chat.json"; return [x["text"] for x in json.loads(f.read_text())["said"]] if f.exists() else []
    def servers(self): return [int(l.split()[0]) for l in subprocess.run(["ps", "-ww", "-A", "-o", "pid=", "-o", "stat=", "-o", "command="], capture_output=True, text=True).stdout.splitlines() if "app.py" in l and str(self.port) in l and "--serve" in l and l.split()[1][0] != "Z"]
    def inside(self, code):
        """Runs a few lines inside this copy, without a server. The last line it prints is its answer."""
        r = subprocess.run([PY, "-B", "-c", "import json, os, threading, time, datetime, signal\nimport app\n"+code], cwd=self.s, env=self.env, capture_output=True, text=True, timeout=60)
        try: return json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError): return {"error": (r.stderr or r.stdout)[-600:]}


res, L = [], threading.Lock()
def ok(name, cond, info=""):
    with L: res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:600]}"), flush=True)


# --- nothing gets lost ---
def restarts():
    b, n = Box("ends", *FILMS), 0
    for _ in range(10): b.end(); b.start(); n += bool(until(lambda: b.running("film-0"), 8))
    J = b.jobs(); ok("ten restarts: the film that ran goes on each time, and the others still wait", n == 10 and b.names() == [*FILMS] and [(j["about"], j["state"]) for j in J] == [("film-0", "working"), ("film-1", "waiting"), ("film-2", "waiting")], (n, b.names(), [(j["about"], j["state"]) for j in J]))


def shutdown():
    b = Box("off", *FILMS); p = b.running("film-0"); p and os.killpg(p, signal.SIGTERM); until(lambda: not living(p)); time.sleep(.4)
    now = b.names(), [(j["about"], j["state"]) for j in b.jobs()]; b.end(); b.start(); r = until(lambda: b.running("film-0"), 8); J = b.jobs()
    ok("the Mac shuts down, the job ends a moment before the app: nothing new starts, and all three go on, the same film first", now[0] == [*FILMS] and r and b.names() == [*FILMS] and not b.made("film-1") and not [j for j in J if j["state"] in ("failed", "stopped")], (now, b.names(), [(j["about"], j["state"]) for j in J]))
    ok("no line for the owner has a word of Python", not any(w in l for j in J for l in j["lines"] for w in ("KeyboardInterrupt", "Traceback")), [j["lines"] for j in J])


def ended():
    b = Box("signal", *FILMS, pace=".02"); n = 0
    for k in range(4):
        until(lambda: len(b.made()) > k); p = b.running("film-0"); p and os.killpg(p, signal.SIGTERM); n += bool(until(lambda: b.running("film-0") not in (0, p), 8))
    b.says("film-0", "done"); ok("a job that somebody ends goes on by itself after a pause, as often as it needs, and the next one waits for it", n == 4 and until(lambda: b.made("film-1")) and b.made()[:6] == ["film-0"]*5+["film-1"] and b.row("film-0", "done"), (n, b.made(), b.names()))
    b.says("film-1", "killed"); r = until(lambda: b.row("film-1", "failed")); ok("a job that dies three times stops, the owner reads why, and the next film goes on", r and len(b.made("film-1")) == 3 and "Try again" in r["lines"][-1] and until(lambda: b.running("film-2")), (r, b.made(), b.names()))


def crashes():
    b = Box("crash", *FILMS)
    for n in range(3): b.srv[-1].kill(); b.srv[-1].wait(); b.start(); until(lambda: len(b.made()) == n+2, 12)      # the maker really began again
    r, f = b.row("film-0", "failed"), b.film/"film-0/needs-you"; ok("the app died three times during a film: the owner sees it with the reason and Try again, and the others go on", r and r["lines"][-1] == "The app ended three times during this film. Press Try again." and f.exists() and f.read_text() == r["lines"][-1] and b.running("film-1") and b.names() == ["film-1", "film-2"], (r, b.names()))
    ok("the log tells that the server was cut off, each time", len(re.findall(TIME+".*was cut off", b.log())) == 3, b.log()[-400:])
    ok("one message says so", len([t for t in b.told() if "Film number 0" in t and "ended three times" in t]) == 1, b.told())
    a = b.do("make", id="film-0"); ok("Try again puts it back into the line, counted from the start", a["ok"] and not f.exists() and next(j for j in b.line() if j["about"] == "film-0").get("again") == 0, (a, b.names()))


def orphan():
    b = Box("orphan"); b.says("film-0", "slow"); b.start(); b.ask("film-0", "film-1"); p = b.running("film-0"); b.srv[-1].kill(); b.srv[-1].wait(); b.start()
    r = until(lambda: b.running("film-0") not in (0, p) and b.running("film-0"), 12); time.sleep(.3); ok("the app died, its job still needs a moment to end: the film waits for that and is not taken for finished", r and b.made() == ["film-0"]*2 and not b.row("film-0", "done") and b.names() == ["film-0", "film-1"], (b.made(), b.names(), [(j["about"], j["state"]) for j in b.jobs()]))


def full():
    b = Box("full"); (b.s/"brain.py").write_text((b.s/"brain.py").read_text()+"\n\n_write = write\ndef write(f, x):\n    if (meme.Path(os.environ['ACT'])/'full').exists() and f.name in ('jobs.json', 'line.json'): raise OSError(28, 'No space left on device')\n    _write(f, x)\n")
    b.start(); b.ask(*FILMS); b.says("full", ""); b.says("film-0", "done"); one = until(lambda: b.made("film-1"), 8); (b.act/"full").unlink(); again = until(lambda: b.names() == ["film-1", "film-2"], 5); b.says("film-1", "done")
    ok("as soon as there is room again, the saved line is written by itself", again, b.names())
    ok("the disk is full when a film ends: the next one starts, and the line is right again later", one and until(lambda: b.running("film-2"), 8) and b.names() == ["film-2"], (b.made(), b.names()))


def taken_out():
    b = Box("out", *FILMS); w = b.row("film-1", "waiting"); a = b.do("stop", job=w["id"]); r = b.row("film-1", "stopped")
    ok("Stop on a waiting film leaves a row and a line with the time in the log", a["ok"] and r and r["lines"][-1] == "Taken out of the line by you." and b.names() == ["film-0", "film-2"] and re.search(TIME+".*out of the line.*Film number 1", b.log()), (a, r, b.log()[-300:]))
    b.says("film-0", "done"); until(lambda: b.running("film-2")); b.end(); b.start(); until(lambda: b.running("film-2")); ok("and nobody makes it, also after a restart", not b.made("film-1") and b.names() == ["film-2"] and b.row("film-1", "stopped"), (b.made(), b.names()))


def deaf():
    b = Box("deaf", pace=".02"); b.says("film-0", "deaf"); b.start(); b.ask("film-0", "film-1"); b.do("stop", job=b.row("film-0", "working")["id"]); ok("Stop on a job that does not listen: a minute later it is ended for good, and the next one starts", until(lambda: b.running("film-1"), 8) and b.row("film-0", "stopped"), [(j["about"], j["state"]) for j in b.jobs()])


def messages():
    b = Box("told", pace=".02"); b.says("film-0", "bad"); b.says("film-1", "fault"); b.start(); b.ask(*FILMS); until(lambda: b.running("film-2") and len(b.told()) > 1, 8); t = b.told()
    ok("every film that fails gives one message with its reason", len([x for x in t if "Film number 0" in x and "not clear enough yet, the first one at 0:21" in x and "STOP" not in x]) == 1, t)
    b.says("film-2", "asks"); t = until(lambda: b.jobs() and any("Film number 2" in x for x in b.told()), 8) and b.told(); ok("when the team has left a plain sentence for the owner, the message says that one", len([x for x in t or [] if "Film number 2" in x and "One picture is not right yet" in x and "redraw" not in x]) == 1, t)
    r = b.row("film-1", "failed"); m = [x for x in t if "Film number 1" in x]; ok("a mistake of the program is told in plain words, on the page and in the message", len(m) == 1 and "KeyError" not in m[0] and "Try again" in m[0] and r["lines"][-1] in m[0], (m, r))


def awake():
    b = Box("awake", "film-0"); p = b.running("film-0"); c = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(p)], capture_output=True, text=True).stdout.split()
    ok("the Mac stays awake as long as the job runs, and the job keeps its own command line", until(lambda: f"-i -w {p}" in (b.act/"awake").read_text(), 5) and c[-3:] == ["story.py", "finish", "film-0"] and "caffeinate" not in c[0], c)


# --- the order ---
def order():
    b = Box("days"); (b.film.parent/"queue/z-short.json").write_text(json.dumps({**NEW, "caption": "Short", "title": "Short", "quick": True})); b.start(); b.ask("film-0", "film-2", "film-1", "z-short")
    due = {v["id"]: v["due"] for c in b.get("/data")["channels"] if c["id"] == "history" for v in c["videos"]}; W = b.names()[1:]
    ok("the video that goes out first is made first", all(due.values()) and W == sorted(W, key=due.get) != ["film-2", "film-1", "z-short"] and set(W) == {"film-1", "film-2", "z-short"}, (W, due))
    b.says("film-0", "done"); ok("and the line takes them in this order", until(lambda: b.running(W[0]), 8), b.line())
    r = Box("rule").inside("""
now = datetime.datetime.now().astimezone(); D = lambda n: (now+datetime.timedelta(days=n)).isoformat(); days = {"today": D(.001), "tomorrow": D(1), "later": D(3), "far": D(30)}
app.growth.due = lambda n, vs: days; app.advance = lambda lane: None
for i in ("far", "by-hand", "later", "by-hand-2", "tomorrow", "today"): app.start("make", "history", i, ["story.py", "finish", i], i)
line = lambda: [j["about"] for j in app.WAIT["make"]]
out = [line()]
for j in app.WAIT["make"]:
    if j["about"] == "by-hand-2": j["came"] = time.time()-3*86400
app.start("make", "history", "today-2", ["story.py", "finish", "today-2"], "today"); out.append(line())
def broken(n, vs): raise KeyError("plan")
app.growth.due = broken; app.start("make", "history", "x", ["story.py", "finish", "x"], "x"); app.growth.due = lambda n, vs: {"y": "soon"}; app.start("make", "history", "y", ["story.py", "finish", "y"], "y"); out.append(len(line())); print(json.dumps(out))""")
    ok("a video without a day comes after today and tomorrow, before all that is later", r[0] == ["today", "tomorrow", "by-hand", "by-hand-2", "later", "far"] if isinstance(r, list) else 0, r)
    ok("it never waits for ever: asked for three days ago, it goes before today's", r[1][0] == "by-hand-2" if isinstance(r, list) else 0, r); ok("a plan or a day that can not be read stops nothing", r[2] == 9 if isinstance(r, list) else 0, r)


# --- one server ---
def twins():
    b = Box("two", *FILMS); b.end(); p = [b.run("--serve") for _ in range(3)]; b.srv += p; until(lambda: sum(x.poll() is None for x in p) == 1, 10); until(b.ready); until(lambda: b.running("film-0")); time.sleep(.4)
    ok("three starts at the same moment give one server and one maker", len(b.servers()) == 1 and b.made() == ["film-0"]*2 and b.names() == [*FILMS] and json.loads((b.work/"app.json").read_text())["port"] == b.port, (b.servers(), b.made(), b.names()))


def slow():
    b = Box("slow", *FILMS); note = (b.work/"app.json").read_text(); os.kill(b.srv[0].pid, signal.SIGSTOP); p = b.run("--serve"); w = b.run("--browser"); gone = until(lambda: p.poll() is not None, 6); time.sleep(.5); still = w.poll() is None and not (b.act/"shown").exists(); os.kill(b.srv[0].pid, signal.SIGCONT); b.srv.append(p)
    ok("a server that does not answer is not taken for a dead one: the second one leaves at once", gone and still and len(b.servers()) == 1 and (b.work/"app.json").read_text() == note and "already running" in b.log(), (gone, still, b.servers()))
    ok("the window waits for it and opens its page", until(lambda: w.poll() is not None, 15) is not None and until(lambda: f"127.0.0.1:{b.port}/#{b.key}" in (b.act/"shown").read_text(), 5) and b.made() == ["film-0"], b.made())


def notes():
    b = Box("note"); p = b.run("--no-open"); until(b.ready); p.terminate(); p.wait(15); ok("the key never stands in the log", b.key and not [l for l in b.log().splitlines() if re.match(TIME, l) and b.key in l], b.log()); b.start(); (b.work/"app.json").write_text(json.dumps({"port": 1, "key": "x"*32})); b.end(); ok("the note of another server is never deleted", (b.work/"app.json").exists()); b.start(); b.end(); ok("the own one goes away at the end", not (b.work/"app.json").exists())
    def held():
        with open(b.work/"app.lock", "a") as h:
            try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); return False
            except BlockingIOError: return True
    b.start(); on = held(); b.srv[-1].kill(); b.srv[-1].wait(); ok("work/app.lock is held exactly as long as the server lives, also when it dies: by this the team sees that it must start it", on and until(lambda: not held(), 2), (on, held()))
    r = b.inside("""
import http.client
s = app.Server(("127.0.0.1", 0), app.Handler); threading.Thread(target=s.serve_forever, daemon=True).start(); app.LOCK.acquire()
def ask(k): c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=3); c.request("GET", "/alive", headers={"X-Key": k}); r = c.getresponse(); r.read(); return r.status
print(json.dumps([ask(app.KEY), ask("x"), ask("")]))"""); ok("the question whether it lives is answered at once, also while the app is busy, and only with the key", r == [200, 403, 403], r)


def heals():
    b = Box("window", "film-0"); w = b.run(); shown = until(lambda: (b.act/"shown").read_text(), 8); k = b.key; b.srv[-1].kill(); b.srv[-1].wait(); r = until(lambda: b.get("/data", key=k), 12); b.says("closed", "")
    ok("the server dies while a window is open: it comes back at the same address with the same key, and the film goes on", shown and k in shown and isinstance(r, dict) and until(lambda: b.running("film-0")) and len(b.servers()) == 1 and w.wait(10) == 0, (shown, r if not isinstance(r, dict) else "", b.servers()))


# --- every end has its reason ---
def reasons():
    b = Box("why", pace=".02"); (b.s/"helper.py").write_text((b.s/"helper.py").read_text()+"\n\nclass Oops(dict):\n    def __getitem__(self, k):\n        if (Path(os.environ['ACT'])/'oops').exists(): raise RuntimeError('a fault for the test')\n        return dict.__getitem__(self, k)\nNOW = Oops(NOW)\n"); out = {}
    for n in ("TERM", "HUP", "INT"):
        b.start(); was = len(b.log()); b.end(getattr(signal, "SIG"+n)); out[n] = b.log()[was:]
    ok("TERM, HUP and INT: the log has the reason and the time, once", all(len(re.findall(rf"{TIME}.*{n}", t)) == 1 for n, t in out.items()) and not (b.work/"app.json").exists(), out)
    b.start(); was = len(b.log()); b.says("oops", ""); c = until(lambda: b.srv[-1].poll() is not None, 12) and b.srv[-1].returncode; (b.act/"oops").unlink(); t = b.log()[was:]; ok("a mistake in the program: the same, with the place of the mistake", c and re.search(TIME+".*a fault for the test", t) and "Traceback" in t and not (b.work/"app.json").exists(), (c, t[-300:]))
    b.start(); was = len(b.log()); e = until(lambda: b.srv[-1].poll() is not None, 9); ok("nothing left to do: the same", e and re.search(TIME+".*[Nn]othing left to do", b.log()[was:]), b.log()[was:])


def kill_error():
    # after an update the server of the old program still runs: it knows neither /alive nor the lock, and it gives the new pages to the window
    OLD = """import http.server, json, os, signal, sys
class H(http.server.BaseHTTPRequestHandler):
    log_message = lambda *a: None
    def do_GET(self): good = self.path == "/data" and self.headers.get("X-Key") == "k"*32; b = b'{"now": 1}' if good else b"no"; self.send_response(200 if good else 404); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
s = http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port")+1])), H); json.dump({"port": s.server_port, "key": "k"*32}, open("work/app.json", "w"))
def off(*a): os.unlink("work/app.json"); open("work/line.json", "w").write(json.dumps([{"lane": "make", "channel": "history", "label": "Film number 1", "cmd": ["story.py", "finish", "film-1"], "about": "film-1", "pid": None}])); os._exit(0)
signal.signal(signal.SIGTERM, off); s.serve_forever()
"""
    for how in ("the window", "the install command", "a new server"):
        b = Box("old"+how[2:7].strip()); new = (b.s/"app.py").read_text(); (b.s/"app.py").write_text(OLD); old = subprocess.Popen([PY, "-B", "app.py" if how == "a new server" else str(b.s/"app.py"), "--serve", "--port", str(b.port)], cwd=b.s, env=b.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); until(lambda: (b.work/"app.json").exists()); time.sleep(.3); (b.s/"app.py").write_text(new)
        if how == "a new server": (b.s/"app.py").write_text(new.replace("timeout=20).read()", "timeout=1).read()")); os.kill(old.pid, signal.SIGSTOP); threading.Timer(4, os.kill, (old.pid, signal.SIGCONT)).start()      # the old one is too busy to answer for a while
        w = b.run("--browser") if how == "the window" else b.run("--serve") if how == "a new server" else subprocess.Popen([PY, "-B", "-c", "import app; app.renew()"], cwd=b.s, env=b.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); gone = until(lambda: old.poll() is not None, 30); up = until(b.ready, 30); again = until(lambda: b.made(), 20)
        ok(f"{how} after an update: the old server ends, one new one goes on at the same address and with the line", gone and up and len(b.servers()) == 1 and json.loads((b.work/"app.json").read_text())["port"] == b.port and again == ["film-1"], (gone, bool(up), again, b.log()[-500:])); (b.act/"closed").touch(); [os.kill(p, signal.SIGTERM) for p in b.servers()]; w.poll() is None and (print("window", subprocess.run(["ps", "-o", "pid,etime,stat,args", "-p", str(w.pid)], capture_output=True, text=True).stdout, b.log()[-900:]), w.kill()); old.poll() is None and old.kill()
    b = Box("perm", LAME="kill"); b.start(); b.ask("film-0"); j = b.row("film-0", "working"); a = b.do("stop", job=j["id"]); c = b.end(); ok("macOS does not let the app stop a job that has just ended: Stop answers well, and the end is clean", a["ok"] and c == 0 and not (b.work/"app.json").exists() and "Traceback" not in b.log(), (a, c, b.log()[-300:]))


def full_log():
    r = Box("log").inside("""
import io
class Full(io.StringIO):
    def write(self, x): raise OSError(28, "No space left on device")
def no(f, x): raise OSError(28, "No space left on device")
import sys, builtins
real, was = builtins.open, sys.stdout; app.brain.write = no
builtins.open = lambda f, m="r", *a, **k: Full() if str(f).endswith("app.log") else real(f, m, *a, **k); sys.stdout = Full(); app.advance = lambda l: None; out = []
try: app.start("make", "history", "x", ["story.py", "finish", "film-0"], "film-0"); app.stop(app.WAIT["make"][0]["id"]); out = ["fine", len(app.WAIT["make"]), app.DONE[0]["state"], app.LAST["unsaved"]]
except OSError as e: out = [str(e)]
sys.stdout = was; print(json.dumps(out))"""); ok("the disk is so full that not even the log takes a line: the buttons and the line work on", r == ["fine", 0, "stopped", True], r)


def slept():
    b = Box("slept", LAME="slept"); b.start(); b.says("slept", ""); time.sleep(1.5 if "STUDIO_PACE" in (b.s/"app.py").read_text() else 7); ok("the Mac slept for ten minutes: the server is still there afterwards", b.srv[-1].poll() is None and isinstance(b.get("/data"), dict), b.log()[-200:] if b.srv[-1].poll() is not None else "")


# --- after an update ---
def git(d, *a): r = subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", *a], cwd=d, capture_output=True, text=True, env={**os.environ, "HOME": str(T), "GIT_CONFIG_NOSYSTEM": "1"}); assert not r.returncode, r.stderr; return r.stdout.strip()


def repo(b):
    """The copy becomes a clone with its own place for new versions. Returns a function that puts a new version there."""
    s = b.t/"studio"; (s/".gitignore").write_text("memes/work/\nmemes/config.local.json\nchannels/\n__pycache__/\n"); name = re.search(r"claude/[\w-]+", (b.s/"app.py").read_text())[0]
    git(s, "init", "-q"); git(s, "checkout", "-q", "-b", name); git(s, "add", "-A"); git(s, "commit", "-qm", "one"); git(b.t, "clone", "-q", "--bare", str(s), "home.git"); git(s, "remote", "add", "origin", str(b.t/"home.git")); git(b.t, "clone", "-q", "home.git", "dev"); D = b.t/"dev/memes"
    def new(n):
        f = D/"app.py"; f.write_text(re.sub(r'"hermes": ("v\d+"|HERMES\["state"\])', f'"hermes": "v{n}"', f.read_text(), count=1)); (D/"app/growth.js").write_text((D/"app/growth.js").read_text()+f"\n// v{n}\n"); git(D, "commit", "-qam", f"v{n}"); git(D, "push", "-q", "origin", "HEAD")
    return new


def update():
    b = Box("update", pace=".05"); new = repo(b); b.start(); b.ask("film-0", "film-1"); p, k, was = b.running("film-0"), b.key, b.get("/growth-data")["pages"]; new(1); a = b.do("update"); time.sleep(1.5)
    ok("an update while a film is made: the film runs on, the old program and its own pages stay until then, and the owner reads that", a["ok"] and a.get("new") and "by itself" in a.get("said", "") and b.running("film-0") == p and b.get("/data")["hermes"] != "v1" and b.get("/growth-data")["pages"] == was and b"// v1" not in b.get("/growth.js"), (a, b.get("/data")["hermes"]))
    b.says("film-0", "done"); r = until(lambda: b.get("/data", key=k)["hermes"] == "v1", 12); time.sleep(.3); ok("the film is ready: the new program runs at the same address with the same key, and an open window loads the new page", r and b.get("/growth-data")["pages"] != was and b"// v1" in b.get("/growth.js") and len(b.servers()) == 1, (r, b.servers(), b.log()[-300:]))
    ok("nothing in the line was lost or made twice", until(lambda: b.running("film-1"), 8) and b.made() == ["film-0", "film-1"] and b.names() == ["film-1"] and b.row("film-0", "done"), (b.made(), b.names()))
    b.says("film-1", "done"); until(lambda: not b.names()); new(2); a = b.do("update"); ok("nothing is being made: the new program runs at once", a["ok"] and until(lambda: b.get("/data", key=k)["hermes"] == "v2", 12) and b.do("update") == {"ok": True, "new": False, "said": "You have the newest version."}, a)


def broken():
    b = Box("broken", pace=".02"); repo(b); b.start(); b.ask(*FILMS); g = b.s/"growth.py"; was = g.read_text(); g.write_text(was+"\ndef half(:\n"); said = until(lambda: re.search(TIME+".*new program", b.log()), 12); b.says("film-0", "done"); on = until(lambda: b.running("film-1"), 8)
    ok("a new program that does not start: the old one goes on with the line, and the log says why", said and on and isinstance(b.get("/data"), dict) and b.srv[-1].poll() is None and "SyntaxError" in b.log(), (bool(said), on, b.log()[-300:]))
    a = b.do("update"); ok("and the button says it too", not a["ok"] and "does not start on this Mac" in a["why"], a); (b.s/"app.py").write_text((b.s/"app.py").read_text().replace('"hermes": HERMES["state"]', '"hermes": "v3"', 1)); g.write_text(was+"\n"); until(lambda: "A new program is here" in b.log(), 12); b.says("film-1", "done")
    ok("repaired: then it runs", until(lambda: b.get("/data")["hermes"] == "v3", 12) and until(lambda: b.running("film-2") and b.made() == [*FILMS], 8), (b.made(), b.log()[-300:]))


def stuck():
    b = Box("git"); new = repo(b); b.start(); s = b.t/"studio"; new(1); (b.s/"app.py").write_text((b.s/"app.py").read_text()+"\n# mine\n"); a = b.do("update"); ok("own changes that are not saved: plain words say what to do", not a["ok"] and "Claude" in a["why"] and not re.search("fatal|error|merge|commit", a["why"]), a)
    git(s, "commit", "-qam", "mine"); h = git(s, "rev-parse", "HEAD"); a = b.do("update"); ok("own changes that are saved: the same, and nothing is changed", not a["ok"] and "Claude" in a["why"] and "Nothing was changed" in a["why"] and git(s, "rev-parse", "HEAD") == h and not git(s, "status", "--short"), a)
    git(s, "remote", "set-url", "origin", "http://127.0.0.1:9/x.git"); a = b.do("update"); ok("no internet: it says so", not a["ok"] and "internet" in a["why"] and "fatal" not in a["why"], a)


def early():
    J = lambda i, pid=0: {"lane": "make", "channel": "history", "label": i, "about": i, "cmd": ["story.py", "finish", i], "tell": False, "again": 0, "pid": pid}
    b = Box("early"); (b.s/"home.py").write_text((b.s/"home.py").read_text()+"\n\ndef watch(): import sys; sys.modules['__main__'].start('make', 'history', 'at once', ['story.py', 'finish', 'film-2'], 'film-2')\n"); (b.s/"phone.py").write_text((b.s/"phone.py").read_text()+"\n\n_saved = saved\ndef saved(): time.sleep(.7); return _saved()\n")
    (b.work/"line.json").write_text(json.dumps([J("film-0", 999999), J("film-1")])); b.start(); until(lambda: b.made("film-0")); ok("a job that is asked for in the first moment does not push out the saved line", sorted(b.names()) == ["film-0", "film-1", "film-2"] and b.names()[0] == "film-0", b.names())
    b = Box("before"); (b.work/"line.json").write_text(json.dumps([{**J("film-0", 999999), "again": 2}])); b.start(); ok("the program from before counted every end as a crash: its numbers do not stop a film", until(lambda: b.running("film-0"), 8) and not b.row("film-0", "failed"), b.names())
    b = Box("torn"); (b.work/"line.json").write_text('[{"lane": "make", "chan'); b.start(); ok("a saved line that is torn is kept aside, and the log says it", any(f.read_text() == '[{"lane": "make", "chan' for f in b.work.glob("line*")) and re.search(TIME+".*line.*could not be read", b.log()) and b.srv[-1].poll() is None, [f.name for f in b.work.glob("line*")])
    b = Box("door"); (b.s/"phone.py").write_text((b.s/"phone.py").read_text()+"\n\nsaved = lambda: {'on': True}\n"); (b.s/"app.py").write_text((b.s/"app.py").read_text().replace("\ndef door_shut():", "\ndef door_open(): raise OSError(48, 'Address already in use')\n\n\ndef door_shut():", 1)); b.start(); ok("the door for the phone can not open: the app runs all the same", isinstance(b.get("/data"), dict) and b.srv[-1].poll() is None, b.log()[-300:])
    b = Box("gone")
    (b.work/"line.json").write_text(json.dumps([J("film-0", 999999), J("film-1")])); r = b.inside("""
def dark(n, vs): raise SystemExit("STOP: the plan can not be read")
app.growth.due = dark; real = app.subprocess.run
def no(*a, **k): raise OSError(35, "Resource temporarily unavailable")
app.subprocess.run = no; app.advance = lambda l: None; app.resume(); print(json.dumps([[j["about"] for j in app.WAIT["make"]], [j["about"] for j in json.loads(app.LINE.read_text())]]))"""); ok("a plan or a list of programs that can not be read loses nothing", r == [["film-0", "film-1"]]*2, r)
    r = b.inside("""
s, seen = [], []
app.LINE.write_text(json.dumps([{"lane": "make", "channel": "history", "label": "film-0", "about": "film-0", "cmd": ["story.py", "finish", "film-0"], "tell": False, "again": 0, "pid": 0}]))
p = app.subprocess.Popen(["sleep", "30"], start_new_session=True); app.LANES["make"] = {**app.job("make", "history", "film-1", ["story.py", "finish", "film-1"], "film-1"), "p": p, "state": "working"}; app.keep_line(); before = json.loads(app.LINE.read_text())
app.stop(app.LANES["make"]["id"]); print(json.dumps([len(before), json.loads(app.LINE.read_text())]))"""); ok("a stopped film is out of the saved line at once, also when the app dies in that moment", r == [1, []], r)


def looks():
    r = Box("looks").inside("""
import types
prog, page, out = ["one"], [0], []
app.program = lambda: prog[0]; app.marks = lambda files: page[0]; app.subprocess.run = lambda *a, **k: types.SimpleNamespace(returncode=0, stderr=""); app.RUNS = "old"
def two(): app.new_files(); a = app.NEWER.is_set(); app.new_files(); return [a, app.NEWER.is_set()]
out.append(two()); prog[0] = "two"; out.append(two()); page[0] = 1; out.append(two()); app.RUNS = "two"; page[0] = 2
def gone(): raise FileNotFoundError("growth.js")
real, app.shelf = app.shelf, gone; app.SHOWN.clear(); app.new_files(); app.new_files(); app.shelf = real; app.new_files(); out.append(len(app.SHOWN) > 5); print(json.dumps(out))""")
    ok("files change again while a new program waits: it starts only after they are complete and tried again", isinstance(r, list) and r[:3] == [[False, True]]*3, r); ok("a page that is just being replaced ends nothing, and it is shown a moment later", isinstance(r, list) and r[3] is True, r)


def named():
    r = Box("named").inside("""
app.start("make", "history", "a cat sailor", ["-c", "import time; print('STORY film-1', flush=True); time.sleep(20)"], "typed:a cat sailor")
for _ in range(200):
    if app.LANES["make"]["about"] == "film-1": break
    time.sleep(.03)
time.sleep(.3); x = json.loads(app.LINE.read_text())[0]["about"]; app.ENDING.set(); app.hit(app.LANES["make"]["p"].pid); print(json.dumps(x))"""); ok("a typed sentence has become a film: the saved line knows it at once, so a crash does not throw it away", r == "film-1", r)
    r = Box("shut").inside("""
app.advance = lambda l: None
for i in ("film-0", "film-1"): app.start("make", "history", i, ["story.py", "finish", i], i)
def no(n): raise SystemExit("STOP: this channel can not be read")
app.use = no
try: app.plan_again()
except BaseException: pass
print(json.dumps([app.LOCK.locked(), len(app.WAIT["make"])]))"""); ok("a channel that can not be read does not lock the app", r == [False, 2], r)


def sign_in():
    b = Box("sign", pace=".02"); (b.s/"youtube.py").write_text((b.s/"youtube.py").read_text()+"""

import http.server, os, threading, time
SIGN["srv"] = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
def _wait():
    while not os.path.exists(os.environ["ACT"]+"/signed"): time.sleep(.05)
    SIGN["srv"].server_close()
threading.Thread(target=_wait, daemon=True).start()
"""); b.start(); time.sleep(4.5); on = b.srv[-1].poll() is None; b.says("signed", ""); ok("the owner is just signing in to YouTube: the server waits for the answer of Google, and ends after it", on and until(lambda: b.srv[-1].poll() is not None, 9), (on, b.log()[-200:]))


def bad_update():
    b = Box("bad", pace=".05"); repo(b); b.start(); D = b.t/"dev/memes"; f = D/"growth.py"; f.write_text(f.read_text()+"\ndef half(:\n"); git(D, "commit", "-qam", "bad"); git(D, "push", "-q", "origin", "HEAD"); a = b.do("update"); tells = lambda: [x for x in b.told() if "does not start" in x]
    until(lambda: b.jobs() is not None and tells(), 12); time.sleep(.5); ok("the button brought a program that does not start: the owner gets one message with what to do, and the app runs on", a["ok"] and len(tells()) == 1 and "Tell Claude" in tells()[0] and isinstance(b.get("/data"), dict), (a, b.told()))


def many():
    r = Box("many").inside("""
due, seen = app.growth.due, []
def count(n, vs): seen.append(n); return due(n, vs)
app.growth.due = count; app.advance = lambda l: None
for k in range(20): app.start("make", "history", str(k), ["story.py", "finish", "film-0", str(k)], "film-0")
seen.clear(); app.plan_again(); a = len(seen); app.WAIT["make"].clear(); seen.clear(); app.resume(); print(json.dumps([a, len(seen), len(app.WAIT["make"])]))"""); ok("twenty films wait: the plan of their channel is made once, not twenty times", r == [1, 1, 20], r)


def names_once():
    c = [n.name for n in ast.parse((SRC/"app.py").read_text()).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]; ok("no name in app.py is used for two things (the second one would quietly replace the first)", len(c) == len(set(c)), sorted({x for x in c if c.count(x) > 1}))


def small():
    r = Box("small").inside("""
real, out = app.subprocess.Popen, []
def no(*a, **k): raise OSError(35, "Resource temporarily unavailable")
app.subprocess.Popen = no; app.start("make", "history", "x", ["story.py", "finish", "film-0"], "film-0"); out.append([app.LANES["make"] is None, [j["state"] for j in app.WAIT["make"]]])
app.subprocess.Popen = real; app.WAIT["make"].clear(); app.LINE.write_text(json.dumps([{"lane": "make", "channel": "gone", "label": "x", "about": "x", "cmd": ["story.py", "finish", "x"], "tell": False, "again": 0, "pid": 0}, 5])); app.resume(); out.append(json.loads(app.LINE.read_text()))
app.ENDING.set()
try: app.start("make", "history", "y", ["story.py", "finish", "film-1"], "film-1"); out.append("taken")
except ValueError as e: out.append(str(e))
print(json.dumps(out))"""); ok("the Mac can not start a job at this moment: it stays in the line", r[0] == [True, ["waiting"]] if isinstance(r, list) else 0, r); ok("a line that belongs to nobody any more is empty afterwards, so no server is started for it again and again", r[1] == [] if isinstance(r, list) else 0, r); ok("a press in the moment of the end is refused, not lost", "once more" in r[2] if isinstance(r, list) else 0, r)


ALL = (restarts, shutdown, ended, crashes, orphan, full, taken_out, deaf, messages, awake, order, twins, slow, notes, heals, reasons, kill_error, full_log, slept, update, broken, stuck, early, looks, many, named, sign_in, bad_update, names_once, small)
def one(f):
    try: f()
    except Exception as e: ok(f.__name__, False, "".join(traceback.format_exception(e))[-600:])
try:
    with concurrent.futures.ThreadPoolExecutor(4) as pool: list(pool.map(one, [f for f in ALL if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]))
finally:
    for b in BOXES:
        for p in b.srv:
            if p.poll() is None: p.kill()
        for p in b.servers():
            try: os.kill(p, 9)
            except OSError: pass
    shutil.rmtree(T, ignore_errors=True); time.sleep(.1); shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
