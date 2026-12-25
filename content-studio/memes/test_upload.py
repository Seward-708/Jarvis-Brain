#!/usr/bin/env python3
"""Everything between the owner's yes and the web pages: a refused key, no room, new accounts, an ended sign-in, files that are cut in the middle, and the phone.
Buffer, Google, Hermes and launchctl are stand-ins. Nothing leaves this computer."""
import contextlib, datetime, http.client, http.server, io, json, os, plistlib, shutil, subprocess, sys, tempfile, threading, time, urllib.parse
from pathlib import Path
SRC, T = Path(__file__).resolve().parent, Path(tempfile.mkdtemp(prefix="uploadtest_")); S = T/"studio/memes"
NOT = shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*")
shutil.copytree(SRC, S, ignore=NOT); shutil.copytree(SRC.parent.parent/"assistant", T/"assistant", ignore=shutil.ignore_patterns("__pycache__"))
B = {"posts": {}, "files": 0, "calls": [], "asked": 0, "heads": [], "mode": "ok", "room": 99, "accounts": []}
G = {"heads": [], "calls": [], "videos": {}, "mode": "ok"}
account = lambda i, site, off=False, name="A channel": {"id": i, "name": i, "displayName": name, "service": site, "isDisconnected": off}
YT, TT = account("yt", "youtube"), account("tt", "tiktok")


class Web(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, x, **head):
        b = json.dumps(x).encode(); self.send_response(code); self.send_header("Content-Length", str(len(b))); [self.send_header(k, v) for k, v in head.items()]; self.end_headers(); self.wfile.write(b)


class Buffer(Web):
    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"])); B["asked"] += 1; B["heads"].append(str(self.headers)); mode = B["mode"]
        if mode == "refused" or self.headers["Authorization"] != "Bearer "+"k"*30: return self.out(401, {})
        if self.path == "/uploads": B["files"] += 1; B.get("meanwhile") and B["meanwhile"](); return self.out(201, {"id": f"asset{B['files']}", "status": "ready"})
        q = json.loads(b); v = q["variables"].get("i"); Q = q["query"]; fault = lambda code: self.out(200, {"data": None, "errors": [{"message": "Something", "extensions": {"code": code}}]})
        if "account {" in Q and mode == "broken": return self.out(500, {})
        if "account {" in Q: d = {"account": {"organizations": [{"id": "org1"}]}}
        elif "channels(" in Q: d = {"channels": B["accounts"]}
        elif "createPost" in Q:
            B["calls"].append((v["channelId"], v["text"]))
            if mode == "refused at the end": return self.out(401, {})
            if mode == "no right": return fault("UNAUTHORIZED")
            if sum(p["ch"] == v["channelId"] and p["status"] == "scheduled" for p in B["posts"].values()) >= B["room"]: d = {"createPost": {"__typename": "LimitReachedError", "message": "Limit"}}
            elif mode == "bad": d = {"createPost": {"__typename": "InvalidInputError", "message": "Bad title"}}
            else:
                k = f"p{len(B['calls'])}"; B["posts"][k] = {"id": k, "text": v["text"], "due": v["dueAt"], "ch": v["channelId"], "status": "scheduled", "externalLink": None, "error": None, "metrics": []}
                if mode == "fault after all": return fault("UNEXPECTED")
                if mode == "refused after all": return self.out(200, {"data": {"createPost": {"__typename": "RestProxyError", "message": "The site said no"}}})
                d = {"createPost": {"__typename": "PostActionSuccess", "post": {"id": k, "status": "scheduled"}}}
        elif "deletePost" in Q: B["posts"].pop(v["id"], None); d = {"deletePost": {"__typename": "DeletePostSuccess"}}
        elif "posts(" in Q:
            f, t = v["filter"], datetime.datetime.fromisoformat
            d = {"posts": {"edges": [{"node": {**p, "dueAt": p["due"]}} for p in B["posts"].values() if p["ch"] in f["channelIds"] and t(f["dueAt"]["start"]) <= t(p["due"]) <= t(f["dueAt"]["end"])]}}
        else: d = {"post": B["posts"][v["id"]]}
        self.out(200, {"data": d})


class Google(Web):
    def go(self):
        n = int(self.headers.get("Content-Length") or 0); b = self.rfile.read(n); G["heads"].append(str(self.headers)); u = urllib.parse.urlsplit(self.path); G["calls"].append((self.command, u.path)); no = lambda c, code: self.out(c, {"error": {"message": code, "errors": [{"reason": code}]}})
        if u.path == "/token":
            if G["mode"] == "ended": return self.out(400, {"error": "invalid_grant"})
            if G["mode"] == "wrong app": return self.out(401, {"error": "invalid_client"})
            return self.out(200, {"access_token": f"A{len(G['calls'])}", "refresh_token": "R", "expires_in": 3600})
        if G["mode"] in ("ended", "taken back"): return no(401, "authError")
        p = u.path.replace("/youtube/v3/", "")
        if u.path.startswith("/upload") and self.command == "POST": G["next"] = json.loads(b); return self.out(200, {}, Location=f"http://127.0.0.1:{self.server.server_port}/place")
        if u.path == "/place":
            if not n: return self.out(308, {})
            k = f"v{len(G['videos'])+1}"; G["videos"][k] = {**G["next"], "id": k, "bytes": n}; return self.out(200, {"id": k})
        if p == "channels": return self.out(200, {"items": [{"id": "ME", "snippet": {"title": "Stories"}, "contentDetails": {"relatedPlaylists": {"uploads": "UP"}}}]})
        if p == "videos" and self.command == "PUT": x = json.loads(b); G["videos"][x["id"]]["status"] = x["status"]; return self.out(200, G["videos"][x["id"]])
        if p == "videos": return self.out(200, {"items": [v for v in G["videos"].values()]})
        if p == "playlistItems": return self.out(200, {"items": [{"contentDetails": {"videoId": k}} for k in G["videos"]] if G["mode"] != "late" else []})
        self.out(200, {"items": []})
    do_GET = do_POST = do_PUT = do_DELETE = go


