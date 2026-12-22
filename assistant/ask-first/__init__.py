"""Ask-first guard for Hermes 1.0.8 and later.

Reading and answering run freely. Every other tool, including ones added later, stops and asks the
owner. Places that hold passwords and keys are blocked outright. If this code breaks, Hermes blocks the tool.
"""
import fnmatch, hashlib, json, os, re, subprocess
from pathlib import Path

FREE = {"web_search", "skills_list", "skill_view", "session_search", "todo_list", "clarify",
        "tool_search", "tool_describe", "my_day"}
HOME = Path.home().resolve()
SECRET_DIRS = [HOME/p for p in (
    ".ssh", ".gnupg", ".aws", ".azure", ".kube", ".docker", ".config/gcloud", ".config/gh", ".password-store", ".hermes/vault",
    ".claude", ".codex", ".cursor", "Library/Keychains", "Library/Cookies", "Library/Messages", "Library/Mail",
    "Library/Application Support/Google/Chrome", "Library/Application Support/Firefox", "Library/Safari",
    "Library/Application Support/1Password", "Library/Application Support/Bitwarden", "Library/Group Containers")]
SECRET_NAMES = ("*.pem", "*.key", "*.p12", "*.pfx", "*.kdbx", "*.keychain*", ".env", ".env.*", "*.env", "id_rsa*", "id_ed25519*",
                ".netrc", ".npmrc", ".pypirc", ".git-credentials", "*password*", "*passwort*", "*secret*", "*credential*", "*token*",
                "*seed phrase*", "*recovery code*", "*recovery-code*", "auth.json", ".zsh_history", ".bash_history")


def resolve(p, base=None):
    p = Path(os.path.expanduser(str(p or ".")))
    return (p if p.is_absolute() else Path(base or os.environ.get("TERMINAL_CWD") or os.getcwd()).expanduser()/p).resolve()


def private(raw):                                               # a relative path is checked from every place it could start
    return any(secret(resolve(raw, b)) for b in (None, os.getcwd(), HOME))


def under(p, d):
    a, b = str(p).casefold(), str(d.resolve()).casefold()       # Mac disks ignore upper and lower case
    return a == b or a.startswith(b.rstrip("/")+"/")


def secret(p):
    return any(under(p, d) for d in SECRET_DIRS) or any(
        fnmatch.fnmatch(part.casefold(), pat) for part in p.parts for pat in SECRET_NAMES)


def holds_secrets(p):
    return any(under(d.resolve(), p) for d in SECRET_DIRS)


def block(why):
    return {"action": "block", "message": why+" Do not try another way. Tell the owner."}


def ask(tool, args):
    text = json.dumps(args, ensure_ascii=False, sort_keys=True, default=str)
    shown = text if len(text) < 900 else text[:900]+f"... ({len(text)} letters in total)"
    # The key covers this exact call, so "always" can never open the whole tool.
    return {"action": "approve", "message": f"{tool} wants to do this: {shown}",
            "rule_key": f"ask-first:{tool}:{hashlib.sha256(text.encode()).hexdigest()[:24]}"}


def decide(tool, args):
    args = args if isinstance(args, dict) else {}
    if tool in FREE:
        return None
    if tool == "tool_call":                                      # a wrapper: judge the tool inside it
        inner = args.get("name") or args.get("tool_name")
        inside = next((args[k] for k in ("arguments", "args", "input", "parameters") if k in args), {})
        if isinstance(inside, str):
            try:
                inside = json.loads(inside)
            except ValueError:
                inside = {"unreadable": inside}
        return decide(inner, inside) if inner and inner != "tool_call" else ask(tool, args)
    if tool == "approve_meme":                                  # the yes counts for this exact video only
        ch = channel(args)
        i = valid(ch, args.get("meme"))
        v = root(ch)/"work"/i/"final.mp4" if i else None
        if not v or not v.exists():
            return block("There is no finished meme with that name on that channel.")
        mark = hashlib.sha256(ch.encode()+v.read_bytes()+(root(ch)/"queue"/f"{i}.json").read_bytes()).hexdigest()[:24]
        return {"action": "approve", "message": f"Approve '{i}' for the channel '{ch}' and prepare it for upload? Nothing is posted.", "rule_key": f"ask-first:approve_meme:{mark}"}
    if tool == "read_file":
        return block("That file is private.") if private(args.get("path")) else None
    if tool == "search_files":
        p = resolve(args.get("path"))
        if private(args.get("path")) or any(x in str(args.get("file_glob") or "").casefold() for x in (".env", "password", "secret", "token", "credential")):
            return block("That place is private.")
        if args.get("target", "content") != "files" and holds_secrets(p):
            return block("Searching inside every file of the home folder is not allowed. Choose a smaller folder, or search by file name.")
        return None
    if tool == "vision_analyze":
        src = str(args.get("image_url") or args.get("image") or args.get("path") or "")
        if src and "://" not in src and not src.startswith("data:"):
            return block("That file is private.") if private(src) else None
    return ask(tool, args)


