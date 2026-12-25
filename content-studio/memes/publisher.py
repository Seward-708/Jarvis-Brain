#!/usr/bin/env python3
"""The uploader. Sends videos that the owner approved to YouTube and TikTok through Buffer (free plan), at the time the owner chose.

  publisher.py connect      asks for the Buffer key and saves it on this Mac only
  publisher.py status       what is planned and what is out
  publisher.py when [time]  the exact time that next, now or a date means
  publisher.py run          sends, checks and reads views once (the company does this every 5 minutes)

It uploads only a video whose approval still fits the file and the text. It never sends a second time when it is not sure about
the first: then it looks in Buffer. Buffer holds the video until its time, so the Mac may sleep.
"""
import base64, contextlib, datetime, fcntl, filecmp, getpass, json, os, re, ssl, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import brain, channels, helper, meme

API, UPLOADS = "https://api.buffer.com", "https://uploads.buffer.com/uploads"
if os.environ.get("STUDIO_TEST_BUFFER", "").startswith("http://127.0.0.1:"):
    API = os.environ["STUDIO_TEST_BUFFER"]; UPLOADS = API+"/uploads"
KEYS = Path(os.environ.get("STUDIO_KEYS") or Path.home()/".config/channel-studio")
KEY, ACCOUNTS, PAUSE, NOTES = KEYS/"buffer.key", KEYS/"accounts.json", KEYS/"pause", KEYS/"uploads.json"
LABEL = {"youtube": "YouTube", "tiktok": "TikTok"}
now = lambda: datetime.datetime.now().astimezone().replace(microsecond=0)
when = lambda t: datetime.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone()
words = lambda t: f"{when(t):%a, %b %-d, %-I:%M %p}"


class Refused(ValueError):
    """Buffer answered and said no: nothing was sent."""


class Unclear(Refused):
    """Something stands in Buffer at that time, and I can not tell whether it is ours."""


class Unsure(ValueError):
    """No clear answer: it may or may not have arrived."""


class Wait(Unsure):
    """Buffer takes nothing at the moment, and surely nothing was sent. The video stays planned and goes on by itself.
    kind: key (it does not take the key), full (no room for more waiting videos), account (it does not show the account)."""
    def __init__(self, text, kind="key"): super().__init__(text); self.kind = kind


BAD_KEY = "Buffer does not take your key. Paste a new one in Settings."
NO_ROOM = "Buffer has no room for more waiting videos right now. This one follows by itself."
ROUND = {"on": False, "key": False, "waits": {}}      # one round of run(): when the key was refused once, Buffer is not asked again in this round


def notes(**new):
    """What to remember about Buffer: rest (accounts without room, until when), told (messages of today), looked (the last look at the accounts), lost (look again soon)."""
    x = {"rest": {}, "told": {}, "looked": 0, "lost": False, **meme.read(NOTES), **new}
    if new: meme.keep(NOTES, json.dumps(x), private=True)
    return x


def once(kind, text, say):
    """One message a day about the same thing, not one for each video and each round."""
    told = notes()["told"]
    if time.time()-told.get(kind, 0) > 86400: notes(told={**told, kind: time.time()}); say(text)


def no_key():
    if ROUND["on"]: ROUND["key"] = True
    return Wait(BAD_KEY)


def quiet(seconds):
    """The free plan has a limit per day: ask nothing for a while, then go on by itself."""
    meme.keep(PAUSE, str(time.time()+min(86400, max(900, seconds)))); return Unsure("Buffer's free limit is reached. It goes on by itself later.")


def pause():
    try: return float(PAUSE.read_text() or 0)
    except (OSError, ValueError): return 0


def use(n):
    meme.CHANNEL, meme.ROOT = n, meme.channel_dir(n)
    meme.QUEUE, meme.WORK, meme.READY = (meme.ROOT/x for x in ("queue", "work", "ready-to-post"))


