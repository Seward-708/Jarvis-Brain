#!/usr/bin/env python3
"""Runs several channels side by side. Each has its own ideas, videos, approvals and numbers.

  channels.py list
  channels.py new NAME --title "..." --about "..." --look "..." --idea "..." [--language English]
  channels.py pause NAME      the night job skips it; nothing is deleted
  channels.py resume NAME

The owner can delete a channel in the app. Its folder with all videos moves to channels/.deleted and comes back with "Start it", so a wrong press costs nothing.
"""
import argparse, datetime, json, re, shutil, sys
import meme

BASE = meme.HERE.parent/"channels"
GONE = BASE/".deleted"


def names():
    return [meme.CATS]+sorted(p.parent.name for p in BASE.glob("*/channel.json") if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", p.parent.name))


def info(n):
    return json.loads((meme.channel_dir(n)/"channel.json").read_text())


def paused(n):
    return (meme.channel_dir(n)/"work/paused").exists()


def active():
    return [n for n in names() if not paused(n)]


def new(n, title, about, look, idea, language, kind="story"):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", n):
        meme.die("the name may use only small letters, numbers and dashes, at most 31")
    if n in names() or (BASE/n).exists():
        meme.die(f"{n} already exists")
    d = {"name": title, "about": about, "look": look, "idea": idea, "language": language}
    d = {k: " ".join(v.split()) for k, v in d.items()}
    for k, v in d.items():
        if not v or len(v) > 600:
            meme.die(f"{k} must have 1 to 600 letters")
    low = (look+idea).lower()
    for b in meme.BANNED:
        if b in low:
            meme.die(f'look and idea may not say "{b}"; the model then draws fake usernames')
    if kind == "film":
        d["kind"] = "film"
    tmp = BASE/f".new-{n}"
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp/"queue").mkdir(parents=True)
    (tmp/"channel.json").write_text(json.dumps(d, indent=1, ensure_ascii=False)+"\n")
    (tmp/"negative.txt").write_text("watermark, username, @handle, on-screen text, caption, subtitles, logo, letters, blurry, "
                                    "extra limbs, extra fingers, deformed hands, distorted face, speech, talking, music\n")
    tmp.rename(BASE/n)
    print(f"Channel {n} is ready. Tonight Claude writes 5 ideas for it. Active channels: {len(active())}.")
    if len(active()) > 3:
        print("Note: more than 3 active channels means few videos for each. Think about pausing one.")


def deleted(n):
    """The folders of this channel that the owner deleted, the newest last. Two deleted on one day keep both."""
    return sorted(f for f in GONE.glob(f"{n}_*") if (f/"channel.json").exists() and f.name.rsplit("_", 1)[0] == n)


def delete(n):
    if n == meme.CATS or n not in names(): raise ValueError("This channel can not be deleted.")
    GONE.mkdir(exist_ok=True); to = GONE/f"{n}_{datetime.datetime.now():%Y%m%d-%H%M%S-%f}"
    (BASE/n).rename(to); return to


def back(n):
    """Takes the newest deleted folder back. False when there is none."""
    f = deleted(n)
    if not f or (BASE/n).exists(): return False
    f[-1].rename(BASE/n); return True


def show():
    for n in names():
        print(f"{n:20} {'paused' if paused(n) else 'active':8} {info(n)['name']}: {info(n)['about']}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True); s.add_parser("list")
    x = s.add_parser("new"); x.add_argument("name"); x.add_argument("--language", default="English"); x.add_argument("--kind", default="story", choices=["story", "film"])
    for k in ("title", "about", "look", "idea"):
        x.add_argument("--"+k, required=True)
    for k in ("pause", "resume"):
        s.add_parser(k).add_argument("name")
    o = a.parse_args()
    if o.cmd == "list": show()
    elif o.cmd == "new": new(o.name, o.title, o.about, o.look, o.idea, o.language, o.kind)
    else:
        f = meme.channel_dir(o.name)/"work/paused"
        f.parent.mkdir(exist_ok=True)
        f.touch() if o.cmd == "pause" else f.unlink(missing_ok=True)
        print(f"{o.name} is {'paused' if o.cmd == 'pause' else 'active'}.")