def guard(tool_name="", args=None, **_):
    return decide(tool_name, args)


def clean(tool_name="", result=None, **_):
    """Remove hits inside private files from search results."""
    if tool_name != "search_files" or not isinstance(result, str):
        return None
    try:
        data = json.loads(result)
    except ValueError:
        return "Search result hidden: it could not be checked for private files." if any(
            w in result.casefold() for w in ("password", "secret", "token", ".env", "credential")) else None
    hidden = [0]
    def bad(x):
        name = x if isinstance(x, str) else str(x.get("path") or x.get("file") or "") if isinstance(x, dict) else ""
        return bool(name) and len(name) < 1000 and "\n" not in name and private(name)
    def walk(x):
        if isinstance(x, list):
            keep = [y for y in x if not bad(y)]
            hidden[0] += len(x)-len(keep)
            return [walk(y) for y in keep]
        if isinstance(x, dict):
            keep = {k: v for k, v in x.items() if not ("/" in k and private(k))}
            hidden[0] += len(x)-len(keep)
            return {k: walk(v) for k, v in keep.items()}
        return x
    data = walk(data)
    if not hidden[0]:
        return None
    if isinstance(data, dict):
        data["note"] = f"{hidden[0]} results in private files were left out."
    return json.dumps(data, ensure_ascii=False)


def conf():
    f = Path(os.environ.get("HERMES_HOME") or HOME/".hermes")/"assistant.json"
    return json.loads(f.read_text()) if f.exists() else {}


def studio(prog, *a):
    c = conf()
    r = subprocess.run([os.path.expanduser(c.get("python", "python3")), prog, *a], cwd=memes(),
                       capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout+r.stderr).strip()[-3000:]


def memes():
    return Path(os.path.expanduser(conf()["memes"]))


NAME = r"[a-z0-9][a-z0-9-]{0,30}"


def root(ch):
    return memes() if ch == "cats" else memes().parent/"channels"/ch


def names():
    return ["cats"]+sorted(p.parent.name for p in (memes().parent/"channels").glob("*/channel.json") if re.fullmatch(NAME, p.parent.name))


def channel(args):
    """The channel the owner means. None when it is not clear: never guess between channels."""
    ch, all_ = str((args or {}).get("channel") or "").strip().casefold(), names()
    if ch:
        return ch if ch in all_ else None
    return all_[0] if len(all_) == 1 else None


def unclear():
    return json.dumps({"error": "Which channel? Ask the owner. Channels: "+", ".join(names())})


def valid(ch, i):
    i = str(i or "")
    return i if ch and re.fullmatch(r"[a-z0-9][a-z0-9-]*", i) and (root(ch)/"queue"/f"{i}.json").exists() else None