@contextlib.contextmanager
def alone(wait=True):
    f = meme.HERE/"work/publish.lock"
    f.parent.mkdir(exist_ok=True)
    with open(f, "w") as h:
        fcntl.flock(h, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        yield


# --- Buffer ---
def http(url, body, key, **headers):
    if ROUND["key"]: raise Wait(BAD_KEY)
    if time.time() < pause(): raise Unsure("Buffer's free limit is reached. It goes on by itself later.")
    r = urllib.request.Request(url, body, {"Authorization": "Bearer "+key, "User-Agent": "Mozilla/5.0", **headers})
    safe = ssl.create_default_context()
    if Path("/etc/ssl/cert.pem").exists():
        safe.load_verify_locations("/etc/ssl/cert.pem")      # some Pythons on a Mac come without any certificates
    handlers = [urllib.request.ProxyHandler({})] if url.startswith("http://127.0.0.1") else [urllib.request.HTTPSHandler(context=safe)]
    try:
        with urllib.request.build_opener(*handlers).open(r, timeout=600 if url == UPLOADS else 60) as h:
            return json.loads(h.read())
    except urllib.error.HTTPError as e:
        t = e.read().decode(errors="replace").replace(key, "[key]")[:300]
        if e.code in (401, 403): raise no_key()
        if e.code == 429: wait = e.headers.get("Retry-After") or ""; raise quiet(int(wait) if wait.isdigit() else 3600)
        raise (Refused if e.code < 500 else Unsure)(f"Buffer error {e.code}: {t}")
    except (OSError, ValueError) as e:
        raise Unsure(f"Buffer did not answer: {e}")


def gql(query, variables=None, key=None):
    key = key or (KEY.read_text().strip() if KEY.exists() else "")
    if not key:
        raise Refused("Buffer is not connected yet.")
    r = http(API, json.dumps({"query": query, "variables": variables or {}}).encode(), key, **{"Content-Type": "application/json"})
    if r.get("errors") or not r.get("data"):
        bad = [e for e in r.get("errors") or [] if isinstance(e, dict)]; said = "; ".join(str(e.get("message")) for e in bad)[:300]; codes = " ".join(str((e.get("extensions") or {}).get("code")) for e in bad).upper()
        if re.search(r"UNAUTH|FORBIDDEN", codes): raise no_key()
        if "RATE_LIMIT" in codes: raise quiet(3600)
        if not bad or re.search(r"UNEXPECTED|INTERNAL", codes): raise Unsure(f"Buffer gave no clear answer. {said}".strip())      # it may have arrived all the same
        raise Refused("Buffer said: "+said)
    return r["data"]


def accounts(key):
    """The YouTube and TikTok accounts that Buffer shows. off: Buffer lost its connection to this one."""
    return [{"id": c["id"], "org": o["id"], "site": c["service"], "name": c["displayName"] or c["name"], **({"off": True} if c["isDisconnected"] else {})}
            for o in gql("query { account { organizations { id } } }", key=key)["account"]["organizations"]
            for c in gql("query($i: ChannelsInput!) { channels(input: $i) { id name displayName service isDisconnected } }", {"i": {"organizationId": o["id"]}}, key)["channels"] if c["service"] in meme.SITES]


def remember(seen):
    """Joins the answer of Buffer with the list that is here. An empty answer changes nothing, and an account that serves a channel here stays in the list,
    with the note "off" as long as Buffer does not show it. The owner's choice is never changed."""
    old, live = brain.read(ACCOUNTS, []), [a for a in seen if not a.get("off")]; chosen = {i for n in channels.names() for i in targets(n).values()}
    both = live+[{**a, **({"off": True} if seen else {})} for a in old if a["id"] not in [x["id"] for x in live] and (not seen or a["id"] in chosen)]
    if both != old: meme.keep(ACCOUNTS, json.dumps(both, indent=1, ensure_ascii=False))
    notes(looked=time.time(), lost=not live or any(a.get("off") for a in both))
    if len(channels.names()) == 1:             # with one channel here and one account there, nothing has to be asked
        n = channels.names()[0]; was = brain.read(meme.channel_dir(n)/"work/upload.json", {})
        for s in meme.SITES:
            of = [a for a in live if a["site"] == s]
            if len(of) == 1 and s not in was: choose(n, s, of[0]["id"])
    return live, [a for a in live if a["id"] not in [x["id"] for x in old]]


def connect(key):
    key = key.strip()
    if not re.fullmatch(r"[\w.~+/=-]{20,2000}", key):
        raise ValueError("That does not look like a Buffer key. Copy the whole key.")
    seen = accounts(key)
    KEYS.mkdir(parents=True, exist_ok=True, mode=0o700)
    meme.keep(KEY, key, private=True)
    notes(rest={}, told={k: v for k, v in notes()["told"].items() if k != "key"})
    return remember(seen)[0]


def look_again(say=None):
    """Asks Buffer for the accounts with the key that is saved here, and returns the list. A fault leaves everything as it is, and it is asked again in an hour."""
    notes(looked=time.time(), lost=True)
    live, new = remember(accounts(None))
    if new and say:
        free = [a for a in new if not any(a["id"] in targets(n).values() for n in channels.names())]
        say(f"I found {' and '.join(LABEL[a['site']]+': '+a['name'] for a in new)} at Buffer."+(" Choose in Settings which channel it belongs to." if free else " It is connected now."))
    return [a for a in brain.read(ACCOUNTS, []) if not a.get("off")]


def choose(n, site, ident):
    """Which account belongs to this channel. One account never serves two channels."""
    if site not in meme.SITES or ident and not any(a["id"] == ident and a["site"] == site for a in brain.read(ACCOUNTS, [])):
        raise ValueError("That account is not in Buffer.")
    if ident and any(targets(x).get(site) == ident for x in channels.names() if x != n):
        raise ValueError("That account already belongs to another channel here.")
    f = meme.channel_dir(n)/"work/upload.json"
    f.parent.mkdir(exist_ok=True)
    brain.write(f, {**brain.read(f, {}), site: ident})


def targets(n):
    t = brain.read(meme.channel_dir(n)/"work/upload.json", {})
    return {s: t[s] for s in meme.SITES if t.get(s)}


def ready(n):
    """One connected account is enough: the free plan takes three accounts, and two channels on both sites are four. The rest goes up another way."""
    return KEY.exists() and bool(targets(n))


# --- when ---
def times(n):
    return brain.read(meme.channel_dir(n)/"work/times.json", ["18:00"])


def set_times(n, text):
    t = sorted({f"{int(h):02d}:{m}" for h, m in re.findall(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b", text)})
    if not t:
        raise ValueError("Write times like 12:00, 18:00.")
    if len(t) > 2:
        raise ValueError("Choose at most 2 times a day. Buffer's free plan puts 2 videos a day on YouTube.")
    f = meme.channel_dir(n)/"work/times.json"; f.parent.mkdir(exist_ok=True)
    brain.write(f, t)


def plan(i):
    return brain.read(meme.WORK/i/"publish.json", {})


def save(i, p):
    meme.keep(meme.WORK/i/"publish.json", json.dumps(p, indent=1, ensure_ascii=False))      # on the disk before the next request goes out


def next_time():
    """The next free time of this channel. The current channel must be chosen with use()."""
    taken = {when(p["at"]) for i in meme.ids() for p in (plan(i), *plan(i).get("sites", {}).values(), *(brain.read(meme.WORK/i/x, {}) for x in ("youtube.json", "youtube-short.json"))) if p.get("at")}
    for d in range(200):
        for t in times(meme.CHANNEL):
            day = now()+datetime.timedelta(days=d)
            at = datetime.datetime(day.year, day.month, day.day, int(t[:2]), int(t[3:])).astimezone()
            if at > now()+datetime.timedelta(minutes=10) and at not in taken:
                return at.isoformat()
    raise ValueError("No free time was found.")


def time_of(text):
    """next, now, or a local date and time like 2026-12-24 18:00"""
    t = str(text or "next").strip()
    if t == "next":
        return next_time()
    if t == "now":
        return (now()+datetime.timedelta(minutes=4)).isoformat()
    try:
        at = datetime.datetime.fromisoformat(t).astimezone()
    except ValueError:
        raise ValueError("Write the time like 2026-12-24 18:00.")
    if not now()+datetime.timedelta(minutes=3) <= at <= now()+datetime.timedelta(days=180):
        raise ValueError("Choose a time from 3 minutes from now up to 6 months.")
    return at.isoformat()


def has(i, site):
    """Is this video at Buffer for this place, or may it be? A crash or a lost answer counts as yes."""
    if meme.torn(meme.WORK/i/"publish.json"): return True
    s = plan(i).get("sites", {}).get(site) or {}
    return bool(s) and s["state"] != "stopped"


def own(i):
    """Its upright video goes to YouTube with the owner's own sign-in (youtube.py)."""
    return (meme.WORK/i/"youtube-short.json").exists()


def open_(i, skip=()):
    """The places that Buffer can still take for this video."""
    out = meme.posted(i)
    return {s: c for s, c in targets(meme.CHANNEL).items() if s not in out and s not in skip and not (s == "youtube" and own(i))} if ready(meme.CHANNEL) else {}


def schedule(i, at, skip=()):
    """Called only with the owner's yes. The upload itself runs right after, in the background. skip: places that go another way."""
    if not meme.approved(i) or not (meme.READY/i).exists():
        raise ValueError("Not approved, or it changed after your yes.")
    if meme.broken(i): raise ValueError(meme.broken(i))
    if not ready(meme.CHANNEL):
        raise ValueError("Uploads are not connected yet.")
    if any(s.get("post") or s["state"] != "new" for s in plan(i).get("sites", {}).values()):
        raise ValueError("It is already planned. Stop that upload first.")
    sites = {s: {"state": "new", "channel": c} for s, c in open_(i, skip).items()}
    if not sites:
        raise ValueError("It is already out everywhere Buffer can post for this channel.")
    save(i, {"at": at, "print": meme.fingerprint(i), "sites": sites})


# --- the work ---
def body(i, s, at, asset):
    m = meme.load(i)
    if m.get("kind") == "film": m = m["short"]            # Buffer takes the short; the owner uploads the long film on YouTube
    text, title = (re.sub(r"[<>]", "", m[k]).strip() for k in ("description", "title"))
    meta = {"youtube": {"title": title[:100], "categoryId": "24", "privacy": "public", "madeForKids": False, "isAiGenerated": True, "type": "short"}} if s["site"] == "youtube" else {"tiktok": {"isAiGenerated": True}}
    return {"channelId": s["channel"], "schedulingType": "automatic", "mode": "customScheduled", "dueAt": at, "text": text, "assets": [{"video": {"id": asset}}], "metadata": meta}


def upload(i, org):
    f, b64 = next((f for f in (meme.READY/i/f"{i}-short.mp4", meme.READY/i/f"{i}.mp4") if f.exists()), None), lambda t: base64.b64encode(t.encode()).decode()
    if not f or not filecmp.cmp(f, meme.WORK/i/("short.mp4" if f.name.endswith("-short.mp4") else "final.mp4"), shallow=False): raise Refused("The copy for the upload is not the video that you said yes to. Press Stop the upload, then say yes again.")
    data = f.read_bytes()
    if len(data) > 95e6:
        raise Refused("The file is larger than 95 MB.")
    a = http(UPLOADS, data, KEY.read_text().strip(), **{"Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream", "Upload-Length": str(len(data)),
             "Upload-Metadata": f"filename {b64(i+'.mp4')},organizationId {b64(org)}"})
    for k in range(12):
        if a.get("status") in ("ready", None):
            return a["id"]
        if a["status"] == "failed":
            raise Refused("Buffer could not read the video file.")
        time.sleep(min(60, 5*2**k))
        a = gql("query($o: OrganizationId!, $i: [AssetId!]!) { assets(input: {organizationId: $o, ids: $i}, first: 1) { edges { node { id status } } } }", {"o": org, "i": [a["id"]]})["assets"]["edges"][0]["node"]
    raise Unsure("Buffer is still working on the file.")


def look_for(s, org, at, text):
    """After a crash or a lost answer: is the post in Buffer? Returns its id, or None when it is surely not there."""
    t = when(at)
    d = gql("query($i: PostsInput!) { posts(input: $i, first: 100) { edges { node { id text } } } }", {"i": {"organizationId": org, "filter": {"channelIds": [s["channel"]],
            "dueAt": {"start": (t-datetime.timedelta(minutes=2)).isoformat(), "end": (t+datetime.timedelta(minutes=2)).isoformat()}}}})
    found = [e["node"] for e in d["posts"]["edges"]]
    same = next((x["id"] for x in found if (x["text"] or "").strip() == text), None)
    if found and not same:
        raise Unclear("I lost the answer, and Buffer has a post at that time that I do not recognise. Look in Buffer. Press Try again only if this video is not there.")
    return same


def send(i, say):
    p = plan(i)
    if own(i) and p["sites"].get("youtube", {}).get("state") == "new":      # it goes up with the own sign-in: never twice
        p["sites"].pop("youtube")
        if not p["sites"]: (meme.WORK/i/"publish.json").unlink(missing_ok=True); return
        save(i, p)
    for site in [k for k, s in p["sites"].items() if s["state"] == "new" and k in meme.posted(i)]:      # the owner has uploaded it there himself
        p["sites"].pop(site)
        if not p["sites"]: (meme.WORK/i/"publish.json").unlink(missing_ok=True); return
        save(i, p)
    if not any(s["state"] in ("new", "sending") or s["state"] == "planned" and when(at_buffer(s, p)) > now() for s in p["sites"].values()):
        return
    if meme.fingerprint(i) != p["print"] or not meme.approved(i): return gone(i, p, say)
    known = {a["id"]: a for a in brain.read(ACCOUNTS, [])}
    for site, s in p["sites"].items():
        if s["state"] not in ("new", "sending"):
            continue
        was = json.dumps(p)
        try:
            if s["state"] == "new" and (known.get(s["channel"]) or {"off": True}).get("off"):      # the owner may have chosen another account meanwhile
                s["channel"] = next((c for c in [targets(meme.CHANNEL).get(site)] if c in known and not known[c].get("off")), s["channel"])
            a = known.get(s["channel"]) or {"off": True}; org = a.get("org")
            if a.get("off") and (s["state"] == "new" or not org): raise Wait(f"Buffer does not show your {LABEL[site]} account any more. Connect it at Buffer again, or choose another one in Settings.", "account")
            text = body(i, {**s, "site": site}, p["at"], "")["text"]
            if s["state"] == "sending":
                if time.time()-s.get("tried", 0) < 900:
                    continue                            # a slow answer may still arrive there: look a little later
                s["post"] = look_for(s, org, at_buffer(s, p), text)
                s["state"] = "planned" if s["post"] else "new"
                if not s["post"]: s.pop("look", None); s.pop("tried", None)
                save(i, p)
            if s["state"] == "new":
                if notes()["rest"].get(s["channel"], 0) > time.time(): raise Wait(NO_ROOM, "full")
                soon, other = now()+datetime.timedelta(minutes=1), any(x.get("post") for x in p["sites"].values())
                if when(p["at"]) < soon and not other:
                    p["at"] = next_time(); p["moved"] = True; save(i, p)
                s.pop("at", None)
                if meme.fingerprint(i, fresh=True) != p["print"]: return gone(i, p, say)      # the whole file is read again right before it goes up
                if time.time()-p.get("sent_up", 0) > 20*3600: p["assets"] = {}      # after a long wait the file at Buffer may be gone
                asset = p.setdefault("assets", {}).get(org) or upload(i, org)
                if org not in p["assets"]: p["assets"][org] = asset; p["sent_up"] = time.time()
                if not meme.approved(i) or meme.fingerprint(i) != p["print"]: return gone(i, p, say)      # the upload took minutes, or the other place did: the yes must still count at this very moment
                if site in meme.posted(i): save(i, p); continue      # marked as uploaded by hand in these minutes: the next round takes this place out of the plan
                if when(p["at"]) < now()+datetime.timedelta(minutes=1):       # the upload was slow, or the other place already has it
                    s["at"] = next_time() if when(p["at"]) < now()-datetime.timedelta(hours=1) else (now()+datetime.timedelta(minutes=3)).isoformat()      # after a long wait it never goes out at some odd hour
                s.update(state="sending", tried=time.time()); save(i, p)      # written before the request: a crash can never lead to a second post
                try:
                    r = gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }", {"i": body(i, {**s, "site": site}, s.get("at") or p["at"], asset)})["createPost"]
                    if r["__typename"] == "LimitReachedError": notes(rest={**notes()["rest"], s["channel"]: time.time()+3600}); raise Wait(NO_ROOM, "full")
                    if r["__typename"] == "UnauthorizedError": raise no_key()
                except Wait:                            # a clear answer that nothing was sent: it waits for its turn
                    s["state"] = "new"; s.pop("tried"); raise
                if r["__typename"] == "UnexpectedError": raise Unsure("Buffer had a fault. I look there first, before I send it again.")
                if r["__typename"] != "PostActionSuccess":
                    raise Refused(r.get("message") or r["__typename"])
                s.update(state="planned", post=r["post"]["id"])
                if p.pop("moved", None): say(f"The Mac was off, or Buffer took nothing, at the time of {i}. New time: {words(p['at'])}.")
                elif s.get("at") and when(s["at"]) > now()+datetime.timedelta(minutes=10): say(f"{i} goes out on {LABEL[site]} later than planned: {words(s['at'])}.")
            s.pop("why", None)
        except Refused as e:
            s.update(state="error", why=str(e), unclear=isinstance(e, Unclear)); say(f"{LABEL[site]} did not take {i}: {e}")
        except Unsure as e:
            s["why"] = str(e)                              # the state stays; the next round looks again
            if isinstance(e, Wait): ROUND["waits"].setdefault(e.kind, set()).add(LABEL[site])
        if json.dumps(p) != was: save(i, p)
    if not meme.approved(i): return gone(i, p, say)      # taken back while Buffer was just answering
    if all(s["state"] == "planned" for s in p["sites"].values()) and not p.get("told"):
        p["told"] = True; save(i, p); say(f"{i} is with Buffer. It goes out on {' and '.join(LABEL[s] for s in p['sites'])}: {words(p['at'])}.")


def at_buffer(s, p):
    """The time under which Buffer has this post, when it arrived."""
    return s.get("look") or s.get("at") or p["at"]


def gone(i, p, say):
    """The yes does not count any more: nothing goes up, and what Buffer has is taken back."""
    try: stop(i)
    except ValueError as e:
        if not p.get("told_stop"):
            if plan(i): save(i, {**plan(i), "told_stop": True})
            say(f"{i}: {e}")
        return
    say(f"{i} {'changed after your yes' if (meme.WORK/i/'approval.json').exists() else 'has no yes any more'}, so I stopped its upload.")


ASK = "query($i: PostInput!) { post(input: $i) { id status externalLink error { message } metrics { type value } } }"


def check(i, say):
    """Is it out? And how many views does it have?"""
    p, changed = plan(i), False
    for site, s in p.get("sites", {}).items():
        age = (now()-when(p["at"])).total_seconds()
        # Buffer's free plan allows few requests a day, so new videos are looked at often and old ones rarely.
        pause = (43200 if age < 3*86400 else 86400 if age < 14*86400 else 7*86400) if s["state"] == "out" else 0 if age < 3600 else 3600
        if not s.get("post") or age < 0 or s["state"] == "error" or time.time()-s.get("read", 0) < pause or s["state"] == "out" and age > 40*86400:
            continue
        try:
            r = gql(ASK, {"i": {"id": s["post"]}})["post"]
        except Wait: continue                              # it is at Buffer already, and only the key has to come back
        except (Refused, Unsure) as e:
            s["why"] = str(e); s["read"] = time.time(); save(i, p); continue
        changed = True
        if r["status"] == "error":
            s.update(state="error", why=(r.get("error") or {}).get("message") or "Buffer gave no reason.")
            say(f"{LABEL[site]} refused {i}: {s['why']}")
        s["read"] = time.time()
        if r["status"] == "sent":
            if s["state"] != "out":
                rest = notes()["rest"]
                if rest.pop(s.get("channel"), None): notes(rest=rest)      # there is room for the next one
                if (meme.READY/i).exists(): meme.mark_posted(i, site)
                else: brain.write(meme.WORK/i/"posted.json", {**meme.posted(i), site: str(datetime.date.today())})      # its yes was taken back too late
                say(f"{i} is out on {LABEL[site]}. {r.get('externalLink') or ''}".strip())
            s.update(state="out", link=r.get("externalLink"), read=time.time(), stats={x["type"]: x["value"] for x in r.get("metrics") or []})
            s.pop("why", None)
    if changed:
        save(i, p)


def stop(i):
    """Takes a planned upload back, on both places. What is already public must be deleted by the owner on the site itself."""
    if meme.torn(meme.WORK/i/"publish.json"): raise ValueError(meme.lost(i))
    p, left = plan(i), []
    orgs = {a["id"]: a["org"] for a in brain.read(ACCOUNTS, [])}
    bad, look = [], []
    for site, s in p.get("sites", {}).items():
        if s.get("unclear") and s["state"] == "error": look.append(LABEL[site])
        try: stop_one(i, p, site, s, orgs, left)
        except (ValueError, OSError, KeyError, TypeError) as e:      # one place that does not answer never keeps the other one planned
            s["why"] = f"NOT stopped yet: {e}" if isinstance(e, ValueError) else "NOT stopped yet."; save(i, p); bad.append(f"{LABEL[site]} is NOT stopped yet, and it can still go out at its time. {e} To be sure, delete it in Buffer.")
    if bad: raise ValueError(" ".join(bad)+(f" It is already out on {' and '.join(left)}." if left else ""))
    if left:
        raise ValueError(f"It is already out on {' and '.join(left)}. Delete it there yourself if you do not want it.")
    (meme.WORK/i/"publish.json").unlink(missing_ok=True)
    if look: raise ValueError(f"Stopped here. But in Buffer there is a post for {' and '.join(look)} at that time that I do not recognise. Look in Buffer, and delete it there if it is this video.")


def stop_one(i, p, site, s, orgs, left):
        if s["state"] == "stopped": return
        if s["state"] == "sending":
            try: s["post"] = look_for(s, orgs.get(s["channel"]), at_buffer(s, p), body(i, {**s, "site": site}, p["at"], "")["text"])
            except Unclear: s["post"] = None; s["unclear"] = True; raise Unsure("Buffer has a post at that time that I do not recognise.")
            if not s["post"] and time.time()-s.get("tried", 0) < 900: raise Unsure("Its answer was lost, and Buffer does not show the post yet. I look again in a quarter of an hour.")
        if s["state"] == "out":
            left.append(LABEL[site]); return
        if s.get("post") and s["state"] != "error":
            r = gql(ASK, {"i": {"id": s["post"]}})["post"]
            if r["status"] in ("sent", "sending"):
                left.append(LABEL[site]); return
            r = gql("mutation($i: DeletePostInput!) { deletePost(input: $i) { __typename ... on VoidMutationError { message } } }", {"i": {"id": s["post"]}})["deletePost"]
            if r["__typename"] != "DeletePostSuccess":
                raise ValueError(f"Buffer did not stop it: {r.get('message')}")
        s.update(state="stopped", post=None); s.pop("why", None)
        save(i, p)


def by_hand(i, site):
    """The owner uploaded it there himself. This place leaves the plan, and what Buffer has for it is deleted there; the other places go on."""
    for k in range(20):
        try: hold = alone(False); hold.__enter__(); break
        except BlockingIOError:
            if k == 19: raise ValueError("The team is uploading a video right now. Mark it again in a few minutes.") from None
            time.sleep(.5)
    try:
        if meme.torn(meme.WORK/i/"publish.json"): raise ValueError(meme.lost(i))
        p = plan(i); s = p.get("sites", {}).get(site)
        if not s or s["state"] == "out": return
        left = []
        try: stop_one(i, p, site, s, {a["id"]: a["org"] for a in brain.read(ACCOUNTS, [])}, left)
        except (ValueError, OSError, KeyError, TypeError) as e: raise ValueError(f"It is still planned on {LABEL[site]}, and I could not take it back. {e if isinstance(e, ValueError) else ''} Delete it in Buffer, or it goes out there a second time. Then mark it again.".replace("  ", " ")) from e
        if left: return                                    # Buffer has just sent it: it is online there anyway
        p["sites"].pop(site)
        if p["sites"]: save(i, p)
        else: (meme.WORK/i/"publish.json").unlink(missing_ok=True)
    finally: hold.__exit__(None, None, None)


def again(i):
    """The owner pressed Try again after an error. Only the place that refused is sent once more."""
    if meme.lost(i): raise ValueError(meme.lost(i))
    p = plan(i)
    for s in p["sites"].values():
        if s["state"] == "error":
            doubt = s.get("tried") and not s.get("post") and not s.get("unclear")      # it was sent once and refused: look first whether it is there after all
            s.update(state="sending" if doubt else "new", post=None, **({"tried": 0, "look": at_buffer(s, p)} if doubt else {}))
            for k in ("why", "at", "unclear", *(() if doubt else ("tried", "look"))): s.pop(k, None)
    if when(p["at"]) < now()+datetime.timedelta(minutes=3):
        p["at"] = time_of("now")
    p.pop("told", None); save(i, p)


def find_again(i):
    """The note about the upload is broken. Buffer knows what it has, so the note is written again from there. When Buffer surely has nothing, the broken note goes aside.
    As long as that is not sure this raises, and nothing changes. Returns the places that Buffer has."""
    f = meme.WORK/i/"publish.json"; raw = f.read_text(errors="replace"); aside = lambda: f.replace(f.with_name(f.name+".broken")); sites, dues = {}, []
    at = [when(t) for t in re.findall(r'"(?:at|look)": "(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d))"', raw)]; text = lambda k, a: body(k, {"channel": a["id"], "site": a["site"]}, "", "")["text"]
    use_ = [a for a in brain.read(ACCOUNTS, []) if a["id"] in targets(meme.CHANNEL).values() or f'"{a["id"]}"' in raw]
    if not use_ or not KEY.exists(): raise ValueError("I can not look in Buffer, because it is not connected. Connect it in Settings, then press Put it right again.")
    def theirs(a):                                         # the other videos of this channel: a post with their words is not this one
        for k in meme.ids():
            try: k != i and (yield text(k, a))
            except (KeyError, TypeError, ValueError, AttributeError): pass
    born = meme.WORK/i/"final.mp4"; start = datetime.datetime.fromtimestamp(born.stat().st_mtime).astimezone() if born.exists() else now()-datetime.timedelta(days=60)      # no post is older than its video
    for a in use_:
        L = [e["node"] for e in gql("query($i: PostsInput!) { posts(input: $i, first: 100) { edges { node { id text dueAt } } } }", {"i": {"organizationId": a["org"], "filter": {"channelIds": [a["id"]],
             "dueAt": {"start": (start-datetime.timedelta(days=1)).isoformat(), "end": (now()+datetime.timedelta(days=181)).isoformat()}}}})["posts"]["edges"]]
        said = lambda x: (x["text"] or "").strip(); same, others = [x for x in L if said(x) == text(i, a)], {*theirs(a)}
        if len(same) > 1 or same and a["site"] in sites: raise ValueError(f"Buffer has this video more than once for {LABEL[a['site']]}. Look in Buffer and delete all but one. Then press Put it right again.")
        if not same and (len(L) > 99 or any(said(x) not in others and x.get("dueAt") and any(abs(when(x["dueAt"])-t) < datetime.timedelta(minutes=2) for t in at) for x in L)):
            raise ValueError(f"Buffer has a post for {LABEL[a['site']]} that I do not recognise. Look in Buffer. If it is this video, delete it there. Then press Put it right again.")
        for x in same: dues.append(x.get("dueAt") or (at[0] if at else now()).isoformat()); sites[a["site"]] = {"state": "planned", "channel": a["id"], "post": x["id"], "at": when(dues[-1]).isoformat()}
    aside()
    if sites: save(i, {"at": min(map(when, dues)).isoformat(), "print": meme.fingerprint(i) if meme.approved(i) else "", "sites": sites, "told": True})      # without a yes the next round takes it back
    return [LABEL[s] for s in sites]


def run(say=None):
    if not KEY.exists():
        return
    with alone():
        ROUND.update(on=True, key=False, waits={})
        try:
            x = notes()
            if time.time()-x["looked"] > (86400 if brain.read(ACCOUNTS, []) and not x["lost"] else 3600):
                try: look_again(say or helper.tell)
                except (Exception, SystemExit) as e: print(f"accounts at Buffer: {type(e).__name__} {e}", flush=True)
            for n in channels.names():
                use(n)
                tell = say or (lambda t, n=n: helper.tell(f"{t} ({n})"))
                for i in sorted((i for i in meme.ids() if plan(i)), key=lambda i: str(plan(i).get("at"))):      # when there is little room, the nearest day goes first
                    for job in (send, check):
                        try:
                            job(i, tell)
                        except (Exception, SystemExit) as e:  # one bad video must not stop the others
                            print(f"{n} {i}: {type(e).__name__} {e}", flush=True)
            w = ROUND["waits"]
            if ROUND["key"]: once("key", BAD_KEY+" Your planned videos wait and go on by themselves then.", say or helper.tell)
            if "full" in w: once("full", f"Buffer takes no more videos for {' and '.join(sorted(w['full']))} right now. On the free plan ten can wait there. The rest follows by itself.", say or helper.tell)
            if "account" in w: once("account", f"Buffer does not show your {' and '.join(sorted(w['account']))} account any more. Connect it at Buffer again, or choose another one in Settings. The videos wait until then.", say or helper.tell)
        finally: ROUND.update(on=False, key=False, waits={})


if __name__ == "__main__":
    a = (sys.argv[1:] or ["help"])[0]
    try:
        if a == "connect":
            print("\n".join(f"{LABEL[c['site']]}: {c['name']}" for c in connect(getpass.getpass("Paste your Buffer key (it stays hidden): "))) or "The key works, but no YouTube or TikTok account is connected in Buffer.")
        elif a == "run":
            run()
        elif a == "when":                        # for the question Hermes asks
            print(json.dumps({"ready": ready(meme.CHANNEL), "words": words(time_of(" ".join(sys.argv[2:])))}))
        elif a == "status":
            for n in channels.names():
                use(n)
                print(f"== {n}: {'connected' if ready(n) else 'not connected'}, times {', '.join(times(n))}")
                for i in meme.ids():
                    p = plan(i)
                    if p: print(f"{i:34} {words(p['at'])}  "+", ".join(f"{LABEL[s]} {x['state']} {x.get('why') or ''}".strip() for s, x in p["sites"].items()))
        else:
            print(__doc__)
    except ValueError as e:
        meme.die(str(e))
