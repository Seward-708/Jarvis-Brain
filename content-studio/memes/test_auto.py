#!/usr/bin/env python3
"""Tests the nightly automation in a temporary copy with stand-ins for LTX, Claude and the Mac's scheduler."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="autotest_")); S = T/"memes"; B = T/"bin"; HOME = T/"home"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__"))
B.mkdir(); HOME.mkdir(); (T/"model").mkdir()
def tool(name, body):
    f = B/name; f.write_text(f"#!{sys.executable}\nimport sys,subprocess,os,json,re\nT=r'{T}'\n{body}"); f.chmod(0o755); return f
tool("ltx", '''a=sys.argv; g=lambda k:a[a.index(k)+1]
if os.path.exists(T+"/broken"): sys.exit(1)
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=s=704x1280:r=24:d=3","-f","lavfi","-i","sine=d=3","-shortest","-pix_fmt","yuv420p","-preset","ultrafast",g("-o")],check=True)''')
tool("claude", '''open(T+"/claude.json","a").write(json.dumps(sys.argv)+"\\n")
if os.path.exists(T+"/claude_fails"): sys.exit("usage limit reached")
if "Ideas writer" in sys.argv[2]:
    assert sys.argv[-1]=="", "ideas must get no tools"
    print('Here:\\n'+json.dumps([{"caption":f"Idea number {k}","action":"The cat sits."} for k in range(1,6)])); sys.exit()
if "picked meme idea" in sys.argv[2]:
    if "number 3" in sys.argv[2]: print("sorry, no"); sys.exit()
    print(json.dumps({"caption":"changed","seconds":5,"title":"t","prompt":"The cat sits.","sound":"room tone","description":"d","extra":1})); sys.exit()
for n,i in enumerate(re.search(r"review these memes: (.*)\\.",sys.argv[2])[1].split(", ")):
    c=["pick",i,"11"] if n==0 else ["drop",i,"paw <b>melts</b>"]
    subprocess.run([sys.executable,"meme.py",*c],check=True,stdout=subprocess.DEVNULL)
print("reviewed")''')
tool("launchctl", '''import plistlib
if sys.argv[1]=="kickstart" and not os.path.exists(T+"/no_start"):
    p=plistlib.load(open(os.environ["HOME"]+"/Library/LaunchAgents/local.meme-studio.nightly.plist","rb"))
    subprocess.run(p["ProgramArguments"][2:],env={"PATH":p["EnvironmentVariables"]["PATH"],"HOME":os.environ["HOME"]},cwd=p["WorkingDirectory"])''')
L = S/"config.local.json"; L.write_text(json.dumps({"ltx": str(B/"ltx"), "model": str(T/"model"), "takes": 1}))
env = {**os.environ, "PATH": f"{B}:{os.environ['PATH']}", "HOME": str(HOME)}
def go(*a, f="auto.py"):
    r = subprocess.run([sys.executable, f, *a], cwd=S, env=env, capture_output=True, text=True); return r.returncode, r.stdout+r.stderr
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {info[-700:]}"))
n = lambda p: len(list(S.glob(p)))
plist = HOME/"Library/LaunchAgents/local.meme-studio.nightly.plist"
c, o = go("status"); ok("starts OFF", "OFF" in o, o)
c, o = go("run"); ok("makes 2 memes, picks one, drops one", c == 0 and n("work/*/take_*.mp4") == 2 and n("work/*/final.mp4") == 1 and n("work/*/dropped.txt") == 1, o)
h = (S/"work/morning.html").read_text(); ok("morning page shows the video and the reason, safely", "<video" in h and "&lt;b&gt;melts" in h and "approve bank-account" in h, h)
a = json.loads((T/"claude.json").read_text().splitlines()[0]); allow = a[a.index("--allowedTools")+1:a.index("--disallowedTools")]
ok("reviewer may not approve, pack or edit files", not [x for x in allow if any(w in x for w in ("approve", "pack", "Write", "Edit"))] and "--dangerously-skip-permissions" not in a, str(allow))
ok("nothing approved or packed", n("work/*/approval.json") == 0 and not (S/"ready-to-post").exists())
go("run"); go("run"); w = n("work/*/final.mp4"); t = n("work/*/take_*.mp4"); c, o = go("run")
ok("stops at 3 waiting memes", w == 3 and "already wait" in o and n("work/*/take_*.mp4") == t, f"{w} {o}")
shutil.rmtree(S/"work"); q = S/"queue"; keep = {f: f.read_text() for f in q.glob("*.json")}
[f.unlink() for f in keep if f.stem != "last-day"]; go("run")
I = S/"work/ideas.json"; ok("low on ideas: Claude proposes 5", I.exists() and len(json.loads(I.read_text())) == 5)
(S/"work/picked.json").write_text(json.dumps([json.loads(I.read_text())[1], json.loads(I.read_text())[2]])); I.unlink(); c, o = go("run"); nf = q/"idea-number-2.json"
ok("a picked idea becomes a meme and gets rendered, caption unchanged", nf.exists() and json.loads(nf.read_text())["caption"] == "Idea number 2" and "extra" not in nf.read_text() and n("work/idea-number-2/take_*.mp4") == 1, o)
ok("a failed idea leaves no file and stays picked", not (q/"idea-number-3.json").exists() and "number 3" in (S/"work/picked.json").read_text(), o)
nf.unlink(missing_ok=True); [f.write_text(t) for f, t in keep.items()]
shutil.rmtree(S/"work"); (T/"claude_fails").touch(); c, o = go("run")
ok("reviewer failure is reported and keeps the takes", c == 0 and "usage limit" in (S/"work/morning.html").read_text() and n("work/*/take_*.mp4") == 2, o)
(T/"claude_fails").unlink(); go("run"); ok("next night reviews those takes first", n("work/*/final.mp4") >= 1)
shutil.rmtree(S/"work"); (T/"broken").touch(); c, o = go("run"); ok("render failure is reported", "no take" in o or "FAILED" in o or "stopped" in o, o); (T/"broken").unlink()
c, o = go("on"); ok("on: checks through the scheduler, then stays on", c == 0 and "ON at 01:30" in o and plist.exists(), o)
ok("on: did not start rendering", n("work/*/take_*.mp4") == 0)
c, o = go("off"); ok("off removes it", "OFF" in o and not plist.exists(), o)
L.write_text(json.dumps({"ltx": "/nope", "model": str(T/"model")})); c, o = go("on"); ok("on: refuses when LTX is missing, stays off", c and "/nope" in o and not plist.exists(), o)
shutil.rmtree(T); print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
