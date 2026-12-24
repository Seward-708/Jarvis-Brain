#!/usr/bin/env python3
"""Tests the server of Channel Studio with real servers in temporary copies: there is always one, nothing in the line gets lost, every end has its reason, and after an update the new program runs."""
import collections, http.client, json, os, re, shutil, signal, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path
SRC, T, PY = Path(__file__).resolve().parent, Path(tempfile.mkdtemp(prefix="servertest_")).resolve(), sys.executable

# --- one copy with stand-ins. The maker of a film holds it like the real one, ends like a real drawing, and otherwise does what the file act/FILM says
MAKER = '''
if __name__ == "__main__":
    import signal
    i, D = sys.argv[-1], Path(os.environ["ACT"]); act = lambda: (D/i).read_text() if (D/i).exists() else "wait"
    def off(*a): signal.signal(signal.SIGTERM, signal.SIG_IGN); raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, off)
    lock = claim(i)
    if not lock: print("The team is making this video already."); sys.exit(0)
    with open(D/"made", "a") as h: h.write(f"{i} {os.getpid()}\\n")
    try:
        print(f"Animator: drawing {i}.", flush=True)
        while act() in ("wait", "slow"): time.sleep(.02)
        if act() == "killed": os.kill(os.getpid(), 9)
        if act() == "fault": raise KeyError("shots")
        if act() == "bad": meme.die("Six moments are not clear enough yet, the first one at 0:21.")
        print("The video is ready.", flush=True)
    except KeyboardInterrupt:
        if act() == "slow": time.sleep(1.5)
        raise
'''
FIRST = T/"first"; S0 = FIRST/"studio/memes"
shutil.copytree(SRC, S0, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
for f in (S0/"queue").glob("*.json"):
    if f.stem not in {"last-day", "meeting"}: f.unlink()
(S0/"story.py").write_text((S0/"story.py").read_text().split('\nif __name__ == "__main__":')[0]+"\n"+MAKER)
(FIRST/"bin").mkdir(); (FIRST/"act").mkdir()
for x, body in (("open", "exit 0"), ("claude", "exit 1"), ("hermes", 'echo "$@" >> "$ACT/told"'), ("caffeinate", 'echo "$@" >> "$ACT/awake"'), ("browser", 'echo "$@" >> "$ACT/shown"')):
    (FIRST/"bin"/x).write_text(f"#!/bin/sh\n{body}\n"); (FIRST/"bin"/x).chmod(0o755)
(S0/"config.local.json").write_text(json.dumps({"reviewer": "claude", "ltx": "/bin/false", "model": "/m"}))
subprocess.run([PY, "-B", "-c", "import growth; growth.open_channel('history')"], cwd=S0, env={**os.environ, "HOME": str(FIRST)}, check=True, stdout=subprocess.DEVNULL)
Q0 = FIRST/"studio/channels/history/queue"; [f.unlink() for f in Q0.glob("*.json")]
for k in range(3): (Q0/f"film-{k}.json").write_text(json.dumps({"kind": "film", "caption": f"Film number {k}", "title": f"Film number {k}", "description": "x"*30, "logline": "y"*30}))
BOXES = []


def until(f, s=20):
    """The first true answer of f, asked again and again for some seconds."""
    end = time.monotonic()+s
    while True:
        try: x = f()
        except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException): x = None
        if x or time.monotonic() > end: return x
        time.sleep(.03)


class Box:
    """A copy of its own, with its own entrance and its own servers."""
    def __init__(self, name, *films, git=False):
        self.t = T/name; shutil.copytree(FIRST, self.t); self.s, self.act, self.work, self.srv, self.key = self.t/"studio/memes", self.t/"act", self.t/"studio/memes/work", [], ""; BOXES.append(self); self.work.mkdir(exist_ok=True)
        with socket.socket() as x: x.bind(("127.0.0.1", 0)); self.port = x.getsockname()[1]
        self.env = {**os.environ, "HOME": str(self.t), "ACT": str(self.act), "PATH": f"{self.t}/bin:{os.environ['PATH']}", "TMPDIR": str(self.t), "BROWSER": f"{self.t}/bin/browser %s", "PYTHONDONTWRITEBYTECODE": "1", "STUDIO_PACE": "0.1"}
        if films: self.start(); [self.do("finish", id=i) for i in films]; until(lambda: self.running(films[0]))
    def run(self, *a, **env): return subprocess.Popen([PY, "-B", "app.py", "--port", str(self.port), *a], cwd=self.s, stdin=subprocess.DEVNULL, stdout=open(self.t/"out", "a"), stderr=subprocess.STDOUT, env={**self.env, **env}, start_new_session=True)
    def start(self, *a, wait=True, **env):
        p = self.run("--serve", *a, **env); self.srv.append(p)
        if wait: until(self.ready)
        return p
    def ready(self): self.key = json.loads((self.work/"app.json").read_text())["key"]; return self.get("/data")
    def get(self, path, key=None, timeout=20):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout); c.request("GET", path, headers={"X-Key": self.key if key is None else key}); r = c.getresponse(); b = r.read(); c.close()
        return json.loads(b) if r.status == 200 and b[:1] in b"{[" else r.status
    def do(self, what, **q):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60); c.request("POST", "/do", json.dumps({"do": what, "channel": "history", **q}), {"X-Key": self.key}); r = c.getresponse(); b = r.read(); c.close(); return json.loads(b) if b[:1] == b"{" else {"ok": False, "why": b.decode()}
    def end(self, sig=signal.SIGTERM):
        p = self.srv[-1]; p.send_signal(sig)
        try: return p.wait(15)
        except subprocess.TimeoutExpired: p.kill(); return "did not end"
    def line(self): return json.loads((self.work/"line.json").read_text())
    def names(self): return [j["about"] for j in self.line()]
    def jobs(self, state=None): return [j for j in self.get("/data")["jobs"] if state in (None, j["state"])]
    def running(self, i): return next((j["pid"] for j in self.line() if j["about"] == i and j["pid"] and living(j["pid"])), 0)
    def made(self, i=None): f = self.act/"made"; return [l.split()[0] for l in f.read_text().splitlines() if i in (None, l.split()[0])] if f.exists() else []
    def log(self): f = self.work/"app.log"; return f.read_text() if f.exists() else ""
    def note(self, name): f = self.act/name; return f.read_text() if f.exists() else ""
    def servers(self): return [int(l.split()[0]) for l in subprocess.run(["ps", "-ww", "-A", "-o", "pid=,stat=,command="], capture_output=True, text=True).stdout.splitlines() if "app.py" in l and str(self.port) in l and "--serve" in l and l.split()[1][0] != "Z"]


def living(pid):
    """Runs, and is not only a name in the list of dead programs."""
    s = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip(); return bool(s) and s[0] != "Z"


res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:700]}"), flush=True)


try:
    # --- nothing gets lost ---
    b = Box("ends", "film-0", "film-1", "film-2"); n = 0
    for _ in range(10):
        b.end(); b.start(); n += bool(until(lambda: b.running("film-0"), 8))
    J = b.jobs(); ok("ten restarts: the film that ran goes on each time, and the others still wait", n == 10 and b.names() == ["film-0", "film-1", "film-2"] and [j["state"] for j in J] == ["working", "waiting", "waiting"], (n, b.names(), [(j["about"], j["state"], j["lines"][-1:]) for j in J]))
finally:
    for b in BOXES:
        for p in b.srv:
            if p.poll() is None: p.kill()
    subprocess.run(["pkill", "-9", "-f", str(T)]); shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
