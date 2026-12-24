#!/usr/bin/env python3
"""Tests the Home facts: film steps come from real files, a yes counts only for the version that was watched, and the lock is read right."""
import json, os, shutil, sys, tempfile, time
from pathlib import Path
import brain, home
T = Path(tempfile.mkdtemp(prefix="hometest_")); home.PLAN, home.ANSWERS = T/"films.json", T/"answers.json"; F = T/"one"; F.mkdir()
S = [{"name": "Script", "file": "SCRIPT.md"}, {"name": "Test", "file": "test.mp4"}, {"name": "Look", "yes": "look"}, {"name": "Film", "file": "film.mp4"}, {"name": "Upload", "yes": "upload"}]
home.PLAN.write_text(json.dumps({"films": [{"id": "one", "title": "One", "upload": "2027-01-08", "folder": str(F), "steps": S, "check": {"file": "test.mp4", "text": "passed"}}]}))
res = []
def ok(name, cond, info=""): res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {info}"))
def one(): return home.films()["list"][0]
def say(what, yes, words=""): home.answer("one", what, yes, words, one().get("made"))
def no(*a):
    try: home.answer(*a, one().get("made")); return False
    except ValueError: return True
try:
    x = one(); ok("nothing made: the script is next, no question", x["now"] == "Script" and not x["ask"] and "video" not in x, x)
    ok("no answer before there is something to watch", no("one", "look", True, "") and no("nope", "look", True, "") and no("one", "", True, ""))
    (F/"SCRIPT.md").write_text("x"); (F/"test.mp4").write_bytes(b"1"); x = one(); ok("the test is there: it asks for the look", x["ask"] == "look" and x["check"] == "passed" and home.video("one") == F/"test.mp4", x)
    say("look", False, "bigger labels"); x = one(); ok("no: the wish is kept and the step stays open", x["wish"] == "bigger labels" and x["ask"] == "look", x)
    os.utime(F/"test.mp4", (1, 1)); x = one(); ok("a new version asks again", x["ask"] == "look" and "wish" not in x, x)
    seen = x["made"]; os.utime(F/"test.mp4", (2, 2))
    try: home.answer("one", "look", True, "", seen); late = False
    except ValueError as e: late = "newer version" in str(e)
    ok("a yes for a version that was replaced is refused", late and one()["ask"] == "look")
    (F/"film.mp4").write_bytes(b"0"); x = one(); ok("the whole film came early: still shows and asks about the test", home.video("one") == F/"test.mp4" and x["ask"] == "look", x)
    say("look", True); ok("and that yes counts", one()["ask"] == "upload"); (F/"film.mp4").unlink()
    x = one(); ok("yes: the whole film is next", x["now"] == "Film" and not x["ask"], x)
    ok("a yes can not skip a step", no("one", "upload", True, ""))
    (F/"film.mp4").write_bytes(b"2"); x = one(); ok("the film is there: the old check is not shown for it", x["ask"] == "upload" and "No check" in x["check"] and home.video("one") == F/"film.mp4", x)
    os.utime(F/"test.mp4", (5, 5)); ok("a changed test takes the old yes away", one()["ask"] == "look")
    ok("other names give no file", home.video("../one") is None and home.video("") is None)
    was, os.environ["HOME"] = os.environ.get("HOME", ""), str(T); (T/"far").mkdir(); (T/"far/film.mp4").write_bytes(b"3"); p = home.plan(); p["films"][0]["steps"] = [{"name": "Film", "file": "~/far/film.mp4"}, {"name": "Upload", "yes": "upload"}]; home.PLAN.write_text(json.dumps(p))
    x = one(); ok("a film may lie in another folder of the owner", x["ask"] == "upload" and home.video("one") == T/"far/film.mp4", x); os.environ["HOME"] = was
    home.PLAN.write_text("{broken"); r = home.films(); ok("a broken plan does not break the page", r["list"] == [], r)
    home.PLAN.write_text('{"films": [{"id": "x"}]}'); ok("a plan with a gap is reported", "error" in home.films())
    L = T/"runner"; (L/"GPU_LOCK.d").mkdir(parents=True); (L/"GPU_QUEUE").mkdir(); (L/"gpu_lock.sh").touch(); (T/"config.local.json").write_text(json.dumps({"studio_lock": str(L/"gpu_lock.sh")})); keep, home.meme.HERE = home.meme.HERE, T
    ok("free chip", home.gpu() == {"busy": None, "waiting": 0})
    (L/"GPU_LOCK.d/owner").write_text(f"{os.getpid()} 10:00:00 blender -b x"); (L/f"GPU_QUEUE/1_{os.getpid()}").touch(); (L/"GPU_QUEUE/2_99999999").touch(); g = home.gpu(); ok("busy chip, and only living jobs wait", g["busy"]["what"] == "Blender pictures" and g["waiting"] == 1, g)
    (L/"GPU_LOCK.d/owner").write_text("99999999 10:00:00 h3"); ok("a lock left by a crash is not busy", home.gpu()["busy"] is None)
    (T/"config.local.json").unlink(); ok("no lock on this Mac: nothing is claimed", home.gpu() is None); home.meme.HERE = keep
finally: shutil.rmtree(T)
print(f"\n{sum(res)}/{len(res)} passed"); sys.exit(not all(res))
