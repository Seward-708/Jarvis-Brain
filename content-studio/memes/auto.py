#!/usr/bin/env python3
"""Nightly automation: Claude writes and reviews, the Mac renders, Hermes tells the owner. Never approves or posts.

Each night: ideas the owner picked become memes, new memes are rendered, takes are reviewed, and if ideas
run low Claude proposes five new ones for the owner to choose from. Every active channel gets its turn and a
fair share of the time; a problem in one channel does not stop the others.

  auto.py run      do tonight's work now
  auto.py on       check this Mac, then start it every night
  auto.py off      stop it
  auto.py status   on or off, and what the last run said
"""
import datetime, fcntl, html, json, os, plistlib, re, shutil, subprocess, sys, time
from pathlib import Path
import channels, meme

HERE, WORK, HOME = meme.HERE, meme.WORK, meme.HERE/"work"     # HOME: things shared by all channels
LABEL = "local.meme-studio.nightly"
PLIST = Path.home()/"Library/LaunchAgents"/f"{LABEL}.plist"
CHECK, RESULT = HOME/"check-only", HOME/"check-result.txt"
MAX_WAITING = 3
TOOLS = ["Read", "Glob"] + [f"Bash(python3 meme.py {c}:*)" for c in ("status", "check", "frames", "sheet", "pick", "drop", "report")]
PROMPT = """You are the Reviewer in TEAM.md. The channel: {about} It must look like this: {look} Read .claude/skills/meme-review/SKILL.md one folder up, or ../.claude/skills/meme-review/SKILL.md, then review these memes: {ids}.
This is an unattended job, so nobody can answer questions. For each meme:
1. Read {work}/ID/sheet.jpg, then run `python3 meme.py frames ID SEED START END` for the promising takes and Read the image it prints.
2. Say what happens in the take before reading its prompt. Be strict: a wrong paw, melting object, fake text, missing action or unclear joke means reject.
3. If a take is good, run `python3 meme.py pick ID SEED START END`. If none is good, run `python3 meme.py drop ID "short reason"`.
Never approve or pack. Do not render. Run each command alone, without cd. Finish with one plain line per meme: its name, picked or dropped, and its weakest point. Say you could not hear the sound."""


IDEAS, PICKED = WORK/"ideas.json", WORK/"picked.json"
IDEA_PROMPT = """You are the Ideas writer for a channel of short one-shot videos. The channel: {about}
Its look, the same in every video: {look}
What an idea must be: {idea}
Team rules (written for the first channel; ignore its cat unless this is the cat channel): {team}
Already used, do not repeat: {used}
Numbers so far: {results}
Think of 12 ideas, then keep the best 5. Each is one shot of about 5 seconds with ONE action that ends on screen, clear within 2 seconds, good without sound, and different from the others. Caption in {language}, under 45 letters. No real people, brands, tragedies or politics.
Answer with only a JSON list of 5 objects: {{"caption": "...", "action": "what happens, one sentence in English"}}"""
WRITE_PROMPT = """Turn this picked idea into a file for a video model. Idea: {idea}
The channel: {about} Its look, the same in every video: {look}
{example_note}: {example}
One continuous shot, locked camera, one action, the point visible to the end, empty space above the main subject for the caption. Describe exactly where each object is. Write prompt and sound in English; title and description in {language}. Never write "smartphone", "TikTok", "Instagram", "YouTube" or "vertical video". Keep the caption exactly as in the idea.
Answer with only one JSON object with the keys caption, seconds, title, prompt, sound, description."""


def about():
    return channels.info(meme.CHANNEL)


def example():
    """A finished file of this channel shows the style. A new channel borrows only the format."""
    own = [i for i in meme.ids() if not meme.problems(i)]
    if own:
        i = "last-day" if "last-day" in own else own[0]
        return {"example_note": "Use this finished file as the model for style and length", "example": (meme.QUEUE/f"{i}.json").read_text()}
    return {"example_note": "Copy only the FORMAT and level of detail of this file from another channel, never its subject, place or joke",
            "example": (HERE/"queue/last-day.json").read_text()}


