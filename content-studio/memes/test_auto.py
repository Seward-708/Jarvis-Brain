#!/usr/bin/env python3
"""Tests the nightly automation in a temporary copy with stand-ins for LTX, Claude and the Mac's scheduler."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="autotest_")); S = T/"memes"; B = T/"bin"; HOME = T/"home"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
for f in (S/"queue").glob("*.json"):              # only in this copy: the owner's own videos must not change the test
    if f.stem not in {"bank-account", "boss-walks-by", "friday-459", "job-interview", "last-day", "meeting", "quick-question"}: f.unlink()
shutil.copy(S/"fixtures/job-interview.json", S/"queue/job-interview.json")      # a fixed story; the owner may change the real one
B.mkdir(); HOME.mkdir(); (T/"model").mkdir()
def tool(name, body):
    f = B/name; f.write_text(f"#!{sys.executable}\nimport sys,subprocess,os,json,re\nT=r'{T}'\n{body}"); f.chmod(0o755); return f
tool("ltx", '''a=sys.argv; g=lambda k:a[a.index(k)+1]
if os.path.exists(T+"/broken"): sys.exit(1)
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=s=704x1280:r=24:d=3","-f","lavfi","-i","sine=d=3","-shortest","-pix_fmt","yuv420p","-preset","ultrafast",g("-o")],check=True)''')
tool("claude", '''open(T+"/claude.json","a").write(json.dumps(sys.argv)+"\\n"); open(T+"/level","a").write(os.environ.get("CLAUDE_CODE_EFFORT_LEVEL","")+" "+os.environ.get("CLAUDE_CODE_DISABLE_WORKFLOWS","")+"\\n")
p=sys.argv[2]
if os.path.exists(T+"/claude_fails"): sys.exit("usage limit reached")
if "It shows 12 moments" in p:
    bad=os.path.exists(T+"/never_good"); print(json.dumps({"proof_visible":not bad,"ok":not bad,"why":"paw <b>melts</b>" if bad else "all there"})); sys.exit()
if "Use web search" in p: print(json.dumps({"moments":[{"moment":"m"}]})); sys.exit()
S={**json.load(open(T+"/story.json")),"truth":"it is true","share":"to a friend"}
if "You are the JUDGE" in p: print(json.dumps([{"n":k,"marks":{x:8 for x in ("story","turn","true","talk","clear","share","makeable","fresh")},"problem":"p","fix":"f"} for k in range(8)])); sys.exit()
names=["Doctor cat","Judge meow","Taxi driver","Hotel desk","Bank robber","Yoga class","Pilot speaking","Night guard"]
print("Here:\\n"+json.dumps([{**S,"caption":x} for x in (names[:3] if "ROUGH" in p or "OWNER'S THOUGHT" in p else names)]))''')
tool("launchctl", '''import plistlib
if sys.argv[1]=="kickstart" and not os.path.exists(T+"/no_start"):
    p=plistlib.load(open(os.environ["HOME"]+"/Library/LaunchAgents/local.meme-studio.nightly.plist","rb"))
    subprocess.run(p["ProgramArguments"][2:],env={"PATH":p["EnvironmentVariables"]["PATH"],"HOME":os.environ["HOME"]},cwd=p["WorkingDirectory"])''')
(T/"story.json").write_text((S/"queue/job-interview.json").read_text())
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
W = S/"work/job-interview"
c, o = go("run"); ok("makes the chosen story, all four scenes", c == 0 and n("work/job-interview/s*/take_*.mp4") == 4 and (W/"final.mp4").exists(), o)
ok("old one-shot clips are left alone", n("work/*/take_*.mp4") == 0)
h = (S/"work/morning.html").read_text(); ok("morning page shows the video", "<video" in h and "approve job-interview" in h, h)
calls = [json.loads(x) for x in (T/"claude.json").read_text().splitlines()]
look = [a for a in calls if "It shows 12" in a[2]]; think = [a for a in calls if "8 COMPLETE" in a[2]]
ok("the checker can only read, the writer has no tools", look and all(a[-1] == "Read" for a in look) and think and all(a[-1] == "" for a in think) and not any("--dangerously-skip-permissions" in a for a in calls))
ok("the team thinks at high, never with a crowd of helpers, whatever the owner has set for their own chats", set((T/"level").read_text().splitlines()) == {"high 1"}, (T/"level").read_text()[:200])
ok("nothing approved or packed", n("work/*/approval.json") == 0 and not (S/"ready-to-post").exists())
I = S/"work/ideas.json"; x = json.loads(I.read_text()); ok("no stories left: five full ones are proposed", len(x) == 5 and all(len(i["scenes"]) == 4 and i["judge"]["average"] == 8 for i in x))
k = len(think); go("run"); ok("does not write more while the owner has not answered", sum("8 COMPLETE" in l for l in (T/"claude.json").read_text().splitlines()) == k)
(S/"work/picked.json").write_text(json.dumps([x[0], {"caption": "Rough one", "action": "The cat sits on the form."}])); I.write_text(json.dumps(x[1:])); c, o = go("run")
ok("a chosen story is made, a rough thought becomes a story to read", (S/"work/doctor-cat/final.mp4").exists() and len(json.loads(I.read_text())) == 5 and not (S/"work/picked.json").exists(), o)
(S/"work/picked.json").write_text(json.dumps([x[1], x[2]])); go("run"); t = n("work/*/s*/take_*.mp4"); c, o = go("run")
ok("stops at 3 waiting videos", len(list(S.glob("work/*/final.mp4"))) == 3 and "already wait" in o and n("work/*/s*/take_*.mp4") == t, o)
shutil.rmtree(S/"work"); [f.unlink() for f in (S/"queue").glob("*.json") if f.stem in ("doctor-cat", "judge-meow", "taxi-driver")]
(T/"never_good").touch(); c, o = go("run"); t = n("work/*/s*/take_*.mp4"); c2, o2 = go("run"); (T/"never_good").unlink()
ok("a scene that never works waits for the owner and is not tried every night", "none is good" in o and t == 1 and n("work/*/s*/take_*.mp4") == t and not (W/"final.mp4").exists(), o+o2)
shutil.rmtree(S/"work"); (T/"claude_fails").touch(); c, o = go("run"); (T/"claude_fails").unlink()
ok("no checker: says so, keeps the clip, does not call it good", c == 0 and "usage limit" in (S/"work/morning.html").read_text() and n("work/*/s*/take_*.mp4") == 1 and not (W/"scenes.json").exists(), o)
shutil.rmtree(S/"work"); (T/"broken").touch(); c, o = go("run"); ok("a failure of the video maker is reported", "FAILED" in o, o); (T/"broken").unlink()
c, o = go("on"); ok("on: checks through the scheduler, then stays on", c == 0 and "ON at 01:30" in o and plist.exists(), o)
ok("on: did not start rendering", n("work/*/s*/take_*.mp4") == 0)
c, o = go("off"); ok("off removes it", "OFF" in o and not plist.exists(), o)
L.write_text(json.dumps({"ltx": "/nope", "model": str(T/"model")})); c, o = go("on"); ok("on: refuses when LTX is missing, stays off", c and "/nope" in o and not plist.exists(), o)
shutil.rmtree(T); print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
