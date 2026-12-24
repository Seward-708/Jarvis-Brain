#!/usr/bin/env python3
"""Followers, views and watch hours of every channel, read once a day, so the owner never types them.

TikTok: the page that TikTok makes for showing a profile on other websites. No account and no key.
YouTube: with the owner's own sign-in (youtube.py). Subscribers and views come with every sign-in; watch hours and
"how much of it people watch" need the permission for YouTube Analytics too.

A number that cannot be read stays away, with the reason. Nothing is guessed, posted or changed on the sites.
"""
import datetime, json, re, time, urllib.error, urllib.parse, urllib.request

EMBED, DATA, REPORTS = "https://www.tiktok.com/embed/@", "https://www.googleapis.com/youtube/v3", "https://youtubeanalytics.googleapis.com/v2/reports"
SHORT = 180                                                    # seconds: YouTube counts upright videos up to three minutes as Shorts
AGAIN, RETRY = 20*3600, 2*3600


class Later(ValueError):
    """It did not work this time. The words are for the owner."""


def fetch(url, head=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", **(head or {})}), timeout=25) as r: return r.read(6_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        x = Later("The site is busy. It tries again in two hours." if e.code in (429, 500, 502, 503) else f"The site answered {e.code}. It tries again in two hours."); x.code, x.body = e.code, e.read(4000).decode("utf-8", "replace"); raise x from None
    except (OSError, ValueError): raise Later("No answer. It tries again in two hours.") from None


# --- TikTok ---
def tiktok(handle, get=fetch):
    lost = Later(f"I see no account @{handle}. If yours has another name, change the handle under Edit.")
    try: t = get(EMBED+urllib.parse.quote(handle))
    except Later as e:
        if getattr(e, "code", 0) in (400, 404): raise lost from None
        raise
    m = re.search(r'<script id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', t, re.S)
    try: d = next(v for k, v in json.loads(m[1])["source"]["data"].items() if k.lower().startswith("/embed/@"))
    except (TypeError, KeyError, ValueError, StopIteration): raise Later("TikTok changed its page. Tell Claude in the chat.") from None
    u = d.get("userInfo") or {}
    if d.get("isError") or str(u.get("uniqueId", "")).lower() != handle.lower() or not isinstance(u.get("followerCount"), int): raise lost
    return {"fans": u["followerCount"], "videos": [{"id": str(v["id"]), "text": str(v.get("desc") or ""), "views": int(v.get("playCount") or 0)} for v in d.get("videoList") or [] if v.get("id")]}


# --- YouTube ---
def seconds(t):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", t or ""); return sum(int(x or 0)*n for x, n in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def youtube(token, today, get=fetch):
    head = {"Authorization": "Bearer "+token}
    ask = lambda base, **q: json.loads(get(base+"?"+urllib.parse.urlencode(q), head))
    c = (ask(DATA+"/channels", part="statistics,contentDetails", mine="true").get("items") or [None])[0]
    if not c: raise Later("This Google account has no YouTube channel yet.")
    ids, page = [], ""
    for _ in range(10):                                        # 500 videos are enough
        try: r = ask(DATA+"/playlistItems", part="contentDetails", playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=50, **({"pageToken": page} if page else {}))
        except Later as e:
            if getattr(e, "code", 0) == 404: break             # a channel without videos has no list yet
            raise
        ids += [x["contentDetails"]["videoId"] for x in r.get("items") or []]; page = r.get("nextPageToken")
        if not page: break
    vs = {}
    for n in range(0, len(ids), 50):
        for v in ask(DATA+"/videos", part="snippet,contentDetails,statistics", id=",".join(ids[n:n+50]), maxResults=50).get("items") or []:
            vs[v["id"]] = {"id": v["id"], "text": v["snippet"]["title"], "short": seconds(v["contentDetails"].get("duration")) <= SHORT, "views": int(v["statistics"].get("viewCount", 0)), "since": v["snippet"]["publishedAt"][:10]}
    out = {"fans": None if c["statistics"].get("hiddenSubscriberCount") else int(c["statistics"]["subscriberCount"]), "videos": list(vs.values()), "hours": None, "shorts": None, "why": ""}
    def report(start, what):
        r = ask(REPORTS, ids="channel==MINE", startDate=start, endDate=today.isoformat(), dimensions="video", metrics=what, sort="-"+what.split(",")[0], maxResults=200)
        return {x[0]: x[1:] for x in r.get("rows") or []}
    try:
        ago = lambda n: (today-datetime.timedelta(days=n)).isoformat()
        out["hours"] = round(sum(x[0] for i, x in report(ago(365), "estimatedMinutesWatched").items() if i in vs and not vs[i]["short"])/60)
        out["shorts"] = sum(x[0] for i, x in report(ago(90), "views").items() if i in vs and vs[i]["short"])
        if vs:
            for i, x in report(min(v["since"] for v in vs.values()), "views,averageViewPercentage").items():
                if i in vs: vs[i]["watched"] = round(x[1], 1)
    except Later as e:
        if getattr(e, "code", 0) not in (400, 401, 403): raise
        out["why"] = "Watch hours need one more permission: switch on the YouTube Analytics API in your Google project, then sign in again."
    return out


# --- what the days add up to ---
def grown(days, today, back):
    """Views of the last days: today's sum less the sum from before. A channel that is younger than that counts from zero."""
    old = max((d for d in days if d <= (today-datetime.timedelta(days=back)).isoformat()), default=None)
    return max(0, days[max(days)]-(days[old] if old else 0)) if days else None


def match(got, videos, site):
    """Which of our videos is this? By its link, else by its words."""
    low = lambda t: re.sub(r"\W+", " ", str(t or "").lower()).strip()
    for v in videos:
        if got["id"] in str((v.get({"film": "yt", "youtube": "ys"}.get(site, "")) or {}).get("link") or ""): return v["id"]      # it went up with the owner's own sign-in
        if got["id"] in str((((v.get("plan") or {}).get("sites") or {}).get(site) or {}).get("link") or ""): return v["id"]
    t = low(got["text"])
    for v in videos:
        if site not in (v.get("posted") or {}): continue
        w = low(v.get("description") if site == "tiktok" else v.get("title"))
        if w and (t == w if site != "tiktok" else len(w) > 15 and t.startswith(w[:60])): return v["id"]
    return ""


def due(a, at=None):
    """Once a day. After a failure again in two hours."""
    a = a or {}; return (at or time.time())-a.get("tried", 0) > (RETRY if a.get("why") and not a.get("half") else AGAIN)