def think(prompt, c):
    """Ask Claude for JSON. It gets no tools here, so it can only answer."""
    exe = shutil.which(meme.path(c["reviewer"])) if c["reviewer"] else None
    if not exe:
        raise RuntimeError("Claude is not available")
    r = subprocess.run([exe, "-p", prompt, "--no-session-persistence", "--strict-mcp-config", "--tools", ""],
                       cwd=WORK, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-300:])
    t = r.stdout
    a = min(x for x in (t.find("["), t.find("{"), len(t)) if x >= 0)
    return json.JSONDecoder().raw_decode(t[a:])[0]


def write_picked(c, say):
    """Ideas the owner picked become queue files. An idea that fails stays picked for the next night."""
    if not PICKED.exists():
        return
    left = []
    for idea in json.loads(PICKED.read_text()):
        i = re.sub(r"[^a-z0-9]+", "-", idea["caption"].lower()).strip("-")[:32].strip("-")
        f = meme.QUEUE/f"{i}.json"
        if not i or f.exists():
            say(f"Idea skipped, already there: {idea['caption']}"); continue
        try:
            m = think(WRITE_PROMPT.format(**{**about(), **example(), "idea": json.dumps(idea, ensure_ascii=False)}), c)
            m = {k: m.get(k) for k in ("caption", "seconds", "title", "prompt", "sound", "description")}
            m["caption"] = idea["caption"]
            f.write_text(json.dumps(m, indent=1, ensure_ascii=False))
            bad = meme.problems(i)
            if bad:
                raise RuntimeError("; ".join(bad))
            say(f"New meme from your pick: {i}")
        except Exception as e:
            f.unlink(missing_ok=True); left.append(idea); say(f"Could not write '{idea['caption']}': {e}")
    PICKED.write_text(json.dumps(left)) if left else PICKED.unlink()


def new_ideas(c, say):
    if IDEAS.exists() or PICKED.exists() or not c["reviewer"]:
        return                                # the owner has not answered yet
    try:
        r = subprocess.run([sys.executable, str(HERE/"meme.py"), "results"], capture_output=True, text=True).stdout
        used = [meme.load(i)["caption"] for i in meme.ids() if not meme.problems(i)]
        got = think(IDEA_PROMPT.format(**about(), team=(HERE/"TEAM.md").read_text(), used="; ".join(used), results=r), c)
        good = [{"caption": str(x["caption"])[:60], "action": str(x["action"])[:300]} for x in got if x.get("caption") and x.get("action")][:5]
        if not good:
            raise RuntimeError("no usable ideas came back")
        IDEAS.write_text(json.dumps(good, indent=1, ensure_ascii=False))
        say(f"{len(good)} new ideas wait for your pick.")
    except Exception as e:
        say(f"Could not write new ideas: {e}")


def cfg():
    return {"start": "01:30", "memes_per_night": 2, "hours": 3, "reviewer": "claude", "python": sys.executable, **meme.config(),
            **({"hours": float(os.environ["MEME_HOURS"])} if os.environ.get("MEME_HOURS") else {})}


def state(i):
    d = WORK/i
    if (d/"dropped.txt").exists(): return "dropped"
    if meme.approved(i): return "approved"
    if (d/"final.mp4").exists(): return "waiting"
    return "takes" if meme.takes(i) else "new"


def by(s):
    return [i for i in meme.ids() if state(i) == s]


def review(todo, c):
    if not c["reviewer"]:
        return "Reviewer is off. Look at the takes and choose one."
    exe = shutil.which(meme.path(c["reviewer"]))
    if not exe:
        return "Reviewer not found, so nothing was picked."
    cmd = [exe, "-p", PROMPT.format(ids=", ".join(todo), work=WORK if meme.CHANNEL != meme.CATS else "work", **{k: about()[k] for k in ("about", "look")}), "--no-session-persistence", "--strict-mcp-config",
           "--permission-mode", "default", "--tools", "Read,Glob,Bash", *(["--add-dir", str(meme.ROOT)] if meme.ROOT != HERE else []), "--allowedTools", *TOOLS,
           "--disallowedTools", "Bash(python3 meme.py approve:*)", "Bash(python3 meme.py pack:*)"]
    env = {**os.environ, "PATH": f"{Path(sys.executable).parent}:{os.environ.get('PATH', '')}"}   # python3 = this one, which has Pillow
    try:
        r = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True, timeout=2400, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "Reviewer took over 40 minutes and was stopped."
    return r.stdout.strip() if r.returncode == 0 else f"Reviewer failed: {(r.stderr or r.stdout).strip()[-400:]}"


