#!/usr/bin/env python3
"""The uploader. Sends videos that the owner approved to YouTube and TikTok through Buffer (free plan), at the time the owner chose.

  publisher.py connect      asks for the Buffer key and saves it on this Mac only
  publisher.py status       what is planned and what is out
  publisher.py when [time]  the exact time that next, now or a date means
  publisher.py run          sends, checks and reads views once (the company does this every 5 minutes)

It uploads only a video whose approval still fits the file and the text. It never sends a second time when it is not sure about
the first: then it looks in Buffer. Buffer holds the video until its time, so the Mac may sleep.
"""
import base64, contextlib, datetime, fcntl, getpass, json, os, re, ssl, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import brain, channels, helper, meme

API, UPLOADS = "https://api.buffer.com", "https://uploads.buffer.com/uploads"
if os.environ.get("STUDIO_TEST_BUFFER", "").startswith("http://127.0.0.1:"):
    API = os.environ["STUDIO_TEST_BUFFER"]; UPLOADS = API+"/uploads"
KEYS = Path(os.environ.get("STUDIO_KEYS") or Path.home()/".config/channel-studio")
KEY, ACCOUNTS, PAUSE = KEYS/"buffer.key", KEYS/"accounts.json", KEYS/"pause"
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
    if PAUSE.exists() and time.time() < float(PAUSE.read_text() or 0):
        raise Unsure("Buffer's free limit is reached. It goes on by itself later.")
    r = urllib.request.Request(url, body, {"Authorization": "Bearer "+key, "User-Agent": "channel-studio", **headers})
    safe = ssl.create_default_context()
    if Path("/etc/ssl/cert.pem").exists():
        safe.load_verify_locations("/etc/ssl/cert.pem")      # some Pythons on a Mac come without any certificates
    handlers = [urllib.request.ProxyHandler({})] if url.startswith("http://127.0.0.1") else [urllib.request.HTTPSHandler(context=safe)]
    try:
        with urllib.request.build_opener(*handlers).open(r, timeout=600) as h:
            return json.loads(h.read())
    except urllib.error.HTTPError as e:
        t = e.read().decode(errors="replace").replace(key, "[key]")[:300]
        if e.code in (401, 403):
            raise Refused("Buffer does not accept the key. Connect again in Settings, Uploads and the team.")
        if e.code == 429:                              # the free plan has a limit per day: be quiet for a while, then go on by itself
            wait = e.headers.get("Retry-After") or ""
            KEYS.mkdir(parents=True, exist_ok=True, mode=0o700)
            PAUSE.write_text(str(time.time()+min(86400, max(900, int(wait) if wait.isdigit() else 3600))))
            raise Unsure("Buffer's free limit is reached. It goes on by itself later.")
        raise (Refused if e.code < 500 else Unsure)(f"Buffer error {e.code}: {t}")
    except (OSError, ValueError) as e:
        raise Unsure(f"Buffer did not answer: {e}")


def gql(query, variables=None, key=None):
    key = key or (KEY.read_text().strip() if KEY.exists() else "")
    if not key:
        raise Refused("Buffer is not connected yet.")
    r = http(API, json.dumps({"query": query, "variables": variables or {}}).encode(), key, **{"Content-Type": "application/json"})
    if r.get("errors") or not r.get("data"):
        raise Refused("Buffer said: "+"; ".join(str(e.get("message")) for e in r.get("errors") or [{}])[:300])
    return r["data"]


