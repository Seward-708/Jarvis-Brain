#!/usr/bin/env python3
"""The entrance for the phone: who gets in, and who does not. Runs on a copy, without a Mac."""
import http.client, json, os, re, shutil, sys, tempfile, threading, time
from pathlib import Path
SRC, T = Path(__file__).resolve().parent, Path(tempfile.mkdtemp(prefix="phone-test-"))
for d in ("memes",): shutil.copytree(SRC, T/d, ignore=shutil.ignore_patterns("work", ".ownvoice", "__pycache__", ".*venv*", "*.mp4", "config.local.json", "hubble-whole*"))
sys.path.insert(0, str(T/"memes")); os.chdir(T/"memes"); (T/"memes/work").mkdir()
import app, http.server, phone
done = []


def ok(name, good, info=""):
    done.append(bool(good)); print(("ok   " if good else "FAIL ")+name, "" if good else info)


phone.agent = lambda on: calls.append(on); phone.awake = lambda: None; calls = []
import socket
with socket.socket() as s: s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]
phone.write({"on": False, "port": PORT, "phones": []})
mac = http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler); threading.Thread(target=mac.serve_forever, daemon=True).start()


def ask(path, body=None, cookie="", to=PORT, method=None, **h):
    c = http.client.HTTPConnection("127.0.0.1", to, timeout=20); h = {k.replace("_", "-"): v for k, v in h.items()}
    if cookie: h["Cookie"] = "studio="+cookie
    c.request(method or ("GET" if body is None else "POST"), path, body, h); r = c.getresponse(); b = r.read(); c.close(); return r.status, b, r


def press(q, **k): s, b, _ = ask("/do", json.dumps(q), **k); return s, json.loads(b) if b[:1] == b"{" else b
def on_mac(q): return press(q, to=mac.server_port, X_Key=app.KEY)
CATS = app.meme.CATS

try:
    ask("/growth"); ok("closed until the owner opens it", False)