def page(note, lines):
    e, out = html.escape, []
    where = "" if meme.CHANNEL == meme.CATS else f" on channel {meme.CHANNEL}"
    for i in by("waiting"):
        out.append(f'<section><h2>{e(meme.load(i)["caption"])}</h2><video src="{i}/final.mp4" controls playsinline loop></video>'
                   f'<p>If you like it, reply to Claude: <b>approve {i}</b>{where}</p></section>')
    for i in by("takes"):
        out.append(f'<section><h2>{e(meme.load(i)["caption"])}</h2><p>No take chosen yet.</p><img src="{i}/sheet.jpg" alt="takes"></section>')
    dropped = "".join(f"<li>{e(i)}: {e((WORK/i/'dropped.txt').read_text())}</li>" for i in by("dropped"))
    f = WORK/"morning.html"
    f.write_text(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(about()["name"])}</title>
<style>body{{font:17px/1.5 -apple-system,sans-serif;max-width:900px;margin:32px auto;padding:0 16px}}video{{width:300px;max-width:100%}}img{{max-width:100%}}pre{{white-space:pre-wrap;font:inherit;background:#f3f3f3;padding:12px}}</style>
<h1>{e(about()["name"])}, {datetime.date.today():%A, %B %d}</h1><p>{len(by("waiting"))} waiting for you. Nothing has been posted.</p>
{''.join(out) or '<p>No new meme to show.</p>'}
{'<h2>Dropped</h2><ul>'+dropped+'</ul>' if dropped else ''}
<h2>Reviewer's notes</h2><pre>{e(note)}</pre><h2>Log</h2><pre>{e(chr(10).join(lines))}</pre>""")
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
        (HOME/"running.json").write_text(json.dumps({"pid": os.getpid(), "channel": n, "since": time.time()}))     # for watch.py
        r = subprocess.run([sys.executable, str(HERE/"auto.py"), "one"], env={**os.environ, "MEME_CHANNEL": n, "MEME_HOURS": f"{share:.3f}"},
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
    c, lines, note = cfg(), [], "Nothing to review."
    def say(t):
        lines.append(f"{datetime.datetime.now():%H:%M} {t}"); print(lines[-1], flush=True)
    write_picked(c, say)
    waiting = by("waiting")
    room = MAX_WAITING-len(waiting)
    if room <= 0:
        say(f"{len(waiting)} memes already wait for your answer, so nothing new was made.")
    else:
        todo = by("takes")[:room]            # finish yesterday's work before starting more
        new = [i for i in by("new") if not meme.problems(i)][:min(c["memes_per_night"], room-len(todo))]
        if new:
            say(f"Rendering {', '.join(new)}")
            r = subprocess.run([sys.executable, str(HERE/"meme.py"), "night", *new, "--takes", str(c["takes"]), "--hours", str(c["hours"])],
                               capture_output=True, text=True)
            say("Rendering finished." if r.returncode == 0 else f"Rendering stopped: {(r.stdout+r.stderr).strip()[-300:]}")
            for i in new:
                if not meme.takes(i):
                    say(f"{i}: rendering FAILED, no take. See work/{i}/*.log")
        elif not todo:
            say("No unused ideas left to render.")
        todo += [i for i in new if meme.takes(i)]
        for i in todo:
            if not (WORK/i/"sheet.jpg").exists():
                meme.sheet(i)
        if todo:
            note = review(todo, c)
            for i in todo:
                say(f"{i}: {dict(waiting='picked, waiting for your OK', dropped='dropped', takes='no take picked').get(state(i), state(i))}")
    if len(by("new")) < c["memes_per_night"]:
        new_ideas(c, say)
    f = page(note, lines)
    with open(WORK/"auto.log", "a") as h:
        h.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M}\n" + "\n".join(lines) + "\n")
    print(f"Morning page: {f}")


def ctl(*a):
    return subprocess.run(["launchctl", *a], capture_output=True, text=True)


def off(quiet=False):
    ctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    PLIST.unlink(missing_ok=True)
    if not quiet:
        print("Nightly automation is OFF.")


def on():
    if not shutil.which("launchctl"):
        meme.die("this only works on a Mac")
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
