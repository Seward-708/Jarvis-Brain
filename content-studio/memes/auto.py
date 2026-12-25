#!/usr/bin/env python3
"""Nightly automation: Claude writes and checks, the Mac makes the videos, Hermes tells the owner. Never approves or posts.

Each night: rough ideas become full stories, stories the owner chose are made scene by scene and checked, and
when stories run low the brain proposes new ones for the owner to choose from. Every active channel gets its turn and a
fair share of the time; a problem in one channel does not stop the others.

  auto.py run      do tonight's work now
  auto.py on       check this Mac, then start it every night
  auto.py off      stop it
  auto.py status   on or off, and what the last run said
"""
import datetime, fcntl, html, json, os, plistlib, re, shutil, subprocess, sys, time
from pathlib import Path
import brain, channels, meme, story

HERE, WORK, HOME = meme.HERE, meme.WORK, meme.HERE/"work"     # HOME: things shared by all channels
LABEL = "local.meme-studio.nightly"
PLIST = Path.home()/"Library/LaunchAgents"/f"{LABEL}.plist"
CHECK, RESULT = HOME/"check-only", HOME/"check-result.txt"
MAX_WAITING = 3
IDEAS, PICKED = WORK/"ideas.json", WORK/"picked.json"


def about():
    return channels.info(meme.CHANNEL)


def write_picked(say):
    """What the owner picked. A full story goes to the videos to make; a rough thought becomes a story for the owner to read first."""
    if not PICKED.exists():
        return
    left, todo = [], json.loads(PICKED.read_text())
    for k, x in enumerate(todo):
        try:
            if meme.whole(x):
                say(f"To make: {brain.accept(x)}")
            else:
                brain.complete(f"{x['caption']}. {x.get('action', '')}", say)
        except brain.Tired:                      # Claude gives no answer now: this one and the others stay for later
            brain.write(PICKED, left+todo[k:]); raise
        except Exception as e:
            left.append(x); say(f"Could not write '{x['caption']}': {e}")
    brain.write(PICKED, left) if left else PICKED.unlink()


def new_ideas(c, say):
    if (IDEAS.exists() and json.loads(IDEAS.read_text())) or PICKED.exists() or not c["reviewer"]:
        return                                # the owner has not answered yet
    try:
        if not brain.fresh_research():
            try: brain.research(say)
            except Exception as e: say(f"Web research did not work ({e}). Going on without it.")
        brain.think(say=say)
    except Exception as e:
        say(f"Could not write new stories: {e}")


def cfg():
    return {"start": "01:30", "stories_per_night": 2, "hours": 3, "reviewer": "claude", "python": sys.executable, **meme.config(),
            **({"hours": float(os.environ["MEME_HOURS"])} if os.environ.get("MEME_HOURS") else {})}


def state(i):
    d = WORK/i
    if (d/"dropped.txt").exists(): return "dropped"
    if meme.approved(i): return "approved"
    if (d/"final.mp4").exists(): return "waiting"
    return "takes" if meme.takes(i) or list(d.glob("s*/take_t*.mp4")) else "new"


def by(s):
    return [i for i in meme.ids() if state(i) == s]


def page(lines):
    e, out = html.escape, []
    where = "" if meme.CHANNEL == meme.CATS else f" on channel {meme.CHANNEL}"
    for i in by("waiting"):
        out.append(f'<section><h2>{e(meme.load(i)["caption"])}</h2><video src="{i}/final.mp4" controls playsinline loop></video>'
                   f'<p>If you like it, reply to Claude: <b>approve {i}</b>{where}</p></section>')
    for i in by("takes"):
        out.append(f'<section><h2>{e(meme.load(i)["caption"])}</h2><p>Not finished. Open Channel Studio to see which scene needs you.</p></section>')
    dropped = "".join(f"<li>{e(i)}: {e((WORK/i/'dropped.txt').read_text())}</li>" for i in by("dropped"))
    f = WORK/"morning.html"
    f.write_text(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(about()["name"])}</title>
