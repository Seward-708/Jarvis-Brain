#!/usr/bin/env python3
"""The Growth page: every channel's kit, schedule, follow-ups and growth plan. Channel Studio shows it at /growth.

  growth.py                 what is due today, for all channels
  growth.py open ID         makes the channel in Channel Studio, with its kit
  growth.py pack FOLDER     writes the kit of every channel into a folder

The plan comes from kits/kits.json, the state from the videos themselves. The ticks of the owner and the numbers of the sites (counts.py) are in work/growth.json.
It never approves, uploads or posts anything.
"""
import datetime, json, re, shutil, statistics, sys
from pathlib import Path
import brain, brands, channels, counts, film, meme

KITS = meme.HERE/"kits"
FILE = meme.HERE/"work/growth.json"
day = datetime.date.fromisoformat
now = datetime.datetime.now
# YouTube asks new channels for more from February 1, 2027: support.google.com/youtube/blog/451804019
GOALS = [("yt_subs", "YouTube subscribers", 500, 1000), ("yt_hours", "Watch hours of long films, last 365 days", 3000, 8000), ("yt_shorts", "Shorts views, last 90 days", 3_000_000, 20_000_000),
         ("tt_fans", "TikTok followers", None, 10_000), ("tt_views", "TikTok views, last 30 days", None, 100_000)]
STEPS = [("idea", 21, "Choose the idea"), ("made", 5, "Make and check the video"), ("yes", 3, "Watch it and say yes"), ("post", 0, "Put it online")]      # days before the date
QUICK = {"idea": 6, "made": 2, "yes": 1, "post": 0}                 # a one minute video needs less time
AFTER = [("d2", 2, "After 2 days: look at the numbers. If few people click, change the title or the picture. If they leave early, note the second."),
         ("d7", 7, "After 7 days: answer the comments and compare with the channel's other videos."),
         ("d28", 28, "After 28 days: write one lesson, then decide: more like this, or not.")]
SETUP = [
    ("yt", "Make the YouTube channel", "Open YouTube Settings, Account, then 'Create a new channel'. All channels can live in one Google account. Paste the name.", "https://www.youtube.com/account"),
    ("yt_look", "Add picture, banner and texts on YouTube", "In YouTube Studio open Customization. Upload the profile picture and the banner, then paste the handle and the description.", "https://studio.youtube.com"),
    ("yt_set", "Set the YouTube basics", "Country: United States. Made for kids: No. Verify your phone number, so you can use your own thumbnails and longer videos.", "https://www.youtube.com/verify"),
    ("tt", "Make the TikTok account", "In the TikTok app open your profile, tap your name at the top, then Add account. Each account needs its own email or phone number.", "https://www.tiktok.com/signup"),
    ("tt_look", "Add picture, name and bio on TikTok", "Edit profile: upload the profile picture, paste the name, the handle and the bio.", "https://www.tiktok.com"),
    ("open", "Open the channel in Channel Studio", "This makes it here. Then the agents look for ideas for it.", ""),
    ("connect", "Connect it for uploads", "In the settings, the round button at the top right. Only you sign in. Never give a password or a key to a chat.", ""),
]


kits = brands.kits


def kit(i):
    k = next((k for k in kits() if k["id"] == i), None)
    if not k: raise ValueError("There is no such channel kit.")
    return k


def state():
    return brain.read(FILE, {})


def mine(s, i):
    return s.setdefault(i, {"done": {}, "counts": [], "start": ""})


def start(k, s):
    return s.get(k["id"], {}).get("start") or k["start"]


STAGE = {"dropped": 0, "new": 1, "takes": 1, "waiting": 2, "approved": 3, "upload": 3, "posted": 4}


def when(v):
    a = (v.get("plan") or {}).get("at")
    return datetime.datetime.fromisoformat(a).date() if a else None


def mini(k):
    """A channel of long films can also post a one minute video every so many days, between the films."""
    return int(k.get("mini") or 0) if k["format"] == "film" else 0