def serve(h): s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); return f"http://127.0.0.1:{s.server_port}"
(T/"bin").mkdir()
def program(name, code): f = T/"bin"/name; f.write_text(f"#!{sys.executable}\nimport json, os, sys, time\n{code}\n"); f.chmod(0o755)
program("claude", "print('{}')")
os.environ.update(HOME=str(T), HERMES_HOME=str(T/".hermes"), STUDIO_KEYS=str(T/"keys"), STUDIO_TEST_BUFFER=serve(Buffer), STUDIO_TEST_GOOGLE=serve(Google), PATH=f"{T/'bin'}:/usr/local/bin:/usr/bin:/bin", PYTHONDONTWRITEBYTECODE="1")
for k in ("MEME_CHANNEL", "TELEGRAM_BOT_TOKEN"): os.environ.pop(k, None)
sys.path.insert(0, str(S)); sys.dont_write_bytecode = True; os.chdir(S)
import brain, channels, helper, meme, phone, publisher as P, youtube as Y
res, told = [], []; sent = helper.tell; helper.tell = lambda t, *v: told.append(t)


def ok(name, look):
    """look: a function that gives True, or the pair (is it right, what was there)."""
    try: x = look(); good, info = x if isinstance(x, tuple) else (x, "")
    except (Exception, SystemExit) as e: good, info = False, f"{type(e).__name__}: {e}"
    res.append(bool(good)); print(("PASS  " if good else "FAIL  ")+name+("" if good else f"\n      {str(info)[:500]}"), flush=True)
def says(f, *a):
    try: f(*a); return ""
    except (Exception, SystemExit) as e: return str(e) or type(e).__name__
STORY = json.loads((SRC/"fixtures/job-interview.json").read_text())
def yes(i):
    (meme.WORK/i/"approval.json").write_text(json.dumps({"fingerprint": meme.fingerprint(i), "words": f"approve {i}"})); (meme.READY/i).mkdir(parents=True, exist_ok=True); shutil.copy(meme.WORK/i/"final.mp4", meme.READY/i/f"{i}.mp4")
def video(i, days=None, what=b""):
    (meme.QUEUE/f"{i}.json").write_text(json.dumps({**STORY, "title": f"The {i} cat", "description": f"About {i}. #cat"})); d = meme.WORK/i; d.mkdir(parents=True, exist_ok=True); (d/"final.mp4").write_bytes(what or i.encode()*50); yes(i)
    if days is not None: P.schedule(i, (P.now()+datetime.timedelta(days=days)).isoformat())
def clean():
    """Nothing planned, Buffer empty and well."""
    for i in meme.ids(): shutil.rmtree(meme.WORK/i, ignore_errors=True); shutil.rmtree(meme.READY/i, ignore_errors=True); (meme.QUEUE/f"{i}.json").unlink()
    B.update(posts={}, calls=[], files=0, mode="ok", room=99, accounts=[YT, TT]); told.clear(); (P.KEYS/"uploads.json").unlink(missing_ok=True); (P.KEYS/"pause").unlink(missing_ok=True); brain.write(P.ACCOUNTS, [{"id": a["id"], "org": "org1", "site": a["service"], "name": "A"} for a in (YT, TT)]); brain.write(S/"work/upload.json", {"youtube": "yt", "tiktok": "tt"})
R = lambda: P.run()
states = lambda *ids: {s: x["state"] for i in ids or meme.ids() for s, x in P.plan(i).get("sites", {}).items()} if len(ids) == 1 else [x["state"] for i in ids or meme.ids() for x in P.plan(i).get("sites", {}).values()]
def past(what, seconds): P.notes(**{what: time.time()-seconds})
def at(i, **more): p = P.plan(i); [s.update(more) for s in p["sites"].values()]; P.save(i, p)