except OSError: ok("closed until the owner opens it", True)
s, j = on_mac({"do": "phone", "on": True}); C = re.search(r"/pair/([\w-]+)$", j["code"]["url"])[1]
ok("the Mac opens it and shows a code", s == 200 and j["code"]["qr"] and calls == [True] and phone.saved()["on"])
ok("no stranger sees anything", all(ask(p)[0] == 403 for p in ("/", "/growth", "/growth-data", "/data", "/machine", "/kit/space-profile", "/growth.js", "/app.js", "/video/space/hubble", "/poster/space/hubble", "/hello", "/app.webmanifest")))
ok("no stranger can press a button", press({"do": "growth_tick"}, X_Key="")[0] == 403 and press({"do": "phone_code"}, X_Key="x"*32)[0] == 403)
ok("a wrong name in the address is refused", ask("/pair/"+C, Host="evil.example.com")[0] == 403 and ask("/pair/"+C, Host="mac.local.evil.com")[0] == 403 and ask("/pair/"+C, Host="8.8.8.8")[0] == 403)
ok("only the own network comes in", all(map(phone.near, ("192.168.1.5", "10.0.0.9", "172.16.3.3", "100.101.1.1"))) and not any(map(phone.near, ("8.8.8.8", "100.128.0.1", "203.0.114.5", "x"))))
s, b, _ = ask("/pair/"+C); ok("looking at the code does not use it up", s == 200 and b"Link this phone</button>" in b and phone.good(C))
s, b, r = ask("/pair/"+C, "", User_Agent="Mozilla (iPhone; x)"); K = r.getheader("Set-Cookie"); t = re.match(r"studio=([\w-]+)", K or "x")
ok("the phone gets its own secret", s == 303 and r.getheader("Location") == "/hello" and "HttpOnly" in K and "SameSite=Strict" in K, (s, K)); t = t[1]
ok("the code works once", b"used up" in ask("/pair/"+C, "")[1] and len(phone.saved()["phones"]) == 1)
ok("the Mac keeps only a fingerprint", t not in phone.FILE.read_text() and phone.FILE.stat().st_mode & 0o77 == 0)
s, b, _ = ask("/growth", cookie=t); ok("the linked phone sees the dashboard as an app", s == 200 and b"data-phone" in b and b"app.webmanifest" in b)
s, b, _ = ask("/growth-data", cookie=t, X_Key=""); d = json.loads(b); ok("it sees the same data as the Mac, but not the other phones", s == 200 and d["phone"] is None and len(d["channels"]) == len(json.loads(ask("/growth-data", to=mac.server_port, X_Key=app.KEY)[1])["channels"]) and "chat" in d)
ok("another website can not use the phone's cookie", ask("/growth-data", cookie=t)[0] == 403 and press({"do": "pause", "channel": CATS, "on": True}, cookie=t)[0] == 403)
s, j = press({"do": "pause", "channel": CATS, "on": True}, cookie=t, X_Key=""); ok("a button on the phone works on the Mac", s == 200 and j["ok"] and (app.meme.HERE/"work/paused").exists(), j)
ok("some buttons stay on the Mac", all(press({"do": w, "channel": CATS, "id": "x", "key": "x"}, cookie=t, X_Key="") == (400, {"ok": False, "why": "Do this on your Mac."}) for w in phone.MAC_ONLY))
s, b, _ = ask("/app.webmanifest", cookie=t); m = json.loads(b); s2, _, r = ask(m["start_url"]); ok("the icon on the home screen gets in by itself", s2 == 303 and r.getheader("Location") == "/growth" and t in r.getheader("Set-Cookie") and ask("/enter/"+"a"*43)[0] == 403)
f = T/"big.bin"; f.write_bytes(os.urandom(3_500_000)); app.media = lambda *a: f
s, b, r = ask("/video/space/hubble", cookie=t, Range="bytes=100-"); ok("a long film comes in pieces, complete", s == 206 and b == f.read_bytes()[100:] and r.getheader("Content-Length") == str(len(b)) and r.getheader("Content-Range") == "bytes 100-3499999/3500000")
s, b, r = ask("/video/space/hubble", cookie=t, Range="bytes=0-1"); ok("the first two bytes, as an iPhone asks", s == 206 and b == f.read_bytes()[:2])
ok("a key or a file for the Mac can not be sent from the phone", all("on your Mac" in press({"do": w, "kit": "space", "art": "profile", "key": "x"}, cookie=t, X_Key="")[1]["why"] for w in ("growth_save", "buffer_connect")))
ok("the Mac itself still needs its own key", ask("/growth-data", to=mac.server_port, cookie=t, X_Key="")[0] == 403)
on_mac({"do": "phone_code"}); old = phone.code(); phone.CODES[old] = time.time()-1; ok("an old code is refused", b"used up" in ask("/pair/"+old, "")[1])
x = phone.saved()["phones"][0]["id"]; on_mac({"do": "phone_unlink", "id": x}); ok("a removed phone is out at once", ask("/growth-data", cookie=t, X_Key="")[0] == 403 and ask("/enter/"+t)[0] == 403)
stays = http.client.HTTPConnection("127.0.0.1", PORT, timeout=20); stays.request("GET", "/icon.png"); stays.getresponse().read()
s, j = on_mac({"do": "phone", "on": False})
stays.request("GET", "/icon.png"); ok("a connection that was still open ends too", stays.getresponse().status == 403)
try: ask("/growth"); ok("off is off", False)
except OSError: ok("off is off", s == 200 and calls == [True, False] and not phone.saved()["on"])
q = phone.qr("http://mac.local:8790/pair/abc"); ok("the code picture is the known one", __import__("hashlib").sha256("".join(q).encode()).hexdigest()[:16] == "65e55aaefe1f2ef9", __import__("hashlib").sha256("".join(q).encode()).hexdigest()[:16])
print(f"{sum(done)} of {len(done)} passed"); shutil.rmtree(T); os._exit(not all(done))
