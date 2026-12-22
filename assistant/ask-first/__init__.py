"""Ask-first guard for Hermes 1.0.8 and later.

Reading and answering run freely. Every other tool, including ones added later, stops and asks the
owner. Places that hold passwords and keys are blocked outright. If this code breaks, Hermes blocks the tool.
"""
import fnmatch, hashlib, json, os, subprocess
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


def my_day(args=None, **_):
    """To-do list and meme status. Reads only."""
    conf = Path(os.environ.get("HERMES_HOME") or HOME/".hermes")/"assistant.json"
    c = json.loads(conf.read_text()) if conf.exists() else {}
    out = {}
    todo = resolve(c.get("todo", "~/.hermes/todo.md"))
    out["todo"] = todo.read_text()[:4000] if todo.exists() else "No to-do list yet."
    if c.get("memes"):
        try:
            r = subprocess.run([os.path.expanduser(c.get("python", "python3")), "meme.py", "status"], cwd=os.path.expanduser(c["memes"]),
                               capture_output=True, text=True, timeout=60)
            out["memes"] = (r.stdout or r.stderr)[-3000:]
        except Exception as e:
            out["memes"] = f"Could not check: {e}"
    out["not_connected"] = ["email", "calendar"]
    return json.dumps(out, ensure_ascii=False)


def register(ctx):
    ctx.register_hook("pre_tool_call", guard)
    ctx.register_hook("transform_tool_result", clean)
    ctx.register_tool(name="my_day", toolset="assistant", handler=my_day, schema={
        "name": "my_day", "description": "The owner's to-do list and the state of the meme channel. Read only. Use for 'what's next', plans and summaries.",
        "parameters": {"type": "object", "properties": {}}})
