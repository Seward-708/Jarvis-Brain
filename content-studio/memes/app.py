#!/usr/bin/env python3
"""Channel Studio: the app to read and change stories, make and redo scenes, approve, upload and learn.

  app.py [--port 8765] [--browser] [--no-open | --serve]

It runs only on this Mac. The owner's own phone can be linked to it at home (phone.py). The owner's click is the owner's yes. After the yes to a video, publisher.py uploads it at the chosen time.
The work runs in a server without a window (--serve), so closing the window stops nothing. It ends by itself when nothing is left to do.
There is only one server: it holds work/app.lock as long as it lives. The line of jobs is in work/line.json, the reason of every end in work/app.log.
"""
import argparse, collections, csv, datetime, hashlib, http.server, json, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request, webbrowser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import auto, brain, brands, channels, company, counts, growth, helper, home, machine, meme, phone, publisher, story, youtube
import faulthandler, fcntl, traceback, urllib.error

PAGE = meme.HERE/"app"
POSTERS = Path(tempfile.gettempdir())/f"channel-watch-{os.getpid()}-{secrets.token_hex(4)}"      # made with the first picture, gone with the server
LOCK = threading.Lock()                       # meme.py works on one channel at a time
HERMES = {"state": "checking"}
KEY = secrets.token_urlsafe(24)              # only the window that this program opens knows it


def same_key(note):
    """The key of the last start, when only this user can read the file. So a window that is open goes on after an update. It has its own file: app.json says that the app runs, and goes away with it."""
    try: k = brain.read(note, {}).get("key"); return k if isinstance(k, str) and re.fullmatch(r"[\w-]{32}", k) and not os.stat(note).st_mode & 0o077 else None
    except (OSError, AttributeError): return None


def leaves(): return [f for f in PAGE.iterdir() if f.is_file() and f.name[0] != "."]      # not the notes that Finder leaves in a folder
def shelf(): return {f.name: f.read_bytes() for f in leaves()}


SHOWN = shelf()                                # the pages that belong to the program that runs: new ones wait for the new program (new_files)


def pages():
    """Changes when an update brought new pages. Then an open window loads itself again."""
    return hashlib.sha256(b"".join(SHOWN[k] for k in sorted(SHOWN))).hexdigest()[:10]


use = publisher.use


def numbers():
    f, latest = meme.ROOT/"results.csv", {}
    if f.exists():
        for r in csv.DictReader(open(f)):
            latest[r["meme"], r["site"]] = {"meme": r["meme"], "site": r["site"], "date": r["date"], "views": int(r["views"]), "watched": float(r["percent_watched"])}
    return sorted(latest.values(), key=lambda r: -r["watched"])


def last_run():
    f = meme.WORK/"auto.log"
    if not f.exists():
        return None
    head, *lines = f.read_text().split("--- ")[-1].strip().splitlines()
    return {"when": head, "lines": lines}


# --- which file the owner watched. The print of a film is made from the whole file, so it is made once for each file, and a big one beside the page ---
PRINTS, UNREAD = {}, {}                       # (channel, video): (the files, their print); what still has to be read
SMALL = 30_000_000                            # so much is read at once


def parts(n, i): d = meme.channel_dir(n); return [d/"queue"/f"{i}.json", *(d/"work"/i/x for x in ("final.mp4", "short.mp4", "thumbnail.jpg"))]


def files(n, i):
    """Name, size and time of the files that the owner answers to. It changes with every new version, and nothing has to be read."""
    out = []
    for f in parts(n, i):
        try: s = f.stat(); out.append((f.name, s.st_size, s.st_mtime_ns))
        except OSError: pass
    return tuple(out)


def seen(i): return format(int.from_bytes(hashlib.sha256(repr(files(meme.CHANNEL, i)).encode()).digest()[:8], "big"), "x")


def print_of(i):
    """meme.fingerprint of this version, or "" while a big film is still being read beside the page."""
    try: old = meme.printed(i)[2]             # it was read before, perhaps by the team or before the last start
    except OSError: old = ""
    if old: return old
    k, now_ = (meme.CHANNEL, i), files(meme.CHANNEL, i)
    if PRINTS.get(k, ("",))[0] == now_: return PRINTS[k][1]
    if sum(x[1] for x in now_) <= SMALL: PRINTS[k] = now_, meme.fingerprint(i); return PRINTS[k][1]
    with JL:
        if not UNREAD: threading.Thread(target=read_films, daemon=True).start()
        UNREAD[k] = now_
    return ""


def read_films():
    """In a program of its own: it works on one channel at a time, as the page does, and must not wait for the page."""
    while True:
        with JL: k = next(iter(UNREAD), None); was = UNREAD.get(k)
        if not k: return
        try: p = subprocess.run([sys.executable, "-c", "import sys, meme; print(meme.fingerprint(sys.argv[1]))", k[1]], cwd=meme.HERE, env={**os.environ, "MEME_CHANNEL": k[0]}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600).stdout.strip()
        except (OSError, subprocess.SubprocessError): p = ""
        if files(*k) == was: PRINTS[k] = was, p
        with JL: UNREAD.pop(k, None); last = not UNREAD
        if last: return


def said_yes(i):
    """meme.approved() without reading a big film for the page. The upload itself always reads the file."""
    f = meme.WORK/i/"approval.json"
    if not f.exists() or not (meme.WORK/i/"final.mp4").exists(): return False
    yes, p = json.loads(f.read_text())["fingerprint"], print_of(i)
    if p: return p == yes
    return all(max(x.stat().st_mtime, x.stat().st_ctime) <= f.stat().st_mtime for x in parts(meme.CHANNEL, i) if x.exists())      # nothing was touched since the yes


def the_same(i, q):
    """The press belongs to the version that stood on the page. A video that was made again meanwhile was watched by nobody."""
    p, s = q.get("print"), q.get("seen")
    if p and ((meme.WORK/i/"final.mp4").exists() and meme.fingerprint(i)) != p or not p and s and s != seen(i): raise ValueError("This video was made again. Watch it first.")


BROKEN = {"approval.json": "the note with your yes. Put it right, then watch it and say yes again.", "posted.json": "the note where it is online. Put it right, then tell the app again where it is online.", **{f: f"the note about its upload. It may still go out, so I send nothing and stop nothing until that is clear. Put it right: then I look {w} first." for f, w in meme.PLANS.items()}}


half = meme.torn                              # is this small file broken? The Mac went off while it was written


def mend(i):
    """A broken note goes aside, it is not deleted. Then the owner answers again. Where the plans know that it is online, that stays."""
    bad = [f for f in (meme.WORK/i/n for n in BROKEN) if half(f)]
    if not bad: raise ValueError("Nothing is broken here any more.")
    there, seek = [], []
    try:                                       # the uploads first: as long as it is not clear what became of them, nothing changes
        if half(meme.WORK/i/"publish.json"):
            with publisher.alone(False): there += [f"{x} (at Buffer)" for x in publisher.find_again(i)]; seek.append("in Buffer")
        for k in youtube.keys(i):
            if half(youtube.file(k)):
                with youtube.alone(f"film-{meme.CHANNEL}-{k}", False): there += ["YouTube"]*youtube.find_again(meme.CHANNEL, k); seek.append("on YouTube")
    except BlockingIOError: raise ValueError("An upload is just running. Try again in a few minutes.")
    on = meme.posted(i) if half(meme.WORK/i/"posted.json") else {}
    for f in bad:
        if f.name not in meme.PLANS: f.replace(f.with_name(f.name+".broken"))
    if there: send_soon(); tube_soon()         # without a yes it is taken back now
    said = "" if not seek else f"It is right again. I found this video: {' and '.join(dict.fromkeys(there))}."+(" It is not sent a second time." if meme.approved(i) else " It has no yes, so I take it back.") if there else f"It is right again. I looked {' and '.join(dict.fromkeys(seek))}, and nothing of this video is there."
    if on: meme.keep(meme.WORK/i/"posted.json", json.dumps(on))
    return said


TOLD = set()


def fault(where, e):
    """Into the log once, not with every look at the page."""
    t = f"{where}: {type(e).__name__}: {e}"
    if t not in TOLD: TOLD.add(t); print(t, flush=True)


def one(i):
    """One video for the pages. A broken file is one row with its reason, and never hides the others."""
    try: return look(i)
    except (Exception, SystemExit) as e:
        fault(f"{meme.CHANNEL} {i}", e)
        d = meme.WORK/i; m = brain.read(meme.QUEUE/f"{i}.json", {}); m = m if isinstance(m, dict) else {}; bad = next((n for n in BROKEN if half(d/n)), "" if m else "story")
        why = "This video has a broken file: "+BROKEN[bad] if bad in BROKEN else "This video has a broken file: its script. Throw it away, or press 'Copy the problem for Claude' in Settings." if bad else "This video has a broken file. Press 'Copy the problem for Claude' in Settings."
        name = str(m.get("title") or m.get("caption") or i.replace("-", " ").capitalize()); gone = (d/"dropped.txt").exists(); final = d/"final.mp4"
        film = {k: f"/{k}/{meme.CHANNEL}/{i}?{final.stat().st_mtime:.0f}" for k in ("video", "poster")} if final.exists() else {}      # the finished video is still there to watch
        return {"id": i, "state": "dropped" if gone else "new", "posted": {}, "plan": {}, "places": list(meme.SITES), "takes": 0, "quick": m.get("quick") is True, "caption": str(m.get("caption") or name), "title": name, "description": str(m.get("description") or ""), "seen": seen(i), **film,
                "problem": why, **({"why": "You threw it away."} if gone else {"broken": bad or "file", "stuck": True, "stuck_why": why})}


def owner_reads(t):
    """Why a video needs help, in the owner's words. Older notes carry an order for the Animator after the first sentence."""
    m = re.match(r"(\d+) pictures? (?:is|are) still not clear enough\.", t)
    if m: return ("One moment of this film is" if m[1] == "1" else f"{m[1]} moments of this film are")+" not clear enough yet. Press Try again, or say what should be different."
    return t


def remarks(d):
    """What the Checker wants the owner to look at: a second in the video that goes out, and one sentence."""
    x = brain.read(d/"look.json", [])
    return [{"at": max(0, float(r["at"])) if isinstance(r.get("at"), (int, float)) else None, "say": str(r["say"])[:300]} for r in x if isinstance(r, dict) and r.get("say")][:12] if isinstance(x, list) else []


