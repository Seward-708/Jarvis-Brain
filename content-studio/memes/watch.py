#!/usr/bin/env python3
"""A page on this Mac that shows every channel: videos, ideas, last night and numbers. It only looks; it changes nothing.

  watch.py [--port 8765] [--no-open]      stop it with Ctrl+C
"""
import argparse, csv, datetime, http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time, webbrowser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import auto, channels, meme

PAGE = meme.HERE/"watch"
POSTERS = Path(tempfile.mkdtemp(prefix="channel-watch-"))
LOCK = threading.Lock()                       # meme.py works on one channel at a time
HERMES = {"state": "checking"}


def use(n):
    meme.CHANNEL, meme.ROOT = n, meme.channel_dir(n)
    meme.QUEUE, meme.WORK, meme.READY = (meme.ROOT/x for x in ("queue", "work", "ready-to-post"))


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


def one(i, posted):
    d = meme.WORK/i
    try:
        m = json.loads((meme.QUEUE/f"{i}.json").read_text())
    except ValueError:
        m = {}
    final, ok = d/"final.mp4", meme.approved(i)
    state = ("dropped" if (d/"dropped.txt").exists() else "posted" if i in posted else "upload" if ok and (meme.READY/i).exists() else "approved" if ok
             else "waiting" if final.exists() else "takes" if meme.takes(i) else "new")
    out = {"id": i, "state": state, "takes": len(meme.takes(i)), **{k: str(m.get(k) or "") for k in ("caption", "title", "description")}}
    if final.exists():
        t = final.stat().st_mtime
        out.update(video=f"/video/{meme.CHANNEL}/{i}?{t:.0f}", poster=f"/poster/{meme.CHANNEL}/{i}?{t:.0f}", made=t)
    if (d/"sheet.jpg").exists():
        out["sheet"] = f"/sheet/{meme.CHANNEL}/{i}?{(d/'sheet.jpg').stat().st_mtime:.0f}"
    if state == "dropped":
        out["why"] = (d/"dropped.txt").read_text()[:400]
    bad = meme.problems(i)
    if bad:
        out["problem"] = "; ".join(bad)
    return out


def channel(n):
    try:
        info = channels.info(n)
        use(n)
        nums, w = numbers(), meme.WORK
        read = lambda f: json.loads(f.read_text()) if f.exists() else []
        return {"id": n, "name": info["name"], "about": info["about"], "paused": channels.paused(n), "numbers": nums, "run": last_run(),
                "videos": [one(i, {x["meme"] for x in nums}) for i in meme.ids()], "ideas": read(w/"ideas.json"), "picked": read(w/"picked.json")}
    except Exception as e:                    # one broken channel must not hide the others
        return {"id": n, "name": n, "about": "", "paused": False, "error": f"Could not read this channel: {e}", "numbers": [], "run": None, "videos": [], "ideas": [], "picked": []}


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


def data():
    with LOCK:
        ch = [channel(n) for n in channels.names()]
        use(meme.CATS)
        c = auto.cfg()
        return {"now": time.time(), "night": {"on": auto.PLIST.exists(), "start": c["start"], "working": working()}, "hermes": HERMES["state"],
                "max_waiting": auto.MAX_WAITING, "free_gb": round(shutil.disk_usage(meme.HERE).free/1e9), "channels": ch}


def ask_hermes():
    while True:
        exe = shutil.which("hermes") or shutil.which(str(Path.home()/".local/bin/hermes"))
        try:
            r = subprocess.run([exe, "gateway", "service-status"], capture_output=True, text=True, timeout=30) if exe else None
            j = json.loads(r.stdout.strip().splitlines()[-1]) if r else None
            HERMES["state"] = "missing" if not exe else "on" if j.get("installed") else "off"
        except Exception:
            HERMES["state"] = "unknown"
        time.sleep(120)


def media(kind, n, i):
    if n not in channels.names() or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", i):
        return None
    d = meme.channel_dir(n)/"work"/i
    if kind == "sheet":
        return d/"sheet.jpg"
    v = d/"final.mp4"
    if kind == "video" or not v.exists():
        return v
    p = POSTERS/f"{n}--{i}-{v.stat().st_mtime:.0f}.jpg"
    if not p.exists():
        part = p.with_suffix(f".{threading.get_ident()}.jpg")
        meme.ff("-i", v, "-frames:v", 1, "-vf", "scale=540:-2", "-q:v", 3, part)
        part.rename(p)
    return p


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *a: None

    def reply(self, code, body=b"", kind="text/plain; charset=utf-8", **extra):
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": len(body), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; font-src data:; frame-ancestors 'none'", **extra}.items():
            self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.reply(403, b"This page only works on this Mac.")   # stops other websites from reading it
        path = unquote(urlsplit(self.path).path)
        try:
            if path == "/data":
                return self.reply(200, json.dumps(data(), ensure_ascii=False).encode(), "application/json")
            files = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript"), "/app.css": ("app.css", "text/css"), "/font.css": ("font.css", "text/css")}
            if path in files:
                return self.reply(200, (PAGE/files[path][0]).read_bytes(), files[path][1])
            m = re.fullmatch(r"/(video|poster|sheet)/([a-z0-9-]+)/([a-z0-9-]+)", path)
            f = media(*m.groups()) if m else None
            if not f or not f.exists():
                return self.reply(404, b"Not found")
            self.file(f, "video/mp4" if m[1] == "video" else "image/jpeg")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            self.reply(500, f"Problem: {e}".encode())

    def file(self, f, kind):
        size, r = f.stat().st_size, re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        a, b = 0, size-1
        if r and (r[1] or r[2]):              # Safari plays video only when parts can be requested
            a, b = (int(r[1]), min(int(r[2] or size-1), size-1)) if r[1] else (max(0, size-int(r[2])), size-1)
            if a > b:
                return self.reply(416, Content_Range=f"bytes */{size}")
        with open(f, "rb") as h:
            h.seek(a)
            body = h.read(b-a+1)
        self.reply(206 if r else 200, body, kind, Accept_Ranges="bytes", **({"Content_Range": f"bytes {a}-{b}/{size}"} if r else {}))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--port", type=int, default=8765); a.add_argument("--no-open", action="store_true")
    o = a.parse_args()
    url = f"http://127.0.0.1:{o.port}/"
    try:
        s = http.server.ThreadingHTTPServer(("127.0.0.1", o.port), Handler)
    except OSError:
        print(f"Already open, or the port is busy: {url}")
        o.no_open or webbrowser.open(url)
        sys.exit()
    threading.Thread(target=ask_hermes, daemon=True).start()
    print(f"Channel watch: {url}\nClose this window to stop it.", flush=True)
    o.no_open or webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        shutil.rmtree(POSTERS, ignore_errors=True)
