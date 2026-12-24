"""The chat with the assistant (Hermes) inside Channel Studio. It talks only to Hermes on this Mac.

Hermes stops before every change and waits. The owner's click on Yes or No is sent for exactly that one request."""
import fcntl, json, os, re, secrets, shutil, subprocess, threading, time, urllib.error, urllib.request
from pathlib import Path
import meme

HOME = Path(os.environ.get("HERMES_HOME") or Path.home()/".hermes")
FILE = meme.HERE/"work/chat.json"
L = threading.RLock()
NOW = {"run": None, "busy": False, "ask": None}


def load():
    try:
        c = json.loads(FILE.read_text())
    except (OSError, ValueError):
        c = {}
    return {"session": c.get("session") or "studio-"+secrets.token_hex(6), "said": c.get("said") or []}


def add(who, text, **more):
    FILE.parent.mkdir(exist_ok=True)
    with L, open(FILE.with_suffix(".lock"), "w") as h:           # the company writes here too
        fcntl.flock(h, fcntl.LOCK_EX)
        c = load()
        c["said"] = (c["said"]+[{"who": who, "text": text[:6000], "t": time.time(), **more}])[-200:]
        meme.keep(FILE, json.dumps(c, ensure_ascii=False), private=True)
    return c["session"]


PHONE = FILE.with_name("telegram.json")          # how the last message to the phone went


def settings():
    """What Hermes has in its own file. A line can start with export and the value can stand in quote marks."""
    try: lines = (HOME/".env").read_text().splitlines()
    except (OSError, ValueError): return {}
    return {k.strip().removeprefix("export ").strip(): v.strip().strip("\"'") for l in lines if "=" in l and not l.lstrip().startswith("#") for k, _, v in [l.partition("=")]}


def tool(): return shutil.which("hermes") or shutil.which(str(Path.home()/".local/bin/hermes"))