def one_channel(ch):
    d, w = {"channel": ch}, root(ch)/"work"
    try:
        info = json.loads((root(ch)/"channel.json").read_text())
        d.update(name=info["name"], about=info["about"], state="paused" if (w/"paused").exists() else "active")
        code, st = studio("meme.py", "status", "--channel", ch)
        if code:
            raise RuntimeError(st[-300:])
        rows = [l.split(None, 1)[0] for l in st.splitlines() if l.endswith("waiting for your OK")]
        d["videos_waiting_for_ok"] = [{"meme": i, "file": str(w/i/"final.mp4")} for i in rows]
        d["ready_to_upload"] = [l.split()[0] for l in st.splitlines() if l.endswith("  packed")]
        d["not_made_yet"] = sum(l.endswith("not rendered") for l in st.splitlines())
        if (w/"ideas.json").exists():
            d["ideas_to_pick"] = [f"{n}. {x['caption']}: {x['action']}" for n, x in enumerate(json.loads((w/"ideas.json").read_text()), 1)]
        log = w/"auto.log"
        d["last_night"] = log.read_text().split("--- ")[-1][-700:] if log.exists() else "The nightly job has not run yet."
        d["results"] = studio("meme.py", "results", "--channel", ch)[1][-500:]
    except Exception as e:
        d["problem"] = f"Could not check: {e}"
    return d


def my_day(args=None, **_):
    """To-do list and every channel: videos, ideas, last night and numbers. Reads only."""
    c, out = conf(), {}
    todo = resolve(c.get("todo", "~/.hermes/todo.md"))
    out["todo"] = todo.read_text()[:4000] if todo.exists() else "No to-do list yet."
    if c.get("memes"):
        only = str((args or {}).get("channel") or "").strip().casefold()
        if only and only not in names():
            return unclear()
        out["channels"] = [one_channel(n) for n in ([only] if only else names())]
    out["not_connected"] = ["email", "calendar", "YouTube and TikTok numbers (the owner tells you them)"]
    return json.dumps(out, ensure_ascii=False)


# Everything below runs only after the owner tapped yes: the guard stops every call first.
def approve_meme(args=None, **_):
    ch = channel(args)
    i = valid(ch, (args or {}).get("meme"))
    if not i:
        return unclear() if not ch else json.dumps({"error": f"No meme with that name on {ch}."})
    code, said = studio("meme.py", "approve", i, "--words", f"approve {i} (owner's yes to Hermes)", "--channel", ch)
    if code == 0:
        code, more = studio("meme.py", "pack", i, "--channel", ch); said += "\n"+more
    return json.dumps({"ok": code == 0, "said": said, "note": "Not posted. The owner uploads it by hand with the AI label on."})


def drop_meme(args=None, **_):
    ch = channel(args)
    i = valid(ch, (args or {}).get("meme"))
    if not i:
        return unclear() if not ch else json.dumps({"error": f"No meme with that name on {ch}."})
    code, said = studio("meme.py", "drop", i, "The owner said no: "+(" ".join(str((args or {}).get("why") or "").split())[:200] or "no reason given"), "--channel", ch)
    return json.dumps({"ok": code == 0, "said": said})


def add_picked(w, ideas):
    f = w/"picked.json"
    w.mkdir(exist_ok=True)
    f.write_text(json.dumps((json.loads(f.read_text()) if f.exists() else [])+ideas, ensure_ascii=False))


def pick_ideas(args=None, **_):
    ch = channel(args)
    if not ch:
        return unclear()
    f = root(ch)/"work/ideas.json"
    if not f.exists():
        return json.dumps({"error": f"There are no ideas waiting on {ch}."})
    ideas = json.loads(f.read_text())
    try:
        n = sorted({int(x) for x in (args or {}).get("numbers") or []})
    except (TypeError, ValueError):
        n = [0]
    if any(not 1 <= x <= len(ideas) for x in n):
        return json.dumps({"error": f"Numbers must be from 1 to {len(ideas)}."})
    if n:
        add_picked(f.parent, [ideas[x-1] for x in n])
    rest = [x for k, x in enumerate(ideas, 1) if n and k not in n]      # an empty list means: I like none of them
    f.write_text(json.dumps(rest, ensure_ascii=False)) if rest else f.unlink()
    return json.dumps({"ok": True, "channel": ch, "picked": [ideas[x-1]["caption"] for x in n],
                       "next": "Made on the next night run, if the night job is on." if n else "Claude writes new ideas on the next night run."})