def look(i):
    if any(half(meme.WORK/i/n) for n in BROKEN): raise ValueError("half a file")
    d, posted, m = meme.WORK/i, meme.posted(i), json.loads((meme.QUEUE/f"{i}.json").read_text())      # half a script: one() says it in the owner's words
    final, ok = d/"final.mp4", said_yes(i)
    state = ("dropped" if (d/"dropped.txt").exists() else "posted" if m and len(posted) == len(meme.places(i)) else "upload" if ok and (meme.READY/i).exists() else "approved" if ok
             else "waiting" if final.exists() else "takes" if meme.takes(i) or list(d.glob("s*/take_t*.mp4")) else "new")
    out = {"id": i, "state": state, "posted": posted, "plan": {k: v for k, v in publisher.plan(i).items() if k in ("at", "sites")}, "places": list(meme.places(i)), "takes": len(meme.takes(i)), "quick": m.get("quick") is True, **{k: str(m.get(k) or "") for k in ("caption", "title", "description")}, "seen": seen(i)}
    if not meme.whole(m): out["clip"] = True      # an old clip with one scene: nobody can change it any more
    if final.exists():
        if state != "dropped": out["print"] = print_of(i)      # it comes back with the yes
        if remarks(d): out["look"] = remarks(d)
        t = final.stat().st_mtime
        out.update(video=f"/video/{meme.CHANNEL}/{i}?{t:.0f}", poster=f"/poster/{meme.CHANNEL}/{i}?{t:.0f}", made=t)
    if (d/"sheet.jpg").exists():
        out["sheet"] = f"/sheet/{meme.CHANNEL}/{i}?{(d/'sheet.jpg').stat().st_mtime:.0f}"
    if state == "dropped":
        out["why"] = re.sub(r"^owner said no: ", "You said no: ", (d/"dropped.txt").read_text())[:400]
    bad = meme.problems(i)
    if bad:
        out["problem"] = "; ".join(bad)
    k = youtube.short(i); p = youtube.plan(k)
    if p: out["ys"] = {**{x: v for x, v in p.items() if x in ("state", "at", "link", "why", "stats")}, **({"state": "stopping"} if youtube.HALT(k).exists() else {})}      # the upright video, with the owner's own sign-in
    if m.get("kind") == "film":
        out["long"] = "film" in meme.places(i)
        out["yt"] = {**{k: v for k, v in youtube.plan(i).items() if k in ("state", "at", "link", "why", "stats", "extras")}, **({"state": "stopping"} if youtube.plan(i) and youtube.HALT(i).exists() else {}), "next": youtube.film_time(meme.CHANNEL, i) if state in ("waiting", "upload") and not posted.get("film") else ""}
        out["film"] = {**{k: m.get(k) for k in ("logline", "question", "cause", "turn", "belief", "links", "sources", "next")}, "chapters": [{"title": c["title"], "lines": [s["say"] for s in c["shots"]]} for c in m.get("chapters") or []] if not bad else []}
        out["changed"], out["stuck"] = final.exists() and not bad and not story.fresh(i, m), (d/"needs-you").exists()
        if out["changed"] and meme.damaged(i): out["damaged"] = True
        if out["stuck"]: out["stuck_why"] = owner_reads((d/"needs-you").read_text())[:600]
        out["unread"] = sum(isinstance(s, dict) and s.get("opened") is False for s in m.get("sources") or [])      # sources that nobody could open on this computer
        for k, f in (("short", "short.mp4"), ("thumb", "thumbnail.jpg"), ("still", "short.mp4")):
            if final.exists() and (d/f).exists(): out[k] = f"/{k}/{meme.CHANNEL}/{i}?{(d/f).stat().st_mtime:.0f}"
    if "scenes" in m:
        out["story"] = {k: m[k] for k in brain.KEEP if k in m}
        out["changed"] = final.exists() and not bad and not story.fresh(i, m)
        out["clips"] = []
        out["stuck"] = (d/"needs-you").exists()
        if out["stuck"]: out["stuck_why"] = owner_reads((d/"needs-you").read_text())[:600]
        out["seen"] = brain.read(d/"seen.json", {})
        for n in range(1, len(m["scenes"])+1 if not bad else 1):
            k = story.picked(i, m, n)
            wait = n > 1 and m["scenes"][n-1].get("start") != "new" and not story.picked(i, m, n-1)
            out["clips"].append({"chosen": k and k["seed"], "waits": bool(wait), "all": [
                {"seed": x["seed"], "ok": x["ok"], "why": x["why"], "url": f"/clip/{meme.CHANNEL}/{i}/{n}/{x['seed']}"} for x in story.clips(i, m, n)]})
    return out


def planned_day(n, i): return growth.due(n, [one(x) for x in meme.ids()]).get(i)
def film_day(n, i): return planned_day(n, i) or youtube.film_time(n, i)


def names(videos):
    """Two videos with one title: the newer one is called version 2 on the pages. The titles for YouTube stay."""
    def born(v):
        try: s = (meme.WORK/v["id"]).stat(); return getattr(s, "st_birthtime", v.get("made") or s.st_mtime)
        except OSError: return time.time()
    many = collections.Counter(q for v in videos for q in {(v["title"] or v["caption"]).strip().lower(), v["caption"].strip().lower()}-{""}); n = {}
    for v in sorted(videos, key=lambda v: (born(v), v["id"])):
        t = {(v["title"] or v["caption"]).strip().lower(), v["caption"].strip().lower()}-{""}; k = max((n.get(q, 0) for q in t if many[q] > 1), default=0)+1
        for q in t: n[q] = k
        v["name"] = (v["title"] or v["caption"] or v["id"])+(f" (version {k})" if k > 1 else "")
        if k > 1: v["version"] = k
    return videos


def channel(n):
    try:
        info = channels.info(n)
        use(n)
        nums, w = numbers(), meme.WORK
        read = lambda f: json.loads(f.read_text()) if f.exists() else []
        videos = names([one(i) for i in meme.ids()]); due = growth.due(n, videos)
        for v in videos:
            v["due"] = due.get(v["id"], "")
            if v["due"] and (v.get("yt") or {}).get("next"): v["yt"]["next"] = v["due"]      # one planned time on every page
        return {"id": n, "kind": info.get("kind") or "story", "name": info["name"], "about": info["about"], "paused": channels.paused(n), "numbers": nums, "run": last_run(),
                "videos": videos, "ideas": [{**x, "id": brain.key(x)} for x in read(w/"ideas.json")], "typed": read(w/"typed.json"), "upload": {"film": signed(n), "ready": publisher.ready(n), "to": publisher.targets(n), "times": publisher.times(n), "next": publisher.next_time()}, "yt": youtube.show(n), "ends": youtube.ends(n), "views": brain.views(), "lessons": brain.read(brain.file("lessons.json"), {}).get("lessons", []), "plan": info, "learned": brain.learned()}
    except Exception as e:                    # one broken channel must not hide the others
        fault(n, e)
        return {"id": n, "name": n, "about": "", "paused": False, "error": "A file of this channel is broken, so I can not show it. Nothing is lost. Press 'Copy the problem for Claude' in Settings.", "numbers": [], "run": None, "videos": [], "ideas": [], "typed": [], "views": [], "lessons": [], "upload": {"ready": False, "to": {}, "times": [], "next": ""}, "plan": {}, "learned": {}}


def working():
    """What the night job is doing now, or None. A leftover note from a crash does not count."""
    try:
        r = json.loads((meme.HERE/"work/running.json").read_text())
        os.kill(r["pid"], 0)
    except (OSError, ValueError, KeyError):
        return None
    f = meme.channel_dir(r["channel"])/"work/night.log"
    r["line"] = f.read_text().strip().splitlines()[-1][:200] if f.exists() and f.stat().st_mtime > r["since"] and f.stat().st_size else ""
    return r


LOOK = {}


def chans():
    """All channels for the pages. A button can hold LOCK for a while (a long film is checked, GitHub or Buffer is slow): then the page gets the last look at once and never waits for it. Only right after a press it waits for a new look: the last one shows how it was before."""
    if LOCK.acquire(timeout=-1 if "at" not in LOOK else .4 if LOOK["since"] > LOOK.get("press", 0) else 3):
        try: t = time.monotonic(); LOOK["at"] = [channel(n) for n in channels.names()]; LOOK["since"] = t
        finally:
            try: use(meme.CATS)
            finally: LOCK.release()
    return [{**c} for c in LOOK["at"]]


def data():
    ch, c = chans(), auto.cfg()
    return {"now": time.time(), "night": {"on": auto.PLIST.exists(), "start": c["start"], "working": working()}, "hermes": HERMES["state"], "chat": helper.state(), "company": company.state(), "accounts": [{k: a[k] for k in ("id", "site", "name", "off") if k in a} for a in brain.read(publisher.ACCOUNTS, [])], "buffer": publisher.KEY.exists(),
            "jobs": jobs(), "hears": os.access(meme.path(c.get("hear_python") or str(meme.HERE/".hear/bin/python")), os.X_OK), "free_gb": round(shutil.disk_usage(meme.HERE).free/1e9), **home.NOW, "channels": ch}


def more(out, chans):
    """What the Growth page needs besides the plan: every video with its state, and the settings. The scripts are long, they come only when asked for."""
    by = {c["id"]: c for c in chans}
    for k in out["channels"]:
        c = by.get(k["id"]) or {}; up = c.get("upload") or {}
        k["clips"] = [{q: v[q] for q in ("id", "title", "caption", "description", "state", "posted", "plan", "places", "quick", "due", "video", "poster", "short", "thumb", "still", "why", "problem", "changed", "damaged", "stuck", "stuck_why", "long", "yt", "ys", "name", "version", "print", "seen", "look", "unread", "clip", "broken", "made") if q in v} for v in c.get("videos") or []]
        k["rules"], k["lessons"], k["upload"] = (c.get("learned") or {}).get("owner_rules") or "", c.get("lessons") or [], {"ready": bool(up.get("ready")), "film": bool(up.get("film")), "to": up.get("to") or {}}
        k["tube"] = {**{q: bool((c.get("yt") or {}).get(q)) for q in ("app", "ready", "gone")}, **{q: (c.get("yt") or {}).get(q) or "" for q in ("name", "said", "why")}, "replies": len((c.get("yt") or {}).get("comments") or []), "ends": c.get("ends") or ""}
        if c.get("error"): k["error"] = c["error"]
    s = growth.state()
    for k in out["channels"]: k["reads"] = growth.reads(k["id"], s, signed(k["id"]))
    out["pages"] = pages(); out["messages"] = HERMES.get("messages")
    out["up"] = {"tube": youtube is not None, "buffer": publisher.KEY.exists(), "accounts": [{k: a[k] for k in ("id", "site", "name", "off") if k in a} for a in brain.read(publisher.ACCOUNTS, [])], "make": company.settings()["make"], "free_gb": round(shutil.disk_usage(meme.HERE).free/1e9)}
    return out


# --- work that takes longer: Claude writes in one lane, the Mac makes videos in the other ---
LANES = {"write": None, "make": None}
WAIT = {"write": collections.deque(), "make": collections.deque()}
HOLD = {"write": 0, "make": 0}                # until this moment a lane starts nothing
PAST = meme.HERE/"work/jobs.json"
DONE = collections.deque(brain.read(PAST, []), maxlen=12)
PACE = float(os.environ.get("STUDIO_PACE") or 1)      # only the tests set it: then the server waits shorter
LAST = {"seen": time.monotonic(), "unsaved": False}      # this clock stands still while the Mac sleeps
JL = threading.RLock()                        # for the line. Who holds it never asks for LOCK
LINE, ENDING, NEWER = meme.HERE/"work/line.json", threading.Event(), threading.Event()
KEEP = ("lane", "channel", "label", "about", "cmd", "tell", "again", "came", "first")
OUTSIDE = (-signal.SIGHUP, -signal.SIGINT, -signal.SIGTERM, 128+signal.SIGHUP, 128+signal.SIGINT, 128+signal.SIGTERM)      # how a job ends when the Mac shuts down or somebody ends it. That is no fault of the film
CRASHES = 3


TELL = threading.local()                       # set while the assistant starts something: it wants to hear when it is ready


def log(t):
    """One line with the time in work/app.log, wherever this server was started from."""
    line, f = f"{time.strftime('%F %T')}  {t}", meme.HERE/"work/app.log"
    try:
        f.parent.mkdir(exist_ok=True)
        with open(f, "a") as h: h.write(line+"\n")
        if not os.path.samestat(os.fstat(1), os.stat(f)): print(line, flush=True)
    except (OSError, ValueError, RuntimeError): pass      # the disk is full, or the Terminal window that started it is closed


