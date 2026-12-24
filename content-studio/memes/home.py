"""Facts for the Home page: the long films and what this Mac is doing. It only reads. The one thing it writes is the owner's answer to a film."""
import datetime, json, os, re, subprocess, time
from pathlib import Path
import brain, meme

PLAN, ANSWERS = meme.HERE/"films.json", meme.HERE/"work/film-answers.json"
# what the page gets. A thread keeps it fresh, so a slow disk or a question from macOS never holds up the app
NOW = {"films": {"name": "", "about": "", "decide": None, "list": [], "reading": True}, "mac": {"gpu": None, "memory": None, "plugged": None}}


def plan():
    return brain.read(PLAN, {"films": []})


def folder(f):
    return Path(f["folder"]).expanduser()


def film(f, answers):
    """A step is done when its file exists, or when the owner said yes to that exact file. The first step that is not done is the current one."""
    said, steps, before, shown = answers.get(f["id"], {}), [], None, None      # shown: the video that belongs to the current step
    for s in f["steps"]:
        if "file" in s:
            p = folder(f)/Path(s["file"]).expanduser()
            ok = p.is_file() and ("has" not in s or s["has"] in brain.read(p, {}))
            if ok and p.suffix == ".mp4": before = p
        else:
            a = said.get(s["yes"], {})
            ok = a.get("yes") is True and a.get("made") == (before.stat().st_mtime if before else None)
        if all(x["done"] for x in steps): shown = before
        steps.append({"name": s["name"], "done": ok, "yes": s.get("yes", "")})
    now = next((s for s in steps if not s["done"]), None)
    out = {"id": f["id"], "title": f["title"], "upload": f["upload"], "steps": steps, "now": now and now["name"], "ask": now["yes"] if now else "", "from": f.get("from")}
    if shown:
        t = shown.stat().st_mtime
        out.update(video=f"/film/{f['id']}?{t:.0f}", made=t)
        c = f.get("check") or {}
        out["check"] = c.get("text", "") if c.get("file") == shown.name else "No check is written down for this version."
        a = said.get(out["ask"], {})
        if a.get("yes") is False and a.get("made") == t:
            out["wish"] = a["words"]
    return out, shown


def films():
    try:
        p, a = plan(), brain.read(ANSWERS, {})
        return {"name": p.get("name", ""), "about": p.get("about", ""), "decide": p.get("decide"), "list": [film(f, a)[0] for f in p["films"]]}
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as e:
        return {"name": "", "about": "", "decide": None, "list": [], "error": f"Could not read films.json: {e}"}


def video(ident):
    f = next((f for f in plan()["films"] if f["id"] == ident), None)
    return film(f, brain.read(ANSWERS, {}))[1] if f else None


def answer(ident, what, yes, words, made):
    """made: the version the page showed. A yes for an older version must not count for a newer one."""
    x = next((x for x in films()["list"] if x["id"] == ident), None)
    if not x or not what or x["ask"] != what:
        raise ValueError("This film does not wait for that answer.")
    if made != x.get("made"):
        NOW["films"] = films()
        raise ValueError("There is a newer version of this film. It is on the page now. Watch it first.")
    a = brain.read(ANSWERS, {})
    a.setdefault(ident, {})[what] = {"yes": yes, "words": words, "made": x.get("made"), "at": datetime.datetime.now().isoformat(timespec="seconds")}
    brain.write(ANSWERS, a)
    NOW["films"] = films()


def kind(command):
    for name, words in (("Channel Studio video", r"gpu_guard|ltx"), ("Blender pictures", r"blender"), ("H3 video", r"(^|/| )h3( |$)"), ("Pictures", r"comfy|qwen|flux|krea")):
        if re.search(words, command, re.I):
            return name
    return "Another job"


def gpu():
    """Who holds the shared lock, and how many wait. The lock script is the one this Mac uses for every heavy job."""
    lock = Path(brain.read(meme.HERE/"config.local.json", {}).get("studio_lock") or "-").expanduser()
    if not lock.is_file():
        return None
    for d in ("GPU_LOCK.d", "GPU_LOCK2.d"):
        f = lock.parent/d/"owner"
        try:
            pid, _, cmd = f.read_text().strip().partition(" ")
            os.kill(int(pid), 0)
            busy = {"what": kind(cmd), "since": f.stat().st_mtime}
            break
        except PermissionError:
            busy = {"what": "Another job", "since": 0}; break
        except (OSError, ValueError):
            busy = None
    wait = 0
    for t in (lock.parent/"GPU_QUEUE").glob("*_*"):
        try: os.kill(int(t.name.rsplit("_", 1)[1]), 0); wait += 1
        except (OSError, ValueError): pass
    return {"busy": busy, "waiting": wait}


def run(*a):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError): return ""


def mac():
    vm = run("vm_stat"); size = re.search(r"page size of (\d+)", vm)
    pages = sum(int(x) for x in re.findall(r"^Pages (?:free|inactive|speculative):\s+(\d+)", vm, re.M))
    total = run("sysctl", "-n", "hw.memsize").strip(); batt = run("pmset", "-g", "batt")
    return {"gpu": gpu(), "memory": {"free": round(pages*int(size[1])/2**30), "all": round(int(total)/2**30)} if size and total.isdigit() else None,
            "plugged": "AC Power" in batt if batt else None}


def watch():
    while True:
        for k, f in (("mac", mac), ("films", films)):
            try: NOW[k] = f()
            except Exception as e: print(f"home {k}: {e}", flush=True)
        time.sleep(5)