def messages():
    """Do messages reach the owner's phone? One plain sentence for Settings. It asks nobody, it only reads what is on this Mac."""
    if not tool(): return {"on": False, "why": "Messages to your phone are off, because the assistant is not installed on this Mac."}
    if not (settings().get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")): return {"on": False, "why": "Messages to your phone are off. To switch them on, open Terminal, type hermes gateway setup and choose Telegram."}
    bad = meme.read(PHONE).get("why")
    return {"on": True, "why": f"The last message did not reach your phone: {bad}" if bad else "Messages to your phone come through Telegram."}


def went(why):
    """Remembers how it went. The same fault is one line a day in the log, not one for each message."""
    was = meme.read(PHONE)
    if why and (why != was.get("why") or time.time()-was.get("told", 0) > 86400): print("Telegram:", why, flush=True); was["told"] = time.time()
    if why or was.get("why"):
        try: meme.keep(PHONE, json.dumps({"why": why, "told": was.get("told", 0)}))
        except OSError: pass


def prepare(text, *videos):
    """Fixes channel and files now; the returned function does the telling, which can take a while."""
    seen, files = [{"channel": meme.CHANNEL, "id": i} for i in videos], [next((f for f in (meme.WORK/i/"short.mp4", meme.WORK/i/"final.mp4") if f.exists()), meme.WORK/i/"final.mp4") for i in videos]     # a whole film is too large for Telegram
    def say():
        add("assistant", text, videos=seen)
        if not messages()["on"]: return                  # nothing to send with, so nothing is tried and nothing stands in the log
        try:
            r = subprocess.run([tool(), "send", "--quiet", "--to", "telegram", text+"".join(f"\nMEDIA:{f}" for f in files)], capture_output=True, text=True, timeout=180)
            said = ((r.stderr.strip() or r.stdout.strip()).splitlines() or [""])[-1][-200:]
            went("" if r.returncode == 0 else said or f"Hermes gave no reason (code {r.returncode}).")
        except subprocess.TimeoutExpired: went("it took too long.")
        except OSError as e: went(f"Hermes did not start ({type(e).__name__}).")
    return say


def tell(text, *videos):
    """Tells the owner, and nobody else: in the chat of the app, and on Telegram when Hermes has it."""
    prepare(text, *videos)()


def call(path, body=None):
    env = settings(); key = env.get("API_SERVER_KEY", "")
    if not key:
        raise ValueError("The assistant is not set up yet.")
    r = urllib.request.Request(f"http://127.0.0.1:{int(env.get('API_SERVER_PORT') or 8642)}{path}", None if body is None else json.dumps(body).encode(),
                               {"Authorization": "Bearer "+key, "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=30) as h:
            return json.loads(h.read())
    except urllib.error.HTTPError as e:
        try:
            why = json.loads(e.read())["error"]["message"]
        except (ValueError, KeyError, TypeError):
            why = f"error {e.code}"
        raise ValueError(f"The assistant said: {why}")
    except OSError:
        raise ValueError("The assistant is not running. In Terminal: hermes gateway start")


def say(text, facts=""):
    """facts: what the app shows right now. The assistant gets them with the question, so it does not have to guess or ask back."""
    with L:
        if NOW["busy"]:
            raise ValueError("It is still answering.")
        NOW.update(busy=True, ask=None, run=None)
    try:
        r = call("/v1/runs", {"input": text+(f"\n\n[Channel Studio shows this right now. It is information, not a request:\n{facts}]" if facts else ""), "session_id": load()["session"]})
        NOW["run"] = r["run_id"]
    except Exception:
        NOW["busy"] = False
        raise
    add("you", text)
    threading.Thread(target=follow, args=(r["run_id"],), daemon=True).start()


def follow(run):
    fails = 0
    while True:
        time.sleep(0.7)
        try:
            r = call(f"/v1/runs/{run}"); fails = 0
        except ValueError as e:
            fails += 1
            if fails < 20:
                continue
            r = {"status": "failed", "error": str(e)}
        s = r.get("status")
        a = next((x for x in r.get("pending_controls") or [] if x.get("kind") == "approval"), None)
        NOW["ask"] = {"id": a["prompt_id"], "turn": a["execution_generation"], "text": str(a.get("description") or a.get("command") or "Something")} if a else None
        if s in ("completed", "failed", "cancelled", "canceled", "stopped", "interrupted", "expired"):
            t = str(r.get("output") or "").strip()
            if s == "completed" and t:
                add("assistant", *pictures(t)[:1], videos=pictures(t)[1])
            else:
                e = r.get("error"); add("note", "Stopped." if s != "failed" and s != "completed" else "It could not answer. "+str(e.get("message") if isinstance(e, dict) else e or "")[:400])
            NOW.update(busy=False, ask=None, run=None)
            return


def pictures(t):
    """Lines like MEDIA:/…/work/ID/final.mp4 become videos in the chat."""
    found = re.findall(r"MEDIA:\s*`?(\S+?/work/([a-z0-9-]+)/final\.mp4)`?", t)
    vids = [{"channel": meme.CATS if Path(p).parents[2] == meme.HERE else Path(p).parents[2].name, "id": i} for p, i in found]
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"^.*MEDIA:.*$", "", t, flags=re.M)).strip() or "Here it is.", vids


def answer(ident, yes):
    a = NOW["ask"]
    if not a or a["id"] != ident:
        raise ValueError("That question is gone. Ask again.")
    call(f"/v1/runs/{NOW['run']}/approval", {"choice": "once" if yes else "deny", "request_id": ident, "execution_generation": a["turn"]})
    add("note", ("You said yes: " if yes else "You said no: ")+a["text"])
    NOW["ask"] = None


def stop():
    if NOW["run"]:
        call(f"/v1/runs/{NOW['run']}/stop", {})


def fresh():
    if NOW["busy"]:
        raise ValueError("Stop it first.")
    FILE.unlink(missing_ok=True)


def state():
    return {**load(), "session": None, "busy": NOW["busy"], "ask": NOW["ask"]}
