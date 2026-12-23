#!/usr/bin/env python3
"""The Growth page: every channel's kit, schedule, follow-ups and growth plan. Channel Studio shows it at /growth.

  growth.py                 what is due today, for all channels
  growth.py open ID         makes the channel in Channel Studio, with its kit
  growth.py pack FOLDER     writes the kit of every channel into a folder

The plan comes from kits/kits.json, the state from the videos themselves. What only the owner knows (a tick, a follower number) is in work/growth.json.
It never approves, uploads or posts anything.
"""
import datetime, json, re, shutil, sys
from pathlib import Path
import brain, channels, meme

KITS = meme.HERE/"kits"
FILE = meme.HERE/"work/growth.json"
day = datetime.date.fromisoformat
now = datetime.datetime.now
GOALS = [("yt_subs", "YouTube subscribers", 500, 1000), ("yt_hours", "Watch hours of long films, last 365 days", 3000, 4000), ("yt_shorts", "Shorts views, last 90 days", 3_000_000, 10_000_000),
         ("tt_fans", "TikTok followers", None, 10_000), ("tt_views", "TikTok views, last 30 days", None, 100_000)]
STEPS = [("idea", 21, "Choose the idea"), ("made", 5, "Make and check the video"), ("yes", 3, "Watch it and say yes"), ("post", 0, "Put it online")]      # days before the date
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
    ("connect", "Connect it for uploads", "In Channel Studio, Settings. Only you sign in. Never give a password or a key to a chat.", ""),
]


def kits():
    names = brain.read(KITS/"names.json", {})
    out = json.loads((KITS/"kits.json").read_text())
    return [{**k, "name": names.get(k["id"], k["name"])} for k in out]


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


