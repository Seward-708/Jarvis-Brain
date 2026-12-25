#!/usr/bin/env python3
"""One-shot meme studio: one realistic clip, one caption, several takes, owner picks and approves.

  meme.py doctor                         check that everything needed is installed
  meme.py check [ID ...]                 check the meme files
  meme.py night [ID ...] [--takes N] [--hq] [--hours H]
                                         render missing takes for the queue, then make sheets
  meme.py sheet ID                       still-frame sheet of every take
  meme.py pick ID SEED [START END]       choose a take (seconds are optional) and build the video
  meme.py frames ID SEED [START END]     12 bigger frames of one take, for a close look
  meme.py drop ID "reason"               give up on a meme and remember why
  meme.py report ID                      what the owner sees before deciding
  meme.py approve ID --words "..."       save the owner's own approval message
  meme.py pack ID                        copy an approved video to ready-to-post (never uploads)
  meme.py status
  meme.py posted ID youtube|tiktok        the owner uploaded it there
  meme.py log ID youtube|tiktok VIEWS PERCENT_WATCHED
                                         record real numbers after posting
  meme.py results                        what worked, best first

Add --channel NAME to any command to work on another channel (see channels.py). Without it: the cat channel.
"""
import argparse, csv, datetime, errno, hashlib, json, os, re, secrets, shutil, struct, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATS = "cats"                                 # the first channel lives in this folder, the others in ../channels


def channel_dir(name):
    if name == CATS:
        return HERE
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", name) or not (HERE.parent/"channels"/name/"channel.json").exists():
        sys.exit(f"STOP: no channel called {name!r}. See: python3 channels.py list")
    return HERE.parent/"channels"/name


if "--channel" in sys.argv[1:-1]:
    _n = sys.argv.index("--channel")
    os.environ["MEME_CHANNEL"] = sys.argv[_n+1]  # the commands this one starts use the same channel
    del sys.argv[_n:_n+2]
CHANNEL = os.environ.get("MEME_CHANNEL") or CATS
ROOT = channel_dir(CHANNEL)
QUEUE, WORK, READY = ROOT/"queue", ROOT/"work", ROOT/"ready-to-post"
W, H, FPS = 704, 1280, 24
OUT_W, OUT_H = 1080, 1920
BANNED = ("smartphone", "tiktok", "instagram", "vertical video", "youtube")


class Later(RuntimeError):
    """Nothing is wrong with the video. This Mac has no room for it right now."""


FULL = "The disk of this Mac is full. Free 10 GB, then this goes on by itself"


def full(e):
    """Did this stop because the disk is full? Chrome and other helpers often do not say so, then the disk itself is asked."""
    if isinstance(e, Later) or not isinstance(e, (OSError, RuntimeError, subprocess.SubprocessError)): return False
    if getattr(e, "errno", None) in (errno.ENOSPC, errno.EDQUOT) or re.search(r"no space left|disk (is )?full|quota exceeded|ENOSPC", str(e), re.I): return True
    try: return shutil.disk_usage(HERE).free < 200e6
    except OSError: return False


def die(m):
    sys.exit(f"STOP: {m}")


def config():
    c = json.loads((HERE/"config.json").read_text())
    local = HERE/"config.local.json"          # this computer's own paths, never committed
    if local.exists():
        c.update(json.loads(local.read_text()))
    return c


def keep(f, text, private=False):
    """First a new file that is really on the disk, then the name. When the Mac goes off in the middle, the old file is still whole."""
    f.parent.mkdir(parents=True, exist_ok=True)
    new = f.with_name(f".{f.name}.{secrets.token_hex(3)}")
    try:
        with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600 if private else 0o666), "w") as h: h.write(text); h.flush(); os.fsync(h.fileno())
        new.replace(f)
    except BaseException: new.unlink(missing_ok=True); raise


def read(f):
    """A small file with notes. One that is missing or cut in the middle counts as empty and never hides the rest."""
    try: x = json.loads(f.read_text())
    except (OSError, ValueError): x = {}
    return x if isinstance(x, dict) else {}


