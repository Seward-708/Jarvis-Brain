#!/usr/bin/env python3
"""The company: a team of agents that runs every channel. The owner approves the idea and the video; the team does the rest.

  company.py on | off       open or close it (Mac). It starts by itself after login
  company.py tick           one look at everything, every 5 minutes: uploads first, then wakes the team
  company.py work           the team works until nothing is left to do
  company.py status

Researcher -> Writer -> Judge -> [owner: yes to the idea] -> Maker -> Checker -> [owner: yes to the video] -> Uploader -> Analyst
"""
import concurrent.futures, contextlib, datetime, fcntl, json, os, plistlib, re, shutil, signal, subprocess, sys, time
from pathlib import Path
import auto, brain, channels, growth, helper, meme, publisher, story, youtube

HOME, LABEL = meme.HERE/"work", "local.meme-studio.company"
PLIST = Path.home()/"Library/LaunchAgents"/f"{LABEL}.plist"
TIMES = HOME/"company-times.json"               # seconds that each video spent on each step
DIARY = HOME/"company-diary.json"
NOW, SET = HOME/"company-now.json", HOME/"company-settings.json"
IDEAS_READY, VIDEOS_READY, STUCK = 3, 3, 2                # how much may wait for the owner before the team rests
STORE, TOGETHER = 10, 2                                   # a channel that posts every day keeps a week in store; two channels are worked on at the same time


def settings():
    return {"make": "always", "choose": "team", **brain.read(SET, {})}


def open_():
    return PLIST.exists()


def desk():
    """What this worker does right now. Each channel has its own, because two are worked on at once."""
    return HOME/f"company-now-{meme.CHANNEL}.json"


@contextlib.contextmanager
def calm():
    """Two workers write in the same diary."""
    HOME.mkdir(exist_ok=True)
    with open(HOME/"company-note.lock", "w") as h: fcntl.flock(h, fcntl.LOCK_EX); yield


def doing(who, what, video=""):
    m = re.match(r"(Researcher|Writer|Fact checker|Animator|Checker|Judge): (.*)", what); who, what = m.groups() if m else (who, what)
    x = {"pid": os.getpid(), "who": who, "what": what, "channel": meme.CHANNEL, "video": video, "since": time.time()}; old = brain.read(desk(), {})
    if video and all(old.get(k) == x[k] for k in ("pid", "channel", "video")): spent(old, x)
    same = all(old.get(k) == x[k] for k in ("pid", "who", "channel", "video")) and re.sub(r"\d+", "", old.get("what", "")) == re.sub(r"\d+", "", what)
    brain.write(desk(), {**x, "began": old.get("began", x["since"]) if same else x["since"]})
    note(who, what, video, same)
    print(f"{datetime.datetime.now():%H:%M} {meme.CHANNEL} {who}: {what}", flush=True)


def spent(old, x):
    """Adds the time since the last message to the step it belonged to. The app learns from it how long a video takes."""
    if old["what"].startswith("Waits for"): return                    # waiting for the Mac is not work
    with calm(): spent_(old, x)


def spent_(old, x):
    t = brain.read(TIMES, {}); v = t.setdefault(f"{x['channel']}/{x['video']}", {}); n = growth.step(old["what"])
    if "quick" not in v: v["quick"] = (meme.QUEUE/f"{x['video']}.json").exists() and meme.load(x["video"]).get("quick") is True
    n = v.get("at", 1) if n is None else n
    v[str(n)] = round(v.get(str(n), 0)+x["since"]-old["since"], 1); v["at"] = n; v["last"] = x["since"]
    if growth.step(x["what"]) == 8: v["done"] = True
    brain.write(TIMES, dict(sorted(t.items(), key=lambda q: q[1].get("last", 0))[-60:]))


def note(who, what, video="", same=False):
    """The diary the owner reads. A counter that goes up stays one line."""
    with calm():
        d = brain.read(DIARY, []); mine = next((x for x in reversed(d) if x["channel"] == meme.CHANNEL), None)
        if same and mine and mine["who"] == who: mine["what"] = what
        else: d.append({"at": time.time(), "who": who, "what": what, "channel": meme.CHANNEL, "video": video})
        brain.write(DIARY, d[-80:])


def state():
    """Who works right now, for the app. A leftover note from a crash does not count."""
    all_ = []
    for f in HOME.glob("company-now*.json"):
        x = brain.read(f, {})
        try: os.kill(x["pid"], 0); all_.append(x)
        except (OSError, KeyError, TypeError): pass
    all_.sort(key=lambda x: -x.get("since", 0))
    return {"open": open_(), "now": all_[0] if all_ else {}, "all": all_, "beat": brain.read(HOME/"company-beat.json", {}).get("at", 0), "make": settings()["make"], "choose": settings()["choose"]}


def rest(name, hours):
    """After a failure a worker waits, so a broken thing does not eat the Claude plan all night."""
    f = meme.WORK/"rest.json"
    brain.write(f, {**brain.read(f, {}), name: time.time()+hours*3600})


