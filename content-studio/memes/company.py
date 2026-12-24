#!/usr/bin/env python3
"""The company: a team of agents that runs every channel. The owner approves the idea and the video; the team does the rest.

  company.py on | off       open or close it (Mac). It starts by itself after login
  company.py tick           one look at everything, every 5 minutes: the team, the waiting line of the app, the uploads
  company.py work           visits every channel that nobody works on, two at the same time
  company.py status

Researcher -> Writer -> Judge -> [owner: yes to the idea] -> Maker -> Checker -> [owner: yes to the video] -> Uploader -> Analyst
"""
import collections, concurrent.futures, contextlib, datetime, fcntl, json, os, plistlib, re, shutil, signal, subprocess, sys, time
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
    return PLIST.exists() and not auto.elsewhere(PLIST, "company.py")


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


def workers(pids):
    """Those of the numbers that are programs of the team. After a crash another program can have the same number."""
    alive = []
    for p in pids:
        try: os.kill(p, 0); alive.append(p)
        except (OSError, TypeError): pass
    if not alive: return set()
    try: out = subprocess.run(["ps", "-ww", "-o", "pid=", "-o", "command=", "-p", ",".join(map(str, alive))], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError): return set(alive)
    return {int(l.split()[0]) for l in out.splitlines() if l.strip() and ("company.py" in l or int(l.split()[0]) == os.getpid())}


def state():
    """Who works right now, for the app. A leftover note from a crash does not count."""
    all_ = [brain.read(f, {}) for f in HOME.glob("company-now*.json")]; now = workers([x.get("pid") for x in all_])
    all_ = sorted((x for x in all_ if x.get("pid") in now), key=lambda x: -x.get("since", 0))
    return {"open": open_(), "now": all_[0] if all_ else {}, "all": all_, "beat": brain.read(HOME/"company-beat.json", {}).get("at", 0), "make": settings()["make"], "choose": settings()["choose"]}


def rest(name, hours):
    """After a failure a worker waits, so a broken thing does not eat the Claude plan all night."""
    f = meme.WORK/"rest.json"
    brain.write(f, {**brain.read(f, {}), name: time.time()+hours*3600})


def resting(name):
    return brain.read(meme.WORK/"rest.json", {}).get(name, 0) > time.time()


def without(e, i=""):
    """Claude gives no answer for now. The channel rests until it does, and nothing counts as a failed try. The diary says it once, however often the team looks again."""
    rest("claude", brain.nap(e, 3600)/3600); what, since = f"{str(e).rstrip('.')}. It goes on by itself {brain.again(e, 3600)}.", brain.read(brain.AWAY, {}).get("since", time.time())
    with calm():
        d = brain.read(DIARY, []); mine = lambda x: x["channel"] == meme.CHANNEL
        k = next((k for k in reversed(range(len(d))) if mine(d[k]) and d[k]["what"] == what and d[k]["at"] >= since), None)      # the same pause as five minutes ago: the tries in between came to nothing
        d = [*d, {"at": time.time(), "who": "Writer", "what": what, "channel": meme.CHANNEL, "video": i}] if k is None else [x for j, x in enumerate(d) if j <= k or not mine(x)]
        brain.write(DIARY, d[-80:])
    print(f"{i or meme.CHANNEL}: {e}", flush=True)


TRIES = 3      # a film that stopped goes on by itself, twice. Every step is kept, so that costs little. Then the owner decides


def again(i, why, weak=False):
    """True when the film goes on by itself later. It stopped on its way, or the checker did not pass it yet (weak)."""
    f = meme.WORK/i/"tries.json"; n = brain.read(f, {}).get("n", 0)+1
    if meme.load(i).get("kind") != "film" or n >= TRIES: f.unlink(missing_ok=True); return False
    brain.write(f, {"n": n, "why": str(why)[:300], "weak": weak}); rest(f"film {i}", .25); return True


def may_make():
    return settings()["make"] == "always" or not 7 <= datetime.datetime.now().hour < 23


def fine(i):
    """Can its file be read? One broken file must not stop the others."""
    try: return isinstance(meme.load(i), dict)
    except (OSError, ValueError, SystemExit): return False      # broken, or thrown away at this moment