def torn(f):
    """Is this small file there, but cut in the middle? That is not the same as no file: what stood in it may be true."""
    try: return f.exists() and not isinstance(json.loads(f.read_text()), dict)
    except (OSError, ValueError): return True


def path(p):
    return str(Path(os.path.expanduser(p)))


def ids(chosen=()):
    known = sorted(p.stem for p in QUEUE.glob("*.json"))
    for i in chosen:
        if i not in known:
            die(f"no meme called {i}. Known: {', '.join(known)}")
    return list(chosen) or known


def load(i):
    if "/" in i or not (QUEUE/f"{i}.json").exists(): ids([i])      # it reads the whole folder, too slow for each of forty videos
    return json.loads((QUEUE/f"{i}.json").read_text())


KNOWN = {}                                    # path: (what the script and the channel are, its faults)


def problems(i):
    """What is wrong with a script. A film is long, and the page asks for all of them every few seconds: one that has not changed is not checked again."""
    f = QUEUE/f"{i}.json"
    def of(p):
        try: s = p.stat(); return s.st_mtime_ns, s.st_size
        except OSError: return None
    now = [of(p) for p in (f, HERE/"work/kits.json", HERE/"kits/kits.json", HERE/"kits/names.json", ROOT/"channel.json")]
    if now[0] and KNOWN.get(str(f), (None,))[0] == now: return list(KNOWN[str(f)][1])
    bad = problems_(i)
    if now[0] and '"kind": "film"' in f.read_text()[:4000]: KNOWN[str(f)] = now, list(bad)
    return bad


def problems_(i):
    try:
        m = load(i)
    except json.JSONDecodeError as e:
        return [f"the file is not valid JSON ({e})"]
    if m.get("kind") == "film":               # a long film; film.py makes these
        import film
        return film.check(m)
    if "scenes" in m:                         # a story with scenes; story.py makes these
        import story
        return story.check(m)
    bad = []
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", i):
        bad.append("file name may use only small letters, numbers and dashes")
    for k in ("caption", "prompt", "sound", "seconds", "title", "description"):
        if not m.get(k):
            bad.append(f"missing {k}")
    if bad:
        return bad
    if not isinstance(m["seconds"], (int, float)) or not 3 <= m["seconds"] <= 8:
        bad.append("seconds must be a number from 3 to 8")
    if len(m["caption"]) > 60:
        bad.append("caption is longer than 60 letters; nobody can read it in time")
    low = (m["prompt"] + m["sound"]).lower()
    bad += [f'prompt says "{b}", which makes the model draw fake usernames' for b in BANNED if b in low]
    if not 0.02 <= m.get("caption_y", 0.07) <= 0.8:
        bad.append("caption_y must be between 0.02 and 0.8")
    return bad


def whole(m):
    """A story with scenes or a film, not an old one-shot clip."""
    return "scenes" in m or m.get("kind") == "film"


def frames(sec):
    return int(round(sec*FPS/8))*8 + 1        # the model needs 8k+1 frames


def ff(*a):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-600:])


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height", "-of", "json", str(f)],
                       capture_output=True, text=True)
    if r.returncode:
        return None
    j = json.loads(r.stdout)
    v = [s for s in j.get("streams", []) if s["codec_type"] == "video"]
    if not v:
        return None
    return {"dur": float(j["format"]["duration"]), "w": v[0]["width"], "h": v[0]["height"],
            "audio": any(s["codec_type"] == "audio" for s in j["streams"])}


def takes(i):
    return sorted((WORK/i).glob("take_*.mp4"))


