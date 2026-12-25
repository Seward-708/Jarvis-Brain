#!/usr/bin/env python3
"""The owner's phone. It shows the same Channel Studio, live from this Mac, over the home Wi-Fi.

  phone.py keep     starts the studio again after a restart of the Mac, when the phone is switched on

A phone gets in only with its own secret. It gets that once, from a code on the Mac's screen that works one time and for ten minutes.
"""
import hashlib, ipaddress, os, plistlib, re, secrets, shutil, socket, subprocess, sys, threading, time
from pathlib import Path
import auto, brain, meme

FILE, LABEL = meme.HERE/"work/phones.json", "local.meme-studio.phone"
PLIST = Path.home()/"Library/LaunchAgents"/f"{LABEL}.plist"
LOCK, CODES, COOKIE, WAIT = threading.Lock(), {}, "studio", 600
MAC_ONLY = {"growth_save", "phone", "phone_code", "phone_unlink", "show_file", "upload_page", "update", "buffer_connect", "tube_app", "tube_page", "tube_sign_in", "tube_forget"}      # a key never travels over the Wi-Fi


def saved(): return {"on": False, "port": 8790, "phones": [], **brain.read(FILE, {})}
def digest(t): return hashlib.sha256(t.encode()).hexdigest()


def write(x):
    brain.write(FILE, x); os.chmod(FILE, 0o600)


def state():
    x = saved(); return {"on": x["on"], "phones": [{k: p.get(k) for k in ("id", "name", "at", "seen")} for p in x["phones"]]}


# --- who may come in ---
def near(ip):
    """Only the own network, never the internet. 100.64.x.x is a private tunnel between the owner's own machines."""
    try: a = ipaddress.ip_address(ip)
    except ValueError: return False
    return a.is_loopback or a.is_private or a.is_link_local or a in ipaddress.ip_network("100.64.0.0/10")


