#!/usr/bin/env python3
"""Tests the numbers that come in by themselves, with a pretend TikTok and a pretend YouTube. Nothing here asks the real sites."""
import datetime, json, os, shutil, sys, tempfile, time, types, urllib.parse
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="counttest_")); S = T/"studio/memes"
shutil.copytree(Path(__file__).resolve().parent, S, ignore=shutil.ignore_patterns("work", "ready-to-post", "results.csv", "config.local.json", "__pycache__", ".film", ".hear", ".app-venv", "hubble-whole*"))
sys.path.insert(0, str(S)); os.chdir(S); os.environ.pop("MEME_CHANNEL", None); os.environ["HOME"] = str(T)
import app, channels, counts, growth, meme
res = []
def ok(name, cond, info=""): res.append(bool(cond)); print(("PASS  " if cond else "FAIL  ")+name+("" if cond else f"\n      {str(info)[-600:]}"))
def why(f, *a):
    try: f(*a)
    except ValueError as e: return str(e)
    return ""
def page(who, fans, *videos, wrong=False): return '<html><script id="__FRONTITY_CONNECT_STATE__" type="application/json">'+json.dumps({"source": {"data": {"/embed/@"+who: {"isError": wrong, "userInfo": {"uniqueId": who, "followerCount": fans}, "videoList": [{"id": str(i), "desc": t, "playCount": n} for i, t, n in videos]}}}})+"</script></html>"
def refuse(code):
    x = counts.Later("The site is busy. It tries again in two hours."); x.code = code; x.body = ""; raise x
