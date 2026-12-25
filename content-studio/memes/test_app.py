#!/usr/bin/env python3
"""Tests Channel Studio in a temporary copy: right data, buttons that do what they say, and nobody else can press them."""
import http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
import film
T = Path(tempfile.mkdtemp(prefix="watchtest_")); S = T/"studio/memes"
with socket.socket() as s: s.bind(("127.0.0.1", 0)); P = s.getsockname()[1]      # a free entrance, so that two copies can test at the same time
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
for f in (S/"queue").glob("*.json"):              # only in this copy: the owner's own videos must not change the test
    if f.stem not in {"bank-account", "boss-walks-by", "friday-459", "job-interview", "last-day", "meeting", "quick-question"}: f.unlink()
shutil.copy(S/"fixtures/job-interview.json", S/"queue/job-interview.json")      # a fixed story; the owner may change the real one
C = T/"studio/channels/robot"; (C/"queue").mkdir(parents=True); (C/"channel.json").write_text("{broken"); (T/"studio/secret.txt").write_text("secret")
d = S/"work/friday-459"; d.mkdir(parents=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=24:d=1", "-f", "lavfi", "-i", "sine=d=1", "-shortest", "-pix_fmt", "yuv420p", "-preset", "ultrafast", str(d/"final.mp4")], check=True)
(S/"work/meeting").mkdir(); (S/"work/meeting/dropped.txt").write_text("<b>bad</b>")
(S/"work/last-day").mkdir(parents=True, exist_ok=True); (S/"work/last-day/posted.json").write_text('{"tiktok": "2026-12-01"}')
(S/"results.csv").write_text("date,meme,site,views,percent_watched\n2026-12-01,last-day,youtube,100,60\n2026-12-02,last-day,youtube,900,82\n")
snap = lambda: sorted((str(f.relative_to(T)), f.stat().st_mtime_ns) for f in T.rglob("*") if f.is_file() and "__pycache__" not in str(f))
(T/"ltx").write_text(f'''#!{sys.executable}
import sys,subprocess,os,time
a=sys.argv; g=lambda k:a[a.index(k)+1]; d=int(g("-f"))/24
if os.path.exists(r"{T}/slow"): time.sleep(20)
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"testsrc2=s=704x1280:r=24:d={{d}}","-f","lavfi","-i",f"sine=d={{d}}","-shortest","-pix_fmt","yuv420p","-preset","ultrafast","-g","12",g("-o")],check=True)
''')
(T/"claude").write_text(f'''#!{sys.executable}
print('{{"proof_visible": true, "ok": true, "why": "good"}}')
''')
for x in ("ltx", "claude"): (T/x).chmod(0o755)
(S/"config.local.json").write_text(json.dumps({"ltx": str(T/"ltx"), "reviewer": str(T/"claude"), "model": "/m", "browser": film.browser()}))
B = T/"bin"; B.mkdir(); (B/"open").write_text(f'#!/bin/sh\necho "$@" >> "{T}/opened"\n'); (B/"open").chmod(0o755)      # on a Mac no window may pop up on the owner's screen
(B/"ffmpeg").write_text(f'#!/bin/sh\nfor a; do shift; case "$a" in slow) set -- "$@" ultrafast -g 12;; *) set -- "$@" "$a";; esac; done\nexec "{shutil.which("ffmpeg")}" "$@"\n'); (B/"ffmpeg").chmod(0o755)      # the real one with the same orders, only in a hurry: packing three videos slowly was nearly the whole time of this test
TMP = Path(tempfile.mkdtemp(prefix="watchtmp_")); ENV = {**os.environ, "HOME": str(T), "PATH": f"{B}:{os.environ['PATH']}", "TMPDIR": str(TMP), "PYTHONDONTWRITEBYTECODE": "1"}
left = lambda: [x.name for x in TMP.glob("channel-watch-*")]
srv = subprocess.Popen([sys.executable, "-B", "app.py", "--no-open", "--port", str(P)], cwd=S, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
KEY = ""
def get(path, method="GET", **h):
    h.setdefault("X_Key", KEY); c = http.client.HTTPConnection("127.0.0.1", P, timeout=20); c.request(method, path, headers={k.replace("_", "-"): v for k, v in h.items()}); r = c.getresponse(); return r.status, r.read(), r
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[:500]}"))
try:
    for _ in range(50):
        try: get("/"); break
        except OSError: time.sleep(.1)
    KEY = json.loads((S/"work/app.json").read_text())["key"]
    def do(what, key=None, host="127.0.0.1", **q):
        c = http.client.HTTPConnection("127.0.0.1", P, timeout=60); c.request("POST", "/do", json.dumps({"do": what, "channel": "cats", **q}), {"X-Key": KEY if key is None else key, "Host": host})
        r = c.getresponse(); b = r.read(); return r.status, json.loads(b) if b[:1] == b"{" else b
    def idle():
        for _ in range(300):
            if not any(j["state"] in ("working", "waiting") for j in json.loads(get("/data")[1])["jobs"]): return
            time.sleep(.2)
    before = snap(); s, b, _ = get("/data"); D = json.loads(b); ch = {c["id"]: c for c in D["channels"]}; v = {x["id"]: x for x in ch["cats"]["videos"]}
    ok("shows each video's real state", (v["friday-459"]["state"], v["meeting"]["state"], v["last-day"]["state"], v["bank-account"]["state"]) == ("waiting", "dropped", "posted", "new"), v)
    a_, g_ = (S/"app/app.js").read_text(), (S/"app/growth.js").read_text(); name_ = lambda t: re.search(r'const KEY = store\("(\w+)"\)', t)[1]
    ok("the Growth page is in the menu and finds the same key", name_(a_) == name_(g_) and f'store("{name_(g_)}", location.hash' in g_ and '["growth", "Growth"' in a_ and get("/growth")[0] == 200 and get("/growth-data")[0] == 200)
    ok("a question in the waiting line is recognised by its label", '"Looking into: " + o.text.slice(0, 80)' in g_ and '"Looking into: "+t[:80]' in (S/"app.py").read_text())
    ok("a broken channel is reported and hides nothing", "error" in ch["robot"] and len(v) == 7, ch["robot"])
    ok("uses only the newest numbers", [n["views"] for n in ch["cats"]["numbers"]] == [900])
    ok("night job is shown as off and idle", D["night"]["on"] is False and D["night"]["working"] is None)
    f = S/"work/running.json"; f.write_text(json.dumps({"pid": os.getpid(), "channel": "cats", "since": time.time()})); on = json.loads(get("/data")[1])["night"]["working"]
    f.write_text(json.dumps({"pid": 99999999, "channel": "cats", "since": 1})); off = json.loads(get("/data")[1])["night"]["working"]; f.unlink()
    ok("shows work in progress, but not after a crash", on and off is None, (on, off))
    size = (d/"final.mp4").stat().st_size; s, b, r = get("/video/cats/friday-459", Range="bytes=0-1"); s2, b2, _ = get("/video/cats/friday-459", Range="bytes=-5")
    ok("video parts work, which Safari needs", s == s2 == 206 and len(b) == 2 and len(b2) == 5 and r.getheader("Content-Range") == f"bytes 0-1/{size}")
    ok("bad range is refused", get("/video/cats/friday-459", Range=f"bytes={size}-")[0] == 416)
    s, b, _ = get("/poster/cats/friday-459"); ok("makes a small picture", s == 200 and b[:2] == b"\xff\xd8")
    ok("cannot reach other files", all(get(p)[0] == 404 for p in ("/video/cats/../../secret.txt", "/%2e%2e/%2e%2e/secret.txt", "/config.json", "/sheet/../x", "/app.py", "/video/nope/friday-459")))
    ok("other websites cannot read it", get("/data", Host="evil.example")[0] == 403)
    ok("watching changed no file", snap() == before, set(snap()) ^ set(before))
    ok("without the app's own key: no data and no buttons", get("/data", X_Key="")[0] == 403 and do("approve", key="x", id="friday-459")[0] == 403 and do("approve", host="evil.example", id="friday-459")[0] == 403 and get("/do", method="DELETE")[0] == 501)
    ok("the key file is private", oct((S/"work/app.json").stat().st_mode)[-3:] == "600")
    ok("tricky names are refused", all(do("approve", id=x)[0] == 400 for x in ("../x", "nope", "")) and do("approve", channel="nope", id="friday-459")[0] == 400 and do("rm")[0] == 400)
    s, r = do("approve", id="friday-459"); a = d/"approval.json"
    ok("yes: approved and prepared for upload", s == 200 and a.exists() and "clicked in Channel Studio" in a.read_text() and (S/"ready-to-post/friday-459/friday-459.mp4").exists(), r)
    do("unapprove", id="friday-459"); ok("a yes can be taken back", not a.exists() and not (S/"ready-to-post/friday-459").exists() and (d/"final.mp4").exists())
    do("reject", id="friday-459", why="not funny"); ok("no: refused with the reason, the writer learns it", "not funny" in json.dumps(json.loads(get("/data")[1])["channels"][0]["learned"]["refused"]))
    I, one = S/"work/ideas.json", {**json.loads((S/"queue/job-interview.json").read_text()), "caption": "Doctor cat", "action": "a"}; I.write_text(json.dumps([one, {**one, "caption": "Judge cat"}]))
    ids = [x["id"] for x in json.loads(get("/data")[1])["channels"][0]["ideas"]]
    s, r = do("save", kind="idea", id=ids[0], story={**one, "scenes": one["scenes"][:1]}); ok("an incomplete edit is refused and nothing is lost", s == 400 and "3 to 5 scenes" in r["why"] and len(json.loads(I.read_text())[0]["scenes"]) == 4, r)
    e = json.loads(json.dumps(one)); e["scenes"][3]["line"] = "You start on Monday."; e["evil"] = 1; s, r = do("save", kind="idea", id=ids[0], story=e)
    ok("an edit is saved, unknown fields are not", s == 200 and json.loads(I.read_text())[0]["scenes"][3]["line"] == "You start on Monday." and "evil" not in I.read_text(), r)
    do("refuse", id=ids[1], why="boring"); ok("a refused story leaves the list", len(json.loads(I.read_text())) == 1 and "boring" in (S/"brain/memory.json").read_text())
    s, r = do("accept", id=r["id"]); s2, _ = do("save", kind="story", id="doctor-cat", story=one); idle(); V = {x["id"]: x for x in json.loads(get("/data")[1])["channels"][0]["videos"]}["doctor-cat"]
    ok("a chosen story is made at once and waits for the owner", s == 200 and V["state"] == "waiting" and [c["chosen"] for c in V["clips"]] == [11]*4, V)
    ok("the script is locked while the Mac makes it", s2 == 400)
    ok("every clip can be watched", get(V["clips"][1]["all"][0]["url"], Range="bytes=0-1")[0] == 206)
    do("save", kind="story", id="doctor-cat", story=one); s, r = do("approve", id="doctor-cat"); ok("a video that no longer fits its script cannot be approved", s == 400 and "script changed" in r["why"], r)
    c = subprocess.run([sys.executable, "meme.py", "approve", "doctor-cat", "--words", "approve doctor-cat"], cwd=S, capture_output=True, text=True); ok("also not from outside the app", c.returncode and "changed after" in c.stderr, c.stderr)
    do("make", id="doctor-cat"); idle(); s, r = do("approve", id="doctor-cat"); ok("made again, then approved", s == 200, r)
    (T/"slow").touch(); do("redo", id="doctor-cat", scene=2); j = json.loads(get("/data")[1])["jobs"][0]; do("stop", job=j["id"]); (T/"slow").unlink(); idle(); st = json.loads(get("/data")[1])["jobs"][0]
    ok("stop really stops it", st["state"] == "stopped" and not list((S/"work/doctor-cat/s2").glob("take_t*.mp4")), st)
    do("rules", notes="No hospitals"); do("pause", on=True); D = json.loads(get("/data")[1])["channels"][0]; ok("rules and pause are saved", D["learned"]["owner_rules"] == "No hospitals" and D["paused"])
    s, r = do("new_channel", short="tiny-bird", name="Tiny bird", about="A bird", look="A small blue bird in a park", idea="It is brave", language="English"); ok("a new channel", s == 200 and (T/"studio/channels/tiny-bird/channel.json").exists(), r)
    s, r = do("report"); ok("the problem report has the facts and no key or name", s == 200 and "VIDEO doctor-cat" in r["text"] and KEY not in r["text"] and str(T) not in r["text"], r)
    s, r = do("go", thought="cat pilot"); ok("a paused channel takes no new idea", s == 400 and "paused" in r["why"], r); do("pause", on=False)
    s, r = do("go", thought="cat pilot"); idle(); D = json.loads(get("/data")[1]); ok("a typed idea that fails is kept and says why", s == 200 and D["jobs"][0]["state"] == "failed" and D["channels"][0]["typed"] == ["cat pilot"], D["jobs"][0])
    do("forget", thought="cat pilot"); ok("and can be thrown away", json.loads(get("/data")[1])["channels"][0]["typed"] == [])
    s, b, _ = get("/", X_Key=""); s2, b2, _ = get("/studio", X_Key=""); ok("the app opens on the Growth page, the old pages stay behind a link", s == s2 == 200 and b"\"growth.js" in b and b"\"app.js" not in b and b"\"app.js" in b2)
    s, r = do("growth_save", kit="history", art="profile"); s2, r2 = do("growth_save", kit="history", art="banner"); W = T/"Downloads"; ok("saving the pictures puts both in Downloads and leaves the page alone", s == s2 == 200 and {r["file"], r2["file"]} == {x.name for x in W.iterdir()} and (W/r["file"]).stat().st_size > 5000, (r, r2))
    (W/r["file"]).write_text("the owner's own"); s, r3 = do("growth_save", kit="history", art="profile"); ok("a file of the owner is never replaced", s == 200 and r3["file"] != r["file"] and (W/r["file"]).read_text() == "the owner's own" and do("growth_save", kit="history", art="profile")[1]["file"] == r3["file"], r3)
    ok("nothing else can be saved this way", all(do("growth_save", kit=k, art=a)[0] == 400 for k, a in (("history", "../kits"), ("../x", "profile"), ("none", "banner"))))
    s, r = do("growth_read", kit="history"); D = json.loads(get("/growth-data")[1]); h = next(c for c in D["channels"] if c["id"] == "history"); ok("numbers: nothing is read before there is an account, and nobody has to type", s == 200 and h["reads"] == {"tt": False, "yt": False} and do("growth_count", kit="history", yt_subs="5")[0] == 400, (r, h["reads"]))
    ok("the page knows how the uploads stand, without any key", h["tube"]["ready"] is False and h["tube"]["app"] is False and h["upload"]["film"] is False and D["up"]["tube"] is True and "secret" not in json.dumps(h["tube"]), (h["tube"], h["upload"], D["up"]))
    ok("only the two upload pages can be opened", do("upload_page", site="https://evil.example")[0] == 400)
    ok("on a Mac Finder shows each saved picture once, and in a test only on paper", sys.platform != "darwin" or (T/"opened").read_text().count("-R ") == 4, (T/"opened").exists())
    subprocess.run([sys.executable, "-B", "-c", "import app"], cwd=S, env=ENV, check=True); ok("only the server with a picture has a folder for pictures", len(left()) == 1, left())
    (T/"slow").touch(); do("redo", id="doctor-cat", scene=2); do("go", thought="cat sailor"); do("go", thought="cat baker"); w = next(j for j in json.loads(get("/data")[1])["jobs"] if j["label"] == "cat baker"); do("stop", job=w["id"])
    old_ = KEY; srv.kill(); srv.wait(); [shutil.rmtree(x) for x in TMP.glob("channel-watch-*")]; (T/"slow").unlink(); before_ = json.loads((S/"work/line.json").read_text())      # the app dies in the middle of the work
    srv = subprocess.Popen([sys.executable, "-B", "app.py", "--no-open", "--port", str(P)], cwd=S, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
    for _ in range(80):
        try: get("/"); KEY = json.loads((S/"work/app.json").read_text())["key"]; assert get("/data")[0] == 200; break
        except (OSError, ValueError, AssertionError): time.sleep(.1)
    ok("an open window goes on after the app started again: the key stays, and only this user can read it", KEY == old_ and (S/"work/app.json").stat().st_mode & 0o077 == 0 and get("/growth-data")[0] == 200 and json.loads(get("/growth-data")[1])["pages"] == json.loads(get("/growth-data")[1])["pages"] != "")
    idle(); J = json.loads(get("/data")[1])["jobs"]
    ok("work that ran or waited goes on after the app ended, stopped work does not", [x["label"] for x in before_] == [x["label"] for x in reversed(J[:2])] and J[0]["label"] == "cat sailor" and J[1]["state"] == "done" and [x["state"] for x in J if x["label"] == "cat baker"] == ["stopped"] and json.loads((S/"work/line.json").read_text()) == [], (before_, J[:3]))
    g_ = (S/"app/growth.js").read_text(); f_ = g_[g_.index("function all()"):g_.index("const ago =")]; ok("a paused channel has a tile and asks for nothing", "A = L.filter(c => !c.paused)" in f_ and all(x in f_ for x in ("A.flatMap(", "A.map(", "idea(A)", "best = A.filter(", "calendar(A, 6)")) and "L.map(c => { const m" in f_)
    ok("the first page has no empty hole: two cards of the same height, then the team over the full width", f_.index('"two even"') < f_.index('"Your list"') < f_.index('"What to make next"') < f_.index('"The team is working on"') and '"stack"' not in f_)
    srv.terminate(); srv.wait(); off = (S/"work/app.json").exists(); srv = subprocess.Popen([sys.executable, "-B", "app.py", "--no-open", "--port", str(P)], cwd=S, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
    for _ in range(80):
        try: got_ = get("/growth-data")[0]; break
        except OSError: time.sleep(.1)
    ok("the same after a normal end, as in an update", not off and got_ == 200 and (S/"work/window.json").stat().st_mode & 0o077 == 0, (off, got_))
    js = (S/"app/app.js").read_text(); ok("text from files is never run as code", "innerHTML" not in js and "eval(" not in js)
finally:
    srv.terminate(); srv.wait(); gone = left() == []; shutil.rmtree(T); shutil.rmtree(TMP, ignore_errors=True)
ok("and it is gone when the server stops", gone)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