def add_idea(args=None, **_):
    a, ch = args or {}, channel(args)
    if not ch:
        return unclear()
    cap, act = (" ".join(str(a.get(k) or "").split()) for k in ("caption", "action"))
    if not cap or not act or len(cap) > 60 or len(act) > 300:
        return json.dumps({"error": "It needs a caption of at most 60 letters and one sentence about what happens."})
    add_picked(root(ch)/"work", [{"caption": cap, "action": act}])
    return json.dumps({"ok": True, "channel": ch, "next": "Claude writes a full story from it on the next night run. The owner reads it before it is made."})


def new_channel(args=None, **_):
    a = {k: str((args or {}).get(k) or "") for k in ("channel", "title", "about", "look", "idea", "language")}
    code, said = studio("channels.py", "new", "--title="+a["title"], "--about="+a["about"], "--look="+a["look"], "--idea="+a["idea"],
                        "--language="+(a["language"] or "English"), "--", a["channel"])
    return json.dumps({"ok": code == 0, "said": said})


def pause_channel(args=None, **_):
    ch = channel(args)
    if not ch:
        return unclear()
    code, said = studio("channels.py", "pause" if (args or {}).get("paused") is not False else "resume", ch)
    return json.dumps({"ok": code == 0, "said": said})


def log_numbers(args=None, **_):
    a, ch = args or {}, channel(args)
    i = valid(ch, a.get("meme"))
    if not i:
        return unclear() if not ch else json.dumps({"error": f"No meme with that name on {ch}."})
    code, said = studio("meme.py", "log", i, str(a.get("site")), str(a.get("views")), str(a.get("percent_watched")), "--channel", ch)
    return json.dumps({"ok": code == 0, "said": said})


T = lambda d, **k: {"type": "string", "description": d, **k}
CH = T("Short channel name from my_day. Ask the owner if it is not clear.")
TOOLS = [
    (my_day, "The owner's to-do list and every channel: videos waiting for a yes, ideas to pick, last night and numbers. Read only. Use for 'what's next', plans and summaries.",
     {"channel": T("Only this channel. Leave out for all.")}, []),
    (approve_meme, "Only when the owner says to approve a named meme. Hermes then asks them to confirm. Prepares it for upload, never posts.",
     {"channel": CH, "meme": T("Short name, for example friday-459")}, ["channel", "meme"]),
    (drop_meme, "Only when the owner says no to a named meme. The files stay on the Mac.", {"channel": CH, "meme": T("Short name"), "why": T("Their reason, if they gave one")}, ["channel", "meme"]),
    (pick_ideas, "Only when the owner chooses ideas by number. An empty list means they like none and want new ones.",
     {"channel": CH, "numbers": {"type": "array", "items": {"type": "integer"}}}, ["channel", "numbers"]),
    (add_idea, "Save the owner's own video idea.", {"channel": CH, "caption": T("Words on the video, at most 60 letters"), "action": T("What happens, one sentence in English")}, ["channel", "caption", "action"]),
    (new_channel, "Start a new channel. First load the skill new-channel and ask its questions.",
     {"channel": T("Short name: small letters, numbers, dashes"), "title": T("Public name"), "about": T("What the channel is, one or two sentences"),
      "look": T("Main character, place and light, the same in every video. In English."), "idea": T("What makes a good video here. In English."), "language": T("Language of captions and titles")},
     ["channel", "title", "about", "look", "idea", "language"]),
    (pause_channel, "Pause a channel (paused true) or start it again (paused false). Deletes nothing.", {"channel": CH, "paused": {"type": "boolean"}}, ["channel", "paused"]),
    (log_numbers, "Save real numbers the owner tells you. Never estimate.",
     {"channel": CH, "meme": T("Short name"), "site": T("Where", enum=["youtube", "tiktok"]), "views": {"type": "integer"}, "percent_watched": {"type": "number"}},
     ["channel", "meme", "site", "views", "percent_watched"]),
]


def register(ctx):
    ctx.register_hook("pre_tool_call", guard)
    ctx.register_hook("transform_tool_result", clean)
    for f, what, props, need in TOOLS:
        ctx.register_tool(name=f.__name__, toolset="assistant", handler=f, schema={
            "name": f.__name__, "description": what, "parameters": {"type": "object", "properties": props, "required": need}})