def job(lane, n, label, cmd, about, tell=False):
    return {"again": 0, "tell": tell, "id": secrets.token_hex(4), "lane": lane, "channel": n, "label": label, "about": about, "cmd": cmd, "lines": [], "state": "waiting", "since": time.time(), "came": time.time()}


def start(lane, n, label, cmd, about=""):
    j = job(lane, n, label, cmd, about, getattr(TELL, "on", False)); j["due"] = day_of(j)
    with JL:
        if ENDING.is_set(): raise ValueError("Channel Studio is just starting again. Press it once more in a moment.")
        if any(x and x["cmd"] == cmd and x["channel"] == n for x in [LANES[lane], *WAIT[lane]]):
            raise ValueError("That is already being done.")
        WAIT[lane].append(j); sort_line(); keep_line()
    advance(lane)


def day_of(j, plans=None):
    """The planned day of its video, or nothing. It needs LOCK and the right channel. plans: who asks for many jobs makes the plan of a channel only once."""
    if j["lane"] != "make": return ""
    n, plans = j["channel"], {} if plans is None else plans
    try:
        if n not in plans: plans[n] = growth.due(n, [one(x) for x in meme.ids()])
        d = plans[n].get(j["about"]) or ""; d and datetime.datetime.fromisoformat(d); return d      # a day that turn() could not read must fail here, not there
    except (Exception, SystemExit) as e: log(f"plan of {n}: {type(e).__name__}: {e}"); return ""      # that stops no work


def turn(j):
    """The video that goes out first is made first. A video without a day counts as planned for the second day after it was asked for: all that is for today or
    tomorrow goes before it, and it never waits for ever, because its day comes nearer like every other. Work that was cut off goes on first of all."""
    if j.get("first"): return 0
    if j.get("due"): return datetime.datetime.fromisoformat(j["due"]).timestamp()
    return datetime.datetime.combine(datetime.date.fromtimestamp(j.get("came") or 0)+datetime.timedelta(days=2), datetime.time()).timestamp()


def sort_line(): WAIT["make"] = collections.deque(sorted(WAIT["make"], key=turn))      # the writer's lane keeps the order of asking


def plan_again():
    """The plan moves with every video that is made, added or thrown away. So the days are looked up again before the next video is chosen."""
    if len(WAIT["make"]) < 2 or not LOCK.acquire(timeout=20): return      # the app is busy: then the order stays as it is
    try:
        plans = {}
        for j in list(WAIT["make"]): use(j["channel"]); j["due"] = day_of(j, plans)
        use(meme.CATS)
    except (Exception, SystemExit) as e: log(f"plan: {type(e).__name__}: {e}")      # for example: the channel was deleted a moment ago
    finally: LOCK.release()
    with JL: sort_line(); keep_line()


def in_use():
    """The assistant works, or the owner is just signing in to YouTube: the answer of Google comes back to this server. Then it must not end and not start again."""
    s = youtube.SIGN.get("srv"); return helper.NOW["busy"] or bool(s) and s.socket.fileno() >= 0


def takes_over(lane):
    """A new program waits to start. Then the lanes run empty: the maker begins no other film, and the writer goes on only as long as a film is being made anyway."""
    return NEWER.is_set() and not in_use() and (lane == "make" or not LANES["make"])