def half_done():
    """A video that was stopped in the middle of a repair still has its old file, and one that nobody could watch yet is not checked. They are not ready for the owner."""
    return [i for i in auto.by("waiting") if fine(i) and meme.whole(meme.load(i)) and (not story.fresh(i, meme.load(i)) or (meme.WORK/i/"unseen").exists())]


def videos():
    """What the plan of the days needs to know about every video, the same as on the page."""
    out = []
    for i in filter(fine, meme.ids()):
        s = auto.state(i); s = "posted" if s != "dropped" and len(meme.posted(i)) == len(meme.places(i)) else s
        out.append({"id": i, "state": s, "plan": publisher.plan(i), "yt": youtube.plan(i), "ys": youtube.plan(youtube.short(i)), "quick": meme.load(i).get("quick") is True})
    return out


def begun(i):
    """Is there work in it already? For a film that begins with its facts."""
    return auto.state(i) != "new" or any((meme.WORK/i/f).exists() for f in ("facts.json", "draft.json", "script.json"))


def to_make():
    """What can be made now: the nearest planned day first, and a half finished one first only within its own day."""
    vs = {v["id"]: v for v in videos()}; due = growth.due(meme.CHANNEL, list(vs.values())); at = lambda i: due.get(i) or str(growth.when(vs[i]) or "9999")
    todo = [i for i in half_done()+[i for s in ("takes", "new") for i, v in vs.items() if v["state"] == s] if meme.whole(meme.load(i)) and not meme.problems(i) and not (meme.WORK/i/"needs-you").exists() and not resting(f"film {i}")]
    return sorted(todo, key=lambda i: (at(i)[:10], not begun(i), at(i)))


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
    for v in videos():
        i, s = v["id"], v["state"]
        if (meme.WORK/i/"needs-you").exists() and s in ("new", "takes"): bad += 1; continue
        if s in ("new", "takes") and brain.read(meme.WORK/i/"tries.json", {}).get("weak"): bad += 1      # it goes on by itself, but no new one is begun while two are like this
        if s in ("new", "takes", "waiting"): open_now += 1
        vs.append(v)
    if bad >= STUCK: return []                                  # twice in a row not good enough: the owner looks first, before more of the plan is spent
    return growth.missing(meme.CHANNEL, vs)[:max(0, most()-open_now)]


def choose():
    """Takes the best idea that the judge let through, for each date that is still empty. The finished video still needs the owner's yes."""
    kinds = planned() or []; ideas = brain.read(meme.WORK/"ideas.json", [])
    small = channels.info(meme.CHANNEL).get("format") == "film"
    for kind, x in zip(kinds, sorted((x for x in ideas if meme.whole(x) and brain.good(x.get("judge")) and not x.get("missing")), key=lambda x: -x["judge"]["average"])):
        i = brain.accept(x, liked=False)                         # the owner's taste is learned from the owner only
        if kind == "short" and small: brain.write(meme.QUEUE/f"{i}.json", {**meme.load(i), "quick": True})      # one minute, on a channel of long films
        ideas = [y for y in ideas if y is not x]; brain.write(meme.WORK/"ideas.json", ideas)
        note("Judge", f"Chosen for the plan: {x.get('title') or x['caption']} ({x['judge']['average']} of 10)")


def questions():
    """The first questions of the kit, as a start for the Researcher."""
    k = next((k for k in growth.kits() if k["id"] == meme.CHANNEL), None)
    q = growth.ideas_left(k, [meme.load(i) for i in meme.ids() if fine(i)]+brain.read(meme.WORK/"ideas.json", []))[:6] if k else []
    return "A true, well sourced story behind one of these questions, if there is one: "+" / ".join(q)+". Other subjects are welcome too." if q else ""


def grab():
    """The next video of this channel, held so that nobody else makes it too: (video, hold)."""
    if channels.info(meme.CHANNEL).get("kind") != "film":
        h = story.locked(True, lambda t: doing("Maker", t)); todo = [] if channels.paused(meme.CHANNEL) else to_make()             # it may have changed while waiting for the Mac
        if todo: return todo[0], h
        h.close(); return "", None
    for i in to_make():
        h = story.claim(i)
        if h and i in to_make(): return i, h                      # nobody finished it a moment ago
        if h: h.close()
    return "", None


def program():
    """The files this worker runs. None while they are being changed."""
    try: return {f.name: (f.stat().st_mtime_ns, f.stat().st_size) for f in meme.HERE.glob("*.py")}
    except OSError: return None