def connect(key):
    key = key.strip()
    if not re.fullmatch(r"[\w.~+/=-]{20,2000}", key):
        raise ValueError("That does not look like a Buffer key. Copy the whole key.")
    found = []
    for o in gql("query { account { organizations { id } } }", key=key)["account"]["organizations"]:
        for c in gql("query($i: ChannelsInput!) { channels(input: $i) { id name displayName service isDisconnected } }", {"i": {"organizationId": o["id"]}}, key)["channels"]:
            if c["service"] in meme.SITES and not c["isDisconnected"]:
                found.append({"id": c["id"], "org": o["id"], "site": c["service"], "name": c["displayName"] or c["name"]})
    KEYS.mkdir(parents=True, exist_ok=True, mode=0o700)
    KEY.unlink(missing_ok=True)
    with os.fdopen(os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as h:
        h.write(key)
    brain.write(ACCOUNTS, found)
    if len(channels.names()) == 1:             # with one channel here and one account there, nothing has to be asked
        for s in meme.SITES:
            of = [c for c in found if c["site"] == s]
            if len(of) == 1:
                choose(channels.names()[0], s, of[0]["id"])
    return found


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
    brain.write(meme.WORK/i/"publish.json", p)


def next_time():
    """The next free time of this channel. The current channel must be chosen with use()."""
    taken = {when(p["at"]) for i in meme.ids() for p in (plan(i), *(brain.read(meme.WORK/i/x, {}) for x in ("youtube.json", "youtube-short.json"))) if p.get("at")}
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
    if m.get("kind") == "film": import film; m = {**m["short"], "description": film.under(m)}            # Buffer takes the short; the owner uploads the long film on YouTube
    text, title = (re.sub(r"[<>]", "", m[k]).strip() for k in ("description", "title"))
    meta = {"youtube": {"title": title[:100], "categoryId": "24", "privacy": "public", "madeForKids": False, "isAiGenerated": True, "type": "short"}} if s["site"] == "youtube" else {"tiktok": {"isAiGenerated": True}}
    return {"channelId": s["channel"], "schedulingType": "automatic", "mode": "customScheduled", "dueAt": at, "text": text, "assets": [{"video": {"id": asset}}], "metadata": meta}


def upload(i, org):
    data, b64 = next(f for f in (meme.READY/i/f"{i}-short.mp4", meme.READY/i/f"{i}.mp4") if f.exists()).read_bytes(), lambda t: base64.b64encode(t.encode()).decode()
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
    if not any(s["state"] in ("new", "sending") or s["state"] == "planned" and when(p["at"]) > now() for s in p["sites"].values()):
        return
    if meme.fingerprint(i) != p["print"] or not meme.approved(i):
        try: stop(i)
        except ValueError as e:
            if not p.get("told_stop"):
                if plan(i): save(i, {**plan(i), "told_stop": True})
                say(f"{i}: {e}")
            return
        say(f"{i} {'changed after your yes' if (meme.WORK/i/'approval.json').exists() else 'has no yes any more'}, so I stopped its upload."); return
    orgs = {a["id"]: a["org"] for a in brain.read(ACCOUNTS, [])}
    for site, s in p["sites"].items():
        if s["state"] not in ("new", "sending"):
            continue
        try:
            org = orgs.get(s["channel"])
            if not org:
                raise Refused("That account is no longer connected.")
            text = body(i, {**s, "site": site}, p["at"], "")["text"]
            if s["state"] == "sending":
                if time.time()-s.get("tried", 0) < 900:
                    continue                            # a slow answer may still arrive there: look a little later
                s["post"] = look_for(s, org, s.get("at") or p["at"], text)
                s["state"] = "planned" if s["post"] else "new"; save(i, p)
            if s["state"] == "new":
                soon, other = now()+datetime.timedelta(minutes=1), any(x.get("post") for x in p["sites"].values())
                if when(p["at"]) < soon and not other:
                    p["at"] = next_time(); save(i, p); say(f"The Mac was off or offline at the time of {i}. New time: {words(p['at'])}.")
                asset = p.setdefault("assets", {}).get(org) or upload(i, org)
                p["assets"][org] = asset
                if when(p["at"]) < now()+datetime.timedelta(minutes=1):       # the upload was slow, or the other place already has it
                    s["at"] = (now()+datetime.timedelta(minutes=3)).isoformat()
                s.update(state="sending", tried=time.time()); save(i, p)      # written before the request: a crash can never lead to a second post
                r = gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }", {"i": body(i, {**s, "site": site}, s.get("at") or p["at"], asset)})["createPost"]
                if r["__typename"] != "PostActionSuccess":
                    raise Refused(r.get("message") or r["__typename"])
                s.update(state="planned", post=r["post"]["id"])
            s.pop("why", None)
        except Refused as e:
            s.update(state="error", why=str(e), unclear=isinstance(e, Unclear)); say(f"{LABEL[site]} did not take {i}: {e}")
        except Unsure as e:
            s["why"] = str(e)                              # the state stays; the next round looks again
        save(i, p)
    if all(s["state"] == "planned" for s in p["sites"].values()) and not p.get("told"):
        p["told"] = True; save(i, p); say(f"{i} is with Buffer. It goes out on {' and '.join(LABEL[s] for s in p['sites'])}: {words(p['at'])}.")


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
        except (Refused, Unsure) as e:
            s["why"] = str(e); s["read"] = time.time(); save(i, p); continue
        changed = True
        if r["status"] == "error":
            s.update(state="error", why=(r.get("error") or {}).get("message") or "Buffer gave no reason.")
            say(f"{LABEL[site]} refused {i}: {s['why']}")
        s["read"] = time.time()
        if r["status"] == "sent":
            if s["state"] != "out":
                if (meme.READY/i).exists(): meme.mark_posted(i, site)
                else: brain.write(meme.WORK/i/"posted.json", {**meme.posted(i), site: str(datetime.date.today())})      # its yes was taken back too late
                say(f"{i} is out on {LABEL[site]}. {r.get('externalLink') or ''}".strip())
            s.update(state="out", link=r.get("externalLink"), read=time.time(), stats={x["type"]: x["value"] for x in r.get("metrics") or []})
            s.pop("why", None)
    if changed:
        save(i, p)


def stop(i):
    """Takes a planned upload back, on both places. What is already public must be deleted by the owner on the site itself."""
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
            try: s["post"] = look_for(s, orgs.get(s["channel"]), s.get("at") or p["at"], body(i, {**s, "site": site}, p["at"], "")["text"])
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


def again(i):
    """The owner pressed Try again after an error. Only the place that refused is sent once more."""
    p = plan(i)
    for s in p["sites"].values():
        if s["state"] == "error":
            s.update(state="new", post=None); s.pop("why", None); s.pop("at", None)
    if when(p["at"]) < now()+datetime.timedelta(minutes=3):
        p["at"] = time_of("now")
    p.pop("told", None); save(i, p)


def run(say=None):
    if not KEY.exists():
        return
    with alone():
        for n in channels.names():
            use(n)
            tell = say or (lambda t, n=n: helper.tell(f"{t} ({n})"))
            for i in [i for i in meme.ids() if plan(i)]:
                for job in (send, check):
                    try:
                        job(i, tell)
                    except (Exception, SystemExit) as e:  # one bad video must not stop the others
                        print(f"{n} {i}: {type(e).__name__} {e}", flush=True)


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