def advance(lane):
    with JL:
        if LANES[lane] or not WAIT[lane] or ENDING.is_set() or time.monotonic() < HOLD[lane] or takes_over(lane):
            return
        j = WAIT[lane].popleft()
        try:
            j["p"] = subprocess.Popen([sys.executable, *j["cmd"]], cwd=meme.HERE, env={**os.environ, "MEME_CHANNEL": j["channel"], "PYTHONUNBUFFERED": "1"}, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", start_new_session=True)
        except OSError as e: log(f"Not started: {e}"); return back(j, "The Mac could not start it at this moment. It tries again in a minute.", 60)
        LANES[lane] = j; j.update(state="working", since=time.time(), lines=[]); j.pop("first", None); j.pop("old", None)
        keep_line(); stay_awake(j["p"].pid)
    threading.Thread(target=follow, args=(lane, j), daemon=True).start()


def stay_awake(pid):
    """The Mac must not fall asleep in the middle of a film. This stands beside the job, because resume() knows a job by its command line."""
    tool = shutil.which("caffeinate")          # only a Mac has it, in /usr/bin
    try: tool and subprocess.Popen([tool, "-i", "-w", str(pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as e: log(f"caffeinate: {e}")


def keep_line(asked=False):
    """What runs and what waits, on disk after every change, so nothing is lost when the app ends. asked: the app ends on purpose, so that is no crash of the job that runs."""
    if ENDING.is_set(): return
    try: brain.write(LINE, [{**{k: j[k] for k in KEEP if k in j}, "pid": j["p"].pid if "p" in j else j.get("old", 0), **({"asked": True} if asked or "p" not in j else {})} for l in LANES for j in [LANES[l], *WAIT[l]] if j and j["state"] != "stopping"]); LAST["unsaved"] = False
    except OSError as e: LAST["unsaved"] = True; log(f"The line could not be written, it is tried again: {e}")      # a full disk must not hold up the work


def back(j, say, wait):
    """To the head of its lane. The pause is for a Mac that shuts down: nothing may start in that moment."""
    j.pop("p", None); j.update(state="waiting", first=True, since=time.time(), lines=[say])
    WAIT[j["lane"]].appendleft(j); HOLD[j["lane"]] = time.monotonic()+wait*PACE; keep_line()


def over(j, state, *say):
    """It leaves the line and stands in the list of finished work, with the reason."""
    j.update(state=state, ended=time.time(), lines=[*j["lines"], *say])
    DONE.appendleft({k: v for k, v in j.items() if k not in ("p", "cmd")})
    try: brain.write(PAST, list(DONE))
    except OSError as e: log(f"The list of finished work could not be written: {e}")


def gives_up(j, why):
    """It died too often. The owner decides: the team leaves the video alone as long as this note is there, and Try again takes the note away."""
    d = channels.meme.channel_dir(j["channel"]); film = j["lane"] == "make" and re.fullmatch(r"[a-z0-9][a-z0-9-]*", j["about"]) and (d/f"queue/{j['about']}.json").exists()
    why = why+" Press Try again." if film else why.replace("this film", "this work")+" Start it again."; over(j, "failed", why)
    if film:
        try: meme.keep(d/"work"/j["about"]/"needs-you", why)
        except OSError as e: log(f"needs-you: {e}")


def hit(pid, how=signal.SIGTERM):
    """A signal for a job and its helpers. macOS answers 'not permitted' when the job has just ended."""
    try: os.killpg(pid, how)
    except (ProcessLookupError, PermissionError): pass


def runs(pid, cmd):
    """Is this job still there? The number alone can belong to another program by now."""
    for _ in range(9):
        try: s = subprocess.run(["ps", "-ww", "-o", "stat=", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout.strip(); return bool(s) and s[0] != "Z" and " ".join(cmd[:2]) in s
        except OSError: time.sleep(.2)         # the Mac has no room for another program at this moment
    return False


def resume():
    """Takes over the work that ran or waited when the app ended. An end on purpose counts for nothing. Work during which the app died three times stops, and the owner reads why.
    This comes before the app can be reached: a button that is pressed before the line is read would write over it."""
    old, dead, saved, plans = [], [], [], {}
    try: saved = json.loads(LINE.read_text()) if LINE.exists() else []
    except ValueError as e: LINE.replace(LINE.with_name("line-torn.json")); log(f"The saved line could not be read, it is kept as work/line-torn.json: {e}")
    with LOCK, JL:
        for x in saved if isinstance(saved, list) else []:
            try:
                n, cmd, pid, about = x["channel"], x["cmd"], x.get("pid") or 0, x["about"]
                if x["lane"] not in LANES or cmd[0] not in ("brain.py", "story.py", "film.py", "brands.py") or n not in channels.names(): log(f"Not started again: {x['label']}"); continue
                if about.startswith("typed:") and about[6:] not in brain.read(channels.meme.channel_dir(n)/"work/typed.json", []): continue      # answered or thrown away since
                j = {**job(x["lane"], n, x["label"], cmd, about, x.get("tell") is True), "again": x.get("again", 0)+bool(pid and not x.get("asked")) if "came" in x else 0}      # without "came" it is from the program that counted every end as a crash
                j["came"] = x.get("came") or j["came"]
                if pid or x.get("first"): j["first"] = True
                if pid and runs(pid, cmd): old.append((pid, cmd)); j["old"] = pid
            except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e: log(f"Not started again: {type(e).__name__}: {e}"); continue      # no job at all
            if j["again"] >= CRASHES: gives_up(j, "The app ended three times during this film."); dead.append(j); continue
            if any(w["cmd"] == cmd and w["channel"] == n for w in WAIT[j["lane"]]): continue
            try: use(n); j["due"] = day_of(j, plans)
            except (Exception, SystemExit) as e: log(f"{n}: {type(e).__name__}: {e}")
            WAIT[j["lane"]].append(j)
        use(meme.CATS); sort_line(); keep_line()
        for l in HOLD: HOLD[l] = float("inf")
    threading.Thread(target=go_on, args=(old, dead), daemon=True).start()


def go_on(old, dead):
    """Nobody listens to the old jobs any more. They must be gone before the line moves: as long as one of them holds its film, the new one would go away again."""
    try:
        for n in range(150):                   # half a minute at most
            for pid, _ in old:
                if n in (0, 100): hit(pid, signal.SIGKILL if n else signal.SIGTERM)
            old = [x for x in old if runs(*x)]
            if not old: break
            time.sleep(.2)
    finally:
        for l in LANES: HOLD[l] = 0; advance(l)
    for j in dead: ready(j)


def follow(lane, j):
    p, broke = j["p"], []
    def read():
        for line in p.stdout:
            if line.strip():
                if line.startswith("STORY "):
                    j["about"] = line.split()[1]      # the sentence has become a film: the saved line must know that at once
                    with JL: keep_line()
                else:
                    j["lines"] = j["lines"][-30:]+[line.strip()[:400]]; j["at"] = time.time()
                    if line.startswith("Traceback (most recent"): broke.append(1)
    r = threading.Thread(target=read, daemon=True); r.start(); rc = p.wait()
    if rc: hit(p.pid)                          # its helpers must not go on alone, and one that still holds the pipe must not hold up the lane
    r.join(5)
    with JL:
        if ENDING.is_set(): return             # the line on disk says already that it goes on
        LANES[lane] = None                     # first of all, so whatever goes wrong below holds up nobody
        if j["state"] != "stopping" and (rc < 0 or rc in OUTSIDE):
            j["again"] += rc not in OUTSIDE
            if j["again"] < CRASHES: return back(j, "It was ended from outside. It goes on by itself in a moment.", 20)
            gives_up(j, "The Mac ended this film three times in the middle. Close other heavy programs.")
        elif j["state"] == "stopping": over(j, "stopped")
        elif rc == 0: over(j, "done")
        else: over(j, "failed", *(["The program made a mistake here. Press Try again. If it happens again, tell Claude."] if broke and re.match(r"[\w.]+(:|$)", (j["lines"] or [""])[-1]) else []))
        keep_line()
    try: plan_again()
    finally: advance(lane)
    if j["state"] == "failed" or j["tell"] and j["state"] != "stopped":
        ready(j)


def tell_owner(t):
    with LOCK: use(meme.CATS); say = helper.prepare(t)
    say()


def ready(j):
    v = channels.meme.channel_dir(j["channel"])/"work"/j["about"]/"final.mp4" if re.fullmatch(r"[a-z0-9][a-z0-9-]*", j["about"]) else None
    good = j["state"] == "done"; note = v and v.with_name("needs-you"); why = "" if good else owner_reads(note.read_text().strip()) if v and note.exists() else growth.reason(j)      # the plain sentence of the team, if there is one
    t = (f"New stories are ready for {j['channel']}." if j["lane"] == "write" else f"Your video is ready: {j['about']} ({j['channel']}). Yes or no?") if good else f"This did not work: {j['label']}. {why}"
    with LOCK:                                # helper.tell needs the right channel, but it must not hold up the app
        use(j["channel"]); say = helper.prepare(t, *([j["about"]] if good and v and v.exists() else []))
    say()


def stop(ident):
    with JL:
        for lane in LANES:
            for j in list(WAIT[lane]):
                if j["id"] == ident:
                    WAIT[lane].remove(j); over(j, "stopped", "Taken out of the line by you."); keep_line(); return log(f"Taken out of the line by the owner: {j['label']} ({j['channel']})")
            j = LANES[lane]
            if j and j["id"] == ident and j["p"].poll() is None:
                j["state"], j["until"] = "stopping", time.monotonic()+60*PACE; hit(j["p"].pid); keep_line(); log(f"Stopped by the owner: {j['label']} ({j['channel']})")


def jobs():
    with JL:
        out = [x for l in LANES for x in [LANES[l], *WAIT[l]] if x]+list(DONE)
        return [{k: v for k, v in j.items() if k not in ("p", "cmd")} for j in out]


# --- a new version ---
def update():
    """Takes a newer version when git can go forward by itself. new_files() then sees them, and the server starts itself again."""
    def git(*a):
        try: return subprocess.run(["git", *a], cwd=meme.HERE, capture_output=True, text=True, timeout=90, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
        except FileNotFoundError: raise ValueError("A small free program is missing. Open Terminal, type xcode-select --install and press Enter. Then try again.")
        except subprocess.TimeoutExpired: raise ValueError("GitHub does not answer. Look at your internet, then try again.")
    busy_ = any(LANES.values()); later = "The new version is here. It starts by itself "+("as soon as the work that runs now is ready." if busy_ else "in a few seconds.")+" You do not have to do anything."
    r = git("fetch", "-q", "origin", "claude/peaceful-turing-hkcjfm")
    if r.returncode:
        log("Update: "+" ".join(r.stderr.split())[-400:])
        raise ValueError("There is no way to GitHub right now. Look at your internet, then try again." if re.search(r"resolve host|connect|timed out|network|unreachable|SSL|early EOF|hung up", r.stderr, re.I) else "This Mac could not look for a new version. Tell Claude on your Mac: The update button of Channel Studio does not work.")
    if git("rev-list", "--count", "HEAD..FETCH_HEAD").stdout.strip() == "0":
        if program() == SEEN["tried"] and not SEEN["good"]: raise ValueError("The new version is here, but it does not start on this Mac. So the old one goes on. Tell Claude on your Mac: The new version of Channel Studio does not start.")
        return {"new": False, "said": "You have the newest version." if program() == RUNS else later}
    r = git("merge", "--ff-only", "FETCH_HEAD")
    if not r.returncode: SEEN["button"] = True; log("Update: a new version is here"); return {"new": True, "said": later}
    log("Update: "+" ".join((r.stderr or r.stdout).split())[-400:])
    if "would be overwritten" in r.stderr: raise ValueError("There is a newer version, but some files were changed on this Mac and are not saved yet. Nothing was changed. Tell Claude on your Mac: Save the changes in Channel Studio, then take the newest version.")
    raise ValueError("There is a newer version, but this Mac has changes of its own, and the button can not join the two. Nothing was changed. Tell Claude on your Mac: Join the newest version of Channel Studio with the changes on this Mac.")


def marks(files): return sorted((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in files)
def program(): return marks(f for f in meme.HERE.glob("*.py") if not f.name.startswith("test_"))


RUNS = program()                               # the files of the program that runs
SEEN = {"files": None, "shown": False, "tried": None, "good": False, "button": False}      # button: the owner asked for the update and waits for it


def new_files():
    """Did an update change the files? Files that are still being written wait for the next look. New pages alone are shown at once. A new program must first prove that it
    starts. Then the lanes run empty, and the server starts itself again (main part). A program that does not start changes nothing."""
    try: now, new = program(), marks(leaves())
    except OSError: return
    if (now, new) != SEEN["files"]: SEEN.update(files=(now, new), shown=False); NEWER.clear(); return
    if now == RUNS:
        if not SEEN["shown"]:
            try: SHOWN.update(shelf()); SEEN["shown"] = True
            except OSError: pass               # a page is just being replaced: the next look shows it
        return
    if now == SEEN["tried"]: return NEWER.set() if SEEN["good"] else None
    SEEN["tried"] = now
    try: r = subprocess.run([sys.executable, "-c", "import app"], cwd=meme.HERE, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL); why = r.stderr.strip()[-600:] if r.returncode else ""
    except (OSError, subprocess.TimeoutExpired) as e: why = str(e)
    SEEN["good"] = not why
    if why:
        log("The new program does not start, so the old one goes on: "+why)
        if SEEN["button"]: SEEN["button"] = False; threading.Thread(target=tell_owner, args=("The new version of Channel Studio does not start on this Mac. The old one goes on and nothing is lost. Tell Claude on your Mac: The new version of Channel Studio does not start.",), daemon=True).start()
    else: NEWER.set(); log("A new program is here. It starts as soon as nothing is being made")


# --- what the buttons do ---
def tell(*a):
    """meme.py keeps its own rules, for example that a changed video needs a new yes."""
    r = subprocess.run([sys.executable, str(meme.HERE/"meme.py"), *a, "--channel", meme.CHANNEL], cwd=meme.HERE, capture_output=True, text=True)
    if r.returncode:
        raise ValueError((r.stderr or r.stdout).strip().removeprefix("STOP: "))


def text(q, k, most=600, need=True):
    v = str(q.get(k) or "").strip()
    if need and not v:
        raise ValueError("Please write something first.")
    return v[:most]


def busy(i):
    j = LANES["make"]
    if j and j["about"] == i and j["channel"] == meme.CHANNEL:
        raise ValueError("This video is being made right now. Stop it first.")
    if any(j["about"] == i and j["channel"] == meme.CHANNEL for j in list(WAIT["make"])):
        raise ValueError("This video waits in the line already. Stop it there first.")
    if any(c.get("video") == i and c["channel"] == meme.CHANNEL for c in company.state()["all"]):
        raise ValueError("The team is making this video right now. Wait until it is ready, or turn the team off first.")


def take_idea(k):
    f = meme.WORK/"ideas.json"
    ideas = brain.read(f, [])
    x = next((x for x in ideas if brain.key(x) == k), None)
    if not x:
        raise ValueError("That story is not in the list any more.")
    return x, lambda: brain.write(f, [y for y in ideas if brain.key(y) != k])


def script(new, old):
    """The owner's own edits. Only the story fields, and only a complete story is saved."""
    x = {**old, **{k: new[k] for k in brain.KEEP if k in new}}
    bad = story.check(x)
    if bad:
        raise ValueError("Not saved: "+"; ".join(bad)+".")
    return x


def report():
    """Everything Claude needs to find a problem, for the owner to paste. No names, no keys."""
    run = lambda *a: (lambda r: (r.stdout+r.stderr).strip())(subprocess.run(a, cwd=meme.HERE, capture_output=True, text=True, timeout=60))
    log = meme.HERE/"work/app.log"
    out = ["CHANNEL STUDIO PROBLEM REPORT", "version "+run("git", "log", "-1", "--format=%h %cs"), run(sys.executable, "meme.py", "doctor")]
    for j in jobs()[:6]:
        out.append(f"\nJOB {j['label']} ({j['state']})\n"+"\n".join(j["lines"][-14:]))
    for i in meme.ids():
        m = meme.load(i)
        if "scenes" in m and not meme.problems(i) and (meme.WORK/i).exists():
            out.append(f"\nVIDEO {i}, joined: {(meme.WORK/i/'final.mp4').exists()}")
            for k in range(1, len(m["scenes"])+1):
                out += [f"  scene {k} clip {c['seed']}: {c['ok']} {c['why']}" for c in story.clips(i, m, k)]
    out.append("\nLOG\n"+(re.sub(r"#[\w-]{20,}", "#key", log.read_text())[-2500:] if log.exists() else "none"))
    return "\n".join(out).replace(str(Path.home()), "~").replace(Path.home().name, "me")[:20000]


def tube_soon():
    """A long film takes minutes to go up, so it runs on its own and keeps the Mac awake."""
    company.tube()


READS = threading.Lock()


def signed(n):
    try: return bool(youtube and youtube.ready(n))
    except (OSError, ValueError, KeyError): return False


def read_numbers(only=None):
    """Followers and views of all channels, once a day, or one channel now. The sites are asked outside of LOCK, so the page never waits for them."""
    said = []
    if not READS.acquire(blocking=False): return ["They are being read now."]
    try:
        for k in growth.kits():
            n = k["id"]
            if only not in (None, n) or n not in channels.names(): continue
            with LOCK: s = growth.state(); can = growth.reads(n, s, signed(n)); use(n); vs = [one(i) for i in meme.ids()]; use(meme.CATS)
            for site in ("tt", "yt"):
                a = s.get(n, {}).get("auto", {}).get(site)
                if not can[site] or not only and not counts.due(a): continue
                if only and time.time()-(a or {}).get("tried", 0) < 120: said.append("Read a moment ago. Wait two minutes."); continue      # a site that is asked too often stops answering
                got, why = None, ""
                try: got = counts.tiktok(k["handle"]) if site == "tt" else counts.youtube(youtube.token(n), growth.now().date())
                except Exception as e:
                    why = str(e) if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) or type(e).__name__ in ("SignedOut", "Refused") else "It did not work this time. It tries again in two hours."; print("numbers:", type(e).__name__, flush=True)
                if why: said.append({"tt": "TikTok: ", "yt": "YouTube: "}[site]+why)
                with LOCK:
                    use(n)
                    try:
                        have = {(x["meme"], x["site"]): x for x in numbers()}
                        for i, place, views, watched in growth.counted(n, site, got, vs, why):      # one line a week for each video is enough to learn from
                            old = have.get((i, place))
                            if not old or (datetime.date.today()-growth.day(old["date"])).days >= 7: meme.log(i, place, views, watched)
                    finally: use(meme.CATS)
    finally: READS.release()
    return list(dict.fromkeys(said))          # the same sentence once, also when it is true for both sites


def numbers_daily():
    time.sleep(20)
    while True:
        try: read_numbers()
        except Exception as e: print("numbers:", type(e).__name__, e, flush=True)
        time.sleep(600)


def keep(kit, what):
    """The picture of a channel goes into the Downloads folder, and Finder shows it. A file that is already there is never replaced."""
    k = next((k for k in brands.kits() if k["id"] == kit), None); f = k and what in ("profile", "banner") and brands.art(kit, what)
    if not f: raise ValueError("There is no such picture.")
    d = Path.home()/"Downloads"; d.mkdir(exist_ok=True); n = 1
    while (to := d/f"{k['handle']}-{what}{f'-{n}' if n > 1 else ''}{f.suffix}").exists() and to.read_bytes() != f.read_bytes(): n += 1
    shutil.copyfile(f, to)
    if sys.platform == "darwin": subprocess.run(["open", "-R", str(to)])
    return to.name


def send_soon():
    """Uploads run beside the app, so a click never waits for them."""
    with open(meme.HERE/"work/publisher.log", "a") as log:
        subprocess.Popen([sys.executable, "publisher.py", "run"], cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


def take_back(i, wait=True):
    """A video that changes or goes away must not be uploaded any more. The film first: that is only a note and never waits. Returns what is still under way."""
    why, busy_, mine = [meme.lost(i)] if meme.lost(i) else [], "", [k for k in youtube.keys(i) if youtube.plan(k)]
    for k in mine:
        try: youtube.stop(meme.CHANNEL, k)
        except ValueError as e: why.append(f"The Short: {e}" if len(mine) > 1 and youtube.small(k) else str(e))
    if mine: tube_soon()
    if publisher.plan(i):
        try:
            with publisher.alone(wait): publisher.stop(i)
            if why: why.append("The short is stopped.")
        except BlockingIOError: busy_ = "The short is going up to Buffer right now. The team takes it back as soon as that ends."      # its yes is gone, so the next round stops it
        except (ValueError, OSError) as e: why.append(f"The short: {e}")
    if meme.lost(i):                           # a Stop for the part that nobody can see now is kept until its note is right again
        for k in youtube.keys(i):
            if half(youtube.file(k)): youtube.HALT(k).touch()
    if why: raise ValueError(" ".join([*why, busy_]).strip())
    return busy_


def still_open(i):
    """Before a video changes or goes away. All that can say no says it here, before anything is touched: a refused press changes nothing."""
    busy(i)
    if meme.approved(i): raise ValueError("You said yes to this video. Take back your yes first.")
    if meme.lost(i): raise ValueError(meme.lost(i))
    if any(youtube.plan(k).get("state") == "out" for k in youtube.keys(i)): raise ValueError("The film is public already. Change it in YouTube Studio.")
    on = [publisher.LABEL[s] for s, x in publisher.plan(i).get("sites", {}).items() if x["state"] == "out"]
    if on: raise ValueError(f"It is already out on {' and '.join(on)}. Delete it there yourself if you do not want it.")


def whole_story(i):
    if not meme.whole(meme.load(i)): raise ValueError("This old video is one clip. It can only be thrown away.")


def no_more(i):
    """Stop. The yes goes away even when a place does not answer, so nothing new starts and the team stops the rest later."""
    mine = [p for p in map(youtube.plan, youtube.keys(i)) if p]; film = bool(mine)
    gone = lambda: (meme.WORK/i/"approval.json").unlink(missing_ok=True)
    if not any(p.get("state") == "out" for p in mine): gone()      # first of all, so an upload that runs right now ends too
    try: more = take_back(i, wait=False)
    finally:
        if publisher.plan(i) or any(p and p.get("state") != "out" for p in map(youtube.plan, youtube.keys(i))): gone()      # what is not public yet must not go on
        if not meme.approved(i): shutil.rmtree(meme.READY/i, ignore_errors=True)
        if publisher.plan(i): send_soon()
    team = "" if company.open_() else " Turn the team on, so it tries again when a connection fails."
    if film: return {"said": f"Stopping it on YouTube. The page of the film says when that is done. {more}".strip()+team}
    return {"said": f"{more}{team}"} if more else {"said": "Stopped. The video waits for your yes again."}


def delete_channel(n, q):
    """Only after the owner said twice that they are sure. Nothing may be on its way: a video that still goes out, or one that is being made."""
    if q.get("sure") is not True: raise ValueError("Press Yes, delete it, when you are sure.")
    if n == meme.CATS: raise ValueError("This channel can only be paused.")
    out = [i for i in meme.ids() if any(p and p.get("state") != "out" for p in map(youtube.plan, youtube.keys(i))) or any(s["state"] in ("new", "sending", "planned") for s in publisher.plan(i).get("sites", {}).values()) or meme.lost(i)]
    if out: raise ValueError(f"{len(out)} {'video of this channel still goes' if len(out) == 1 else 'videos of this channel still go'} out. Open {'it' if len(out) == 1 else 'them'} and press Stop the upload first.")
    f = meme.ROOT/"work/paused"; was = f.exists(); f.parent.mkdir(exist_ok=True); f.touch()      # from now on the team takes nothing new from it
    try:
        if any(c.get("channel") == n for c in company.state()["all"]): raise ValueError("The team is making something for this channel right now. Wait until it is done, or turn the team off first.")
        with JL:
            if any(j and j["channel"] == n for j in LANES.values()): raise ValueError("Something is being made for this channel right now. Stop it on the Team page first.")
            for l in WAIT:
                for j in [j for j in WAIT[l] if j["channel"] == n]: WAIT[l].remove(j)
            keep_line()
        said = youtube.forget(n) if youtube.account(n).exists() else ""
        growth.leave(n)
    except Exception:
        if not was: f.unlink(missing_ok=True)
        raise
    if not was: f.unlink(missing_ok=True)          # when it comes back, it is as it was
    use(meme.CATS); channels.delete(n)
    return {"said": "Deleted. You can get it back under Add a channel."+(f" YouTube: {said}" if said else "")}


def send_out(n, i, q):
    """The owner's yes. Every place gets exactly one way: YouTube goes with the owner's own sign-in where there is one, all the rest through Buffer.
    A second press changes nothing that is on its way: it only plans what is still missing."""
    if meme.broken(i): raise ValueError(meme.broken(i))      # before the yes is saved
    when, out, same = q.get("when") or "next", meme.posted(i), meme.approved(i) and (meme.READY/i).exists()
    going = lambda k: same and youtube.plan(k).get("state") not in (None, "error") and not youtube.HALT(k).exists()
    sent = lambda s: same and publisher.has(i, s)
    tube = [k for k in youtube.keys(i) if youtube.ready(n) and youtube.place(k) in meme.places(i) and youtube.place(k) not in out and not going(k) and not (youtube.small(k) and sent("youtube"))]
    for k in tube: youtube.free(k)                 # a wrong time or a film that is still there must fail before the yes is saved
    mine = [youtube.place(k) for k in youtube.keys(i) if k in tube or going(k)]
    buf = [] if same and publisher.plan(i) else list(publisher.open_(i, mine))      # what Buffer has already stays exactly as it is
    under = [youtube.plan(k).get("at") for k in youtube.keys(i) if going(k)]+([publisher.plan(i)["at"]] if same and publisher.plan(i) else [])
    if not tube and not buf and under:
        t = next((x for x in under if x), None); return {"at": t, "said": "It is planned already."+(f" It goes out {publisher.words(t)}." if t and publisher.when(t) > publisher.now() else "")}
    film_, at = i in tube, None
    if tube or buf:
        near = next((x for x in under if x and publisher.when(x) > publisher.now()+datetime.timedelta(minutes=10)), None)      # the rest of a video goes out together with it
        at = near if near and when in ("plan", "next") else film_day(n, i) if film_ and when in ("next", "plan") else when == "plan" and planned_day(n, i) or publisher.time_of("next" if when == "plan" else when)
    if not same:
        if at and (publisher.plan(i) or any(map(youtube.plan, youtube.keys(i)))):
            take_back(i)
            for k in tube: youtube.free(k)         # an old version that is just being stopped: the new one waits for that
        tell("approve", i, "--words", f"approve {i} ({'the owner told Hermes' if q.get('tell') else 'clicked in Channel Studio'})"); f = meme.WORK/i/"approval.json"
        if q.get("print") and brain.read(f, {}).get("fingerprint") != q["print"]: f.unlink(missing_ok=True); raise ValueError("This video was made again. Watch it first.")      # it changed while the yes was being written
        tell("pack", i)
    now_ = when == "now"
    for k in tube: youtube.schedule(k, None if now_ else at, q.get("synthetic") is True or meme.load(i).get("kind") != "film")      # videos made of AI pictures look real, so they always say so
    if tube: tube_soon()
    if buf: publisher.schedule(i, at, mine); send_soon()
    if not tube and not buf: return {"said": "Approved. Uploads are not connected yet, so upload it by hand or connect them in Settings."}
    long_ = "film" in meme.places(i); names = {"film": "the film on YouTube", "youtube": "the Short on YouTube" if long_ else "YouTube", "tiktok": "TikTok"}
    on = [youtube.place(k) for k in tube]+buf; hand = [s for s in meme.places(i) if s not in on and s not in mine and s not in out and not sent(s)]
    if film_: said = "The film goes up to YouTube now and becomes public "+("as soon as it is there." if now_ else f"by itself: {publisher.words(at)}.")+(f" {' and '.join(names[s][0].upper()+names[s][1:] if k == 0 else names[s] for k, s in enumerate(on[1:]))} {'go' if len(on) > 2 else 'goes'} out {'now too' if now_ else 'at the same time'}." if on[1:] else "")
    else: said = f"It goes out on {' and '.join(names[s].replace('the Short on ', '') for s in on)}: {'as soon as it is there' if now_ and not buf else publisher.words(at)}."
    if hand: said += f" Put {' and '.join('it on TikTok' if s == 'tiktok' else names[s] if long_ else 'it on YouTube' for s in hand)} by hand, or connect that place in Settings."
    return {"at": at, "said": "Approved. "+said+("" if company.open_() else " Turn the team on, so it can check that it really went out.")}


GONE_NOW = {"make", "finish", "better", "redo", "use", "save", "change", "describe", "approve", "posted", "tube_upload", "upload_again", "tube_again"}


def do(what, n, q):
    """One button press. Runs under LOCK with the right channel selected."""
    i = str(q.get("id") or "")
    video = {"make", "finish", "better", "stop_story", "redo", "use", "save", "change", "describe", "approve", "unapprove", "reject", "bring_back", "show_file", "numbers", "posted", "unposted", "stop_upload", "upload_again", "film_text", "tube_upload", "tube_again", "tube_drop", "script", "mend"}
    if what in video and q.get("kind") != "idea" and i not in meme.ids():
        raise ValueError("That video is not in this channel.")
    if what in GONE_NOW and q.get("kind") != "idea" and (meme.WORK/i/"dropped.txt").exists(): raise ValueError("You threw this video away. Bring it back first.")      # an old window still shows it
    if what in ("go", "think", "complete", "accept") and channels.paused(n):
        raise ValueError(f"{channels.info(n)['name']} is paused. Start it again in Settings, Channel settings.")
    if what == "go":                          # the one box
        t = " ".join(text(q, "thought", 1500).split()); story.typed(add=t)
        if channels.info(n).get("kind") == "film" and q.get("fast") is not True:
            start("write", n, "Looking into: "+t[:80], ["brain.py", "complete", "--", t], "typed:"+t)
        else:
            start("make", n, t, ["story.py", "idea", "--", t], "typed:"+t)
    elif what == "forget":
        story.typed(done=str(q.get("thought") or ""))
    elif what == "finish":
        if meme.approved(i) and story.fresh(i, meme.load(i)): raise ValueError("You said yes to this video. Take back your yes first.")
        (meme.WORK/i/"needs-you").unlink(missing_ok=True)
        start("make", n, meme.load(i)["caption"], ["story.py", "finish", i], i)
    elif what == "better":
        whole_story(i); wish = text(q, "wish", 1500); still_open(i); the_same(i, q)
        more_ = take_back(i, wait=False); start("make", n, meme.load(i)["caption"], ["story.py", "better", "--", i, wish], i)
        if publisher.plan(i): send_soon()          # the round that runs now ends, the next one takes the upload back
        return {"said": more_} if more_ else {}
    elif what == "report":
        return {"text": report()}
    elif what == "update":
        return update()
    elif what == "think":
        w = text(q, "wish", need=False)
        start("write", n, "Writing new stories", ["brain.py", "think", "--wish", w] if w else ["brain.py", "think"])
    elif what == "complete":
        start("write", n, "Building a story from your thought", ["brain.py", "complete", "--", text(q, "thought", 1500)])
    elif what == "change":
        if q.get("kind") != "idea":
            whole_story(i); busy(i)
            if meme.approved(i): raise ValueError("You said yes to this video. Take back your yes first.")
        start("write", n, "Changing a story", ["brain.py", "change", "--", "idea" if q.get("kind") == "idea" else "story", i, text(q, "wish", 1500)], i)
    elif what == "describe":
        start("write", n, "Writing a title and description", ["brain.py", "describe", i], i)
    elif what == "save":
        if q.get("kind") == "idea":
            x, _ = take_idea(i)
            new = script(q["story"], x)
            f = meme.WORK/"ideas.json"
            if new != x:
                new.pop("judge", None)         # those marks were for the old words
                new["action"] = new["logline"]
            brain.write(f, [new if brain.key(y) == i else y for y in brain.read(f, [])])
            return {"id": brain.key(new)}
        busy(i)
        if meme.approved(i): raise ValueError("You said yes to this video. Take back your yes first.")      # new words would take the yes away without a word
        m = meme.load(i)
        brain.write(meme.QUEUE/f"{i}.json", script(q["story"], m) if "scenes" in m else {**m, **{k: text(q["story"], k, 1000) for k in ("title", "description")}})
    elif what == "accept":
        x, gone = take_idea(i)
        if not meme.whole(x):
            raise ValueError("This is an old short idea. Use 'Build a story from it'.")
        new = brain.accept(x); gone()
        if company.open_():
            company.wake()                       # the team makes it
        else:
            start("make", n, x["caption"], ["story.py", "finish", new], new)
        return {"id": new}
    elif what == "refuse":
        x, gone = take_idea(i)
        brain.remember("refused", x, text(q, "why", need=False)); gone()
    elif what == "make":
        (meme.WORK/i/"needs-you").unlink(missing_ok=True)
        start("make", n, f"Making {meme.load(i)['caption']}", ["story.py", "finish", i] if meme.load(i).get("kind") == "film" else ["story.py", "make", i, "--takes", str(max(1, min(12, int(q.get("takes") or 4))))], i)
    elif what == "redo":
        busy(i); story.redo(i, int(q["scene"]))
        start("make", n, f"Making {meme.load(i)['caption']}", ["story.py", "make", i], i)
    elif what == "use":
        busy(i); story.use(i, int(q["scene"]), int(q["seed"]))
        m = meme.load(i)
        if not all(story.picked(i, m, k) for k in range(1, len(m["scenes"])+1)):     # the Mac goes on with the next scene
            start("make", n, f"Making {m['caption']}", ["story.py", "make", i], i)
    elif what == "approve":
        m = meme.load(i)
        if meme.whole(m) and not story.fresh(i, m):
            raise ValueError("A file of this video is damaged. Press Try again, then it is put together once more. What is ready is kept." if meme.damaged(i) else "The script changed after this video was made. Press Make it again first.")
        the_same(i, q)
        return send_out(n, i, q)
    elif what == "stop_upload":
        return no_more(i)
    elif what == "tube_drop":
        gone = [youtube.drop(n, k) for k in youtube.keys(i) if youtube.plan(k) and youtube.plan(k).get("on", youtube.me(n)) != youtube.me(n)]
        if not gone: youtube.drop(n, i)            # says why there is nothing to forget
    elif what == "upload_again":
        with publisher.alone():
            publisher.again(i)
        send_soon()
    elif what == "tube_app":
        youtube.save_app(text(q, "id", 400), text(q, "secret", 400))
    elif what == "tube_page":                  # fixed pages of Google, for the steps in Settings
        subprocess.run(["open" if sys.platform == "darwin" else "true", {"project": "https://console.cloud.google.com/projectcreate", "api": "https://console.cloud.google.com/apis/library/youtube.googleapis.com", "hours": "https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com", "consent": "https://console.cloud.google.com/auth/overview", "client": "https://console.cloud.google.com/auth/clients/create"}[q["page"]]])
    elif what == "tube_sign_in":
        subprocess.run(["open" if sys.platform == "darwin" else "true", youtube.sign_in(n)])
    elif what == "tube_forget":
        return {"said": youtube.forget(n)}
    elif what == "tube_upload":                # a film that was approved before YouTube was connected
        if not youtube.ready(n): raise ValueError("Connect YouTube first, in Settings, Uploads and the team.")
        if "film" not in meme.places(i): raise ValueError("This is a one minute video. It has no long film to upload.")
        if not meme.approved(i): raise ValueError("Say yes to the film first.")
        the_same(i, q)
        return send_out(n, i, {**q, "when": "plan"})
    elif what == "tube_again":
        for k in youtube.keys(i): youtube.again(n, k)
        tube_soon()
    elif what == "reply":                      # the owner's yes to exactly these texts
        r = youtube.reply(n, q.get("items")); tube_soon(); return r
    elif what == "reply_skip":
        youtube.skip(n, i)
    elif what == "buffer_connect":
        return {"found": [{k: a[k] for k in ("site", "name")} for a in publisher.connect(text(q, "key", 2000))]}
    elif what == "buffer_again":
        if not publisher.KEY.exists(): raise ValueError("Paste your Buffer key first.")
        return {"found": [{k: a[k] for k in ("site", "name")} for a in publisher.look_again()]}
    elif what == "buffer_choose":
        publisher.choose(n, str(q["site"]), str(q["account"]))
    elif what == "times":
        publisher.set_times(n, text(q, "times"))
    elif what == "company_make":
        brain.write(company.SET, {**brain.read(company.SET, {}), "make": "night" if q.get("make") == "night" else "always"})
    elif what == "company_choose":
        brain.write(company.SET, {**brain.read(company.SET, {}), "choose": "owner" if q.get("choose") == "owner" else "team"})
    elif what == "company":
        r = subprocess.run([sys.executable, "company.py", "on" if q.get("on") else "off"], cwd=meme.HERE, capture_output=True, text=True, timeout=90)
        if r.returncode:
            raise ValueError((r.stderr or r.stdout).strip().removeprefix("STOP: "))
        return {"said": r.stdout.strip().splitlines()[-1]}
    elif what == "unapprove":
        return no_more(i)
    elif what == "reject":
        still_open(i); the_same(i, q); why = text(q, "why", need=False); more_ = take_back(i, wait=False)
        tell("drop", i, f"owner said no: {why or 'no reason given'}")
        if publisher.plan(i): send_soon()
        return {"said": more_} if more_ else {}
    elif what == "mend":
        said = mend(i); return {"said": said} if said else {}
    elif what == "bring_back":
        (meme.WORK/i/"dropped.txt").unlink(missing_ok=True)
    elif what == "unposted":                   # the owner pressed "It is online" by mistake: only that one mark goes
        site, f = str(q.get("site")), meme.WORK/i/"posted.json"; x = brain.read(f, {})
        k = youtube.short(i) if site == "youtube" else i
        if publisher.plan(i).get("sites", {}).get(site, {}).get("state") == "out" or site != "tiktok" and youtube.plan(k).get("state") == "out": raise ValueError("The team put it online there. Take it away on the site itself.")
        if site not in x: raise ValueError("Its numbers say that it is online there." if site in meme.posted(i) else "It is not marked as online.")
        x.pop(site); brain.write(f, x)
    elif what == "posted":
        tell("posted", i, q["site"])
    elif what == "numbers":
        tell("log", i, q["site"] if q.get("site") in ("tiktok", "film") else "youtube", str(int(q["views"])), str(float(q["watched"])))
    elif what == "rules":
        f = brain.file("memory.json")
        brain.write(f, {**brain.read(f, {}), "notes": text(q, "notes", 2000, need=False)})
    elif what == "plan":
        c = channels.info(n)
        brain.write(meme.ROOT/"channel.json", {**c, **{k: text(q, k) for k in ("name", "about", "look", "idea", "language")}})
    elif what == "pause":
        f = meme.ROOT/"work/paused"; f.parent.mkdir(exist_ok=True)
        f.touch() if q.get("on") else f.unlink(missing_ok=True)
    elif what == "delete_channel":
        return delete_channel(n, q)
    elif what == "new_channel":
        r = subprocess.run([sys.executable, "channels.py", "new", *(f"--{a}={text(q, b)}" for a, b in (("title", "name"), ("about", "about"), ("look", "look"), ("idea", "idea"), ("language", "language"))), "--", text(q, "short", 31)],
                           cwd=meme.HERE, capture_output=True, text=True)
        if r.returncode:
            raise ValueError((r.stderr or r.stdout).strip().splitlines()[-1].removeprefix("STOP: "))
    elif what == "night":
        r = subprocess.run([sys.executable, "auto.py", "on" if q.get("on") else "off"], cwd=meme.HERE, capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise ValueError((r.stderr or r.stdout).strip().removeprefix("STOP: "))
    elif what == "show_file":
        f = meme.READY/i/f"{i}.mp4"
        if not f.exists():
            raise ValueError("Approve it first.")
        if sys.platform == "darwin":
            subprocess.run(["open", "-R", str(f)])
        return {"file": str(f)}
    elif what == "script":                    # to read, with its sources
        return {"film": one(i).get("film") or {}}
    elif what == "film_text":
        import film
        return {"text": film.texts(meme.load(i), json.loads((meme.WORK/i/"plan.json").read_text()))[0]}
    elif what == "upload_page":                # a fixed list: the page can not open anything else
        subprocess.run(["open" if sys.platform == "darwin" else "true", {"youtube": "https://www.youtube.com/upload", "film": "https://www.youtube.com/upload", "tiktok": "https://www.tiktok.com/upload"}[q["site"]]])
    elif what == "film":
        home.answer(i, str(q.get("ask") or ""), q.get("yes") is True, text(q, "words", need=q.get("yes") is not True), q.get("made"))
    elif what == "stop":
        stop(str(q["job"]))
    else:
        raise ValueError("Unknown button.")
    return {}


def ask_hermes():
    while True:
        try:
            helper.call("/v1/toolsets"); HERMES["state"] = "on"
        except ValueError:
            HERMES["state"] = "off" if shutil.which("hermes") or shutil.which(str(Path.home()/".local/bin/hermes")) else "missing"
        try: HERMES["messages"] = helper.messages()
        except Exception as e: print("messages:", type(e).__name__, e, flush=True)
        time.sleep(15)


def media(kind, n, i, scene=None, seed=None):
    if n not in channels.names() or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", i):
        return None
    d = meme.channel_dir(n)/"work"/i
    if kind == "clip":
        return d/f"s{scene}"/f"take_t{seed}.mp4"
    if kind in ("short", "thumb"):
        return d/{"short": "short.mp4", "thumb": "thumbnail.jpg"}[kind]
    if kind == "sheet":
        return d/"sheet.jpg"
    v = d/("short.mp4" if kind == "still" else "final.mp4")
    if kind == "video" or not v.exists():
        return v
    if kind != "still" and (d/"thumbnail.jpg").exists():
        return d/"thumbnail.jpg"
    p = POSTERS/f"{n}--{i}-{kind}-{v.stat().st_mtime:.0f}.jpg"
    if not p.exists():
        POSTERS.mkdir(mode=0o700, exist_ok=True)
        part = p.with_suffix(f".{threading.get_ident()}.jpg")
        meme.ff(*(("-ss", 1.5) if kind == "still" else ()), "-i", v, "-frames:v", 1, "-vf", "scale=540:-2", "-q:v", 3, part)
        part.rename(p)
    return p


def film_picture(f):
    """A frame from a third of the way in: films often open on black."""
    p = POSTERS/f"film-{f.stem}-{f.stat().st_mtime:.0f}.jpg"
    if not p.exists():
        length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout or 0)
        part = p.with_suffix(f".{threading.get_ident()}.jpg")
        meme.ff("-ss", length/3, "-i", f, "-frames:v", 1, "-vf", "scale=1280:-2", "-q:v", 3, part)
        part.rename(p)
    return p


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError): super().handle_error(request, client_address)      # a closed window is not a fault


ODD = re.compile(r"Errno|Traceback|invalid literal|could not convert|codec can|NoneType|object |index out of|unexpected keyword|\w+(Error|Exception|Expired)\b")
ASIDE = {"update", "buffer_again"}            # GitHub and Buffer may take long, and neither belongs to one channel: nobody waits for them
ONCE = threading.Lock()


def plain(e):
    """The reason for the owner. What the program wrote for the owner stays; everything else is a fault and goes into the log."""
    t = str(e).strip().removeprefix("STOP: ")
    if isinstance(e, json.JSONDecodeError): print(f"button: {type(e).__name__}: {e}", flush=True); return "A file of this is broken. Press 'Copy the problem for Claude' in Settings."
    if isinstance(e, (ValueError, RuntimeError, SystemExit)) and not isinstance(e, UnicodeError) and " " in t and not ODD.search(t): return t[:900]
    print(f"button: {type(e).__name__}: {e}", flush=True); return "That did not work. Try again in a minute."


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *a: None

    def reply(self, code, body=b"", kind="text/plain; charset=utf-8", **extra):
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": len(body), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; font-src data:; frame-ancestors 'none'", **{k.replace("_", "-"): v for k, v in extra.items()}}.items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(body)

    guest = property(lambda self: isinstance(self.server, Door))         # it came over the Wi-Fi, so it must be a linked phone

    def visitor(self):
        """The linked phone that asks, or nothing."""
        return phone.known(phone.token(self.headers.get("Cookie")))

    def door(self, post=False):
        """Everything that comes over the Wi-Fi passes here first. True: it may go on to the studio."""
        path, agent, w, html = unquote(urlsplit(self.path).path), self.headers.get("User-Agent", ""), self.wfile, "text/html; charset=utf-8"
        if not phone.saved()["on"] or not phone.near(self.client_address[0]) or not phone.host_ok(self.headers.get("Host", "")): self.close_connection = True; self.reply(403, b"No."); return False      # also for a connection that is still open
        m = re.fullmatch(r"/(pair|enter)/([\w-]{16,80})", path)
        def inside(t, to): self.reply(303, Location=to, Set_Cookie=f"{phone.COOKIE}={t}; Path=/; HttpOnly; SameSite=Strict; Max-Age=34560000")
        if m and m[1] == "pair" and not post: self.reply(200, phone.pair_page(m[2]), html)
        elif m and m[1] == "pair": t = phone.link(m[2], agent); inside(t, "/hello") if t else self.reply(200, phone.pair_page(""), html)
        elif m and not post and phone.known(m[2]): inside(m[2], "/growth")
        elif path in ("/growth.css", "/font.css", "/icon.png") and not post: return True
        elif not self.visitor(): self.reply(403, phone.stranger(), html)
        elif path == "/hello": self.reply(200, phone.hello(agent), html)
        elif path == "/app.webmanifest": self.reply(200, json.dumps(phone.manifest(phone.token(self.headers.get("Cookie")))).encode(), "application/manifest+json")
        elif path == "/": self.reply(303, Location="/growth")
        else: return True
        return False

    def trusted(self):
        LAST["seen"] = time.monotonic()
        if self.guest: return "X-Key" in self.headers and bool(self.visitor())      # another website can not send this header
        return secrets.compare_digest(self.headers.get("X-Key", ""), KEY)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0) if (self.headers.get("Content-Length") or "0").isdigit() else 1 << 30
        if self.guest and urlsplit(self.path).path != "/do": self.close_connection = True; self.door(True); return
        if (not phone.near(self.client_address[0]) or not phone.host_ok(self.headers.get("Host", "")) if self.guest else self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost")) or not self.trusted() or size > 200_000:
            self.close_connection = True
            return self.reply(403, b"Not allowed.")
        try:
            q = json.loads(self.rfile.read(size))
            what, n = str(q["do"]), str(q.get("channel") or meme.CATS)
            if self.guest and what in phone.MAC_ONLY: raise ValueError("Do this on your Mac.")
            if what in ("phone", "phone_code", "phone_unlink"):
                out = door_switch(q.get("on") is True) if what == "phone" else {"code": phone.invite()} if what == "phone_code" else phone.unlink(str(q["id"]))
                return self.reply(200, json.dumps({"ok": True, **(out or {})}).encode(), "application/json")
            if n not in channels.names():
                raise ValueError("There is no such channel.")
            if what == "growth_add":
                form = "short" if q.get("format") == "short" else "film"; t = " ".join(text(q, "about", 1000).split())
                with LOCK: use(meme.CATS); start("write", meme.CATS, "A new channel: "+t[:80], ["brands.py", "plan", "--format", form, "--", t], "new-channel")
                return self.reply(200, b'{"ok": true}', "application/json")
            if what in ("growth_voice", "growth_own"):
                k = str(q["kit"])
                if not brands.made(k) or k not in channels.names(): raise ValueError("Open the channel first, in the steps under Set it up.")
                with LOCK: use(k); start("write", k, *(("The voices", ["film.py", "samples", *(["--again"] if q.get("again") else [])]) if what == "growth_voice" else ("Installing the own voice", ["film.py", "setup", "--own"])), "voices")
                return self.reply(200, b'{"ok": true}', "application/json")
            if what == "growth_read":
                bad = read_numbers(str(q["kit"]))
                if bad: raise ValueError(" ".join(bad))
                return self.reply(200, b'{"ok": true}', "application/json")
            if what == "growth_save":
                return self.reply(200, json.dumps({"ok": True, "file": keep(str(q["kit"]), str(q["art"]))}).encode(), "application/json")
            if what.startswith("growth_"):
                with LOCK: growth.do(what[7:], q); LOOK["press"] = time.monotonic()
                return self.reply(200, b'{"ok": true}', "application/json")
            if what in ("say", "answer", "hush", "new_chat"):        # the chat waits for nothing else
                out = {"say": lambda: helper.say(text(q, "text", 4000), text(q, "facts", 2500, need=False)), "answer": lambda: helper.answer(str(q["id"]), q["yes"] is True), "hush": helper.stop, "new_chat": helper.fresh}[what]()
            elif what in ASIDE:
                if not ONCE.acquire(blocking=False): raise ValueError("I am looking already. Wait a moment.")
                try: out = do(what, n, q)
                finally: ONCE.release()
            else:
                with LOCK:
                    use(n); TELL.on = q.get("tell") is True
                    try: out = do(what, n, q)
                    finally: LOOK["press"] = time.monotonic()
            code, out = 200, {"ok": True, **(out or {})}
        except (Exception, SystemExit) as e:      # a button always gets an answer
            code, out = 400, {"ok": False, "why": plain(e)}
        self.reply(code, json.dumps(out, ensure_ascii=False).encode(), "application/json")

    def do_GET(self):
        if self.guest:
            if not self.door(): return
        elif self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.reply(403, b"This page only works on this Mac.")   # stops other websites from reading it
        path = unquote(urlsplit(self.path).path)
        if path == "/alive":                    # answered at once, however busy the app is
            t = self.trusted(); return self.reply(503 if t and ENDING.is_set() else 200 if t else 403, json.dumps({"pid": os.getpid()} if t else {}).encode(), "application/json")
        try:
            if path == "/data":
                if not self.trusted():
                    return self.reply(403, b"Open this from the Channel Studio app.")
                return self.reply(200, json.dumps(data(), ensure_ascii=False).encode(), "application/json")
            if path == "/growth-data":
                if not self.trusted():
                    return self.reply(403, b"Open this from the Channel Studio app.")
                ch = chans(); out = more(growth.data(ch), ch); out["team"] = growth.team(ch, {**company.state(), "diary": brain.read(company.DIARY, []), "times": brain.read(company.TIMES, {})}, jobs())
                out["chat"], out["hermes"], out["phone"] = helper.state(), HERMES["state"], None if self.guest else phone.state()
                out["voicing"] = next(({"channel": j["channel"], "state": j["state"], "line": (j["lines"] or ["It starts in a moment."])[-1].removeprefix("STOP: ")} for j in jobs() if j["about"] == "voices"), None)
                out["adding"] = [{"id": j["id"], "label": j["label"], "state": j["state"], "line": (j["lines"] or ["It starts in a moment."])[-1].removeprefix("STOP: "), "at": j.get("ended") or j["since"]} for j in jobs() if j["about"] == "new-channel"][:3]
                return self.reply(200, json.dumps(out, ensure_ascii=False).encode(), "application/json")
            if path == "/machine":
                if not self.trusted():
                    return self.reply(403, b"Open this from the Channel Studio app.")
                roots = [os.getpid(), *(x.get("pid") for x in company.state()["all"])]
                return self.reply(200, json.dumps(machine.look([r for r in roots if r])).encode(), "application/json")
            m = re.fullmatch(r"/kit/([a-z0-9-]+)-(profile|banner)", path)
            if m and (f := brands.art(m[1], m[2])):
                return self.file(f, "image/png" if m[2] == "profile" else "image/jpeg")
            m = re.fullmatch(r"/voice/([a-z0-9-]+)-(free|own)", path)
            if m and (f := meme.HERE/f"work/voices/{m[1]}-{m[2]}.m4a").exists(): return self.file(f, "audio/mp4")
            files = {"/growth": ("growth.html", "text/html; charset=utf-8"), "/growth.js": ("growth.js", "text/javascript"), "/growth.css": ("growth.css", "text/css"), "/": ("growth.html", "text/html; charset=utf-8"), "/studio": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript"), "/app.css": ("app.css", "text/css"), "/font.css": ("font.css", "text/css"), "/icon.png": ("icon.png", "image/png")}
            if path in files:
                b = SHOWN[files[path][0]]
                if self.guest and b.startswith(b"<!doctype html>"): b = b.replace(b'<html lang="en">', b'<html lang="en" data-phone>', 1).replace(b"<title>", b'<link rel="manifest" href="/app.webmanifest" crossorigin="use-credentials"><link rel="apple-touch-icon" href="/icon.png"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Studio"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><title>', 1)
                return self.reply(200, b, files[path][1])
            if path.startswith(("/film/", "/film-picture/")):
                _, what, i = path.split("/", 2)
                f = home.video(i)
                return self.reply(404, b"Not found") if not f else self.file(f, "video/mp4") if what == "film" else self.file(film_picture(f), "image/jpeg")
            m = re.fullmatch(r"/(video|poster|sheet|short|thumb|still)/([a-z0-9-]+)/([a-z0-9-]+)", path) or re.fullmatch(r"/(clip)/([a-z0-9-]+)/([a-z0-9-]+)/(\d)/(\d+)", path)
            f = media(*m.groups()) if m else None
            if not f or not f.exists():
                return self.reply(404, b"Not found")
            self.file(f, "video/mp4" if m[1] in ("video", "clip", "short") else "image/jpeg")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            print(f"{path}: {type(e).__name__}: {e}", flush=True); self.reply(500, b"This did not work. It tries again by itself. Does it stay? Close Channel Studio and open it again.")

    def file(self, f, kind):
        size, r = f.stat().st_size, re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        a, b = 0, size-1
        if r and (r[1] or r[2]):              # Safari plays video only when parts can be requested
            a, b = (int(r[1]), min(int(r[2] or size-1), size-1)) if r[1] else (max(0, size-int(r[2])), size-1)
            if a > b:
                return self.reply(416, Content_Range=f"bytes */{size}")
        with open(f, "rb") as h:              # in pieces, a long film is never in memory as a whole
            h.seek(a); left = b-a+1
            body = h.read(min(left, 1 << 20)); left -= len(body)
            self.reply(206 if r else 200, body, kind, Content_Length=b-a+1, Accept_Ranges="bytes", **({"Content_Range": f"bytes {a}-{b}/{size}"} if r else {}))
            while left > 0 and (body := h.read(min(left, 1 << 20))): self.wfile.write(body); left -= len(body)


class Door(http.server.ThreadingHTTPServer):
    """The second entrance, for the owner's linked phone on the same Wi-Fi."""
    daemon_threads = True
    def handle_error(self, *a): pass


DOOR = {"at": None}


def door_open():
    if DOOR["at"]: return
    p = phone.saved()["port"]
    try: DOOR["at"] = Door(("0.0.0.0", p), type("Guest", (Handler,), {"timeout": 60}))
    except OSError: raise ValueError(f"Another program on this Mac uses the entrance {p}.")
    threading.Thread(target=DOOR["at"].serve_forever, daemon=True).start()


def door_switch(on):
    if on:
        door_open()
        try: phone.agent(True)
        except ValueError: door_shut(); raise
        phone.switch(True); DOOR["awake"] = DOOR.get("awake") or phone.awake()
        return {"code": phone.invite()}
    phone.switch(False); door_shut(); phone.agent(False)


def door_shut():
    if DOOR["at"]: DOOR["at"].shutdown(); DOOR["at"].server_close(); DOOR["at"] = None
    if DOOR.get("awake"): DOOR.pop("awake").terminate()


def alive(note, old=False):
    """The studio that already runs, or nothing. Nothing can also mean that it is slow: only the lock says that it is gone. With old it is the server of a program from before December 25, 2026, which knows neither the lock nor the new buttons."""
    k = brain.read(note, {})
    for path in ("alive", "data") if old else ("alive",):
        try:
            r = urllib.request.Request(f"http://127.0.0.1:{int(k['port'])}/{path}", headers={"X-Key": k["key"]})
            return k if urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20).read()[:1] == b"{" and (path == "data" or not old) else None
        except urllib.error.HTTPError as e:
            if e.code != 404: return None
        except (OSError, KeyError, TypeError, ValueError, AttributeError, http.client.HTTPException): return None


def end_old(note):
    """After an update the server of the old program still runs. It gives the new pages to the window and does not know their buttons, and a second server beside it would make the same videos. So it ends here: it writes its line down, and the new one goes on with it. False: it does not end."""
    k = brain.read(note, {}); slow = not alive(note, old=True)      # slow: it can also be too busy to answer. Then only who really has the address of the note counts, and this one has the lock, so that is an old one
    if not isinstance(k, dict) or not str(k.get("port", "")).isdigit(): return None
    def out(*cmd):
        try: return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.splitlines()
        except (OSError, subprocess.SubprocessError): return []
    rows = {int(r.split(None, 1)[0]): r for r in out("ps", "-axww", "-o", "pid=", "-o", "command=") if r.strip()}; here = {f"{h}/app.py" for h in (meme.HERE, meme.HERE.resolve())}
    lsof = "/usr/sbin/lsof" if Path("/usr/sbin/lsof").exists() else "lsof"; ours = lambda p, r: any(h in r for h in here) or any(x[1:]+"/app.py" in here for x in out(lsof, "-a", "-p", str(p), "-d", "cwd", "-Fn") if x[:1] == "n")      # another copy of the studio is left alone
    door = {int(x) for x in out(lsof, "-t", "-nP", f"-iTCP:{int(k['port'])}", "-sTCP:LISTEN") if x.strip().isdigit()}      # who has its address, however it was started
    pids = [p for p, r in rows.items() if p not in (os.getpid(), os.getppid()) and re.search(r"app\.py.* --(serve|no-open)\b", r) and (p in door or not slow) and ours(p, r)]
    if slow and not pids: return None
    for sig, wait in ((signal.SIGTERM, 40), (signal.SIGKILL, 5)) if pids else ():
        for p in pids:
            try: os.kill(p, sig)
            except OSError: pass
        end = time.monotonic()+wait
        while time.monotonic() < end:
            if not any(up(p) for p in pids): log("The server of the program before the update ended"); return k
            time.sleep(.2)
    return False


def up(pid):
    """Is this process still there? One that ended and that nobody has asked about yet counts as gone."""
    try: s = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True, timeout=20).stdout.strip(); return bool(s) and s[0] != "Z"
    except (OSError, subprocess.SubprocessError): return False


def renew():
    """The install command asks this: an old server makes room for the new one, and an open window goes on."""
    note = meme.HERE/"work/app.json"
    if k := alive(note, old=True): serve(k["port"])


def hold(tries=20):
    """The lock of the one server. It holds this as long as it lives, also when it is too busy to answer. Nothing: another one has it."""
    h = open(meme.HERE/"work/app.lock", "a")
    for _ in range(tries):
        try: fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); return h
        except BlockingIOError: time.sleep(.1)      # the team looks at the lock for a moment too
    h.close()


def serve(port):
    """Starts the server in the background. It goes away at once when there is one already."""
    with open(meme.HERE/"work/app.log", "a") as out:
        subprocess.Popen([sys.executable, str(meme.HERE/"app.py"), "--serve", "--port", str(port)], cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True)


def stay(note, port):
    """The open window keeps the server awake, and brings it back when it ended: at the same address and with the same key, so the window goes on."""
    while True:
        time.sleep(20*PACE)
        try: alive(note) or serve(port)
        except OSError as e: log(f"The server could not be started: {e}")      # the next round tries it again


def window(url):
    """A real window when pywebview is installed (the app installs it). Otherwise the browser."""
    try:
        import webview
    except ImportError:
        return False
    try:
        webview.create_window("Channel Studio", url, width=1440, height=940, min_size=(900, 640), text_select=True)
        webview.start()
    except Exception as e:
        print(f"No window, so I use the browser: {e}", flush=True)
        return False
    return True


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--port", type=int, default=8765); a.add_argument("--no-open", action="store_true"); a.add_argument("--serve", action="store_true"); a.add_argument("--browser", action="store_true")
    o = a.parse_args()
    note = meme.HERE/"work/app.json"
    note.parent.mkdir(exist_ok=True)
    if not (o.no_open or o.serve):            # the window: it only shows what the server does
        k = alive(note)
        if not k:
            serve(o.port); end = time.monotonic()+60
            while not k and time.monotonic() < end: time.sleep(.25); k = alive(note)
        if not k and (h := hold(1)): h.close(); sys.exit("The studio did not start. See work/app.log.")
        k = k or brain.read(note, None) or sys.exit("The studio did not start. See work/app.log.")      # it lives, but it is very slow: its page comes when it answers
        url = f"http://127.0.0.1:{k['port']}/#{k['key']}"
        threading.Thread(target=stay, args=(note, k["port"]), daemon=True).start()
        if o.browser or not window(url):
            webbrowser.open(url)              # an open page keeps the server awake
        sys.exit()
    mine = hold()                             # never two servers: both would make the same films
    old = mine and end_old(note)
    if old: o.port = int(old["port"])         # the open window goes on at the same address
    if not mine or old is False or alive(note):
        log("Channel Studio is already running."); sys.exit(1)
    s, first = None, o.port
    while not s:
        try:
            s = Server(("127.0.0.1", o.port), Handler)
        except OSError:
            o.port += 1                       # another program uses this port
            if o.port > first+20:
                log("It did not start: no free port."); sys.exit(1)

    def asked(n, _):
        for x in signals: signal.signal(x, signal.SIG_IGN)      # a second one must not break off the clean end
        log(f"Asked to end ({signal.Signals(n).name[3:]})"); sys.exit()
    signals = [x for x in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP) if signal.getsignal(x) != signal.SIG_IGN]      # nohup: then it goes on when the Terminal window closes
    for x in signals: signal.signal(x, asked)
    new, wrong, stays = False, False, meme.HERE/"work/window.json"; KEY = same_key(stays) or KEY
    try:
        faulthandler.enable()                 # a crash inside Python leaves its place in the log
        if note.exists(): log("The server before this one was cut off: it crashed, or the Mac went off without warning")
        try: resume()
        except BaseException: ENDING.set(); raise      # not read to its end: then the saved line stays on disk as it is
        for f, x in ((stays, {"key": KEY}), (note, {"port": o.port, "key": KEY})):
            f.unlink(missing_ok=True)
            with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as h: json.dump(x, h)
        for f in (ask_hermes, home.watch, numbers_daily, s.serve_forever): threading.Thread(target=f, daemon=True).start()
        log(f"Channel Studio: http://127.0.0.1:{o.port}/")      # the key does not belong in the log file
        if not o.serve: print(f"http://127.0.0.1:{o.port}/#{KEY}", flush=True)
        if phone.saved()["on"]:
            try: door_open(); DOOR["awake"] = phone.awake()
            except (ValueError, OSError) as e: log(f"The door for the phone stays shut: {e}")
        while True:
            time.sleep(5*PACE); new_files()
            if LAST["unsaved"]:
                with JL: keep_line()
            for l in LANES:
                if (j := LANES[l]) and j["state"] == "stopping" and time.monotonic() > j["until"]: hit(j["p"].pid, signal.SIGKILL)      # it does not listen
                advance(l)                    # after a pause, and so that no lane ever stands still
            if NEWER.is_set() and not any(LANES.values()) and not in_use():
                LOCK.acquire()                # no button is in the middle of its work
                with JL: new = not any(LANES.values())
                if new: log("Starts again with the new program"); break
                LOCK.release()
            if o.serve and not DOOR["at"] and time.monotonic()-LAST["seen"] > 150*PACE and not any(LANES.values()) and not any(WAIT.values()) and not in_use():
                log("Ends: nothing left to do"); break
    except Exception as e:
        wrong = True; log(f"Ends because of a mistake in the program: {type(e).__name__}: {e}\n{traceback.format_exc()}")
    finally:
        with JL: keep_line(asked=not wrong); ENDING.set()      # the line stays on disk for the next start
        for j in LANES.values():
            if j and j["state"] == "stopping": over(j, "stopped")
            if j: hit(j["p"].pid)             # no half-made work goes on unseen
        shutil.rmtree(POSTERS, ignore_errors=True); door_shut()
        if brain.read(note, {}).get("key") == KEY and brain.read(note, {}).get("port") == o.port: note.unlink(missing_ok=True)
    if new:
        try: os.execv(sys.executable, [sys.executable, str(meme.HERE/"app.py"), "--serve" if o.serve else "--no-open", "--port", str(o.port)])
        except OSError as e: wrong = True; log(f"Ends: the new program could not be started: {e}")
    sys.exit(wrong)