try:
    P.use("cats"); [f.unlink() for f in meme.QUEUE.glob("*.json")]
    # --- the accounts at Buffer ---
    ok("the key is taken although no account is connected at Buffer yet", lambda: (P.connect("k"*30) == [] and P.KEY.exists() and P.KEY.stat().st_mode & 0o77 == 0, P.KEY.exists()))
    def later(): B["accounts"] = [YT, TT]; past("looked", 3700); R(); return {a["id"] for a in brain.read(P.ACCOUNTS, [])} == {"yt", "tt"} and P.targets("cats") == {"youtube": "yt", "tiktok": "tt"} and sum("at Buffer" in t for t in told) == 1, (brain.read(P.ACCOUNTS, []), told)
    ok("accounts that are connected later are found by themselves, without a new key, and the owner hears it once", later)
    def rarely(): n = B["asked"]; R(); R(); a = B["asked"]-n; past("looked", 90000); R(); return a == 0 and B["asked"]-n == 2, (a, B["asked"]-n)
    ok("with a list it looks once a day, not in every round", rarely)
    before = P.ACCOUNTS.read_text()
    def empty(): B["accounts"] = []; past("looked", 90000); R(); a = P.ACCOUNTS.read_text() == before and P.targets("cats") == {"youtube": "yt", "tiktok": "tt"}; P.connect("k"*30); return a and P.ACCOUNTS.read_text() == before
    ok("an empty answer deletes neither the list nor the choice, also when the key is pasted again", empty)
    def fault(): B["mode"] = "broken"; past("looked", 90000); R(); x = says(P.look_again); B["mode"] = "ok"; return "500" in x and P.ACCOUNTS.read_text() == before and P.targets("cats") == {"youtube": "yt", "tiktok": "tt"}, x
    ok("a fault at Buffer deletes nothing either", fault)
    def choice(): B["accounts"] = [YT, TT]; P.choose("cats", "youtube", ""); P.look_again(); P.connect("k"*30); return P.targets("cats") == {"tiktok": "tt"}, P.targets("cats")
    ok("when the owner took an account away from a channel, it stays away", choice)
    def lost():
        clean(); video("a", 2); B["accounts"] = [{**YT, "isDisconnected": True}, TT]; P.look_again(); R(); x = states("a"), list(told), len(brain.read(P.ACCOUNTS, [])); B["accounts"] = [YT, TT]; past("looked", 3700); R(); return x[0] == {"youtube": "new", "tiktok": "planned"} and x[2] == 2 and sum("does not show your YouTube" in t for t in x[1]) == 1 and set(states("a").values()) == {"planned"}, (x, P.plan("a"))
    ok("an account that lost its connection: the video waits, is no error, and goes on when it is back", lost)

    # --- a refused key ---
    def refused():
        clean(); [video(i, 2+k) for k, i in enumerate(("one", "two", "three"))]; B["mode"] = "refused"; n = B["asked"]; past("looked", 0); R(); a = B["asked"]-n; R(); return states() == ["new"]*6 and a == 1 and len(told) == 1 and "Buffer does not take your key. Paste a new one in Settings." in told[0] and "key" in P.plan("two")["sites"]["tiktok"]["why"], (states(), a, told)
    ok("Buffer refuses the key: no error, one question in a round, one message for all videos", refused)
    ok("the key works again: all of them go on by themselves, once", lambda: (B.update(mode="ok"), R(), R(), states() == ["planned"]*6 and len(B["calls"]) == 6 and "why" not in P.plan("one")["sites"]["youtube"])[-1])
    def days():
        B["mode"] = "refused"; video("four", 2); told.clear(); (P.KEYS/"uploads.json").unlink(); past("looked", 0); p = P.plan("four"); p["at"] = (P.now()-datetime.timedelta(hours=2)).isoformat(); P.save("four", p); R(); R(); a = len(told); n = P.notes()["told"]; P.notes(told={k: v-90000 for k, v in n.items()}); R(); R(); b = len(told)
        B["mode"] = "ok"; R(); return (a, b) == (1, 2) and set(states("four").values()) == {"planned"} and sum("New time" in t for t in told) == 1 and P.when(P.plan("four")["at"]) > P.now(), (a, b, told)
    ok("it lasts for days: one message a day, and a missed time is told once, when the new time is sure", days)
    def middle():
        out = []
        for mode in ("refused at the end", "no right"): clean(); video("m", 2); B["mode"] = mode; R(); x = set(states("m").values()); B["mode"] = "ok"; c = len(B["calls"]); R(); out.append((x, len(B["calls"])-c, len(B["posts"]), set(states("m").values())))
        return all(o == ({"new"}, 2, 2, {"planned"}) for o in out), out
    ok("the key is refused just at the last request: nothing was sent, so it waits and goes out once", middle)
    def doubt():
        clean(); video("d", 2); at("d", state="sending", tried=time.time()-2000); [B["posts"].update({c: {"id": c, "text": "About d. #cat", "due": P.plan("d")["at"], "ch": c, "status": "scheduled"}}) for c in ("yt", "tt")]; B["mode"] = "refused"; R(); x = states("d"); B["mode"] = "ok"; R(); return set(x.values()) == {"sending"} and set(states("d").values()) == {"planned"} and not B["calls"], (x, P.plan("d"), B["calls"])
    ok("a video whose answer was lost before is never put back: it is looked for, and found", doubt)
    def changed(): clean(); video("c", 2); R(); told.clear(); (meme.WORK/"c/final.mp4").write_bytes(b"other"); video("b", 1); B["mode"] = "refused"; R(); R(); x = [t for t in told if "NOT stopped yet" in t]; B["mode"] = "ok"; R(); return len(x) == 1 and not P.plan("c") and len(B["posts"]) == 2, (told, P.plan("c"))
    ok("a video that changed after the yes is not hidden by the refused key: the owner reads it, and it is taken back later", changed)

    # --- ten waiting posts ---
    ids = [f"v{k:02d}" for k in range(12)]
    def ten(): clean(); B["room"] = 10; [video(i, 14-k) for k, i in enumerate(ids)]; R(); return [i for i in ids if set(states(i).values()) != {"planned"}] == ids[:2] and "error" not in states() and all(s["state"] == "new" and "no room" in s["why"] for i in ids[:2] for s in P.plan(i)["sites"].values()) and sum("no more videos for TikTok and YouTube" in t for t in told) == 1, ({i: states(i) for i in ids}, told[-2:])
    ok("the eleventh and twelfth video wait with a reason, the nearest days go first, one message", ten)
    def rest(): n, f, m = B["asked"], B["files"], len(told); R(); R(); return (B["asked"], B["files"], len(told)) == (n, f, m)
    ok("an account without room is left alone for an hour", rest)
    def room(): [p.update(status="sent") for p in B["posts"].values() if any(f"About {i}." in p["text"] for i in ids[-2:])]; [P.save(i, {**P.plan(i), "at": P.now().isoformat()}) for i in ids[-2:]]; R(); R(); return all(set(states(i).values()) == {"planned"} for i in ids[:2]) and len({(c, t) for c, t in B["calls"]}) == 24 and len(B["posts"]) == 24, ({i: states(i) for i in ids[:2]}, len(B["posts"]))
    ok("as soon as something went out, the waiting ones follow by themselves, each once", room)

    def odd():
        clean(); P.set_times("cats", "18:00"); B["room"] = 0; video("e", 1); s = P.plan("e"); s["sites"]["tiktok"].update(state="planned", post="old"); s["at"] = (P.now()-datetime.timedelta(hours=9)).isoformat(); B["posts"]["old"] = {"id": "old", "text": "x", "due": s["at"], "ch": "tt", "status": "sent", "externalLink": None, "metrics": []}; P.save("e", s); R(); B["room"] = 9; P.notes(rest={}); R(); x = P.plan("e")["sites"]["youtube"]
        (meme.WORK/"e/final.mp4").write_bytes(b"new"); R(); return x["state"] == "planned" and P.when(x["at"]).strftime("%H:%M") == "18:00" and any("later than planned" in t for t in told) and [p["ch"] for p in B["posts"].values()] == ["tt"], (x, told, B["posts"])
    ok("one place waited longer than the other: it gets a normal time, and a change after the yes still takes it back", odd)

    # --- never twice, and never without the yes ---
    def after_all():
        out = []
        for mode in ("fault after all", "refused after all"):
            clean(); video("f", 2); B["mode"] = mode; R(); B["mode"] = "ok"; x = set(states("f").values()); at("f", tried=1)
            if mode == "refused after all": P.again("f")
            R(); R(); out.append((x, len(B["posts"]), len(B["calls"]), set(states("f").values())))
        return out == [({"sending"}, 2, 2, {"planned"}), ({"error"}, 2, 2, {"planned"})], out
    ok("Buffer tells a fault but has the post: also Try again finds it there and sends nothing twice", after_all)
    def again(): clean(); video("g", 2); B["mode"] = "bad"; R(); x = states("g"); B["mode"] = "ok"; P.again("g"); R(); return set(x.values()) == {"error"} and set(states("g").values()) == {"planned"} and len(B["posts"]) == 2, (x, P.plan("g"))
    ok("a real no of Buffer is still an error, and Try again sends it", again)
    def crash():
        clean(); video("h", 2); seen, real = [], P.gql
        def gql(q, *a, **k):
            if "createPost" in q: seen.append(json.loads((meme.WORK/"h/publish.json").read_text())["sites"]["youtube"]["state"]); raise KeyboardInterrupt
            return real(q, *a, **k)
        P.gql = gql
        try: R()
        except KeyboardInterrupt: pass
        finally: P.gql = real
        return seen == ["sending"] and P.plan("h")["sites"]["youtube"]["state"] == "sending", seen
    ok("'sending' is on the disk before the request goes out", crash)
    def sneaky():
        clean(); video("s", 2, b"a"*4000); f = meme.WORK/"s/final.mp4"; t = f.stat(); time.sleep(3.1); meme.fingerprint("s"); meme.fingerprint("s"); f.write_bytes(b"a"*3999+b"b"); os.utime(f, ns=(t.st_atime_ns, t.st_mtime_ns))
        n = json.loads((meme.WORK/"s/print.json").read_text()); s = f.stat(); n["files"][1][1:] = [s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_ino]; (meme.WORK/"s/print.json").write_text(json.dumps(n)); a = meme.approved("s"); R(); return a and not B["calls"] and not B["files"] and not P.plan("s") and any("changed after your yes" in x for x in told), (a, B["calls"], told)
    ok("one changed byte is seen before the upload, even when the remembered print does not show it", sneaky)
    def half(): clean(); video("k", 2); f = meme.READY/"k/k.mp4"; f.write_bytes(f.read_bytes()[:40]); R(); return not B["files"] and not B["calls"] and "not the video that you said yes to" in P.plan("k")["sites"]["youtube"]["why"], P.plan("k")
    ok("half a copy in the folder for the upload never goes up", half)
    def quick():
        clean()
        for k in range(20): video(f"q{k:02d}", None, os.urandom(1000)*30000)
        time.sleep(3.1); all(map(meme.approved, meme.ids())); t = time.time(); a = all(map(meme.approved, meme.ids())); t = time.time()-t; r = subprocess.run([sys.executable, "-c", "import time, meme; t = time.time(); a = all(map(meme.approved, meme.ids())); print(a, time.time()-t < .5)"], cwd=S, capture_output=True, text=True).stdout; x = meme.approved("q03"); (meme.WORK/"q03/final.mp4").write_bytes(b"x"); return a and t < .5 and r.split() == ["True", "True"] and x and not meme.approved("q03"), (a, t, r, x)
    ok("a second look at 20 approved films takes no time, also for the next program, and a change is seen at once", quick)

    # --- a Stop during the upload, and a broken note about it ---
    def stopped():
        out = []
        for n in (1, 2):                                     # while the file goes up, and between the first and the second place
            clean(); video("u", 2); gone_ = lambda: (meme.WORK/"u/approval.json").unlink(missing_ok=True); real = P.gql
            def gql(q, *a, **k): r = real(q, *a, **k); "createPost" in q and gone_(); return r
            if n == 1: B["meanwhile"] = gone_
            else: P.gql = gql
            try: R()
            finally: B.pop("meanwhile", None); P.gql = real
            out.append((len(B["calls"]), len(B["posts"]), P.plan("u")))
        return out == [(0, 0, {}), (1, 0, {})], out
    ok("the yes is taken back while the file goes up to Buffer: no post is made, and one that was just made goes away at once", stopped)
    import app; pages = []; app.send_soon = lambda: pages.append(1); app.tube_soon = lambda: None; app.company.open_ = lambda: True
    def torn():
        clean(); P.use("cats"); video("n", 2); R(); f = meme.WORK/"n/publish.json"; whole = f.read_text(); f.write_text(whole[:60]); v = app.one("n"); a = says(app.send_out, "cats", "n", {"when": "next"}); R(); b = says(app.no_more, "n"); R()
        return v.get("broken") == "publish.json" and v["state"] == "new" and v.get("video") and all("is broken" in x and "Put it right" in x for x in (a, b)) and "Stopped" not in b and len(B["posts"]) == 2 and f.read_text() == whole[:60] and not meme.approved("n"), (v, a, b, B["posts"])
    ok("the note about an upload is broken: no second upload, no 'Stopped', and the page says what to do", torn)
    def found(): s = app.mend("n"); a = states("n"); R(); return "take it back" in s and a == {"youtube": "planned", "tiktok": "planned"} and not B["posts"] and not P.plan("n"), (s, a, B["posts"], P.plan("n"))
    ok("Put it right looks in Buffer: the yes was taken back, so both posts are found and deleted", found)
    def kept(): clean(); video("n", 2); video("n2", 2); R(); was = P.plan("n"); f = meme.WORK/"n/publish.json"; f.write_text("{"); s = app.mend("n"); R(); p = P.plan("n"); return "not sent a second time" in s and len(B["posts"]) == 4 and {k: x["post"] for k, x in p["sites"].items()} == {k: x["post"] for k, x in was["sites"].items()} and P.when(p["at"]) == P.when(was["at"]) and app.one("n")["state"] == "upload", (s, p, was)
    ok("with a yes the found plan goes on as it was, and nothing is sent twice", kept)
    def nothing(): clean(); video("n", 2); f = meme.WORK/"n/publish.json"; f.write_text(f.read_text()[:60]); s = app.mend("n"); return "nothing of this video is there" in s and not f.exists() and app.one("n")["state"] == "upload" and "Approved" not in says(app.send_out, "cats", "n", {"when": "next"}) and P.plan("n") != {}, s
    ok("Buffer surely has nothing: the note goes aside and the video can go up", nothing)
    def odd_():
        clean(); video("n", 2); R(); f = meme.WORK/"n/publish.json"; f.write_text(f.read_text()[:60]); [p.update(text="Somebody changed this") for p in B["posts"].values()]; a = says(app.mend, "n"); B["mode"] = "refused"; b = says(app.mend, "n"); B["mode"] = "ok"; return "do not recognise" in a and "does not take your key" in b and f.exists() and len(B["posts"]) == 2, (a, b)
    ok("a post that nobody recognises, or a Buffer that does not answer, leaves the note as it is", odd_)

    # --- the owner uploads a planned video by hand ---
    hand = lambda i, site, how: app.do("posted", "cats", {"id": i, "site": site}) if how == "app" else subprocess.run([sys.executable, "meme.py", "posted", i, site, "--channel", "cats"], cwd=S, capture_output=True, text=True)
    def by_hand():
        out = []
        for how in ("app", "assistant"):
            for there in (False, True):
                clean(); video("h", 2)
                if there: R()
                hand("h", "tiktok", how); R(); R(); out.append(([p["ch"] for p in B["posts"].values()], states("h"), sorted(meme.posted("h")), sorted(c for c, _ in B["calls"])))
        return out == [(["yt"], {"youtube": "planned"}, ["tiktok"], ["yt"]), (["yt"], {"youtube": "planned"}, ["tiktok"], ["tt", "yt"])]*2, out
    ok("uploaded by hand and said so: the team does not send it there a second time, and takes back what Buffer had for that place", by_hand)
    def both(): clean(); video("h", 2); [hand("h", s, "app") for s in ("tiktok", "youtube")]; R(); return not B["calls"] and P.plan("h") == {} and set(meme.posted("h")) == {"tiktok", "youtube"} and app.one("h")["state"] == "posted", (B["calls"], P.plan("h"), app.one("h")["state"])
    ok("uploaded by hand to both places: the plan is empty and nothing goes up", both)
    def dead():
        clean(); video("h", 2); R(); B["mode"] = "refused"; a = hand("h", "tiktok", "assistant"); B["mode"] = "ok"; said = a.stdout+a.stderr
        return a.returncode != 0 and "still planned on TikTok" in said and "second time" in said and not meme.posted("h") and len(B["posts"]) == 2, said
    ok("Buffer does not answer: the mark is refused in plain words, never quietly a second upload", dead)
    def just_sent():
        clean(); video("h", 2); R(); [p.update(status="sent", externalLink="https://t/1") for p in B["posts"].values() if p["ch"] == "tt"]; hand("h", "tiktok", "app"); R(); return meme.posted("h").get("tiktok") and sum(c == "tt" for c, _ in B["calls"]) == 1 and len(B["posts"]) == 2, (B["posts"], meme.posted("h"))
    ok("Buffer has sent it just before: it is marked, and nothing is deleted", just_sent)
    def meanwhile(): clean(); video("h", 2); B["meanwhile"] = lambda: meme.mark_posted("h", "tiktok") if "tiktok" not in meme.posted("h") else None; R(); B.pop("meanwhile"); R(); return [c for c, _ in B["calls"]] == ["yt"] and "tiktok" not in states("h"), (B["calls"], states("h"))
    ok("marked while the file is going up to Buffer: no post for this place", meanwhile)
    def own_():
        clean(); video("h", 2); Y.save("h", {"state": "new", "at": (P.now()+datetime.timedelta(days=2)).isoformat()}); a = says(hand, "h", "film", "app"); Y.file("h").unlink(); return "Stop the upload first" in a and not meme.posted("h"), a
    ok("the app itself uploads the film to YouTube: the owner stops that first", own_)

    # --- files that are cut in the middle ---
    def cut():
        clean(); bad = []; video("x"); video("y"); meme.mark_posted("x", "tiktok"); w = meme.WORK/"x"; meme.keep(w/"pick.json", "{}"); P.save("x", {"at": P.now().isoformat(), "sites": {"tiktok": {"state": "out", "channel": "tt"}}})
        for f in (w/"approval.json", w/"posted.json", w/"publish.json", w/"youtube.json", w/"pick.json", w/"print.json", meme.QUEUE/"x.json", P.ACCOUNTS, P.KEYS/"uploads.json", P.PAUSE, S/"work/chat.json", S/"work/telegram.json", phone.FILE, S/"work/upload.json", S/"work/times.json"):
            was = f.read_bytes() if f.exists() else None; f.parent.mkdir(exist_ok=True)
            for part in (b"", (was or b'{"at": "2026-12-24", "x": 1}')[:len(was or b"x"*20)//2]):
                f.write_bytes(part)
                for look in (lambda: [(meme.posted(i), meme.approved(i), meme.places(i), P.plan(i), Y.plan(i)) for i in meme.ids()], P.next_time, R, helper.load, helper.messages, phone.state, lambda: P.ready("cats"), P.notes):
                    e = says(look); e and bad.append((f.name, e))
            f.write_bytes(was) if was is not None else f.unlink(missing_ok=True)
        return not bad, bad
    ok("a small file that was cut in the middle stops nothing and hides no other video", cut)
    def page():
        import app; bad = []; video("p1"); video("p2"); P.use("cats"); w = meme.WORK/"p1"; meme.mark_posted("p1", "youtube")
        for f in (w/"approval.json", w/"posted.json", w/"publish.json", meme.QUEUE/"p1.json"):
            was = f.read_bytes() if f.exists() else None; f.write_bytes((was or b'{"at": "2026-12-24"}')[:12]); c = app.channel("cats"); f.write_bytes(was) if was else f.unlink()
            if c.get("error") or {v["id"] for v in c["videos"]} != set(meme.ids()): bad.append((f.name, c.get("error")))
        return not bad, bad
    ok("the page shows the channel with all its videos, whatever small file is cut", page)
    ok("half a note of the yes is no yes, and the owner can say yes again", lambda: (video("x2"), (meme.WORK/"x2/approval.json").write_text('{"words": "app'), not meme.approved("x2") and "Not approved" in says(P.schedule, "x2", P.next_time()) and (yes("x2") or meme.approved("x2")))[-1])
    def where():
        video("z"); P.save("z", {"at": "2026-12-20T18:00:00+00:00", "sites": {"tiktok": {"state": "out", "channel": "tt"}}}); (meme.WORK/"z/posted.json").write_text('{"tiktok": "2026-12'); a = meme.posted("z"); (meme.WORK/"z/publish.json").unlink(); n = says(P.schedule, "z", P.next_time()), says(Y.free, "z@short"); return a == {"tiktok": "2026-12-20"} and all("It is online" in x for x in n) and not P.plan("z"), (a, n)
    ok("the note about where it is online is cut: the plan still knows it, and nothing goes up a second time", where)
    def power():
        f = T/"note.json"; meme.keep(f, "old"); real = os.fsync
        def off(*a): raise OSError("no power")
        os.fsync = off
        try: e = says(meme.keep, f, "new and longer")
        finally: os.fsync = real
        return "no power" in e and f.read_text() == "old" and [x.name for x in T.glob("*note*")] == ["note.json"]
    ok("a file that is just being written: the old one stays whole", power)
    def packed(): video("w"); shutil.rmtree(meme.READY/"w"); real = shutil.copy2; shutil.copy2 = lambda a, b: (_ for _ in ()).throw(OSError("no power")); e = says(meme.pack, "w"); shutil.copy2 = real; a = (meme.READY/"w").exists(); meme.pack("w"); return "no power" in e and not a and (meme.READY/"w/w.mp4").read_bytes() == (meme.WORK/"w/final.mp4").read_bytes() and not (meme.READY/".w").exists()
    ok("the folder for the upload gets its name only when it is complete", packed)
    ok("half a line in the numbers does not swallow the next one", lambda: ((S/"results.csv").write_text("date,meme,site,views,percent_watched\r\n2026-12-24,w,tik"), meme.log("w", "youtube", 5, 50.0), meme.results(), "youtube" in meme.posted("w"), (S/"results.csv").unlink())[3])

    # --- the own sign-in of YouTube ---
    clean(); [P.KEY.unlink(missing_ok=True), Y.save_app("123456789-abc.apps.googleusercontent.com", "GOCSPX-secret-1")]; N = "cats"
    def sign(days=0): Y.finish_sign_in(N, brain.read(Y.APP, {}), "c", "p", "http://127.0.0.1"); a = brain.read(Y.account(N), {}); Y.secret(Y.account(N), {**a, "signed": a["signed"]-days*86400, "until": 0})
    def ends(): sign(); a = Y.ends(N); sign(5); b = Y.ends(N); sign(6); c = Y.ends(N); end = datetime.datetime.now().astimezone()+datetime.timedelta(days=1); return a == b == "" and c == f"Sign in to YouTube again before {end:%A}." and Y.show(N)["ends"] == c, (a, b, c)
    ok("from the sixth day on it says before which day to sign in again", ends)
    ok("and on the last day it says the hour", lambda: (lambda x, end: (end.date() != datetime.date.today() or x.startswith("Sign in to YouTube again today, before "), x))((sign(7-.0007), Y.ends(N))[1], datetime.datetime.now()+datetime.timedelta(seconds=60)))
    def tells(): sign(6); told.clear(); Y.run(told.append); Y.run(told.append); return sum("Sign in to YouTube again before" in t for t in told) == 1, told
    ok("the owner gets it as a message once a day", tells)
    ok("a sign-in that Google did not end after seven days is left in peace", lambda: (sign(8), Y.ends(N) == "")[-1])
    def eight():
        video("film1"); video("film2"); far = (P.now()+datetime.timedelta(days=3)).isoformat(); told.clear(); sign(8); [Y.schedule(Y.short(i), far) for i in ("film1", "film2")]; G["mode"] = "ended"; Y.run(told.append); Y.run(told.append); p = [Y.plan(Y.short(i)) for i in ("film1", "film2")]; a = list(told), Y.ends(N)
        G["mode"] = "ok"; sign(); Y.run(told.append); q = [Y.plan(Y.short(i)) for i in ("film1", "film2")]; return all(x["state"] == "new" and "sign in again" in x["why"] for x in p) and len(a[0]) == 1 and "2 planned uploads wait" in a[0][0] and "sign in again" in a[1] and all(x["state"] == "up" and "why" not in x for x in q) and len(G["videos"]) == 2, (p, a, q)
    ok("the sign-in is over: two planned films wait without an error, one message, and both go up once after the new sign-in", eight)
    def others():
        out = []
        for k, mode in enumerate(("taken back", "wrong app")): video(f"o{k}"); Y.schedule(Y.short(f"o{k}"), (P.now()+datetime.timedelta(days=4)).isoformat()); G["mode"] = mode; sign_ = brain.read(Y.account(N), {}); Y.secret(Y.account(N), {**sign_, "until": 0 if mode == "wrong app" else time.time()+3000}); Y.run(told.append); out.append(Y.plan(Y.short(f"o{k}"))["state"]); G["mode"] = "ok"; Y.run(told.append); out.append(Y.plan(Y.short(f"o{k}"))["state"])
        return out == ["new", "up", "new", "up"], out
    ok("a sign-in that was taken back at Google, or a wrong client ID, is no error of the film either", others)
    def film_byte(): video("t", None, b"a"*4000); Y.schedule("t@short", (P.now()+datetime.timedelta(days=5)).isoformat()); f = meme.READY/"t/t.mp4"; f.write_bytes(b"a"*3999+b"b"); n = len(G["videos"]); Y.run(told.append); a = Y.plan("t@short"); f.write_bytes(b"a"*4000); (meme.WORK/"t/final.mp4").write_bytes(b"a"*3999+b"b"); Y.save("t@short", {**a, "state": "new"}); Y.run(told.append); return a["state"] == "error" and not Y.plan("t@short") and len(G["videos"]) == n, (a, Y.plan("t@short"))
    ok("a changed film or a changed copy does not go up on YouTube", film_byte)
    def tube_torn():
        clean(); G["videos"].clear(); G["mode"] = "ok"; sign(); video("y1"); video("y2"); k = "y1@short"; Y.schedule(k, (P.now()+datetime.timedelta(days=5)).isoformat()); Y.schedule("y2@short", (P.now()+datetime.timedelta(days=6)).isoformat()); Y.run(told.append); f = Y.file(k); was = f.read_text(); n = len(G["videos"]); f.write_text(was[:60])
        a = says(app.send_out, N, "y1", {"when": "next"}), says(app.no_more, "y1"); Y.run(told.append); b = Y.HALT(k).exists(), f.read_text() == was[:60], len(G["videos"]) == n; Y.HALT(k).unlink(missing_ok=True); yes("y1")
        G["mode"] = "late"; c = says(app.mend, "y1"); G["mode"] = "ok"; s = app.mend("y1"); Y.run(told.append); p = Y.plan(k); return n == 2 and all("is broken" in x for x in a) and all(b) and "press Put it right again tomorrow" in c and "YouTube" in s and p["video"] == json.loads(was)["video"] and p["state"] == "up" and P.when(p["at"]) == P.when(json.loads(was)["at"]) and len(G["videos"]) == 2, (n, a, b, c, s, p, was)
    ok("a broken note about YouTube: nothing goes up twice, a Stop is not forgotten, and Put it right finds the video there", tube_torn)
    def tube_stop(): k = "y1@short"; Y.file(k).write_text('{"sta'); says(app.no_more, "y1"); app.mend("y1"); Y.run(told.append); return not Y.plan(k) and not Y.HALT(k).exists() and next(v for v in G["videos"].values() if v["snippet"]["title"].startswith("The y1"))["status"]["privacyStatus"] == "private", (Y.plan(k), G["videos"])
    ok("a Stop that came while the note was broken is done as soon as the note is right", tube_stop)
    names = ("studio", "channel-studio", "meme", T.name.lower())
    ok("no request carries the name of the program", lambda: (bool(B["heads"] and G["heads"]) and all("User-Agent: Mozilla/5.0\n" in h.replace("\r", "") and not any(x in h.lower() for x in names) for h in B["heads"]+G["heads"]), [h for h in B["heads"]+G["heads"] if any(x in h.lower() for x in names)][:1]))

    # --- messages to the phone ---
    def tell():
        with contextlib.redirect_stdout(io.StringIO()) as o: sent("Hello")
        return o.getvalue()
    n_ = lambda: len((T/"hermes-asked").read_text().splitlines()) if (T/"hermes-asked").exists() else 0
    ok("without Hermes it is one sentence", lambda: (lambda m: (m["on"] is False and "not installed" in m["why"], m))(helper.messages()))
    program("hermes", f"open({str(T/'hermes-asked')!r}, 'a').write(' '.join(sys.argv[1:3])+'\\n'); M = open({str(T/'hermes-mode')!r}).read(); M == 'silent' and sys.exit(1); M == 'reason' and (print('Traceback', file=sys.stderr), print('chat not found', file=sys.stderr), sys.exit(3))"); (T/"hermes-mode").write_text("ok")
    ok("Telegram is not set up: nothing is sent, nothing stands in the log, the chat has it, and Settings says how", lambda: (lambda out, m: (out == "" and not n_() and m["on"] is False and "hermes gateway setup" in m["why"] and helper.load()["said"][-1]["text"] == "Hello", (out, n_(), m)))(tell()+tell(), helper.messages()))
    (T/".hermes").mkdir(exist_ok=True); (T/".hermes/.env").write_text("API_SERVER_KEY=x\nTELEGRAM_BOT_TOKEN=\n"); ok("an empty line for the token counts as not set up", lambda: helper.messages()["on"] is False and tell() == "" and not n_())
    def silent(): (T/".hermes/.env").write_text('export TELEGRAM_BOT_TOKEN="1:a"\n'); (T/"hermes-mode").write_text("silent"); a, b = tell(), tell(); return a.count("\n") == 1 and "code 1" in a and b == "" and n_() == 2, (a, b, n_())
    ok("a fault without words: one line with the code, not one for each message", silent)
    def reason(): (T/"hermes-mode").write_text("reason"); a = tell(); m = helper.messages(); (T/"hermes-mode").write_text("ok"); b = tell(); return "chat not found" in a and "Traceback" not in a and m["on"] and "chat not found" in m["why"] and b == "" and "come through" in helper.messages()["why"], (a, b, m)
    ok("a fault with words: Settings shows the last one until a message arrives", reason)

    # --- the phone ---
    phone.FILE.unlink(missing_ok=True); phone.write({"on": True, "port": 1, "phones": []})
    def link(): real = time.time; old = phone.code(); time.time = lambda: real()+540; new = phone.code(); a = phone.good(old); time.time = lambda: real()+601; b = phone.link(old, "iPhone"), phone.pair_page(old), phone.link(new, "iPhone"), phone.link(new, "iPhone"); time.time = real; return a and b[0] is None and b"This link is over" in b[1] and b"Open Settings on your Mac and scan the new one" in b[1] and b[2] and b[3] is None and b"This link is over. Open Settings on your Mac and scan the new one." in phone.stranger(), (a, b)
    ok("after ten minutes the old link says what to do, the new one links the phone, once, and a new link does not end the one that is just in use", link)
    program("launchctl", f"open({str(T/'ctl')!r}, 'a').write(' '.join(sys.argv[1:])+'\\n')"); two = T/"two/memes"; two.mkdir(parents=True); (two/"phone.py").write_text("")
    def copy():
        phone.PLIST.parent.mkdir(parents=True, exist_ok=True); phone.PLIST.write_bytes(plistlib.dumps({"WorkingDirectory": str(two)})); was = phone.PLIST.read_bytes(); a = says(phone.agent, True); b = says(phone.agent, False); return "another copy of Channel Studio" in a and b == "" and phone.PLIST.read_bytes() == was and {l.split()[0] for l in (T/"ctl").read_text().splitlines()} == {"print"}, (a, b, (T/"ctl").read_text())
    ok("a second copy of the program leaves the start file of the first alone, and says why", copy)
    def own():
        (two/"phone.py").unlink(); a = says(phone.agent, True); d = plistlib.loads(phone.PLIST.read_bytes())["WorkingDirectory"]; phone.PLIST.write_bytes(phone.PLIST.read_bytes()[:50]); b = says(phone.agent, True); c = plistlib.loads(phone.PLIST.read_bytes())["WorkingDirectory"]; phone.agent(False); return a == b == "" and d == c == str(phone.meme.HERE) and not phone.PLIST.exists(), (a, b, d)
    ok("when the other copy is gone, or the file is half, the own one is written; off takes it away", own)

    # --- the check of the assistant ---
    def check(code, **env):
        program("hermes", f"if '-z' in sys.argv:\n    {code}"); r = subprocess.run(["bash", str(T/"assistant/check.sh")], env={**os.environ, **env}, capture_output=True, text=True, timeout=100); return next((l for l in r.stdout.splitlines() if "Its brain answers" in l), r.stdout+r.stderr)
    ok("the check says why the brain does not answer, with the code and without a key", lambda: (lambda l: (l.startswith("FIX") and "out of memory: [hidden] (code 7)" in l and "brain.sh" in l, l))(check("print('Traceback', file=sys.stderr); print('out of memory: sk-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', file=sys.stderr); sys.exit(7)")))
    ok("or that it was too slow", lambda: (lambda l: ("needed more than 4 minutes" in l, l))(check("time.sleep(9)", CHECK_WAIT="1")))
    ok("or what it said instead", lambda: (lambda l: ("it answered: Hello there" in l, l))(check("print('Hello there.')")))
    ok("and a good answer is good", lambda: (lambda l: (l == "OK    Its brain answers", l))(check("print('READY')")))
finally: shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(res)}/{len(res)} passed"); os._exit(not all(res))