def one():
    """All work of one channel that can be done without the owner. When Claude gives no answer, the channel rests until it does."""
    try: visit()
    except brain.Tired as e: without(e)


def visit():
    n, began = meme.CHANNEL, program()
    go = lambda: not channels.paused(n) and program() == began      # asked before every new piece of work: a paused channel gets none, and a worker with an old program ends. The next tick starts the new one
    meme.WORK.mkdir(exist_ok=True)
    if resting("claude") or not go(): return
    before = brain.read(meme.WORK/"ideas.json", [])
    if auto.PICKED.exists() and not resting("picked"):
        doing("Writer", "Writing the ideas you chose")
        auto.write_picked(lambda t: doing("Writer", t))
        if auto.PICKED.exists():
            rest("picked", 2)
    ideas = brain.read(meme.WORK/"ideas.json", [])
    miss = planned()
    useful = lambda x: brain.good(x.get("judge")) and not x.get("missing")      # an idea that can not be drawn yet fills no date
    if go() and (len(ideas) < ideas_ready() if miss is None else sum(map(useful, ideas)) < min(len(miss), ideas_ready())) and not resting("ideas"):          # words before pictures: the owner gets something to read early
        try:
            if not brain.fresh_research() and not resting("research"):
                doing("Researcher", "Looking for real moments on the web")
                rest("research", 24)
                try: brain.research(lambda t: None)
                except brain.Tired: rest("research", 0); raise
                except (Exception, SystemExit) as e: print(f"research: {e}", flush=True)
            doing("Writer", "Writing new stories")
            brain.think(wish=questions() if miss is not None else "", say=lambda t: doing("Judge" if "udg" in t else "Writer", t))
            now = brain.read(meme.WORK/"ideas.json", []); rest("ideas", 1 if (len(now) > len(ideas) if miss is None else sum(map(useful, now)) > sum(map(useful, ideas))) else 4)
        except brain.Tired: raise                                 # no fault of the writer, so nothing else rests
        except (Exception, SystemExit) as e:
            rest("ideas", 3); print(f"ideas: {e}", flush=True)
    if go(): choose()
    old = {brain.key(x) for x in before}
    new = [x["caption"] for x in brain.read(meme.WORK/"ideas.json", []) if brain.key(x) not in old]
    if new and miss is None:
        note("Judge", f"{len(new)} new {'idea waits' if len(new) == 1 else 'ideas wait'} for your answer")
        helper.tell(f"New ideas wait for your yes on {channels.info(n)['name']}: "+"; ".join(new))
    if go() and not resting("lessons"):
        lessons()
    while go() and may_make() and not resting("make") and len(auto.by("waiting"))-len(half_done()) < most() and to_make():
        i, lock = grab()
        if not i: break
        try:
            say = lambda t: doing("Checker" if "check" in t.lower() or "Watching" in t else "Maker", t, i)
            doing("Maker", f"Making {i}", i); why, need = "", meme.WORK/i/"needs-you"
            try:
                good = story.finish(i, say)
            except meme.Later as e:
                rest("make", 0.5); print(f"{i}: later. {e}", flush=True); break
            except brain.Tired as e: without(e, i); return      # nothing is wrong with the video
            except (Exception, SystemExit) as e:
                print(f"{i}: {e}", flush=True); good, why = False, " ".join(str(e).split()) or "It ended without a reason"
            if not good:
                weak = not why; why = why or (need.read_text() if need.exists() else "The checker did not pass it")
                if again(i, why, weak): need.unlink(missing_ok=True); note("Checker", f"It stopped: {why[:160].rstrip('. ')}. It goes on by itself in a quarter of an hour.", i); continue
                if not need.exists(): meme.needs_owner(i, why)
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
    except brain.Tired: rest("lessons", 0); raise
    except (Exception, SystemExit) as e:
        rest("lessons", 24); print(f"lessons: {e}", flush=True)


def take(name):
    """A lock of the team, or None when somebody else has it. The file says who, so the team can be stopped."""
    h = open(HOME/name, "a+")
    try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: h.close(); return None
    try: os.ftruncate(h.fileno(), 0); os.write(h.fileno(), str(os.getpid()).encode())
    except OSError: pass                                          # a full disk
    return h


