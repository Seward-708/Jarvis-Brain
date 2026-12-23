#!/usr/bin/env python3
"""Tests the Growth page's logic in a temporary copy: schedule, lists, buttons, kits."""
import datetime, json, os, shutil, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="growtest_")); S = T/"studio/memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "config.local.json", "__pycache__", ".film", ".hear", ".app-venv", "hubble-whole*"))
sys.path.insert(0, str(S)); os.chdir(S); os.environ.pop("MEME_CHANNEL", None)
import channels, film, growth
res = []
def ok(name, cond, info=""): res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[-600:]}"))
def fails(f, *a):
    try: f(*a)
    except ValueError: return True
real = datetime.datetime
def on(d): growth.now = lambda: real.fromisoformat(d+"T10:00:00")
V = lambda i, state, at=None: {"id": i, "state": state, "title": i, "caption": i, "plan": {"at": at+"T17:00:00-06:00"} if at else {}}
C = lambda n, *v: {"id": n, "videos": list(v), "views": [], "numbers": [], "paused": False}
get = lambda chans, i: next(c for c in growth.data(chans)["channels"] if c["id"] == i)
try:
    ks = growth.kits()
    ok("five kits, each with its own name, sign, voice and colours", len(ks) == 5 and all(len({json.dumps(k[q]) for k in ks}) == 5 for q in ("id", "name", "handle", "sign", "voice", "colors", "key")))
    ok("texts fit YouTube and TikTok", all(len(k["bio"]) <= 80 and len(k["about"]) <= 1000 and len(k["handle"]) <= 24 and len(k["ideas"]) == 10 for k in ks))
    ok("every sign has pictures and sounds", all(k["sign"] == "ring" or k["sign"] in film.OPEN and f"  {k['sign']}: {{ hit:" in (film.KIT/"kit.js").read_text() for k in ks))
    on("2026-12-23"); c = get([C("space", V("hubble", "waiting"))], "space")
    ok("the finished film gets the first date, the team waits for the yes", c["moments"][0]["date"] == "2027-01-08" and c["moments"][0]["video"] == "hubble" and c["moments"][0]["next"] == "Watch it and say yes" and c["moments"][1]["date"] == "2027-01-22", c["moments"][:2])
    ok("an idea that is already a film is not offered again", "Why was Hubble blurry?" not in get([C("space", {**V("hubble", "waiting"), "title": "Why Was Hubble Blurry? The 1.3 mm Mistake"})], "space")["ideas"])
    ok("a channel that starts in March does not ask for anything in December", get([], "fathoms")["todo"] == [])
    c = get([C("space", V("a", "posted", "2027-01-08"), V("b", "waiting"))], "space"); ok("an upload time wins over the plan", [m["video"] for m in c["moments"][:3]] == ["a", "b", None], c["moments"][:3])
    on("2027-01-11"); c = get([C("space", V("a", "posted", "2027-01-08"))], "space"); ok("two days after a post its check is due", any(x["id"] == "a-d2" for x in c["todo"]) and not any(x["id"] == "a-d7" for x in c["todo"]), c["todo"])
    growth.do("tick", {"kit": "space", "id": "a-d2"}); ok("a tick takes it away, and it stays away", not any(x["id"] == "a-d2" for x in get([C("space", V("a", "posted", "2027-01-08"))], "space")["todo"]))
    ok("once a week it asks for the numbers", any(x["kind"] == "count" for x in get([C("space")], "space")["todo"]))
    growth.do("count", {"kit": "space", "yt_subs": "1,250", "tt_fans": ""}); c = get([C("space")], "space"); ok("numbers are saved and it stops asking", c["counts"][-1] == {"date": "2027-01-11", "yt_subs": 1250} and not any(x["kind"] == "count" for x in c["todo"]), c["counts"])
    ok("wrong input is refused", fails(growth.do, "count", {"kit": "space", "yt_subs": "many"}) and fails(growth.do, "count", {"kit": "space"}) and fails(growth.do, "tick", {"kit": "space", "id": "../x"}) and fails(growth.do, "start", {"kit": "space", "date": "soon"}) and fails(growth.do, "open", {"kit": "zz"}))
    on("2027-03-20"); c = get([C("space")], "space"); ok("empty dates that went by do not nag", all(m["date"] >= "2027-03-20" for m in c["moments"]) and c["phase"]["now"] == "repeat", c["moments"][:2])
    growth.do("start", {"kit": "rope", "date": "2027-04-02"}); ok("a new first date moves the plan", get([], "rope")["moments"][0]["date"] == "2027-04-02")
    growth.do("open", {"kit": "springs"}); i = channels.info("springs"); ok("a kit opens as a channel, once and again", i["kind"] == "film" and i["format"] == "short" and i["name"] == "Springs and Screws" and growth.do("open", {"kit": "springs"}) == {}, i)
    d = growth.pack(T/"kit"); ok("the kit folder is complete", all({"profile_picture.png", "youtube_banner.jpg", "channel_texts_and_plan.txt"} == {f.name for f in x.iterdir()} for x in d.iterdir()) and len(list(d.iterdir())) == 5)
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)} of {len(res)} passed"); sys.exit(not all(res))