def slots(k, s, videos, upto):
    """The dates of a channel: (day, video or None, film or short). Long films and one minute videos each have their own dates."""
    first = day(start(k, s)); all_ = [first+datetime.timedelta(days=n) for n in range(max(0, (upto-first).days+1))]
    main = [d for d in all_ if (d-first).days % k["every"] == 0]; m = mini(k)
    if not m: return [(d, v, k["format"]) for d, v in fill(main, videos, k["every"], upto)]
    small = [d for d in all_ if (d-first).days % k["every"] and (d-first).days % k["every"] % m == 0]
    return sorted([(d, v, "film") for d, v in fill(main, [v for v in videos if not v.get("quick")], k["every"], upto)]+[(d, v, "short") for d, v in fill(small, [v for v in videos if v.get("quick")], m, upto)], key=lambda x: x[0])


def fill(days, videos, every, upto):
    """A video with an upload time keeps it; the others fill the free dates in order."""
    videos = [v for v in videos if v["state"] != "dropped"]
    fixed = sorted((v for v in videos if when(v)), key=when); rest = sorted((v for v in videos if not when(v)), key=lambda v: -STAGE.get(v["state"], 1))
    out = []
    for d in days:
        near = next((v for v in fixed if abs((when(v)-d).days) <= every//2), None)
        if near: fixed.remove(near); out.append((when(near), near))
        else: out.append((d, None))
    out = sorted(out+[(when(v), v) for v in fixed if when(v) <= upto], key=lambda x: x[0]); today = now().date()
    for j, (d, v) in enumerate(out):
        if v is None and rest and (d >= today or rest[0]["state"] == "posted"): out[j] = (d, rest.pop(0))
    return out


def missing(i, videos, days=28):
    """The kinds of video that the next four weeks still need, the nearest date first. Only channels that have a plan."""
    k = next((k for k in kits() if k["id"] == i), None); today = now().date()
    return [f for d, v, f in slots(k, state(), videos, today+datetime.timedelta(days=days)) if v is None and d >= today] if k else []


def due(i, videos):
    """The planned day and hour of every video that has no upload time yet. A yes puts it there."""
    k = next((k for k in kits() if k["id"] == i), None); t = now()
    if not k: return {}
    at = lambda d: datetime.datetime.combine(d, datetime.time.fromisoformat(k["time"]))
    return {v["id"]: at(d).astimezone().isoformat() for d, v, _ in slots(k, state(), videos, t.date()+datetime.timedelta(days=170)) if v and not when(v) and v["state"] != "posted" and at(d) > t+datetime.timedelta(minutes=10)}


def often(k):
    """Many videos a week: then the owner is not asked three times about each one."""
    return mini(k) or k["every"] < 7


def moment(k, s, d, v, kind):
    """One date, and what is missing for it."""
    have = STAGE.get(v["state"], 1) if v else 0
    need = {"idea": 1, "made": 2, "yes": 3, "post": 4}; today = now().date()
    steps = [{"id": i, "text": t, "by": (d-datetime.timedelta(days=QUICK[i] if kind == "short" and often(k) else b)).isoformat(), "done": have >= need[i]} for i, b, t in STEPS]
    left = next((x for x in steps if not x["done"]), None); ticks = s.get(k["id"], {}).get("done", {})
    after = [{"id": f"{v['id']}-{i}", "text": t, "by": (d+datetime.timedelta(days=n)).isoformat(), "done": f"{v['id']}-{i}" in ticks} for i, n, t in AFTER] if v and have == 4 and not (kind == "short" and often(k)) else []
    return {"date": d.isoformat(), "time": k["time"], "kind": kind, "video": v and v["id"], "title": (v or {}).get("title") or (v or {}).get("caption") or "", "have": have, "steps": steps, "after": after,
            "late": bool(left and left["by"] < today.isoformat()), "next": left and left["text"]}


def ideas_left(k, videos):
    low = " ".join((v.get("title") or "")+" "+(v.get("caption") or "") for v in videos).lower()
    long = lambda x: {w for w in re.findall(r"[a-z]{5,}", x.lower())}-{"there", "their", "could", "without", "inside", "buried", "anyone"}
    return [x for x in k["ideas"] if not (long(x) and len(long(x) & long(low)) >= min(2, len(long(x))))]


def team_chooses():
    return brain.read(meme.HERE/"work/company-settings.json", {}).get("choose", "team") == "team"


def todo(k, s, moments, made, byhand=lambda x: False):
    """What the owner has to do, and what the team has to do, with a day for each. byhand: this one is not uploaded by the team."""
    m, today, out = s.get(k["id"], {}), now().date(), []
    first = day(start(k, s)); soon = first-datetime.timedelta(days=21)
    if today >= soon or m.get("done"):
        for n, (i, t, how, link) in enumerate(SETUP):
            if not (i in m.get("done", {}) or i == "open" and made): out.append({"id": i, "who": "you", "text": t, "how": how, "link": link, "by": (first-datetime.timedelta(days=14 if i != "connect" else 7)).isoformat(), "kind": "setup"})
    for x in moments:
        left = next((q for q in x["steps"] if not q["done"]), None)
        if left and day(left["by"]) <= today+datetime.timedelta(days=7) and made:
            out.append({"id": "", "who": "you" if left["id"] == "yes" or left["id"] == "idea" and not team_chooses() or left["id"] == "post" and byhand(x) else "team", "text": left["text"]+(f": {x['title']}" if x["title"] else ""), "how": f"For {x['date']}.", "link": "", "by": left["by"], "kind": "video", "video": x["video"]})
        for q in x["after"]:
            if not q["done"] and day(q["by"]) <= today: out.append({"id": q["id"], "who": "you", "text": f"{x['title']}: {q['text']}", "how": "", "link": "", "by": q["by"], "kind": "after", "video": x["video"]})
    return out


def pace(rows, g):
    """How fast one number grows: the change of the last week, and per week over the last month."""
    r = [(day(x["date"]), x[g]) for x in rows if x.get(g) is not None]
    if len(r) < 2 or (r[-1][0]-r[0][0]).days < 6: return None
    a = next((x for x in r if (r[-1][0]-x[0]).days <= 35), r[0])
    if (r[-1][0]-a[0]).days < 6: a = [x for x in r if (r[-1][0]-x[0]).days >= 6][-1]
    b = [x for x in r if (r[-1][0]-x[0]).days >= 6][-1]
    return {"last": r[-1][1]-b[1], "since": b[0].isoformat(), "week": round((r[-1][1]-a[1])/((r[-1][0]-a[0]).days/7), 1)}


def reach(rows, g, goal):
    """The day the goal comes at this speed. No speed, no day; more than three years away says nothing."""
    p, v = pace(rows, g), next((x[g] for x in reversed(rows) if x.get(g) is not None), None)
    if not p or v is None or v >= goal or p["week"] <= 0: return None
    n = (goal-v)/p["week"]
    return (now().date()+datetime.timedelta(weeks=n)).isoformat() if n <= 156 else None


def scores(c):
    """Every video that is online, with its numbers, compared with the usual video of the same channel on the same site."""
    v = {x["id"]: x for x in c.get("videos") or [] if x["state"] == "posted" or x.get("posted")}
    rows = [{"video": x["meme"], "site": x["site"], "views": x["views"], "watched": x["watched"]} for x in c.get("numbers") or [] if x["meme"] in v]
    have = {(x["video"], x["site"]) for x in rows}; rows += [{"video": i, "site": "tiktok", "views": n, "watched": None} for i, n in (c.get("plays") or {}).items() if i in v and (i, "tiktok") not in have]      # TikTok tells the views, not how long people stay
    for x in rows:
        same = [y for y in rows if y["site"] == x["site"] and (y["watched"] is None) == (x["watched"] is None)]; x["title"] = v[x["video"]].get("title") or v[x["video"]].get("caption") or x["video"]
        if len(same) >= 3:
            n = statistics.median(y["views"] for y in same); w = None if x["watched"] is None else statistics.median(y["watched"] for y in same); a, b = (x["views"], n) if w is None else (x["watched"], w)
            x["usual"] = {"watched": w, "views": n}; x["word"] = "strong" if a >= b*1.15 and a else "weak" if a <= b*.85 else "usual"
    have = {(x["video"], x["site"]) for x in rows}
    wait = [{"video": i, "title": x.get("title") or i, "site": s} for i, x in v.items() for s in x.get("posted") or {} if (i, s) not in have]
    return sorted(rows, key=lambda x: (x["site"], -(x["views"] if x["watched"] is None else x["watched"]))), wait


def advice(k, s, c, moments):
    """What the numbers say, and only that. Too few numbers is an answer too."""
    out, rows = [], s.get(k["id"], {}).get("counts", []); got, _ = scores(c); today = now().date().isoformat()
    free = [m for m in moments if m["date"] >= today and not m["video"]][:3]; ahead = [m for m in moments if m["date"] >= today][:3]
    if len(free) and len(ahead) == 3: out.append({"text": f"{len(free)} of the next 3 dates {'has' if len(free) == 1 else 'have'} no video yet. {'The team fills them by itself, first' if team_chooses() else 'Choose an idea for'} {day(free[0]['date']):%B} {day(free[0]['date']).day}.", "wish": ""})
    judged = [x for x in got if x.get("word") and x["watched"] is not None]
    if not judged:
        n = len({x["video"] for x in got}); out.append({"text": f"Too early to say what works: {n} of 3 videos have numbers." if n else "What works shows after three videos with numbers.", "wish": ""})
    best = max((x for x in judged if x["word"] == "strong"), key=lambda x: x["watched"]/max(1, x["usual"]["watched"]), default=None)
    weak = min((x for x in judged if x["word"] == "weak"), key=lambda x: x["watched"]/max(1, x["usual"]["watched"]), default=None)
    if best: out.append({"text": f"Make more like \"{best['title']}\". People watched {best['watched']:.0f}% of it, your usual video gets {best['usual']['watched']:.0f}%.", "wish": f"Stories like '{best['title']}', which viewers watched longest. Same kind of question, a different subject."})
    if weak: out.append({"text": f"People left \"{weak['title']}\" early: {weak['watched']:.0f}% watched. See the second where they leave, and start the next video faster.", "wish": ""})
    for g, name in (("yt_subs", "YouTube subscribers"), ("tt_fans", "TikTok followers")):
        p = pace(rows, g)
        if p and p["week"] <= 0: out.append({"text": f"{name} did not grow in the last weeks. Change the titles and first pictures of the next two videos, nothing else.", "wish": ""})
    return out


def offers(k, c):
    """What to make next: first the ideas that the judge passed, then the questions of the kit."""
    a = [{"id": x["id"], "text": x.get("title") or x["caption"], "why": x.get("logline") or "", "marks": (x.get("judge") or {}).get("average"), "from": "team"} for x in c.get("ideas") or [] if x.get("id")]
    a.sort(key=lambda x: -(x["marks"] or 0))
    return a[:3]+[{"id": "", "text": x, "why": "", "marks": None, "from": "kit"} for x in ideas_left(k, (c.get("videos") or [])+(c.get("ideas") or []))][:max(0, 4-len(a[:3]))]


def phase(k, s):
    first, t = day(start(k, s)), now().date(); w = (t-first).days//7
    return {"week": w+1 if w >= 0 else 0, "days": (first-t).days, "decide": (first+datetime.timedelta(weeks=12)).isoformat(), "now": "start" if t < first else "learn" if w < 4 else "repeat" if w < 12 else "decide"}


# --- the numbers of the sites, read once a day (the app calls this) ---
def reads(i, s, signed):
    """Which sites can be read for this channel now. A handle is only read after the owner made the account: before that it may belong to somebody else."""
    done = s.get(i, {}).get("done", {}); return {"tt": "tt" in done, "yt": bool(signed)}


def counted(i, site, got, videos, why="", at=None):
    """Writes down what one site said, or why it said nothing. An old number is never replaced by a guess."""
    s = state(); m = mine(s, i); a = m.setdefault("auto", {}).setdefault(site, {}); a.update(tried=at or now().timestamp(), why=why or (got or {}).get("why") or "", half=bool(got)); today = now().date(); d = today.isoformat(); out = []
    if got:
        a["at"] = a["tried"]; seen = a.setdefault("seen", {}); days = a.setdefault("days", {}); row = {}
        for v in got["videos"]:
            place = "tiktok" if site == "tt" else "youtube" if v["short"] else "film"; mine_ = counts.match(v, videos, place); old = seen.get(v["id"]) or {}
            seen[v["id"]] = {"n": max(v["views"], old.get("n", 0)), "video": mine_ or old.get("video", ""), "site": place}
            if mine_ and v.get("watched") is not None and v["views"]: out.append((mine_, place, v["views"], v["watched"]))
        days[d] = sum(x["n"] for x in seen.values() if x["site"] != "film"); a["days"] = {k: n for k, n in days.items() if k >= (today-datetime.timedelta(days=120)).isoformat()}
        if got["fans"] is not None: row["tt_fans" if site == "tt" else "yt_subs"] = got["fans"]
        if site == "tt": row["tt_views"] = counts.grown(a["days"], today, 30)
        else:
            row["yt_shorts"] = got["shorts"] if got["shorts"] is not None else counts.grown(a["days"], today, 90)
            if got["hours"] is not None: row["yt_hours"] = got["hours"]
        same = next((x for x in m["counts"] if x["date"] == d), {}); m["counts"] = [x for x in m["counts"] if x["date"] != d]+[{**same, "date": d, **row}]
    brain.write(FILE, s); return out


def plays(i, s):
    return {x["video"]: x["n"] for x in s.get(i, {}).get("auto", {}).get("tt", {}).get("seen", {}).values() if x.get("video")}


def data(chans, weeks=16):
    s, today = state(), now().date(); upto, by = today+datetime.timedelta(weeks=weeks), {c["id"]: c for c in chans}; out = []
    for k in kits():
        c = by.get(k["id"]); v = (c or {}).get("videos") or []
        if c: c["plays"] = plays(k["id"], s)
        ms = [moment(k, s, d, x, f) for d, x, f in slots(k, s, v, upto) if x or d >= today]      # a date that went by empty is gone; nagging does not bring it back
        out.append({**{q: k[q] for q in ("id", "name", "handle", "line", "bio", "about", "category", "words", "tags", "format", "every", "time", "plan", "colors", "voice", "look", "idea", "sign")}, "mini": mini(k), "sound": k.get("sound", ""), "samples": brands.sounds(k["id"]), "first": k["ideas"], "mine": bool(k.get("mine")), "changed": k["id"] in brands.read(brands.OWN, {}) and not k.get("mine"), "art": round(max([f.stat().st_mtime for f in (brands.art(k["id"], "profile"), brands.art(k["id"], "banner")) if f] or [0])), "start": start(k, s), "made": bool(c), "paused": bool(c and c.get("paused")), "phase": phase(k, s),
                    "moments": ms, "todo": todo(k, s, ms, bool(c), lambda x, up=(c or {}).get("upload") or {}: not up.get("ready") or x["kind"] == "film" and not up.get("film")), "ideas": ideas_left(k, v), "advice": advice(k, s, c or {}, ms), "offers": offers(k, c or {}), "videos": scores(c or {})[0], "unmeasured": scores(c or {})[1], "pace": {g: pace(s.get(k["id"], {}).get("counts", []), g) for g in ("yt_subs", "tt_fans")},
                    "reach": {g: reach(s.get(k["id"], {}).get("counts", []), g, full) for g, _, _, full in GOALS if g in ("yt_subs", "tt_fans")}, "done": s.get(k["id"], {}).get("done", {}), "counts": s.get(k["id"], {}).get("counts", []), "auto": {q: {x: a.get(x) for x in ("at", "why")} for q, a in s.get(k["id"], {}).get("auto", {}).items()}, "views": (c or {}).get("views") or [], "numbers": (c or {}).get("numbers") or []})
    return {"today": today.isoformat(), "channels": out, "later": [{q: k[q] for q in ("id", "name", "line", "format", "every")} for k in brands.all_kits() if k.get("later")], "setup": [dict(zip(("id", "text", "how", "link"), x)) for x in SETUP], "own": film.own_ready(), "choices": {"voice": brands.VOICES, "sign": brands.SIGNS, "every": {str(n): t for n, t in brands.EVERY.items()}, "mini": {str(n): t for n, t in brands.MINI.items()}}, "goals": [dict(zip(("id", "text", "first", "full"), g)) for g in GOALS]}


# --- the team, live ---
STAGES = ("Idea", "Facts", "Script", "Drawing plan", "Voice", "Pictures", "Sound", "Last check", "Your answer")
SAYS = ((8, "ready. It waits|joined"), (7, "finished film|whole video|good enough"), (6, "music|the short"), (5, "^Drawing[: ]|Loaded picture|making clip|checking clip"), (4, "voice"), (3, "drawing plan|test pictures|faults|shots"),
        (2, "script|sentence|complete stor|full story|your story"), (1, "facts"), (0, "true stories|deas|moments|stories"))


def step(what):
    return next((n for n, r in SAYS if re.search(r, what)), None)


def drawn(what, began):
    """Real progress while the pictures are drawn, and the time left at this speed."""
    m = re.search(r"Drawing: (\d+) of (\d+)", what)
    if not m or not int(m[2]): return {}
    a, b = int(m[1]), int(m[2]); spent = now().timestamp()-began
    return {"percent": round(100*a/b), **({"left": round(spent/a*(b-a)/60)} if a >= 3 and spent > 60 else {})}


def whole(x, times, form):
    """The bar for the complete video, from the facts to the last check. With finished videos of the same kind it knows the time; before that it counts steps."""
    s, mine_ = x["step"], times.get(f"{x['channel']}/{x['video']}", {}); s = mine_.get("at", 1) if s is None else s
    if not x["video"] or not 1 <= s <= 7: return {}
    here = max(0, now().timestamp()-x["said"]); spent = {n: mine_.get(str(n), 0) for n in range(1, 8)}; spent[s] += here; total = sum(spent.values())
    old = [v for k, v in times.items() if v.get("done") and k != f"{x['channel']}/{x['video']}" and form.get(k.split("/")[0]) == form.get(x["channel"])]
    part = x["percent"]/100 if x.get("percent") is not None else None
    if not old: return {"worked": round(total), "all": round(100*(s-1+(part or 0))/7), "basis": "steps"}
    usual = {n: statistics.median(v.get(str(n), 0) for v in old) for n in range(1, 8)}
    left = x["left"]*60 if x.get("left") is not None else max(usual[s]-spent[s], usual[s]*.08); left += sum(usual[n] for n in range(s+1, 8))
    return {"worked": round(total), "all": min(99, round(100*total/max(1, total+left))), "togo": round(left), "basis": len(old)}


def team(chans, co, jobs):
    """Who works, on which step, what is next, what waits for the owner, and what was done. Only what the files say."""
    by, run = {c["id"]: c for c in chans}, []
    def name(c, v): x = next((x for x in by.get(c, {}).get("videos") or [] if x["id"] == v), None); return (x.get("title") or x.get("caption") or v) if x else ""
    n = co.get("now") or {}
    if n: run.append({"who": n["who"], "what": n["what"], "channel": n["channel"], "video": n.get("video") or "", "title": name(n["channel"], n.get("video")), "since": n.get("began", n["since"]), "said": n["since"], "step": step(n["what"]), **drawn(n["what"], n.get("began", n["since"]))})
    for j in jobs:
        if j["state"] not in ("working", "waiting"): continue
        t = (j["lines"] or [""])[-1]; m = re.match(r"(Researcher|Writer|Fact checker|Animator|Checker|Judge): (.*)", t); v = name(j["channel"], j["about"])
        run.append({"who": m[1] if m else "Writer" if j["lane"] == "write" else "Animator", "what": (m[2] if m else t) if j["state"] == "working" and t else j["label"] if j["state"] == "working" else "Waits for its turn: "+j["label"], "job": j["id"], "channel": j["channel"], "video": j["about"] if v else "", "title": v or j["label"], "since": j["since"], "said": j["since"], "step": step(t), **drawn(t, j["since"])})
    form = {k["id"]: k["format"] for k in kits()}
    for x in run: x.update(whole(x, co.get("times") or {}, form) if not x["what"].startswith("Waits for") else {})
    busy = {(x["channel"], x["video"]) for x in run if x["video"]}; wait, line = [], []
    for c in chans:
        for v in c["videos"]:
            if (c["id"], v["id"]) in busy or c.get("paused"): continue
            x = {"channel": c["id"], "id": v["id"], "title": v.get("title") or v.get("caption") or v["id"], "upload": bool((c.get("upload") or {}).get("ready")), "due": v.get("due") or ""}
            if v.get("stuck"): wait.append({**x, "kind": "stuck"})
            elif v["state"] == "waiting" and not v.get("changed"): wait.append({**x, "kind": "video", **{k: v[k] for k in ("video", "poster", "short", "thumb") if v.get(k)}})
            elif v["state"] in ("new", "takes", "waiting") and not v.get("problem"): line.append(x)
    mine_ = {k["id"]: k["name"] for k in kits()}; names = {c["id"]: mine_.get(c["id"], c["name"]) for c in chans}
    return {"open": bool(co.get("open")), "choose": co.get("choose") or "team", "late": bool(co.get("open")) and now().timestamp()-co.get("beat", 0) > 900, "steps": STAGES, "names": names, "run": run, "wait": wait, "line": line, "ideas": [{"channel": c["id"], "n": len(c.get("ideas") or [])} for c in chans if c.get("ideas") and not c.get("paused")],
            "diary": [{**x, "title": name(x["channel"], x.get("video"))} for x in reversed((co.get("diary") or [])[-30:]) if x["channel"] in names and not (n and (x["what"], x["channel"]) == (n["what"], n["channel"]))]}


# --- the buttons ---
def open_channel(i):
    k = kit(i)
    if i not in channels.names():
        channels.new(i, k["name"], in_short(k), k["look"], k["idea"], "English", kind="film")
        for f in (film.KIT/f"first-{i}").glob("*.json"): shutil.copy2(f, meme.channel_dir(i)/"queue"/f.name)      # the first video is written already
    follow(k)


def in_short(k):
    p = k["about"].split("\n\n"); return k["line"]+". "+" ".join(p[min(1, len(p)-1)].split())[:380]


def follow(k):
    """The makers read channel.json, so every change of the kit goes there too. Finished videos stay as they are."""
    if not brands.made(k["id"]): return
    f = meme.channel_dir(k["id"])/"channel.json"
    brain.write(f, {**json.loads(f.read_text()), "kit": k["id"], "name": k["name"], "about": in_short(k), "look": k["look"], "idea": k["idea"], "format": k["format"], "tags": k["tags"]})


def do(what, q):
    if what == "begin": i = str(q.get("kit")); brands.aside(i, False); return {}
    k, s = kit(str(q.get("kit"))), state(); m = mine(s, k["id"])
    if what == "tick":
        i = str(q["id"])
        if not re.fullmatch(r"[a-z0-9_-]{1,60}", i): raise ValueError("Unknown step.")
        m["done"].pop(i, None) if q.get("on") is False else m["done"].__setitem__(i, now().date().isoformat())
    elif what == "start":
        d = str(q["date"]); day(d); m["start"] = d
    elif what == "edit": follow(brands.save(k["id"], q["fields"])); return {}
    elif what == "reset": brands.reset(k["id"]); follow(kit(k["id"])); return {}
    elif what == "aside":
        if brands.made(k["id"]): raise ValueError("This channel already has its own folder with videos. Pause it instead.")
        brands.aside(k["id"], True); return {}
    elif what == "remove": brands.remove(k["id"]); s.pop(k["id"], None)
    elif what == "open": open_channel(k["id"]); m["done"]["open"] = now().date().isoformat()
    else: raise ValueError("Unknown button.")
    FILE.parent.mkdir(exist_ok=True); brain.write(FILE, s)
    return {}


# --- the kit as a folder ---
def sheet(k):
    d, long = day(k["start"]), k["format"] == "film"
    dates = [d+datetime.timedelta(days=k["every"]*n) for n in range(6)]
    rule = lambda t: f"\n{t}\n"
    return "\n".join([rule("NAME"), k["name"], rule("HANDLE (YouTube and TikTok; looked free on December 23, 2026)"), "@"+k["handle"], rule("YOUTUBE DESCRIPTION"), k["about"], rule("TIKTOK BIO"), k["bio"],
                      rule("YOUTUBE KEYWORDS"), ", ".join(k["words"]), rule("YOUTUBE SETTINGS"), f"Country: United States. Language: English. Made for kids: No. Category: {k['category']}.",
                      rule("PICTURES"), "profile_picture.png for YouTube and TikTok. youtube_banner.jpg for YouTube.",
                      rule("STEPS"), *[f"{n}. {t}. {how} {link}".rstrip() for n, (_, t, how, link) in enumerate(SETUP, 1)],
                      rule("SCHEDULE"), ("One long film and one Short" if long else "One Short")+" "+brands.EVERY[k["every"]].lower()+(f", {d:%A} at {k['time']} Central" if k["every"] >= 7 else f", at {k['time']} Central")+". The Short also goes to TikTok."+(f" Between the films: a one minute video {brands.MINI[mini(k)].lower()}, for Shorts and TikTok." if mini(k) else ""), *[f"{x:%A, %B} {x.day}, {x.year}" for x in dates],
                      rule("FIRST TEN IDEAS (questions only; the agents check the facts before a script is written)"), *[f"{n}. {x}" for n, x in enumerate(k["ideas"], 1)],
                      rule("GROWTH PLAN"), "Weeks 1 to 4, learn: keep every date. Change only one thing at a time.", "Weeks 5 to 12, repeat: make more of the two videos that people watched longest.", "Week 12, decide: keep, change or stop, from the numbers.", *["- "+x for x in k["plan"]]])+"\n"


def pack(to):
    to = Path(to)
    for n, k in enumerate(kits(), 1):
        d = to/f"{n}_{k['name'].replace(' ', '-')}"; d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(brands.art(k["id"], "profile"), d/"profile_picture.png"); shutil.copy2(brands.art(k["id"], "banner"), d/"youtube_banner.jpg"); (d/"channel_texts_and_plan.txt").write_text(sheet(k))
    return to


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["open"] and len(a) == 2: open_channel(a[1])
    elif a[:1] == ["pack"] and len(a) == 2: print(pack(a[1]))
    elif not a:
        import app
        for c in data([app.channel(n) for n in channels.names()])["channels"]:
            for x in c["todo"]: print(f"{x['by']}  {c['name']:22} {x['who']:4}  {x['text']}")
    else: print(__doc__)
