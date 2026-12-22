#!/usr/bin/env python3
"""Tests the Channel Watch page's server in a temporary copy: right data, and no way to change or leak anything."""
import http.client, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="watchtest_")); S = T/"studio/memes"; P = 8797
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__"))
C = T/"studio/channels/robot"; (C/"queue").mkdir(parents=True); (C/"channel.json").write_text("{broken"); (T/"studio/secret.txt").write_text("secret")
d = S/"work/friday-459"; d.mkdir(parents=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=24:d=1", "-pix_fmt", "yuv420p", "-preset", "ultrafast", str(d/"final.mp4")], check=True)
(S/"work/meeting").mkdir(); (S/"work/meeting/dropped.txt").write_text("<b>bad</b>")
(S/"results.csv").write_text("date,meme,site,views,percent_watched\n2026-12-01,last-day,youtube,100,60\n2026-12-02,last-day,youtube,900,82\n")
snap = lambda: sorted((str(f.relative_to(T)), f.stat().st_mtime_ns) for f in T.rglob("*") if f.is_file() and "__pycache__" not in str(f))
srv = subprocess.Popen([sys.executable, "-B", "watch.py", "--no-open", "--port", str(P)], cwd=S, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "HOME": str(T)})
def get(path, method="GET", **h):
    c = http.client.HTTPConnection("127.0.0.1", P, timeout=20); c.request(method, path, headers={k.replace("_", "-"): v for k, v in h.items()}); r = c.getresponse(); return r.status, r.read(), r
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:500]}"))
try:
    for _ in range(50):
        try: get("/"); break
        except OSError: time.sleep(.1)
    before = snap(); s, b, _ = get("/data"); D = json.loads(b); ch = {c["id"]: c for c in D["channels"]}; v = {x["id"]: x for x in ch["cats"]["videos"]}
    ok("shows each video's real state", (v["friday-459"]["state"], v["meeting"]["state"], v["last-day"]["state"], v["bank-account"]["state"]) == ("waiting", "dropped", "posted", "new"), v)
    ok("a broken channel is reported and hides nothing", "error" in ch["robot"] and len(v) == 6, ch["robot"])
    ok("uses only the newest numbers", [n["views"] for n in ch["cats"]["numbers"]] == [900])
    ok("night job is shown as off and idle", D["night"]["on"] is False and D["night"]["working"] is None)
    f = S/"work/running.json"; f.write_text(json.dumps({"pid": os.getpid(), "channel": "cats", "since": time.time()})); on = json.loads(get("/data")[1])["night"]["working"]
    f.write_text(json.dumps({"pid": 99999999, "channel": "cats", "since": 1})); off = json.loads(get("/data")[1])["night"]["working"]; f.unlink()
    ok("shows work in progress, but not after a crash", on and off is None, (on, off))
    size = (d/"final.mp4").stat().st_size; s, b, r = get("/video/cats/friday-459", Range="bytes=0-1"); s2, b2, _ = get("/video/cats/friday-459", Range="bytes=-5")
    ok("video parts work, which Safari needs", s == s2 == 206 and len(b) == 2 and len(b2) == 5 and r.getheader("Content-Range") == f"bytes 0-1/{size}")
    ok("bad range is refused", get("/video/cats/friday-459", Range=f"bytes={size}-")[0] == 416)
    s, b, _ = get("/poster/cats/friday-459"); ok("makes a small picture", s == 200 and b[:2] == b"\xff\xd8")
    ok("cannot reach other files", all(get(p)[0] == 404 for p in ("/video/cats/../../secret.txt", "/%2e%2e/%2e%2e/secret.txt", "/config.json", "/sheet/../x", "/watch.py", "/video/nope/friday-459")))
    ok("other websites cannot read it", get("/data", Host="evil.example")[0] == 403)
    ok("nothing can be changed through it", all(get("/data", method=m)[0] == 501 for m in ("POST", "PUT", "DELETE")))
    ok("watching changed no file", snap() == before, set(snap()) ^ set(before))
    js = (S/"watch/app.js").read_text(); ok("text from files is never run as code", "innerHTML" not in js and "eval(" not in js)
finally:
    srv.terminate(); srv.wait(); shutil.rmtree(T)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