def resting(name):
    return brain.read(meme.WORK/"rest.json", {}).get(name, 0) > time.time()


TRIES = 3      # a film that stopped goes on by itself, twice. Every step is kept, so that costs little. Then the owner decides


def again(i, why):
    """True when the film goes on by itself later. It stopped on its way, nobody looked at it and called it bad."""
    f = meme.WORK/i/"tries.json"; n = brain.read(f, {}).get("n", 0)+1
    if meme.load(i).get("kind") != "film" or n >= TRIES: f.unlink(missing_ok=True); return False
    brain.write(f, {"n": n, "why": str(why)[:300]}); rest(f"film {i}", .25); return True


def may_make():
    return settings()["make"] == "always" or not 7 <= datetime.datetime.now().hour < 23


def half_done():
    """A video that was stopped in the middle of a repair still has its old file. It is not ready for the owner."""
    return [i for i in auto.by("waiting") if meme.whole(meme.load(i)) and not story.fresh(i, meme.load(i))]


def to_make():
    return [i for i in half_done()+auto.by("takes")+auto.by("new") if meme.whole(meme.load(i)) and not meme.problems(i) and not (meme.WORK/i/"needs-you").exists() and not resting(f"film {i}")]


def most():
    """How many videos may wait. A channel that posts every day needs about a week in store."""
    k = next((k for k in growth.kits() if k["id"] == meme.CHANNEL), None)
    return STORE if k and growth.often(k) else VIDEOS_READY


def ideas_ready():
    """How many judged ideas may lie ready. Two weeks of a channel that posts every day would be too long a list, three ideas too short."""
    return IDEAS_READY*2 if most() == STORE else IDEAS_READY


def planned():
    """The team plans by itself on a channel that has a plan: None where the owner still chooses every idea, else the kinds of video that are missing, the most urgent first."""
    if settings()["choose"] != "team" or not any(k["id"] == meme.CHANNEL for k in growth.kits()): return None
    vs, bad, open_now = [], 0, 0
    for i in meme.ids():
        s = auto.state(i)
        if (meme.WORK/i/"needs-you").exists() and s in ("new", "takes"): bad += 1; continue
        if s in ("new", "takes", "waiting"): open_now += 1
        vs.append({"id": i, "state": s, "plan": publisher.plan(i), "yt": youtube.plan(i), "ys": youtube.plan(youtube.short(i)), "quick": meme.load(i).get("quick") is True})
    if bad >= STUCK: return []                                  # twice in a row not good enough: the owner looks first, before more of the plan is spent
    return growth.missing(meme.CHANNEL, vs)[:max(0, most()-open_now)]


def choose():
    """Takes the best idea that the judge let through, for each date that is still empty. The finished video still needs the owner's yes."""
    kinds = planned() or []; ideas = brain.read(meme.WORK/"ideas.json", [])
    small = channels.info(meme.CHANNEL).get("format") == "film"
    for kind, x in zip(kinds, sorted((x for x in ideas if meme.whole(x) and brain.good(x.get("judge"))), key=lambda x: -x["judge"]["average"])):
        i = brain.accept(x, liked=False)                         # the owner's taste is learned from the owner only
        if kind == "short" and small: brain.write(meme.QUEUE/f"{i}.json", {**meme.load(i), "quick": True})      # one minute, on a channel of long films
        ideas = [y for y in ideas if y is not x]; brain.write(meme.WORK/"ideas.json", ideas)
        note("Judge", f"Chosen for the plan: {x.get('title') or x['caption']} ({x['judge']['average']} of 10)")


def questions():
    """The first questions of the kit, as a start for the Researcher."""
    k = next((k for k in growth.kits() if k["id"] == meme.CHANNEL), None)
    q = growth.ideas_left(k, [meme.load(i) for i in meme.ids()]+brain.read(meme.WORK/"ideas.json", []))[:6] if k else []
    return "A true, well sourced story behind one of these questions, if there is one: "+" / ".join(q)+". Other subjects are welcome too." if q else ""


def grab():
    """The next video of this channel, held so that nobody else makes it too: (video, hold)."""
    if channels.info(meme.CHANNEL).get("kind") != "film":
        h = story.locked(wait=True); todo = to_make()             # it may have changed while waiting for the Mac
        if todo: return todo[0], h
        h.close(); return "", None
    for i in to_make():
        h = story.claim(i)
        if h: return i, h
    return "", None