def render(i, seed, hq, c):
    m, d = load(i), WORK/i
    d.mkdir(parents=True, exist_ok=True)
    out = d/f"take_{'hq' if hq else 't'}{seed}.mp4"
    if probe(out):
        return "kept", 0
    tmp = d/f"part_{seed}.mp4"
    tmp.unlink(missing_ok=True)
    cmd = [path(c["ltx"]), "generate", "--prompt", f"{m['prompt']} Sound: {m['sound']}",
           "--negative-prompt", (ROOT/"negative.txt").read_text().strip(),
           *(["--two-stage"] if hq else ["--distilled", "--nag"]),
           "-H", str(H), "-W", str(W), "-f", str(frames(m["seconds"])), "--frame-rate", str(FPS),
           "--seed", str(seed), "--model", path(c["model"]), "-o", str(tmp)]
    if c.get("gpu_lock"):
        cmd = [path(c["gpu_lock"]), "run"] + cmd
    env = {**os.environ, **{k: path(v) if v.startswith("~") else v for k, v in c.get("env", {}).items()}}
    t = time.time()
    with open(d/f"{out.stem}.log", "w") as log:
        rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode
    if rc or not probe(tmp):
        tmp.unlink(missing_ok=True)
        return "FAILED", time.time()-t
    tmp.rename(out)                           # a half-written take never looks finished
    return "ok", time.time()-t