def slots(k, s, videos, upto):
    """The dates of a channel, each with the video that belongs to it. A video with an upload time keeps it; the others fill the free dates in order."""
    videos = [v for v in videos if v["state"] != "dropped"]
    fixed = sorted((v for v in videos if when(v)), key=when); rest = sorted((v for v in videos if not when(v)), key=lambda v: -STAGE.get(v["state"], 1))
    out, d, n = [], day(start(k, s)), 0
    dates = [when(v) for v in fixed]
    while d <= upto:
        near = next((v for v in fixed if abs((when(v)-d).days) <= k["every"]//2), None)
        if near: fixed.remove(near); out.append((when(near), near))
        else: out.append((d, None))
        d += datetime.timedelta(days=k["every"]); n += 1
    out = sorted(out+[(when(v), v) for v in fixed if when(v) <= upto], key=lambda x: x[0]); today = now().date()
    for j, (d, v) in enumerate(out):
        if v is None and rest and (d >= today or rest[0]["state"] == "posted"): out[j] = (d, rest.pop(0))
    return out


def moment(k, s, d, v):
    """One date, and what is missing for it."""
    have = STAGE.get(v["state"], 1) if v else 0
    need = {"idea": 1, "made": 2, "yes": 3, "post": 4}; today = now().date()
    steps = [{"id": i, "text": t, "by": (d-datetime.timedelta(days=b)).isoformat(), "done": have >= need[i]} for i, b, t in STEPS]
    left = next((x for x in steps if not x["done"]), None); ticks = s.get(k["id"], {}).get("done", {})
    after = [{"id": f"{v['id']}-{i}", "text": t, "by": (d+datetime.timedelta(days=n)).isoformat(), "done": f"{v['id']}-{i}" in ticks} for i, n, t in AFTER] if v and have == 4 else []
    return {"date": d.isoformat(), "time": k["time"], "kind": k["format"], "video": v and v["id"], "title": (v or {}).get("title") or (v or {}).get("caption") or "", "have": have, "steps": steps, "after": after,
            "late": bool(left and left["by"] < today.isoformat()), "next": left and left["text"]}


def ideas_left(k, videos):
    low = " ".join((v.get("title") or "")+" "+(v.get("caption") or "") for v in videos).lower()
    long = lambda x: {w for w in re.findall(r"[a-z]{5,}", x.lower())}-{"there", "their", "could", "without", "inside", "buried", "anyone"}
    return [x for x in k["ideas"] if not (long(x) and len(long(x) & long(low)) >= min(2, len(long(x))))]


def todo(k, s, moments, made):
    """What the owner has to do, and what the team has to do, with a day for each."""
    m, today, out = s.get(k["id"], {}), now().date(), []
    first = day(start(k, s)); soon = first-datetime.timedelta(days=21)
    if today >= soon or m.get("done"):
        for n, (i, t, how, link) in enumerate(SETUP):
            if not (i in m.get("done", {}) or i == "open" and made): out.append({"id": i, "who": "you", "text": t, "how": how, "link": link, "by": (first-datetime.timedelta(days=14 if i != "connect" else 7)).isoformat(), "kind": "setup"})
    for x in moments:
        left = next((q for q in x["steps"] if not q["done"]), None)
        if left and day(left["by"]) <= today+datetime.timedelta(days=7) and made:
            out.append({"id": "", "who": "you" if left["id"] in ("idea", "yes") else "team", "text": left["text"]+(f": {x['title']}" if x["title"] else ""), "how": f"For {x['date']}.", "link": "", "by": left["by"], "kind": "video", "video": x["video"]})
        for q in x["after"]:
            if not q["done"] and day(q["by"]) <= today: out.append({"id": q["id"], "who": "you", "text": f"{x['title']}: {q['text']}", "how": "", "link": "", "by": q["by"], "kind": "after", "video": x["video"]})
    last = (m.get("counts") or [{}])[-1].get("date")
    if today >= first and (not last or (today-day(last)).days >= 7): out.append({"id": "", "who": "you", "text": "Write in this week's followers and views", "how": "Two minutes, once a week. The graph and the goals use it.", "link": "", "by": (day(last)+datetime.timedelta(days=7) if last else first).isoformat(), "kind": "count"})
    return out


def phase(k, s):
    first, t = day(start(k, s)), now().date(); w = (t-first).days//7
    return {"week": w+1 if w >= 0 else 0, "days": (first-t).days, "decide": (first+datetime.timedelta(weeks=12)).isoformat(), "now": "start" if t < first else "learn" if w < 4 else "repeat" if w < 12 else "decide"}


def data(chans, weeks=16):
    s, today = state(), now().date(); upto, by = today+datetime.timedelta(weeks=weeks), {c["id"]: c for c in chans}; out = []
    for k in kits():
        c = by.get(k["id"]); v = (c or {}).get("videos") or []
        ms = [moment(k, s, d, x) for d, x in slots(k, s, v, upto) if x or d >= today]      # a date that went by empty is gone; nagging does not bring it back
        out.append({**{q: k[q] for q in ("id", "name", "handle", "line", "bio", "about", "category", "words", "tags", "format", "every", "time", "plan", "colors", "voice")}, "start": start(k, s), "made": bool(c), "paused": bool(c and c.get("paused")), "phase": phase(k, s),
                    "moments": ms, "todo": todo(k, s, ms, bool(c)), "ideas": ideas_left(k, v), "done": s.get(k["id"], {}).get("done", {}), "counts": s.get(k["id"], {}).get("counts", []), "views": (c or {}).get("views") or [], "numbers": (c or {}).get("numbers") or []})
    return {"today": today.isoformat(), "channels": out, "setup": [dict(zip(("id", "text", "how", "link"), x)) for x in SETUP], "goals": [dict(zip(("id", "text", "first", "full"), g)) for g in GOALS]}


# --- the buttons ---
def open_channel(i):
    k = kit(i)
    if i not in channels.names(): channels.new(i, k["name"], k["line"]+". "+" ".join(k["about"].split("\n\n")[1].split())[:380], k["look"], k["idea"], "English", kind="film")
    f = meme.channel_dir(i)/"channel.json"; brain.write(f, {**json.loads(f.read_text()), "kit": i, "format": k["format"], "tags": k["tags"]})


def do(what, q):
    k, s = kit(str(q.get("kit"))), state(); m = mine(s, k["id"])
    if what == "tick":
        i = str(q["id"])
        if not re.fullmatch(r"[a-z0-9_-]{1,60}", i): raise ValueError("Unknown step.")
        m["done"].pop(i, None) if q.get("on") is False else m["done"].__setitem__(i, now().date().isoformat())
    elif what == "count":
        row = {"date": now().date().isoformat()}
        for g, *_ in GOALS:
            t = re.sub(r"[,\s]", "", str(q.get(g) or ""))
            if t:
                if not re.fullmatch(r"\d{1,12}(\.\d+)?", t): raise ValueError("Write only numbers, for example 1250.")
                row[g] = round(float(t))
        if len(row) == 1: raise ValueError("Write at least one number.")
        old = [x for x in m["counts"] if x["date"] != row["date"]]; same = next((x for x in m["counts"] if x["date"] == row["date"]), {}); m["counts"] = old+[{**same, **row}]
    elif what == "start":
        d = str(q["date"]); day(d); m["start"] = d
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
                      rule("SCHEDULE"), ("One long film and one Short" if long else "One Short")+(" every week" if k["every"] == 7 else " every two weeks")+f", {d:%A} at {k['time']} Central. The Short also goes to TikTok.", *[f"{x:%A, %B} {x.day}, {x.year}" for x in dates],
                      rule("FIRST TEN IDEAS (questions only; the agents check the facts before a script is written)"), *[f"{n}. {x}" for n, x in enumerate(k["ideas"], 1)],
                      rule("GROWTH PLAN"), "Weeks 1 to 4, learn: keep every date. Change only one thing at a time.", "Weeks 5 to 12, repeat: make more of the two videos that people watched longest.", "Week 12, decide: keep, change or stop, from the numbers.", *["- "+x for x in k["plan"]]])+"\n"


def pack(to):
    to = Path(to)
    for n, k in enumerate(kits(), 1):
        d = to/f"{n}_{k['name'].replace(' ', '-')}"; d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(KITS/f"art/{k['id']}-profile.png", d/"profile_picture.png"); shutil.copy2(KITS/f"art/{k['id']}-banner.jpg", d/"youtube_banner.jpg"); (d/"channel_texts_and_plan.txt").write_text(sheet(k))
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