<style>body{{font:17px/1.5 -apple-system,sans-serif;max-width:900px;margin:32px auto;padding:0 16px}}video{{width:300px;max-width:100%}}img{{max-width:100%}}pre{{white-space:pre-wrap;font:inherit;background:#f3f3f3;padding:12px}}</style>
<h1>{e(about()["name"])}, {datetime.date.today():%A, %B %d}</h1><p>{len(by("waiting"))} waiting for you. Nothing has been posted.</p>
{''.join(out) or '<p>No new video to show.</p>'}
{'<h2>Dropped</h2><ul>'+dropped+'</ul>' if dropped else ''}
<h2>What happened</h2><pre>{e(chr(10).join(lines))}</pre>""")
    return f


def notify(text):
    if sys.platform == "darwin":
        subprocess.run(["osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "Meme studio"',
                        "-e", "end run", text], capture_output=True)


def run():
    HOME.mkdir(exist_ok=True)
    if CHECK.exists():                       # "on" asks: does this work when launchd starts it?
        CHECK.unlink()
        r = subprocess.run([sys.executable, str(HERE/"meme.py"), "doctor"], capture_output=True, text=True)
        RESULT.write_text(f"{r.returncode}\n{r.stdout}{r.stderr}")
        return
    lock = open(HOME/"auto.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Already running.")
    todo = channels.active()
    if not todo:
        print("Every channel is paused."); return
    turn = datetime.date.today().toordinal() % len(todo)
    todo, end = todo[turn:]+todo[:turn], time.time()+cfg()["hours"]*3600     # a different channel goes first each night
    for k, n in enumerate(todo):
        share = max(0.0, end-time.time())/3600/(len(todo)-k)
        if len(todo) > 1:
            print(f"== {n}", flush=True)
        (HOME/"running.json").write_text(json.dumps({"pid": os.getpid(), "channel": n, "since": time.time()}))     # for app.py
        r = subprocess.run([sys.executable, str(HERE/"auto.py"), "one"], env={**os.environ, "MEME_CHANNEL": n, "MEME_HOURS": f"{share:.3f}", "MEME_HAS_MAC": "1"},
                           stderr=subprocess.PIPE, text=True)
        if r.returncode:
            d = meme.channel_dir(n)/"work"; d.mkdir(exist_ok=True)
            why = (r.stderr.strip().splitlines() or ["unknown error"])[-1][-300:]
            print(f"{n} STOPPED: {why}", flush=True)
            with open(d/"auto.log", "a") as h:
                h.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M}\nThis channel STOPPED with an error: {why}\n")
    (HOME/"running.json").unlink(missing_ok=True)
    e = html.escape
    rows, total = "", 0
    for n in channels.names():
        d = meme.channel_dir(n)/"work"
        w = sum(1 for f in d.glob("*/final.mp4") if not (f.parent/"approval.json").exists() and not (f.parent/"dropped.txt").exists())
        total += w
        link = f'<a href="{e((d/"morning.html").as_uri())}">{e(channels.info(n)["name"])}</a>' if (d/"morning.html").exists() else e(channels.info(n)["name"])
        rows += f"<li>{link}: {w} waiting{', ideas to pick' if (d/'ideas.json').exists() else ''}{', paused' if channels.paused(n) else ''}</li>"
    (HOME/"all-channels.html").write_text(f'<!doctype html><meta charset="utf-8"><title>All channels</title><body style="font:18px/1.7 -apple-system,sans-serif;max-width:700px;margin:32px auto"><h1>All channels</h1><ul>{rows}</ul>')
    notify(f"{total} videos wait for your OK.")
    print(f"All channels: {HOME/'all-channels.html'}")


def one():
    """Tonight's work for one channel. Only run() starts this, so the lock is already held."""
    WORK.mkdir(exist_ok=True)
    c, lines, end = cfg(), [], time.time()+cfg()["hours"]*3600
    def say(t):
        lines.append(f"{datetime.datetime.now():%H:%M} {t}"); print(lines[-1], flush=True)
    try: write_picked(say)
    except brain.Tired as e: say(f"{e}. What you picked stays for the next night.")
    room = MAX_WAITING-len(by("waiting"))
    if room <= 0:
        say(f"{MAX_WAITING-room} videos already wait for your answer, so nothing new was made.")
    else:
        # yesterday's unfinished stories first; one that needs the owner's choice is not tried again
        todo = [i for i in by("takes")+by("new") if meme.whole(meme.load(i)) and not meme.problems(i) and not (WORK/i/"needs-you").exists()]
        for i in todo[:min(c["stories_per_night"], room)]:
            say(f"Making {i}")
            try:
                if not story.make(i, c["takes"], end, say) and time.time() < end:
                    (WORK/i/"needs-you").touch()
            except (brain.Tired, meme.Later) as e:       # nothing is wrong with the video, and the next one would fail too
                say(f"{i} is not finished: {e}. It goes on the next night."); break
            except Exception as e:
                if meme.full(e): say(f"{i} is not finished: {meme.FULL}."); break
                say(f"{i} FAILED: {e}")
        if not todo:
            say("No chosen story is left to make.")
    if len([i for i in by("new") if meme.whole(meme.load(i))]) < c["stories_per_night"]:
        new_ideas(c, say)
    f = page(lines)
    with open(WORK/"auto.log", "a") as h:
        h.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M}\n" + "\n".join(lines) + "\n")
    print(f"Morning page: {f}")


def ctl(*a):
    return subprocess.run(["launchctl", *a], capture_output=True, text=True)


def elsewhere(plist, name, label=""):
    """The folder of another copy of this program that this Mac starts under the same name, or None. The start file says it. With a label the Mac itself is asked too: a copy with another home folder does not see the file.
    A copy that is not there any more does not count."""
    try: p = plistlib.loads(plist.read_bytes()); said = "\n".join([f"{p.get('WorkingDirectory', '')}/{name}", *p.get("ProgramArguments", [])])
    except Exception: said = ""
    if label and shutil.which("launchctl"): said += "\n"+ctl("print", f"gui/{os.getuid()}/{label}").stdout
    return next((d for d in re.findall(rf"^\s*(/.*)/{re.escape(name)}\s*$", said, re.M) if Path(d).resolve() != HERE.resolve() and (Path(d)/name).exists()), None)


def only_mine(plist, name, label, what):
    if elsewhere(plist, name, label): meme.die(f"{what} belongs to another copy of Channel Studio. Open that one to switch it on or off.")


def off(quiet=False):
    only_mine(PLIST, "auto.py", LABEL, "The night job")
    ctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    PLIST.unlink(missing_ok=True)
    if not quiet:
        print("Nightly automation is OFF.")


def on():
    if not shutil.which("launchctl"):
        meme.die("this only works on a Mac")
    only_mine(PLIST, "auto.py", LABEL, "The night job")
    c = cfg()
    try:
        t = datetime.datetime.strptime(c["start"], "%H:%M")
    except ValueError:
        meme.die('"start" must look like 01:30')
    HOME.mkdir(exist_ok=True); PLIST.parent.mkdir(parents=True, exist_ok=True)
    off(quiet=True)
    dirs = [str(Path(shutil.which(x)).parent) for x in ("ffmpeg", "claude", "python3") if shutil.which(x)]
    PLIST.write_bytes(plistlib.dumps({
        "Label": LABEL, "WorkingDirectory": str(HERE), "ProcessType": "Interactive",
        "ProgramArguments": ["/usr/bin/caffeinate", "-i", meme.path(c["python"]), str(HERE/"auto.py"), "run"],
        "StartCalendarInterval": {"Hour": t.hour, "Minute": t.minute},
        "EnvironmentVariables": {"PATH": ":".join(dict.fromkeys(dirs+["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]))},
        "StandardOutPath": str(HOME/"launchd.log"), "StandardErrorPath": str(HOME/"launchd.log")}))
    RESULT.unlink(missing_ok=True); CHECK.touch()
    r = ctl("bootstrap", f"gui/{os.getuid()}", str(PLIST))
    if r.returncode == 0:
        ctl("kickstart", f"gui/{os.getuid()}/{LABEL}")
        for _ in range(60):
            if RESULT.exists() and RESULT.read_text().strip(): break
            time.sleep(0.5)
    got = RESULT.read_text() if RESULT.exists() else f"no answer from the scheduled job. {r.stderr}"
    CHECK.unlink(missing_ok=True)
    if not got.startswith("0\n"):
        off(quiet=True)
        meme.die("the check failed, so the automation stays OFF:\n"+got)
    print(f"Nightly automation is ON at {c['start']}. The Mac must be awake and logged in. Stop it with: python3 auto.py off")


def status():
    print("Nightly automation is " + ("ON" if PLIST.exists() else "OFF"))
    for n in channels.names():
        f = meme.channel_dir(n)/"work/auto.log"
        print(f"== {n}{' (paused)' if channels.paused(n) else ''}")
        if f.exists():
            print("---" + f.read_text().split("---")[-1].rstrip())


if __name__ == "__main__":
    a = sys.argv[1:] or ["help"]
    {"run": run, "one": one, "on": on, "off": off, "status": status}.get(a[0], lambda: print(__doc__))()