def one():
    """All work of one channel that can be done without the owner."""
    n = meme.CHANNEL
    meme.WORK.mkdir(exist_ok=True)
    if resting("claude"): return
    before = brain.read(meme.WORK/"ideas.json", [])
    if auto.PICKED.exists() and not resting("picked"):
        doing("Writer", "Writing the ideas you chose")
        auto.write_picked(lambda t: doing("Writer", t))
        if auto.PICKED.exists():
            rest("picked", 2)
    ideas = brain.read(meme.WORK/"ideas.json", [])
    miss = planned()
    if (len(ideas) < ideas_ready() if miss is None else sum(1 for x in ideas if brain.good(x.get("judge"))) < min(len(miss), ideas_ready())) and not resting("ideas"):          # words before pictures: the owner gets something to read early
        try:
            if not brain.fresh_research() and not resting("research"):
                doing("Researcher", "Looking for real moments on the web")
                rest("research", 24)
                try: brain.research(lambda t: None)
                except (Exception, SystemExit) as e: print(f"research: {e}", flush=True)
            doing("Writer", "Writing new stories")
            brain.think(wish=questions() if miss is not None else "", say=lambda t: doing("Judge" if "udg" in t else "Writer", t))
            rest("ideas", 1 if len(brain.read(meme.WORK/"ideas.json", [])) > len(ideas) else 4)
        except (Exception, SystemExit) as e:
            rest("ideas", 3); print(f"ideas: {e}", flush=True)
    choose()
    old = {brain.key(x) for x in before}
    new = [x["caption"] for x in brain.read(meme.WORK/"ideas.json", []) if brain.key(x) not in old]
    if new and miss is None:
        note("Judge", f"{len(new)} new {'idea waits' if len(new) == 1 else 'ideas wait'} for your answer")
        helper.tell(f"New ideas wait for your yes on {channels.info(n)['name']}: "+"; ".join(new))
    if not resting("lessons"):
        lessons()
    while may_make() and not resting("make") and len(auto.by("waiting"))-len(half_done()) < most() and to_make():
        i, lock = grab()
        if not i: break
        try:
            say = lambda t: doing("Checker" if "check" in t.lower() or "Watching" in t else "Maker", t, i)
            doing("Maker", f"Making {i}", i)
            try:
                good = story.finish(i, say)
            except meme.Later as e:
                rest("make", 0.5); print(f"{i}: later. {e}", flush=True); break
            except brain.Tired as e: rest("claude", 1); note("Writer", "The Claude plan is used up for now. It goes on by itself.", i); print(f"{i}: {e}", flush=True); return      # nothing is wrong with the video
            except (Exception, SystemExit) as e:
                print(f"{i}: {e}", flush=True)
                if again(i, e): note("Checker", f"It stopped: {' '.join(str(e).split())[:160]}. It goes on by itself in a quarter of an hour.", i); continue
                good = False; meme.needs_owner(i, e)
            (meme.WORK/i/"tries.json").unlink(missing_ok=True)
            note("Checker", "The video is ready. It waits for your answer." if good else "The video is not good enough. It needs you.", i)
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
        def channel(n):
            r = subprocess.run([sys.executable, str(meme.HERE/"company.py"), "one"], env={**os.environ, "MEME_CHANNEL": n})
            if r.returncode: print(f"{n}: stopped with an error", flush=True)
        with concurrent.futures.ThreadPoolExecutor(TOGETHER) as pool: list(pool.map(channel, todo[k:]+todo[:k]))
    finally: clear()


def clear():
    for f in HOME.glob("company-now*.json"): f.unlink(missing_ok=True)


def tick():
    HOME.mkdir(exist_ok=True)
    brain.write(HOME/"company-beat.json", {"at": time.time()})
    wake()
    publisher.run()
    if youtube.APP.exists(): tube()


def tube():
    """YouTube in its own process: a long film must not hold up the team."""
    HOME.mkdir(exist_ok=True); youtube.soon()
    with open(HOME/"youtube.log", "a") as log:
        subprocess.Popen([*(["/usr/bin/caffeinate", "-i"] if Path("/usr/bin/caffeinate").exists() else []), sys.executable, "youtube.py", "run"], cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


def wake():
    """Starts the team in the background. If it already works, the second one ends at once."""
    HOME.mkdir(exist_ok=True)
    log = open(HOME/"company.log", "a")
    subprocess.Popen([*(["/usr/bin/caffeinate", "-i"] if Path("/usr/bin/caffeinate").exists() else []), sys.executable, str(meme.HERE/"company.py"), "work"],
                     cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


def off(quiet=False):
    auto.ctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    PLIST.unlink(missing_ok=True)
    for x in state()["all"]:                     # the team stops in the middle; finished clips are kept
        try:
            if "company.py" in subprocess.run(["ps", "-o", "command=", "-p", str(x["pid"])], capture_output=True, text=True).stdout: os.killpg(os.getpgid(x["pid"]), signal.SIGTERM)
        except OSError: pass
    clear()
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
    print("The company is "+("open" if s["open"] else "closed")+("".join(f"\n{x['channel']}: {x['who']}: {x['what']}" for x in s["all"]) or ". Nobody works right now."))


if __name__ == "__main__":
    {"on": on, "off": off, "tick": tick, "work": work, "one": one, "status": status}.get((sys.argv[1:] or ["help"])[0], lambda: print(__doc__))()
