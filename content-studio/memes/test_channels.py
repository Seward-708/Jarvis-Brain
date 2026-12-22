#!/usr/bin/env python3
"""Tests several channels side by side in a temporary copy, with stand-ins for LTX and Claude."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="chantest_")); S = T/"studio/memes"; CH = T/"studio/channels"; B = T/"bin"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "results.csv", "__pycache__"))
B.mkdir(); (T/"model").mkdir()
def tool(name, body):
    f = B/name; f.write_text(f"#!{sys.executable}\nimport sys,subprocess,os,json,re\nT=r'{T}'\n{body}"); f.chmod(0o755)
tool("ltx", '''a=sys.argv; g=lambda k:a[a.index(k)+1]
open(T+"/ltx.log","a").write(g("--prompt")[:40]+"|"+g("--negative-prompt")[:400].replace("\\n"," ")+"\\n")
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=s=704x1280:r=24:d=3","-f","lavfi","-i","sine=d=3","-shortest","-pix_fmt","yuv420p","-preset","ultrafast",g("-o")],check=True)''')
tool("claude", '''p=sys.argv[2]; open(T+"/claude.log","a").write(json.dumps(sys.argv)+"\\n")
if "Ideas writer" in p: print(json.dumps([{"caption":f"{'Robot' if 'robot' in p else 'Other'} idea {k}","action":"It moves."} for k in range(1,6)])); sys.exit()
if "picked idea" in p: print(json.dumps({"caption":"x","seconds":4,"title":"t","prompt":"A small robot waters a plant.","sound":"hum","description":"d"})); sys.exit()
for i in re.search(r"review these memes: (.*)\\.",p)[1].split(", "): subprocess.run([sys.executable,"meme.py","pick",i,"11"],check=True,stdout=subprocess.DEVNULL)
print("reviewed")''')
(S/"config.local.json").write_text(json.dumps({"ltx": str(B/"ltx"), "model": str(T/"model"), "takes": 1, "memes_per_night": 1}))
env = {**os.environ, "PATH": f"{B}:{os.environ['PATH']}", "HOME": str(T)}; env.pop("MEME_CHANNEL", None)
def go(f, *a):
    r = subprocess.run([sys.executable, f, *a], cwd=S, env=env, capture_output=True, text=True); return r.returncode, r.stdout+r.stderr
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[-700:]}"))
N = lambda n, **k: go("channels.py", "new", n, *sum((["--"+a, b] for a, b in {**dict(title="Garden robot", about="A small robot looks after a garden.", look="A small rusty robot in a green garden.", idea="The robot is kind to one plant or animal."), **k}.items()), []))
c, o = N("robot"); ok("makes a new channel", c == 0 and (CH/"robot/channel.json").exists(), o)
c, o = N("robot"); ok("refuses the same name twice", c and "already" in o, o)
ok("refuses tricky names", all(N(x)[0] for x in ("../x", "A B", "cats", "")))
c, o = N("bad", look="a TikTok video"); ok("refuses a look that draws fake usernames", c and not (CH/"bad").exists(), o)
c, o = go("meme.py", "status", "--channel", "nope"); ok("unknown channel is refused", c and "no channel" in o, o)
c, o = go("auto.py", "run"); ok("one night works on both channels", c == 0 and len(list(S.glob("work/*/final.mp4"))) == 1 and (CH/"robot/work/ideas.json").exists(), o)
ok("ideas come from that channel's own plan", "Robot" in (CH/"robot/work/ideas.json").read_text() and not (S/"work/ideas.json").exists())
I = CH/"robot/work/ideas.json"; (CH/"robot/work/picked.json").write_text(json.dumps(json.loads(I.read_text())[:1])); I.unlink()
c, o = go("auto.py", "run"); ok("picked idea is made in the right channel", (CH/"robot/work/robot-idea-1/final.mp4").exists() and not (S/"queue/robot-idea-1.json").exists(), o)
L = [x for x in (T/"ltx.log").read_text().splitlines() if "robot" in x]; ok("the robot channel does not use the cat's rules", L and "second cat" not in L[0] and "username" in L[0], L)
A = [json.loads(x) for x in (T/"claude.log").read_text().splitlines()]; w = [x[2] for x in A if "picked idea" in x[2]]
ok("a new channel borrows only the format of the example", "Copy only the FORMAT" in w[0] and "rusty robot" in w[0])
r = [x for x in A if "review these memes: robot" in x[2]]; ok("reviewer may look into that channel, not approve", r and str(CH/"robot") in r[0] and str(CH/"robot/work") in r[0][2] and not [t for t in r[0][r[0].index("--allowedTools"):r[0].index("--disallowedTools")] if "approve" in t])
c, o = go("meme.py", "approve", "robot-idea-1", "--words", "approve robot-idea-1"); ok("approving in the wrong channel fails", c, o)
c, o = go("meme.py", "approve", "robot-idea-1", "--words", "approve robot-idea-1", "--channel", "robot"); c2, o2 = go("meme.py", "pack", "robot-idea-1", "--channel", "robot")
ok("approve and pack stay inside the channel", c == c2 == 0 and (CH/"robot/ready-to-post/robot-idea-1").exists() and not (S/"ready-to-post").exists(), o+o2)
go("meme.py", "log", "robot-idea-1", "youtube", "500", "70", "--channel", "robot"); ok("numbers are kept apart", "500" in go("meme.py", "results", "--channel", "robot")[1] and "No numbers yet" in go("meme.py", "results")[1])
go("channels.py", "pause", "cats"); n = len(list(S.glob("work/*/take_*"))); c, o = go("auto.py", "run"); ok("a paused channel is skipped, nothing deleted", len(list(S.glob("work/*/take_*"))) == n and "== cats" not in o and "paused" in go("channels.py", "list")[1], o)
go("channels.py", "resume", "cats"); (CH/"robot/channel.json").write_text(json.dumps({"name": "Broken"})); (CH/"robot/work/ideas.json").unlink(missing_ok=True); c, o = go("auto.py", "run")
ok("a broken channel does not stop the others", c == 0 and len(list(S.glob("work/*/take_*"))) > n and ("STOPPED" in o or "Could not" in o), o)
ok("one page lists every channel", "Office cat" in (S/"work/all-channels.html").read_text())
shutil.rmtree(T); print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