def font(size):
    from PIL import ImageFont
    for f in (config().get("font"), "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if f and Path(path(f)).exists():
            return ImageFont.truetype(path(f), size)
    die("no bold font found; set \"font\" in config.local.json")


def caption_image(text, y, out):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for size in range(84, 40, -4):
        f, lines, cur = font(size), [], ""
        for w in text.split():
            t = f"{cur} {w}".strip()
            if cur and dr.textlength(t, font=f) > OUT_W-140:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
        if len(lines) <= (2 if size > 72 else 3) and all(dr.textlength(l, font=f) <= OUT_W-140 for l in lines):
            break
    for n, l in enumerate(lines):
        dr.text((OUT_W/2, OUT_H*y + n*size*1.18), l, font=f, fill="white", anchor="mt",
                stroke_width=max(5, size//11), stroke_fill="black")
    im.save(out)


def sheet(i):
    from PIL import Image, ImageDraw
    ts, rows, cw, ch, n = takes(i), [], 200, 364, 8
    if not ts:
        die(f"{i} has no takes yet")
    d = WORK/i
    for t in ts:
        p = probe(t)
        row = Image.new("RGB", (cw*n, ch+34), "white")
        ImageDraw.Draw(row).text((8, 4), f"{i}   seed {t.stem[5:].lstrip('thq')}   {t.name}", fill="black", font=font(22))
        for k in range(n):
            f = d/"_frame.png"
            ff("-ss", f"{(p['dur']-0.25)*k/(n-1):.2f}", "-i", t, "-frames:v", 1, "-vf", f"scale={cw}:{ch}", f)
            row.paste(Image.open(f), (k*cw, 34))
            f.unlink()
        rows.append(row)
    s = Image.new("RGB", (cw*n, (ch+34)*len(rows)), "white")
    for k, r in enumerate(rows):
        s.paste(r, (0, k*(ch+34)))
    s.save(d/"sheet.jpg", quality=88)
    return d/"sheet.jpg"


def find_take(i, seed):
    src = next((t for t in (WORK/i/f"take_hq{seed}.mp4", WORK/i/f"take_t{seed}.mp4") if t.exists()), None)
    return src or die(f"{i} has no take with seed {seed}")


def frames_sheet(i, seed, a=None, b=None):
    from PIL import Image, ImageDraw
    src = find_take(i, seed)
    end = probe(src)["dur"]-0.1
    a, b = max(0, a or 0), min(b or end, end)
    if a >= b:
        die("the end must come after the start")
    out, cw, ch = WORK/i/f"frames_{seed}.jpg", 330, 600
    im = Image.new("RGB", (cw*6, (ch+26)*2), "white")
    for k in range(12):
        t, f = a+(b-a)*k/11, WORK/i/"_frame.png"
        ff("-ss", f"{t:.2f}", "-i", src, "-frames:v", 1, "-vf", f"scale={cw}:{ch}", f)
        x, y = k % 6*cw, k//6*(ch+26)
        im.paste(Image.open(f), (x, y+26)); ImageDraw.Draw(im).text((x+6, y+2), f"{t:.2f}s", fill="black", font=font(20))
        f.unlink()
    im.save(out, quality=90)
    return out


def drop(i, why):
    ids([i]); (WORK/i).mkdir(parents=True, exist_ok=True)
    if approved(i):
        die("the owner approved this one; only they can drop it")
    keep(WORK/i/"dropped.txt", why)
    print(f"Dropped {i}. To bring it back, delete {WORK/i/'dropped.txt'}")


def build(i, seed, a=None, b=None):
    m, d = load(i), WORK/i
    src = find_take(i, seed)
    p = probe(src)
    a, b = a or 0.0, min(b or p["dur"], p["dur"])
    if not 0 <= a < b or b-a < 2:
        die("the chosen part must be at least 2 seconds long")
    cap, out = d/"_caption.png", d/"final.mp4"
    caption_image(m["caption"], m.get("caption_y", 0.07), cap)
    vf = f"[0:v]scale={OUT_W}:-2:flags=lanczos,crop={OUT_W}:{OUT_H},setsar=1[v];[v][1:v]overlay=0:0,format=yuv420p[o]"
    au = ["-map", "0:a", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k"] if p["audio"] else []
    ff("-ss", a, "-t", b-a, "-i", src, "-i", cap, "-filter_complex", vf, "-map", "[o]", *au,
       "-c:v", "libx264", "-crf", 17, "-preset", "slow", "-movflags", "+faststart", out)
    cap.unlink()
    (d/"approval.json").unlink(missing_ok=True); (d/"dropped.txt").unlink(missing_ok=True)
    keep(d/"pick.json", json.dumps({"seed": seed, "take": src.name, "from": a, "to": b}, indent=1))
    return out


def technical(i):
    """Only what a computer can measure. Someone still has to look at the picture and the joke."""
    f = WORK/i/"final.mp4"
    p = probe(f)
    if not p:
        return ["no finished video"]
    bad = []
    is_film = load(i).get("kind") == "film"
    if is_film:                               # film.py measured the whole film right after making it
        return bad_film(i, p)
    if (p["w"], p["h"]) != (OUT_W, OUT_H):
        bad.append(f"wrong size {p['w']}x{p['h']}")
    if not p["audio"]:
        bad.append("no sound track")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-vf", "crop=iw:ih*0.6:0:ih*0.4,blackdetect=d=0.3,freezedetect=n=0.0005:d=1.5",
                        "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    if "black_start" in r:
        bad.append("black picture somewhere")
    if "freeze_start" in r:
        bad.append("picture freezes for over 1.5 seconds")
    v = re.search(r"max_volume: (-?[\d.]+|-inf)", r)
    if p["audio"] and (not v or v[1] == "-inf" or float(v[1]) < -40):
        bad.append("sound is silent")
    return bad


def cut(f):
    """Is a film cut off? Its parts name their own sizes, so that is seen without playing it. The length in the head of the file says nothing about it."""
    with open(f, "rb") as h:
        size, at = f.stat().st_size, 0
        while at < size:
            h.seek(at); b = h.read(16); n = struct.unpack(">I", b[:4])[0] if len(b) > 7 else 0
            if not at and b[4:8] != b"ftyp": return False      # not an mp4: probe() says what it is
            n = struct.unpack(">Q", b[8:])[0] if n == 1 and len(b) == 16 else size-at if not n and len(b) > 7 else n
            if n < 8 or at+n > size: return True
            at += n
    return not size


LOOKED = {}                                   # path: (its size and time, is it damaged)


def damaged(i):
    """The files of a finished video that are not as they were when it was made: a hard end of the Mac or a bad disk cut them. They are looked at again only when they changed."""
    d, sizes, out = WORK/i, read(WORK/i/"pick.json").get("sizes") or {}, []
    for n in ("final.mp4", "short.mp4", "thumbnail.jpg", "plan.json"):
        try: s = (d/n).stat()
        except OSError: continue
        now, k = (s.st_size, s.st_mtime_ns, s.st_ctime_ns), str(d/n)
        if LOOKED.get(k, ("",))[0] != now:
            try: bad = cut(d/n) if n.endswith(".mp4") else json.loads((d/n).read_text()) is None if n == "plan.json" else not s.st_size
            except (OSError, ValueError): bad = True
            LOOKED[k] = now, bad
        if LOOKED[k][1] or sizes.get(n, s.st_size) != s.st_size: out.append(n)
    return out


def bad_film(i, p):
    good = [(1920, 1080)]+[(1080, 1920)]*(load(i).get("quick") is True)      # a video of one minute is only seen upright. The ones from before are wide, with their short beside them
    bad = [] if (p["w"], p["h"]) in good else [f"wrong size {p['w']}x{p['h']}"]
    if not p["audio"]:
        bad.append("no sound track")
    need = ["plan.json"]+(["short.mp4"] if load(i).get("short") else [])+(["thumbnail.jpg"] if load(i).get("thumb") else [])
    return bad+[f"{f} is missing" for f in need if not (WORK/i/f).exists()]+[f"{f} is damaged" for f in damaged(i)]


def printed(i):
    """The files that belong to the print of a video, how they look on the disk now, and the print that is remembered for exactly these, or ""."""
    files = [QUEUE/f"{i}.json", *(WORK/i/f for f in ("final.mp4", "short.mp4", "thumbnail.jpg") if f == "final.mp4" or (WORK/i/f).exists())]
    marks, old = [[f.name, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_ino] for f in files for s in [f.stat()]], read(WORK/i/"print.json")
    return files, marks, old.get("print") or "" if old.get("files") == marks else ""


def fingerprint(i, fresh=False):
    """The print of a video and its text. A yes belongs to exactly one print. Films are large, so it is remembered as long as no file changed;
    fresh reads the files again, whatever is remembered. That is asked right before an upload."""
    files, was, old = printed(i)
    if old and not fresh: return old
    h = hashlib.sha256()
    for f in files:
        with open(f, "rb") as x:
            while b := x.read(2**20): h.update(b)
    # a file that changed a moment ago could change once more without a new time, so it is not remembered yet
    if time.time_ns()-max(max(m[2:4]) for m in was) > 3e9 and printed(i)[1] == was:
        try: keep(WORK/i/"print.json", json.dumps({"files": was, "print": h.hexdigest()}))
        except OSError: pass                  # a full disk only makes it slower
    return h.hexdigest()


def report(i):
    m, d = load(i), WORK/i
    if not (d/"final.mp4").exists():
        die("pick a take first")
    pk, bad = read(d/"pick.json"), technical(i)
    print(f"MEME READY - needs your OK: {i}\n\nCaption: {m['caption']}\nTitle: {m['title']}\n"
          f"Length: {probe(d/'final.mp4')['dur']:.1f}s, take {pk.get('take', 'unknown')}\nVideo: {d/'final.mp4'}\n"
          f"Technical checks: {'; '.join(bad) or 'passed'}\n"
          f"Not checked by the computer: is it funny, and does it look real?\n\n"
          f"Reply: approve {i}  |  other take  |  reject")


def approve(i, words):
    if not (WORK/i/"final.mp4").exists():
        die("nothing to approve yet")
    if damaged(i): die("A file of this video is damaged. Press Try again, then it is put together once more. What is ready is kept.")
    no, tech = problems(i), technical(i)
    if whole(load(i)):
        import story
        if not story.fresh(i, load(i)): no.append("the script or a clip changed after this video was made")
    if no or tech:
        print("Not ready: "+"; ".join(no+tech), flush=True)      # the exact words are for the log
        die("This video needs more work first: "+("the script changed after it was made" if any("after this video" in x for x in no) else "its script is not complete" if no else "a test of the finished video found a fault")+". Press Try again.")
    if not re.search(rf"\bapprove {re.escape(i)}(?![\w-])", words.lower()):
        die(f"the owner's message must say: approve {i}")
    if re.search(r"\b(don'?t|do not|not|never)\b", words.lower()):
        die("that message says not to; ask the owner again")
    keep(WORK/i/"approval.json", json.dumps(
        {"words": words, "when": datetime.datetime.now().astimezone().isoformat(), "fingerprint": fingerprint(i, fresh=True)}, indent=1))
    print("Approval saved. Any change to the video or its text cancels it.")


def needs_owner(i, why=""):
    """The team can not go on with this video alone. The owner reads why."""
    (WORK/i).mkdir(parents=True, exist_ok=True); keep(WORK/i/"needs-you", " ".join(str(why).split())[:600])


def approved(i):
    """Only a whole note with the right print is a yes. A broken one is none, and the owner is asked again."""
    yes = read(WORK/i/"approval.json").get("fingerprint")
    return bool(yes) and (WORK/i/"final.mp4").exists() and (QUEUE/f"{i}.json").exists() and yes == fingerprint(i)


def pack(i):
    m = load(i)
    if not approved(i):
        die(f"{i} is not approved, or it changed after approval")
    dest, done = READY/f".{i}", READY/i       # it gets its name when it is complete, so half a copy never goes up
    for d in (dest, done): shutil.rmtree(d, ignore_errors=True)      # never mix an older version in
    dest.mkdir(parents=True)
    if m.get("kind") == "film":
        import film
        film.pack(i, dest); dest.rename(done)
        print(f"Ready to upload: {done}"); return
    shutil.copy2(WORK/i/"final.mp4", dest/f"{i}.mp4")
    (dest/"text-to-paste.txt").write_text(
        f"YOUTUBE TITLE\n{m['title']}\n\nYOUTUBE DESCRIPTION\n{m['description']}\n\nTIKTOK CAPTION\n{m['description']}\n\n"
        "BEFORE YOU POST\n- YouTube: answer Yes to the altered or synthetic content question.\n"
        "- TikTok: turn ON the AI-generated content label.\n- Set audience: not made for kids, unless it is.\n")
    dest.rename(done); print(f"Ready to upload by hand: {done}")


SITES = ("youtube", "tiktok")


def posted(i):
    """Where the owner uploaded it. Every video goes to both; numbers from a site prove it is there too."""
    f, r = WORK/i/"posted.json", ROOT/"results.csv"
    on = read(f)
    if torn(f):                               # the plans still know what went out by itself
        p = read(WORK/i/"publish.json")
        for x, site in ((read(WORK/i/"youtube.json"), "film"), (read(WORK/i/"youtube-short.json"), "youtube"), *(({"at": p.get("at"), **s}, k) for k, s in p.get("sites", {}).items())):
            if x.get("state") == "out": on[site] = str(x.get("at") or datetime.date.today())[:10]
    if r.exists():
        with open(r) as h:
            for x in csv.DictReader(h):
                if x.get("meme") == i: on.setdefault(x.get("site"), x.get("date"))
    return {k: on[k] for k in places(i) if k in on}


def broken(i):
    """Is the note about where this video is online, or about its upload, cut in the middle? Then nothing goes up until it is clear where it is: it could be there already."""
    if torn(WORK/i/"posted.json"): return "The note about where this video is online is broken. Look on YouTube and TikTok, and press It is online for each place where you find it."
    return lost(i)


PLANS = {"publish.json": "in Buffer", "youtube.json": "on YouTube", "youtube-short.json": "on YouTube"}      # what is under way, and where it can be looked up


def lost(i):
    """Is a note about an upload of this video cut in the middle? Then nobody here knows whether it is at Buffer or on YouTube: it is neither sent nor called stopped."""
    w = list(dict.fromkeys(PLANS[f] for f in PLANS if torn(WORK/i/f)))
    return f"The note about the upload of this video is broken, so I do not know whether it still goes out. Press Put it right: then I look {' and '.join(w)} first." if w else ""


def places(i):
    """A film goes to YouTube by hand. Its short goes to both places. A channel of one minute videos has only the short."""
    m = read(QUEUE/f"{i}.json")
    if m.get("kind") != "film" or m.get("quick") is True: return SITES
    return SITES if read(channel_dir(CHANNEL)/"channel.json").get("format") == "short" else ("film", *SITES)


def by_hand(i, site):
    """The owner uploaded it there and says so. The program must not send it there a second time, so what it still has planned for this place is taken back first."""
    ids([i])
    if not (READY/i).exists(): die(f"{i} is not approved and packed")
    import publisher, youtube
    publisher.use(CHANNEL)                    # started as a program, this file is there twice: the other one gets the same channel
    try:
        if site != "tiktok" and youtube.plan(youtube.short(i) if site == "youtube" else i).get("state") in ("new", "sending", "up"): raise ValueError("The app uploads it to YouTube by itself. Press Stop the upload first, then mark it as online.")
        publisher.by_hand(i, site)
    except ValueError as e: die(str(e))
    mark_posted(i, site)


def mark_posted(i, site):
    ids([i])
    if not (READY/i).exists():
        die(f"{i} is not approved and packed")
    keep(WORK/i/"posted.json", json.dumps({**posted(i), site: str(datetime.date.today())}))
    left = [k for k in places(i) if k not in posted(i)]
    print(f"Saved. Still to upload: {', '.join(left)}" if left else "Saved. It is on both.")


def log(i, site, views, watched):
    ids([i])
    if views < 0 or not 0 <= watched <= 200:     # Shorts that loop can pass 100
        die("views must be 0 or more, and percent watched between 0 and 200")
    f = ROOT/"results.csv"; old = f.read_bytes()[-1:] if f.exists() else b""; new = not old
    with open(f, "a", newline="") as h:
        w = csv.writer(h)
        if old not in (b"", b"\n"): h.write("\r\n")      # the last line was cut in the middle: it must not swallow the next one
        if new:
            w.writerow(["date", "meme", "site", "views", "percent_watched"])
        w.writerow([datetime.date.today(), i, site, views, watched])
    print("Saved.")


def results(): print(results_text())


def results_text():
    f, out = ROOT/"results.csv", []
    if not f.exists(): return "No numbers yet."
    latest = {}
    for r in csv.DictReader(open(f)):
        try: int(r["views"]), float(r["percent_watched"])
        except (TypeError, ValueError): continue     # a line that was cut in the middle
        latest[r["meme"], r["site"]] = r         # the newest entry replaces older ones
    for r in sorted(latest.values(), key=lambda r: -float(r["percent_watched"])):
        out.append(f"{r['meme']:20} {r['site']:8} {int(r['views']):>9,} views  {float(r['percent_watched']):.0f}% watched")
    n = len({m for m, _ in latest})
    return "\n".join([*out, f"\n{n} posted. " + ("Too early to judge; wait for 10." if n < 10 else "Enough to compare.")])


def night(chosen, n, hq, hours):
    c, todo = config(), ids(chosen)
    if not chosen:
        todo = [i for i in todo if not whole(load(i))]
    for i in todo:
        if whole(load(i)):
            die(f"{i} is a story: use story.py finish {i}")
        if problems(i):
            die(f"{i}: " + "; ".join(problems(i)))
    end, fails, WORKLOG = time.time()+hours*3600, 0, WORK/"night.log"
    WORK.mkdir(exist_ok=True)
    def say(t):
        line = f"{datetime.datetime.now():%H:%M:%S} {t}"
        print(line, flush=True)
        with open(WORKLOG, "a") as f:
            f.write(line+"\n")
    say(f"start: {len(todo)} memes x {n} takes, {'high quality' if hq else 'turbo'}")
    for seed in range(11, 11+n):              # every meme gets take 1 before any gets take 2
        for i in todo:
            if time.time() > end:
                say("time limit reached; run again to continue"); break
            r, s = render(i, seed, hq, c)
            say(f"{i} seed {seed}: {r} {s:.0f}s")
            fails = fails+1 if r == "FAILED" else 0
            if fails == 3:
                say(f"3 failures in a row, stopping. See {WORK/i}")
                sys.exit(1)
        else:
            continue
        break
    for i in todo:
        if takes(i):
            try:
                say(f"sheet: {sheet(i)}")
            except Exception as e:            # the takes are already saved; one bad sheet must not stop the rest
                say(f"sheet FAILED for {i}: {e}")
    say("DONE")


def doctor():
    c, ok = config(), True
    def line(good, t):
        nonlocal ok
        ok &= bool(good)
        print(("OK    " if good else "FIX   ") + t)
    for t in ("ffmpeg", "ffprobe"):
        line(shutil.which(t), t)
    try:
        import PIL; line(True, "Pillow"); font(40); line(True, "bold font")
    except ImportError:
        line(False, "Pillow")
    import channels, film
    kinds = [channels.info(n).get("kind") for n in channels.active()]
    if any(k != "film" for k in kinds):       # only the cat videos need the video model
        line(os.access(path(c["ltx"]), os.X_OK), f"LTX program: {c['ltx']}")
        line(Path(path(c["model"])).exists(), f"LTX model: {c['model']}")
    if "film" in kinds:
        for t in film.ready():
            line(False, t)
        if not film.ready(): line(True, "film voice and film browser")
    if c.get("gpu_lock"):
        line(os.access(path(c["gpu_lock"]), os.X_OK), f"GPU lock: {c['gpu_lock']}")
    free = shutil.disk_usage(HERE).free/1e9
    line(free > 10, f"free disk {free:.0f} GB")
    for i in ids():
        line(not problems(i), f"{i} {'; '.join(problems(i))}")
    sys.exit(0 if ok else 1)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    s.add_parser("doctor"); s.add_parser("status"); s.add_parser("results")
    x = s.add_parser("posted"); x.add_argument("id"); x.add_argument("site", choices=(*SITES, "film"))
    x = s.add_parser("log"); x.add_argument("id"); x.add_argument("site", choices=["youtube", "tiktok", "film"])
    x.add_argument("views", type=int); x.add_argument("watched", type=float)
    x = s.add_parser("check"); x.add_argument("ids", nargs="*")
    x = s.add_parser("night"); x.add_argument("ids", nargs="*")
    x.add_argument("--takes", type=int, default=config()["takes"]); x.add_argument("--hq", action="store_true")
    x.add_argument("--hours", type=float, default=5)
    x = s.add_parser("drop"); x.add_argument("id"); x.add_argument("why")
    for n in ("pick", "frames"):
      x = s.add_parser(n); x.add_argument("id"); x.add_argument("seed", type=int)
      x.add_argument("start", type=float, nargs="?"); x.add_argument("end", type=float, nargs="?")
    for n in ("sheet", "report", "pack", "approve"):
        x = s.add_parser(n); x.add_argument("id")
        if n == "approve":
            x.add_argument("--words", required=True)
    o = a.parse_args()
    if o.cmd == "doctor": doctor()
    elif o.cmd == "check":
        res = {i: problems(i) for i in ids(o.ids)}
        for i, b in res.items(): print(("FIX   " if b else "OK    ") + i + "  " + "; ".join(b))
        sys.exit(any(res.values()))
    elif o.cmd == "night": night(o.ids, o.takes, o.hq, o.hours)
    elif o.cmd == "sheet": print(sheet(o.id))
    elif o.cmd == "pick": print(build(o.id, o.seed, o.start, o.end)); print("Checks:", "; ".join(technical(o.id)) or "passed")
    elif o.cmd == "frames": print(frames_sheet(o.id, o.seed, o.start, o.end))
    elif o.cmd == "drop": drop(o.id, o.why)
    elif o.cmd == "report": report(o.id)
    elif o.cmd == "approve": approve(o.id, o.words)
    elif o.cmd == "pack": pack(o.id)
    elif o.cmd == "posted": by_hand(o.id, o.site)
    elif o.cmd == "log": log(o.id, o.site, o.views, o.watched)
    elif o.cmd == "results": results()
    elif o.cmd == "status":
        for i in ids():
            st = "dropped" if (WORK/i/"dropped.txt").exists() else "packed" if approved(i) and (READY/i).exists() else "approved, not packed" if approved(i) else "waiting for your OK" if (WORK/i/"final.mp4").exists() else "a scene needs your choice in Channel Studio" if (WORK/i/"needs-you").exists() else "pick a take" if takes(i) else "not rendered"
            print(f"{i:20} {len(takes(i))} takes   {st}")


if __name__ == "__main__":
    main()