class Tube:
    """Answers like Google does. deny = the permission for Analytics is missing."""
    def __init__(s, deny=False, videos=(), hidden=False): s.deny, s.v, s.hidden, s.asked = deny, videos, hidden, []
    def __call__(s, url, head=None):
        u = urllib.parse.urlsplit(url); q = dict(urllib.parse.parse_qsl(u.query)); s.asked.append((u.path, q)); p = u.path
        assert head == {"Authorization": "Bearer key-1"}
        if p.endswith("/channels"): return json.dumps({"items": [{"statistics": {"subscriberCount": "321", "hiddenSubscriberCount": s.hidden}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        if p.endswith("/playlistItems"):
            n = int(q.get("pageToken", 0)); return json.dumps({"items": [{"contentDetails": {"videoId": v[0]}} for v in s.v[n:n+50]], **({"nextPageToken": str(n+50)} if len(s.v) > n+50 else {})}) if s.v else refuse(404)
        if p.endswith("/videos"):
            assert q["id"].count(",") < 50
            return json.dumps({"items": [{"id": v[0], "snippet": {"title": v[1], "publishedAt": "2027-01-08T23:00:00Z"}, "contentDetails": {"duration": v[2]}, "statistics": {"viewCount": str(v[3])}} for v in s.v if v[0] in q["id"].split(",")]})
        if s.deny: refuse(403)
        return json.dumps({"rows": [[v[0], *({"estimatedMinutesWatched": [v[4]], "views": [v[3]], "views,averageViewPercentage": [v[3], v[5]]}[q["metrics"]])] for v in s.v]})
today = datetime.date(2027, 2, 1)
VS = [("f1", "Why Was Hubble Blurry?", "PT12M5S", 1000, 6000, 41.234), ("s1", "One minute of rust", "PT59S", 5000, 900, 88.0), ("s2", "Three minutes", "PT3M", 700, 60, 120.5), ("f2", "Just a film", "PT3M1S", 10, 30, 20)]
try:
    t = counts.tiktok("theleastbraveman", lambda u: page("theleastbraveman", 1234, (7, "Why the wall stopped", 500)) if u.endswith("/embed/@theleastbraveman") else "")
    ok("TikTok: followers and the views of each video", t == {"fans": 1234, "videos": [{"id": "7", "text": "Why the wall stopped", "views": 500}]}, t)
    ok("TikTok: no such account says so, and what to do", "no account @x" in why(counts.tiktok, "x", lambda u: refuse(400)) and "Edit" in why(counts.tiktok, "x", lambda u: page("x", 5, wrong=True)))
    ok("TikTok: another account's page is never taken for ours", "no account @mine" in why(counts.tiktok, "mine", lambda u: page("other", 99)))
    ok("TikTok: a changed page is a clear message, a busy site another", "changed its page" in why(counts.tiktok, "x", lambda u: "<html>new</html>") and "busy" in why(counts.tiktok, "x", lambda u: refuse(429)))
    ok("lengths are read right", [counts.seconds(x) for x in ("PT59S", "PT3M1S", "PT1H2M", "P1DT1S", "", "x")] == [59, 181, 3720, 86401, 0, 0])
    y = counts.youtube("key-1", today, Tube(videos=VS)); ok("YouTube: subscribers, watch hours of long films only, views of Shorts only", (y["fans"], y["hours"], y["shorts"], y["why"]) == (321, 100, 5700, ""), y)
    ok("YouTube: how much people watch comes with each video", {v["id"]: (v["short"], v["watched"]) for v in y["videos"]} == {"f1": (False, 41.2), "s1": (True, 88.0), "s2": (True, 120.5), "f2": (False, 20)}, y["videos"])
    y = counts.youtube("key-1", today, Tube(deny=True, videos=VS)); ok("without the second permission the rest still comes, and it says what is missing", y["fans"] == 321 and y["hours"] is None and "Watch hours need one more permission" in y["why"] and y["videos"][0]["views"] == 1000, y)
    y = counts.youtube("key-1", today, Tube(hidden=True)); ok("a new channel without videos is no error, and a hidden number is not zero", y["videos"] == [] and y["fans"] is None and y["hours"] == 0, y)
    big = Tube(videos=[(f"v{n}", f"t{n}", "PT50S", 1, 1, 50) for n in range(120)]); ok("more than one page of videos", len(counts.youtube("key-1", today, big)["videos"]) == 120)
    ok("the views of the last days", counts.grown({"2027-01-01": 100, "2027-01-20": 300, "2027-02-01": 900}, today, 30) == 800 and counts.grown({"2027-01-20": 300, "2027-02-01": 900}, today, 30) == 900 and counts.grown({}, today, 30) is None)
    now = 1e9; ok("once a day, and after a failure in two hours", counts.due({}, now) and not counts.due({"tried": now-3600*3}, now) and counts.due({"tried": now-3600*21}, now) and counts.due({"tried": now-3600*3, "why": "x"}, now) and not counts.due({"tried": now-3600*3, "why": "x", "half": True}, now))
    vs = [{"id": "wall", "title": "Why Was the Great Wall Built in Pieces?", "description": "Rome tried three times and built two walls. A soldier tells you.", "posted": {"tiktok": "2027-01-27", "youtube": "2027-01-27"}}, {"id": "new", "title": "Not out yet", "posted": {}}, {"id": "linked", "title": "z", "plan": {"sites": {"tiktok": {"link": "https://www.tiktok.com/@x/video/777"}}}}]
    m = lambda i, t, s: counts.match({"id": i, "text": t}, vs, s)
    ok("a video on the site finds our video: by link, by text, or not at all", (m("777", "", "tiktok"), m("1", "Rome tried three times, and built two walls! A soldier tells you. #history", "tiktok"), m("2", "why was the great wall built in pieces?", "youtube"), m("3", "Not out yet", "youtube"), m("4", "Why Was the Great Wall", "youtube")) == ("linked", "wall", "wall", "", ""))
    # the whole way: the sites, the app, the page
    growth.do("open", {"kit": "history"}); day = {"d": "2027-01-27"}; growth.now = lambda: datetime.datetime.fromisoformat(day["d"]+"T10:00:00")
    q = {**json.loads((S.parent/"channels/history/queue/scotland.json").read_text())}; w = S.parent/"channels/history/work/scotland"; w.mkdir(parents=True, exist_ok=True); (w/"posted.json").write_text('{"tiktok": "2027-01-27", "youtube": "2027-01-27"}')
    calls = []; TT = {"fans": 40, "views": 900}; real_tt, real_yt = counts.tiktok, counts.youtube
    counts.tiktok = lambda h: calls.append(h) or real_tt(h, lambda u: page(h, TT["fans"], (71, q["description"], TT["views"])))
    app.read_numbers(); ok("before the owner made the account nothing is read: the name may be somebody else's", calls == [])
    growth.do("tick", {"kit": "history", "id": "tt"}); app.read_numbers(); st = growth.state()["history"]
    ok("after the tick TikTok is read under the channel's own name", calls == ["theleastbraveman"] and st["counts"] == [{"date": "2027-01-27", "tt_fans": 40, "tt_views": 900}], st)
    app.read_numbers(); ok("not twice on one day", len(calls) == 1)
    ok("pressing the button again and again does not bother the site", "Wait two minutes" in " ".join(app.read_numbers("history")) and len(calls) == 1)
    def later(d):
        day["d"] = d; s = growth.state()
        for a in s["history"]["auto"].values(): a["tried"] = 0
        growth.brain.write(growth.FILE, s)
    app.youtube = types.SimpleNamespace(**{k: v for k, v in vars(app.youtube).items() if k not in ("ready", "token")}, ready=lambda n: n == "history", token=lambda n: "key-1"); tube = Tube(videos=[("yt1", q["title"], "PT60S", 5000, 900, 72.0)]); counts.youtube = lambda k, d: real_yt(k, d, tube)
    later("2027-01-28"); TT.update(fans=55, views=1500); app.read_numbers(); st = growth.state()["history"]
    ok("the next day has its own line, with YouTube too", st["counts"][-1] == {"date": "2027-01-28", "tt_fans": 55, "tt_views": 1500, "yt_subs": 321, "yt_shorts": 5000, "yt_hours": 0} and len(st["counts"]) == 2, st["counts"])
    rows = lambda: [x.split(",")[1:] for x in (S.parent/"channels/history/results.csv").read_text().split()[1:]]
    ok("what people watched reaches the brain by itself", rows() == [["scotland", "youtube", "5000", "72.0"]], rows()); later("2027-01-29"); app.read_numbers(); ok("one line a week for each video, not one a day", len(rows()) == 1)
    app.use("history"); c = {"id": "history", "videos": [app.one(i) for i in meme.ids()], "views": [], "numbers": app.numbers(), "paused": False}; app.use(app.meme.CATS)
    g = next(x for x in growth.data([c])["channels"] if x["id"] == "history"); ok("the page shows both sites, and no invented percent for TikTok", {(x["video"], x["site"], x["views"], x["watched"]) for x in g["videos"]} == {("scotland", "youtube", 5000, 72.0), ("scotland", "tiktok", 1500, None)}, g["videos"])
    counts.tiktok = lambda h: refuse(429); later("2027-01-30"); said = app.read_numbers("history"); st = growth.state()["history"]
    ok("a busy site is said, and the old number stays", "TikTok: The site is busy" in " ".join(said) and st["counts"][-2]["tt_fans"] == 55 and "tt_fans" not in st["counts"][-1] and "busy" in st["auto"]["tt"]["why"] and not st["auto"]["yt"]["why"], (said, st["counts"]))
    app.youtube.token = lambda n: (_ for _ in ()).throw(RuntimeError("secret-token-9")); later("2027-01-31"); app.read_numbers(); st = growth.state()["history"]
    ok("an unknown error shows no inside text", "did not work this time" in st["auto"]["yt"]["why"] and "secret" not in json.dumps(st))
    ok("no other channel was touched", all("counts" not in v or not v["counts"] for k, v in growth.state().items() if k != "history"))
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f"{sum(res)} of {len(res)} passed"); sys.exit(not all(res))
