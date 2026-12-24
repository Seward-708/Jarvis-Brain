"""Stories and the brain, with a stand-in video maker and a stand-in Claude."""
import copy, json, os, shutil, stat, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LTX = r'''#!/usr/bin/env python3
import sys,subprocess,json,os
a=sys.argv; g=lambda k:a[a.index(k)+1]
open(os.environ["LOG"],"a").write(json.dumps(a)+"\n")
d=int(g("-f"))/24
subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"color=c=gray:s=704x1280:r=24:d={d}","-f","lavfi","-i",f"sine=440:d={d}","-shortest","-pix_fmt","yuv420p",g("-o")],check=True)
'''
CLAUDE = r'''#!/usr/bin/env python3
import sys,os,json
p=sys.argv[2]; L=os.environ["CLOG"]; open(L,"a").write(json.dumps(sys.argv)+"\n")
S=json.load(open(os.environ["STORY"]))
if "It shows 12 moments" in p:
    bad = "pushes it to the front edge" in p and len([l for l in open(L) if "pushes it to the front edge" in l and "It shows 12" in l]) <= int(os.environ.get("MISS","1"))
    print(json.dumps({"happens":"x","proof_visible":not bad,"ok":True,"why":"The cup never falls." if bad else "All there."}))
elif "16 moments" in p:
    n=len([l for l in open(L) if "16 moments" in l]); print(json.dumps({"happens":"A cat gets a job.","ok":n>1,"bad_scene":None if n>1 else 4,"why":"The boss changes his face."}))
elif "You are a comedy writer" in p: print(json.dumps([{"opening_line":f"q{k}","cat":"c","ending":"e"} for k in range(15)]))
elif "hard to amuse" in p: print(json.dumps({"best":[7,2,1],"why":"x"}))
elif "LAST spoken line" in p: print(json.dumps({"scene":4,"line":"Welcome to the board."}))
elif "Only scene 2 must change" in p: S["scenes"][1]["see"]="The big cup lies broken on the floor already, and the cat looks down at it calmly."; print(json.dumps(S))
elif "You are the JUDGE" in p:
    n=len(json.loads(p.split("IDEAS\n",1)[1].split("\n\nImagine")[0])); m=lambda v:{k:v for k in ("story","turn","true","talk","clear","share","makeable","fresh")}
    first="fixed" not in p.split("IDEAS\n",1)[1]
    print("Here:",json.dumps([{"n":k,"marks":m(8 if k==0 or not first else 4),"problem":"too soft","fix":"more"} for k in range(n)]))
elif "STORIES TO FIX" in p: print(json.dumps([{**S,"caption":"fixed one"}]))
elif "THE OWNER SAYS" in p: S["scenes"][3]["line"]="You start on Monday."; print(json.dumps(S))
else:
    bad={**S,"scenes":S["scenes"][:1],"caption":"half an idea"}
    print("```json\n"+json.dumps([{**S,"caption":"The waiter"},{**S,"caption":"Doctor cat"},bad])+"\n```")
'''