def host_ok(h):
    h = h.rsplit(":", 1)[0].lower().rstrip(".")
    return bool(re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", h) and near(h) or re.fullmatch(r"[a-z0-9-]+\.local|[a-z0-9.-]+\.ts\.net", h) or h == "localhost")


def token(cookie):
    m = re.search(rf"(?:^|;\s*){COOKIE}=([\w-]{{20,80}})(?:;|$)", cookie or ""); return m[1] if m else ""


def known(t):
    """The phone with this secret, or nothing. Only a fingerprint of the secret is kept on the Mac."""
    if not t: return None
    d = digest(t)
    with LOCK:
        x = saved(); p = next((p for p in x["phones"] if secrets.compare_digest(p["key"], d)), None)
        if p and time.time()-p.get("seen", 0) > 60: p["seen"] = time.time(); write(x)
        return p if x["on"] else None


def code():
    """A new one does not end the one before: that one is perhaps on the phone right now, and it ends by itself."""
    with LOCK:
        for old in [k for k, end in CODES.items() if end < time.time()]: del CODES[old]
        c = secrets.token_urlsafe(16); CODES[c] = time.time()+WAIT
    return c


def good(c): return CODES.get(c, 0) > time.time()


def link(c, agent):
    """The code is used up. Returns the secret for this phone."""
    with LOCK:
        if CODES.pop(c, 0) < time.time(): return None
        t, x = secrets.token_urlsafe(32), saved()
        name = "iPhone" if "iPhone" in agent else "iPad" if "iPad" in agent else "Android phone" if "Android" in agent else "Browser"
        n = sum(p["name"].startswith(name) for p in x["phones"])
        x["phones"].append({"id": secrets.token_hex(4), "name": f"{name} {n+1}" if n else name, "key": digest(t), "at": time.time(), "seen": time.time()}); write(x)
    return t


def unlink(i):
    with LOCK:
        x = saved(); x["phones"] = [p for p in x["phones"] if p["id"] != i]; write(x)


# --- the address ---
def name():
    tool = shutil.which("scutil") or "/usr/sbin/scutil"                             # started by macOS itself, the app does not see that folder
    if os.path.exists(tool):
        n = subprocess.run([tool, "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
        if re.fullmatch(r"[A-Za-z0-9-]{1,63}", n): return n.lower()+".local"      # stays the same when the router gives the Mac another number
    return ip()


def ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try: s.connect(("192.0.2.1", 9)); return s.getsockname()[0]          # sends nothing, it only asks which network is used
        except OSError: return "127.0.0.1"


def invite():
    c, p = code(), saved()["port"]; u = f"http://{name()}:{p}/pair/{c}"
    return {"url": u, "other": f"http://{ip()}:{p}/pair/{c}", "qr": qr(u), "until": time.time()+WAIT}


# --- on and off ---
def others():
    """The folder of another copy of this program that the start file belongs to, or nothing. A copy that is gone does not count."""
    try: d = Path(plistlib.loads(PLIST.read_bytes())["WorkingDirectory"])
    except Exception: return None                 # none there, or one that is cut in the middle: it belongs to nobody
    return d if d.resolve() != meme.HERE.resolve() and (d/"phone.py").exists() else None


def agent(on):
    """The Mac opens the studio again after a restart. Only on a Mac."""
    if not shutil.which("launchctl"): return
    if others():                                  # the start file of the first copy stays as it is
        if not on: return
        raise ValueError("The phone belongs to another copy of Channel Studio on this Mac. Switch it off there first.")
    auto.ctl("bootout", f"gui/{os.getuid()}/{LABEL}"); PLIST.unlink(missing_ok=True)
    if not on: return
    dirs = [str(Path(shutil.which(x)).parent) for x in ("ffmpeg", "claude", "hermes", "python3") if shutil.which(x)]; log = str(meme.HERE/"work/phone.log"); PLIST.parent.mkdir(parents=True, exist_ok=True)
    new = PLIST.with_suffix(".new"); new.write_bytes(plistlib.dumps({"Label": LABEL, "WorkingDirectory": str(meme.HERE), "ProcessType": "Interactive", "RunAtLoad": True, "StartInterval": 300, "AbandonProcessGroup": True, "ProgramArguments": [sys.executable, str(meme.HERE/"phone.py"), "keep"],
        "EnvironmentVariables": {"PATH": ":".join(dict.fromkeys(dirs+["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]))}, "StandardOutPath": log, "StandardErrorPath": log})); new.replace(PLIST)
    r = auto.ctl("bootstrap", f"gui/{os.getuid()}", str(PLIST))
    if r.returncode: PLIST.unlink(missing_ok=True); raise ValueError("The Mac did not start it: "+r.stderr.strip()[-200:])


def switch(on):
    with LOCK: write({**saved(), "on": bool(on)})
    if not on: CODES.clear()


def awake():
    """While the Mac is plugged in, it does not fall asleep, so the phone reaches it. On battery it sleeps as always."""
    if Path("/usr/bin/caffeinate").exists(): return subprocess.Popen(["/usr/bin/caffeinate", "-s", "-w", str(os.getpid())], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --- the code on the screen: a small QR maker (bytes, level L, sizes 1 to 6) ---
SIZES = [(19, 7, 1), (34, 10, 1), (55, 15, 1), (80, 20, 1), (108, 26, 1), (68, 18, 2)]      # data bytes and check bytes in each block, blocks


def checks(data, n):
    exp, log, x = [0]*512, [0]*256, 1
    for i in range(255): exp[i] = x; log[x] = i; x = x << 1 ^ (0x11d if x & 128 else 0)
    for i in range(255, 512): exp[i] = exp[i-255]
    g = [1]
    for i in range(n): g = [(a and exp[log[a]+i]) ^ b for a, b in zip([0]+g, g+[0])]      # highest power first
    r = list(data)+[0]*n
    for i in range(len(data)):
        if r[i]:
            f = log[r[i]]
            for k, c in enumerate(g): r[i+k] ^= exp[log[c]+f] if c else 0
    return r[len(data):]


def qr(text):
    b = text.encode(); v = next((k for k, (d, _, n) in enumerate(SIZES, 1) if len(b)+2 <= d*n), None)
    if not v: raise ValueError("The address of this Mac is too long for a code.")
    d, e, n = SIZES[v-1]; bits = f"0100{len(b):08b}"+"".join(f"{x:08b}" for x in b)+"0000"; raw = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)]
    raw += [(0xec, 0x11)[i % 2] for i in range(d*n-len(raw))]; blocks = [raw[i*d:i*d+d] for i in range(n)]; ends = [checks(x, e) for x in blocks]
    stream = "".join(f"{x:08b}" for part in (blocks, ends) for row in zip(*part) for x in row)+"0"*7
    N = 17+4*v; M = [[None]*N for _ in range(N)]

    def square(r, c, k):
        for y in range(-1 if k == 7 else 0, k+(k == 7)):
            for x in range(-1 if k == 7 else 0, k+(k == 7)):
                if 0 <= r+y < N and 0 <= c+x < N: M[r+y][c+x] = int(max(abs(y-k//2), abs(x-k//2)) in ((0, 1, 3) if k == 7 else (0, 2)))
    for r, c in ((0, 0), (0, N-7), (N-7, 0)): square(r, c, 7)
    if v > 1: square(N-9, N-9, 5)
    for i in range(8, N-8): M[6][i] = M[i][6] = 1-i % 2
    spots = [[(8, i) for i in (0, 1, 2, 3, 4, 5, 7, 8)]+[(i, 8) for i in (7, 5, 4, 3, 2, 1, 0)], [(N-1-i, 8) for i in range(7)]+[(8, N-8+i) for i in range(8)]]
    for s in spots:
        for r, c in s: M[r][c] = 0
    M[N-8][8], free = 1, []
    cols = [c for c in range(N-1, 6, -2)]+[5, 3, 1]
    for k, c0 in enumerate(cols):
        for r in (range(N-1, -1, -1) if k % 2 == 0 else range(N)):
            free += [(r, c) for c in (c0, c0-1) if M[r][c] is None]
    rule = [lambda r, c: (r+c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r+c) % 3, lambda r, c: (r//2+c//3) % 2, lambda r, c: r*c % 2+r*c % 3, lambda r, c: (r*c % 2+r*c % 3) % 2, lambda r, c: ((r+c) % 2+r*c % 3) % 2]
    best = None
    for m, f in enumerate(rule):
        W = [row[:] for row in M]
        for (r, c), x in zip(free, stream): W[r][c] = int(x) ^ (f(r, c) == 0)
        x = q = (1 << 3 | m) << 10
        for i in range(14, 9, -1):
            if x >> i & 1: x ^= 0x537 << i-10
        s = f"{(q | x) ^ 0x5412:015b}"
        for where in spots:
            for (r, c), z in zip(where, s): W[r][c] = int(z)
        rows = ["".join(map(str, r)) for r in W]+["".join(map(str, c)) for c in zip(*W)]
        bad = sum(len(g[0])-2 for r in rows for g in re.finditer(r"0{5,}|1{5,}", r))+3*sum(len({W[r][c], W[r][c+1], W[r+1][c], W[r+1][c+1]}) == 1 for r in range(N-1) for c in range(N-1))
        bad += 40*sum(len(re.findall(r"(?=00001011101|10111010000)", r)) for r in rows)+10*int(abs(sum(map(sum, W))*20/N/N-10))
        if best is None or bad < best[0]: best = bad, rows[:N]
    return best[1]


# --- the few pages before the dashboard ---
def page(title, *body):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>Channel Studio</title>
<link rel="stylesheet" href="/growth.css"><link rel="icon" href="/icon.png"><div id="field" aria-hidden="true">{'<i style="--l:#2f6fd0"></i><i style="--l:#e2674a"></i><i style="--l:#16324f"></i><i style="--l:#1d8a70"></i><i style="--l:#6a4bb0"></i>'}</div>
<main class="hello"><img src="/icon.png" alt=""><h1>{title}</h1>{''.join(body)}</main></html>""".encode()


def pair_page(c):
    if not good(c): return page("This link is over", "<p>It is used up, or older than ten minutes. Open Settings on your Mac and scan the new one.</p>")
    return page("Link this phone", "<p>It then shows your channels, your team and the videos that wait for your yes. Do this only on your own phone.</p>", f'<form method="post" action="/pair/{c}"><button class="act main">Link this phone</button></form>')


def hello(agent):
    ios = "iPhone" in agent or "iPad" in agent
    steps = ["Press the Share button, the square with the arrow. It can be behind the three dots.", "Choose Add to Home Screen, then Add.", "Open Channel Studio from the new icon."] if ios else ["Press the three dots of the browser.", "Choose Add to Home screen.", "Open Channel Studio from the new icon."]
    return page("Your phone is linked", "<p>Now put it on your home screen, so it opens like an app.</p>", '<ol class="glass card">'+"".join(f"<li>{s}</li>" for s in steps)+'</ol><a class="act" href="/growth">Go on without the icon</a>')


def stranger(): return page("This phone is not linked", "<p>This link is over. Open Settings on your Mac and scan the new one.</p>")


def manifest(t):
    """The icon opens with the secret of this phone, so it works also when the phone keeps the icon and the browser apart."""
    return {"name": "Channel Studio", "short_name": "Studio", "start_url": f"/enter/{t}", "scope": "/", "display": "standalone", "background_color": "#0a0d14", "theme_color": "#0a0d14", "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png"}]}


def keep():
    import app
    note = meme.HERE/"work/app.json"
    if saved()["on"] and not app.alive(note):
        with open(meme.HERE/"work/app.log", "a") as log:
            subprocess.Popen([sys.executable, str(meme.HERE/"app.py"), "--serve"], cwd=meme.HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)


if __name__ == "__main__":
    keep() if sys.argv[1:] == ["keep"] else print(__doc__)
