#!/usr/bin/env python3
"""The company: a team of agents that runs every channel. The owner approves the idea and the video; the team does the rest.

  company.py on | off       open or close it (Mac). It starts by itself after login
  company.py tick           one look at everything, every 5 minutes: uploads first, then wakes the team
  company.py work           the team works until nothing is left to do
  company.py status

Researcher -> Writer -> Judge -> [owner: yes to the idea] -> Maker -> Checker -> [owner: yes to the video] -> Uploader -> Analyst
"""
import datetime, fcntl, json, os, plistlib, re, shutil, signal, subprocess, sys, time
from pathlib import Path
import auto, brain, channels, helper, meme, publisher, story

HOME, LABEL = meme.HERE/"work", "local.meme-studio.company"
PLIST = Path.home()/"Library/LaunchAgents"/f"{LABEL}.plist"
NOW, SET = HOME/"company-now.json", HOME/"company-settings.json"
IDEAS_READY, VIDEOS_READY = 3, 3                # how much may wait for the owner before the team rests


def settings():
    return {"make": "always", **brain.read(SET, {})}


def open_():
    return PLIST.exists()


def doing(who, what, video=""):
    who, what = (re.match(r"(Researcher|Writer|Fact checker|Animator|Checker|Judge): (.*)", what) or [0, who, what])[1:3]
    brain.write(NOW, {"pid": os.getpid(), "who": who, "what": what, "channel": meme.CHANNEL, "video": video, "since": time.time()})
    print(f"{datetime.datetime.now():%H:%M} {meme.CHANNEL} {who}: {what}", flush=True)


def state():
    """Who works right now, for the app. A leftover note from a crash does not count."""
    x = brain.read(NOW, {})
    try:
        os.kill(x["pid"], 0)
    except (OSError, KeyError, TypeError):
        x = {}
    return {"open": open_(), "now": x, "beat": brain.read(HOME/"company-beat.json", {}).get("at", 0), "make": settings()["make"]}


def rest(name, hours):
    """After a failure a worker waits, so a broken thing does not eat the Claude plan all night."""
    f = meme.WORK/"rest.json"
    brain.write(f, {**brain.read(f, {}), name: time.time()+hours*3600})


def resting(name):
    return brain.read(meme.WORK/"rest.json", {}).get(name, 0) > time.time()


def may_make():
    return settings()["make"] == "always" or not 7 <= datetime.datetime.now().hour < 23


def half_done():
    """A video that was stopped in the middle of a repair still has its old file. It is not ready for the owner."""
    return [i for i in auto.by("waiting") if meme.whole(meme.load(i)) and not story.fresh(i, meme.load(i))]


def to_make():
    return [i for i in half_done()+auto.by("takes")+auto.by("new") if meme.whole(meme.load(i)) and not meme.problems(i) and not (meme.WORK/i/"needs-you").exists()]


def one():
    """All work of one channel that can be done without the owner."""
    n = meme.CHANNEL
    meme.WORK.mkdir(exist_ok=True)
    before = brain.read(meme.WORK/"ideas.json", [])
    if auto.PICKED.exists() and not resting("picked"):
        doing("Writer", "Writing the ideas you chose")
        auto.write_picked(lambda t: doing("Writer", t))
        if auto.PICKED.exists():
            rest("picked", 2)
    ideas = brain.read(meme.WORK/"ideas.json", [])
    if len(ideas) < IDEAS_READY and not resting("ideas"):          # words before pictures: the owner gets something to read early
        try:
            if not brain.fresh_research() and not resting("research"):
                doing("Researcher", "Looking for real moments on the web")
                rest("research", 24)
                try: brain.research(lambda t: None)
                except (Exception, SystemExit) as e: print(f"research: {e}", flush=True)
            doing("Writer", "Writing new stories")
            brain.think(say=lambda t: doing("Judge" if "udg" in t else "Writer", t))
            rest("ideas", 1 if len(brain.read(meme.WORK/"ideas.json", [])) > len(ideas) else 4)
        except (Exception, SystemExit) as e:
            rest("ideas", 3); print(f"ideas: {e}", flush=True)
    old = {brain.key(x) for x in before}
    new = [x["caption"] for x in brain.read(meme.WORK/"ideas.json", []) if brain.key(x) not in old]
    if new:
        helper.tell(f"New ideas wait for your yes on {channels.info(n)['name']}: "+"; ".join(new))
    if not resting("lessons"):
        lessons()
    while may_make() and len(auto.by("waiting"))-len(half_done()) < VIDEOS_READY and to_make():
        lock = story.locked(wait=True)
        try:
            todo = to_make()                                       # it may have changed while waiting for the Mac
            if not todo:
                break
            i = todo[0]
            say = lambda t: doing("Checker" if "check" in t.lower() or "Watching" in t else "Maker", t, i)
            doing("Maker", f"Making {i}", i)
            try:
                good = story.finish(i, say)
            except (Exception, SystemExit) as e:
                good = False; (meme.WORK/i/"needs-you").touch(); print(f"{i}: {e}", flush=True)
            helper.tell(f"The video is ready: {meme.load(i)['caption']}. Yes or no?" if good else f"I could not make a good video of '{meme.load(i)['caption']}'. Try again, or throw it away.", *([i] if good else []))
        finally:
            lock.close()