class Story(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp()); self.m = self.t/"studio/memes"
        shutil.copytree(HERE, self.m, ignore=shutil.ignore_patterns("work", "brain", ".ownvoice", "ready-to-post", "config.local.json", "results.csv", "__pycache__", ".hear", ".app-venv", ".film", "hubble*"))
        for f in (self.m/"queue").glob("*.json"):              # only in this copy: the owner's own videos must not change the test
            if f.stem not in {"bank-account", "boss-walks-by", "friday-459", "job-interview", "last-day", "meeting", "quick-question"}: f.unlink()
        for n, code in (("ltx", LTX), ("claude", CLAUDE)):
            (self.t/n).write_text(code); (self.t/n).chmod(0o755)
        (self.m/"config.local.json").write_text(json.dumps({"ltx": str(self.t/"ltx"), "reviewer": str(self.t/"claude"), "model": "/m"}))
        shutil.copy(HERE/"fixtures/job-interview.json", self.m/"queue"); self.s = json.loads((HERE/"fixtures/job-interview.json").read_text())      # a fixed story; the owner may change the real one
        self.idea = {**self.s, "truth": "t is true", "share": "to a friend"}
        (self.t/"story.json").write_text(json.dumps(self.idea))
        self.env = {**os.environ, "LOG": str(self.t/"log"), "CLOG": str(self.t/"clog"), "STORY": str(self.t/"story.json"), "PYTHONDONTWRITEBYTECODE": "1"}
        self.env.pop("MEME_CHANNEL", None)

    def tearDown(self):
        shutil.rmtree(self.t)

    def run_(self, *a, **env):
        return subprocess.run([sys.executable, *a], cwd=self.m, env={**self.env, **env}, capture_output=True, text=True)

    def bad(self, change):
        s = copy.deepcopy(self.s); change(s)
        r = self.run_("-c", "import json,sys,story;print(story.check(json.loads(sys.argv[1])))", json.dumps(s))
        return r.stdout

    def test_incomplete_scripts_are_refused(self):
        self.assertEqual(self.bad(lambda s: None).strip(), "[]")
        self.assertIn("nobody says", self.bad(lambda s: [x.update(line="") for x in s["scenes"]]))
        self.assertIn("no proof", self.bad(lambda s: s["scenes"][1].update(must="")))
        self.assertIn("3 to 5 scenes", self.bad(lambda s: s.update(scenes=s["scenes"][:2])))
        self.assertIn("12 to 20", self.bad(lambda s: [x.update(seconds=2) for x in s["scenes"]]))
        self.assertIn("too long", self.bad(lambda s: s["scenes"][0].update(line="one two three four five six seven eight nine ten eleven twelve")))
        self.assertIn("in the cast", self.bad(lambda s: s["scenes"][0].update(who="The king")))
        self.assertIn("exactly what we see", self.bad(lambda s: s["scenes"][0].update(see="funny")))

    def test_a_missing_action_is_made_again(self):
        r = self.run_("story.py", "make", "job-interview")
        self.assertIn("The cup never falls.", r.stdout); self.assertIn("It waits for you", r.stdout, r.stderr)
        calls = [json.loads(l) for l in (self.t/"log").read_text().splitlines()]
        self.assertEqual(len(calls), 5)                                    # 4 scenes, one of them twice
        self.assertNotIn("--image", calls[0]); self.assertIn("--image", calls[1])
        self.assertIn('"So, why should we hire you?"', calls[0][calls[0].index("--prompt")+1])
        neg = calls[0][calls[0].index("--negative-prompt")+1]
        self.assertNotIn("speech", neg)
        w = self.m/"work/job-interview"
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(w/"final.mp4")], capture_output=True, text=True).stdout)
        self.assertAlmostEqual(d, 16, delta=.4)
        self.assertFalse((w/"approval.json").exists())
        # nothing is made twice, and changing scene 3 keeps 1 and 2
        self.run_("story.py", "make", "job-interview")
        self.assertEqual(len((self.t/"log").read_text().splitlines()), 5)
        f = self.m/"queue/job-interview.json"; s = json.loads(f.read_text()); s["scenes"][2]["see"] += " A piece rolls."; f.write_text(json.dumps(s))
        o = self.run_("story.py", "show", "job-interview").stdout
        self.assertEqual(o.count("no clip yet"), 2)
        self.run_("story.py", "make", "job-interview")
        self.assertEqual(len((self.t/"log").read_text().splitlines()), 7)

    def test_never_good_stops_and_the_owner_can_choose(self):
        r = self.run_("story.py", "make", "job-interview", "--takes", "2", MISS="9")
        self.assertIn("none is good", r.stdout); self.assertFalse((self.m/"work/job-interview/final.mp4").exists())
        self.assertIn("Chosen", self.run_("story.py", "use", "job-interview", "2", "12").stdout)
        self.assertIn("It waits for you", self.run_("story.py", "make", "job-interview", MISS="9").stdout)
        self.run_("story.py", "redo", "job-interview", "2")
        self.assertEqual(self.run_("story.py", "show", "job-interview").stdout.count("no clip yet"), 3)
        self.run_("story.py", "make", "job-interview")
        seeds = [c[c.index("--seed")+1] for c in map(json.loads, (self.t/"log").read_text().splitlines())]
        self.assertIn("13", seeds)                                        # a new clip, not the refused one again
        self.assertNotEqual(self.run_("story.py", "use", "job-interview", "2", "11").returncode, 0)

    def test_brain_repairs_refuses_and_learns(self):
        r = self.run_("brain.py", "think")
        x = json.loads((self.m/"work/ideas.json").read_text())
        self.assertEqual([i["caption"] for i in x], ["The waiter", "fixed one"], r.stdout+r.stderr)      # the half idea never arrives
        self.assertIn("2 of 2", r.stdout)
        self.assertTrue(all(i["judge"]["average"] >= 7 and i["action"] for i in x))
        k = self.run_("-c", "import json,brain;print(brain.key(json.load(open('work/ideas.json'))[0]))").stdout.strip()
        self.assertIn("Changed", self.run_("brain.py", "change", "idea", k, "end on Monday").stdout)
        self.assertEqual(json.loads((self.m/"work/ideas.json").read_text())[0]["scenes"][3]["line"], "You start on Monday.")
        self.run_("-c", "import json,brain;x=json.load(open('work/ideas.json'));brain.remember('refused',x[1],'not funny');print(brain.accept(x[0]))")
        self.run_("brain.py", "think")
        last = [json.loads(l)[2] for l in (self.t/"clog").read_text().splitlines() if "8 COMPLETE" in l][-1]
        self.assertIn("fixed one: not funny", last); self.assertIn("end on Monday", last)

    def test_one_sentence_becomes_a_finished_video(self):
        r = self.run_("story.py", "idea", "the cat wants a job", MISS="99")
        q = json.loads((self.m/"queue/the-waiter.json").read_text())
        self.assertEqual(q["scenes"][3]["line"], "Welcome to the board.", r.stdout+r.stderr)
        self.assertIn("too hard to show", r.stdout); self.assertIn("lies broken", q["scenes"][1]["see"])          # written in a simpler way by itself
        self.assertIn("Scene 4 spoils it", r.stdout)                                                               # the whole video was watched, one scene made again
        self.assertEqual(r.returncode, 0); w = self.m/"work/the-waiter"
        self.assertTrue((w/"final.mp4").exists() and json.loads((w/"seen.json").read_text())["ok"])
        self.assertFalse((w/"approval.json").exists()); self.assertEqual((self.m/"work/typed.json").read_text(), "[]")
        self.assertNotIn("changes", (self.m/"brain/memory.json").read_text() if (self.m/"brain/memory.json").exists() else "")

    def test_night_makes_a_story_and_never_approves(self):
        self.assertIn("It waits for you", self.run_("auto.py", "run").stdout)
        self.assertFalse(list(self.m.glob("work/*/approval.json")))
        self.assertTrue((self.m/"work/ideas.json").exists())

    def test_real_speech_is_compared(self):
        h = self.t/"hear"; h.write_text('#!/bin/sh\necho \'[{"word":"Bananas","from":0.5,"to":1}]\'\n'); h.chmod(0o755)
        c = json.loads((self.m/"config.local.json").read_text()); (self.m/"config.local.json").write_text(json.dumps({**c, "hear_python": str(h)}))
        r = self.run_("story.py", "make", "job-interview", "--takes", "1")
        self.assertIn("We hear: Bananas", r.stdout)


if __name__ == "__main__":
    unittest.main()