def work():
    """Visits the channels that nobody works on. Every channel has its own lock, so a quick one does not wait for a slow one, and there are only two places to work, for all rounds together."""
    HOME.mkdir(exist_ok=True)
    old = open(HOME/"company-work.lock", "a")
    try: fcntl.flock(old, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError: return                                # a worker of an older version still holds all channels
    todo = channels.active(); k = datetime.date.today().toordinal() % max(1, len(todo)); todo = collections.deque(todo[k:]+todo[:k])
    def place(k):
        seat = take(f"company-seat-{k}.lock")
        if not seat: return
        with seat:
            while todo:
                try: n = todo.popleft()
                except IndexError: return
                mine = take(f"company-work-{n}.lock")
                if not mine: continue
                with mine:
                    try: r = subprocess.run([sys.executable, str(meme.HERE/"company.py"), "one"], env={**os.environ, "MEME_CHANNEL": n}, pass_fds=[x.fileno() for x in (old, seat, mine)])      # the worker holds them too, so its channel stays taken when only this starter is stopped
                    finally: (HOME/f"company-now-{n}.json").unlink(missing_ok=True)
                    if r.returncode: print(f"{n}: stopped with an error", flush=True)
    with concurrent.futures.ThreadPoolExecutor(TOGETHER) as pool: list(pool.map(place, range(TOGETHER)))


def clear():
    for f in HOME.glob("company-now*.json"): f.unlink(missing_ok=True)


def tick():
    """Every part gets its turn, also when one before it fails: a full disk or a broken file must not stop the uploads."""
    HOME.mkdir(exist_ok=True)
    for part in (lambda: brain.write(HOME/"company-beat.json", {"at": time.time()}), wake, line, publisher.run, lambda: youtube.APP.exists() and tube(), brain.news):
        try: part()
        except (Exception, SystemExit) as e:
            try: print(f"{datetime.datetime.now():%H:%M} one part of this look failed: {e}", flush=True)
            except OSError: pass


def line():
    """After a restart of the Mac nobody has opened the app yet, but what waited in it goes on: this starts the app without its window. It ends by itself when its line is empty."""
    f, mark = HOME/"line.json", HOME/"company-line.json"
    if not brain.read(f, []): return
    with open(HOME/"app.lock", "a") as h:
        try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: return                            # the app runs and takes care of its line itself
    was, now = brain.read(mark, {}), {"line": f.stat().st_mtime_ns, "at": time.time()}
    if was.get("line") == now["line"] and now["at"]-was["at"] < 1800: return      # it was started for exactly this line and did not come far, so not again at every look
    brain.write(mark, now)
    with open(HOME/"app.log", "a") as log: subprocess.Popen([sys.executable, "app.py", "--serve"], cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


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


def seated():
    """The starters that run now, also when their worker shows no step at this moment."""
    out = []
    for f in HOME.glob("company-seat-*.lock"):
        with open(f) as h:
            try: fcntl.flock(h, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError: out += [int(x) for x in h.read().split() if x.isdigit()]
    return out


def off(quiet=False):
    auto.only_mine(PLIST, "company.py", LABEL, "The team")
    auto.ctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    PLIST.unlink(missing_ok=True)
    for pid in workers({x["pid"] for x in state()["all"]} | set(seated()))-{os.getpid()}:      # the team stops in the middle; finished clips are kept
        try: os.killpg(os.getpgid(pid), signal.SIGTERM)
        except OSError: pass
    clear()
    if not quiet:
        print("The company is closed. Videos that are already with Buffer still go out at their time.")


def on():
    if not shutil.which("launchctl"):
        meme.die("this only works on a Mac")
    auto.only_mine(PLIST, "company.py", LABEL, "The team")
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
    for n in channels.names():                   # switched on by hand: it looks at once whether Claude answers again
        f = meme.channel_dir(n)/"work/rest.json"; x = brain.read(f, {}); x.pop("claude", 0) and brain.write(f, x)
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
    if sys.argv[1:] == ["one"]: signal.signal(signal.SIGTERM, story.stop)      # so a stopped worker takes its browsers with it, and its log has no word of Python
    try: {"on": on, "off": off, "tick": tick, "work": work, "one": one, "status": status}.get((sys.argv[1:] or ["help"])[0], lambda: print(__doc__))()
    except KeyboardInterrupt: story.stopped()