def lessons():
    """Once a week the Analyst looks at the real numbers and writes down what to do more and less."""
    rest("lessons", 24*7)
    seen = brain.views()
    if len({x["video"] for x in seen}) < 5:
        rest("lessons", 24); return
    doing("Analyst", "Reading the numbers")
    try:
        got = brain.ask(f"You are the ANALYST of a short-video channel. {brain.about()}\nREAL NUMBERS (YouTube and TikTok separately)\n{json.dumps(seen, ensure_ascii=False)}\n"
                        'Write what the writers should do more and less. Only what the numbers support; with few videos say how weak the evidence is. Never invent a number. Answer with only one JSON object: {"lessons": ["at most 5 short sentences"], "for_the_owner": "two short sentences in simple English"}')
        brain.write(brain.file("lessons.json"), {"date": str(datetime.date.today()), "lessons": [str(x)[:300] for x in got["lessons"]][:5]})
        helper.tell(f"This week on {channels.info(meme.CHANNEL)['name']}: {got['for_the_owner']}")
    except (Exception, SystemExit) as e:
        rest("lessons", 24); print(f"lessons: {e}", flush=True)


def work():
    HOME.mkdir(exist_ok=True)
    h = open(HOME/"company-work.lock", "w")
    try:
        fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    try:
        todo = channels.active()
        k = datetime.date.today().toordinal() % max(1, len(todo))
        for n in todo[k:]+todo[:k]:
            r = subprocess.run([sys.executable, str(meme.HERE/"company.py"), "one"], env={**os.environ, "MEME_CHANNEL": n})
            if r.returncode:
                print(f"{n}: stopped with an error", flush=True)
    finally:
        NOW.unlink(missing_ok=True)


def tick():
    HOME.mkdir(exist_ok=True)
    brain.write(HOME/"company-beat.json", {"at": time.time()})
    wake()
    publisher.run()


def wake():
    """Starts the team in the background. If it already works, the second one ends at once."""
    HOME.mkdir(exist_ok=True)
    log = open(HOME/"company.log", "a")
    subprocess.Popen([*(["/usr/bin/caffeinate", "-i"] if Path("/usr/bin/caffeinate").exists() else []), sys.executable, str(meme.HERE/"company.py"), "work"],
                     cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


def off(quiet=False):
    auto.ctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    PLIST.unlink(missing_ok=True)
    try:                                         # the team stops in the middle; finished clips are kept
        pid = brain.read(NOW, {})["pid"]
        if "company.py" in subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
    except (OSError, KeyError):
        pass
    NOW.unlink(missing_ok=True)
    if not quiet:
        print("The company is closed. Videos that are already with Buffer still go out at their time.")


def on():
    if not shutil.which("launchctl"):
        meme.die("this only works on a Mac")
    r = subprocess.run([sys.executable, str(meme.HERE/"meme.py"), "doctor"], capture_output=True, text=True)
    if r.returncode:
        meme.die("fix this first:\n"+(r.stdout+r.stderr).strip()[-600:])
    if auto.PLIST.exists():
        auto.off(quiet=True)                     # the company does what the night job did
    off(quiet=True)
    HOME.mkdir(exist_ok=True); PLIST.parent.mkdir(parents=True, exist_ok=True)
    dirs = [str(Path(shutil.which(x)).parent) for x in ("ffmpeg", "claude", "hermes", "python3") if shutil.which(x)]
    PLIST.write_bytes(plistlib.dumps({"Label": LABEL, "WorkingDirectory": str(meme.HERE), "ProcessType": "Interactive", "RunAtLoad": True, "StartInterval": 300, "AbandonProcessGroup": True,
        "ProgramArguments": [sys.executable, str(meme.HERE/"company.py"), "tick"],
        "EnvironmentVariables": {"PATH": ":".join(dict.fromkeys(dirs+["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]))},
        "StandardOutPath": str(HOME/"company.log"), "StandardErrorPath": str(HOME/"company.log")}))
    began = time.time()
    r = auto.ctl("bootstrap", f"gui/{os.getuid()}", str(PLIST))
    for _ in range(40):
        if r.returncode or brain.read(HOME/"company-beat.json", {}).get("at", 0) > began: break
        time.sleep(0.5)
    else:
        off(quiet=True); meme.die("the Mac did not start it. See work/company.log")
    if r.returncode:
        off(quiet=True); meme.die("the Mac did not start it: "+r.stderr.strip()[-300:])
    print("The company is open. It works while this Mac is awake and logged in.")


def status():
    s = state()
    print("The company is "+("open" if s["open"] else "closed")+(f". {s['now']['who']}: {s['now']['what']}" if s["now"] else ". Nobody works right now."))


if __name__ == "__main__":
    {"on": on, "off": off, "tick": tick, "work": work, "one": one, "status": status}.get((sys.argv[1:] or ["help"])[0], lambda: print(__doc__))()
