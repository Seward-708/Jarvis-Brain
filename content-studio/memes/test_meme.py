#!/usr/bin/env python3
"""Tests the meme studio in a temporary copy with a stand-in for LTX. Uses no GPU and touches no real files."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="memetest_")); S = T/"memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
FAKE = T/"ltx"
FAKE.write_text(f'''#!{sys.executable}
import sys,subprocess,os,json
a=sys.argv; g=lambda k:a[a.index(k)+1]
open(r"{T}/calls.jsonl","a").write(json.dumps(a[1:])+"\\n")
if os.path.exists(r"{T}/broken"): open(g("-o"),"w").write("half a file"); sys.exit(1)
n=int(g("-f")); assert (n-1)%8==0; d=n/24
src="color=c=black:" if os.path.exists(r"{T}/black") else "testsrc2="
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"{{src}}s=704x1280:r=24:d={{d}}","-f","lavfi","-i",f"sine=f=300:d={{d}}","-shortest","-pix_fmt","yuv420p","-preset","ultrafast",g("-o")],check=True)
''')
FAKE.chmod(0o755); (T/"model").mkdir()
(S/"config.local.json").write_text(json.dumps({"ltx": str(FAKE), "model": str(T/"model")}))
for q in (S/"queue").glob("*.json"):
    if q.stem not in ("last-day", "meeting"): q.unlink()
def go(*a):
    r = subprocess.run([sys.executable, str(S/"meme.py"), *a], capture_output=True, text=True)
    return r.returncode, r.stdout+r.stderr
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {info[-500:]}"))
def calls(): return [json.loads(l) for l in (T/"calls.jsonl").read_text().splitlines()]
c, o = go("doctor"); ok("doctor passes when everything is there", c == 0, o)
(T/"broken").touch(); c, o = go("night", "--takes", "3")
ok("stops after 3 failures and keeps no broken take", c and "3 failures" in o and not list(S.glob("work/*/*.mp4")), o); (T/"broken").unlink()
(T/"calls.jsonl").unlink()
c, o = go("night", "--takes", "2"); ok("renders every take", c == 0 and len(list(S.glob("work/*/take_*.mp4"))) == 4, o)
k = calls(); ok("take 1 of each meme comes before take 2", [x[x.index("--seed")+1] for x in k] == ["11", "11", "12", "12"], str(k)[:300])
ok("turbo sends the no-text list", all("--nag" in x and "watermark" in x[x.index("--negative-prompt")+1] for x in k))
ok("makes still-frame sheets", (S/"work/last-day/sheet.jpg").exists())
c, o = go("night", "--takes", "2"); ok("running again does not redo finished takes", c == 0 and len(calls()) == 4, o)
c, o = go("report", "last-day"); ok("no report before a take is picked", c, o)
c, o = go("pick", "last-day", "99"); ok("refuses a take that does not exist", c, o)
c, o = go("pick", "last-day", "11", "0.5", "4.5"); ok("builds a checked 1080x1920 video", c == 0 and "Checks: passed" in o, o)
c, o = go("pack", "last-day"); ok("cannot pack without approval", c and not (S/"ready-to-post").exists(), o)
for w in ("looks good", "approve meeting", "do not approve last-day", "approve last-day-2"):
    c, o = go("approve", "last-day", "--words", w); ok(f'"{w}" is not an approval', c, o)
c, o = go("approve", "last-day", "--words", "Approve last-day"); ok("the right words approve it", c == 0, o)
c, o = go("pack", "last-day"); t = S/"ready-to-post/last-day/text-to-paste.txt"
ok("packs the video and text with the AI label reminder", c == 0 and "AI-generated" in t.read_text(), o)
c, o = go("status"); ok("status shows it as packed", "packed" in o and "not packed" not in o, o)
c, o = go("results"); ok("no numbers are made up", "No numbers yet" in o, o)
go("log", "last-day", "youtube", "100", "60"); go("log", "last-day", "youtube", "900", "82"); go("log", "meeting", "tiktok", "50", "95"); c, o = go("results")
ok("results use the newest numbers, best first", "900" in o and " 100 views" not in o and o.index("meeting") < o.index("last-day") and "Too early" in o, o)
c, o = go("log", "last-day", "youtube", "5", "999"); ok("rejects impossible numbers", c, o)
q = S/"queue/last-day.json"; m = json.loads(q.read_text()); m["title"] = "changed"; q.write_text(json.dumps(m))
c, o = go("pack", "last-day"); ok("editing after approval cancels it", c, o)
go("approve", "last-day", "--words", "approve last-day"); go("pick", "last-day", "12"); c, o = go("pack", "last-day"); ok("switching take cancels approval", c, o)
(T/"black").touch(); go("night", "meeting", "--takes", "3"); (T/"black").unlink()
c, o = go("pick", "meeting", "13"); ok("notices a black, frozen video", "black" in o and "freezes" in o, o)
c, o = go("approve", "meeting", "--words", "approve meeting"); ok("cannot approve a broken video", c, o)
m["prompt"] = "TikTok smartphone video of a cat"; m["seconds"] = 30; q.write_text(json.dumps(m))
c, o = go("check"); ok("rejects bad prompts and lengths", c and "tiktok" in o and "seconds" in o, o)
q.write_text("{bad"); c, o = go("check"); ok("explains a broken file", c and "not valid JSON" in o and "Traceback" not in o, o)
shutil.rmtree(T); print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
