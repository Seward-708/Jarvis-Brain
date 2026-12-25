#!/usr/bin/env python3
"""Makes one story video: 3 to 5 scenes that follow each other, people who speak, and a check of every scene.

  story.py idea "one sentence"         does everything: writes the story, makes it, checks it, repairs it
  story.py better ID "what is wrong"   changes a video and makes it again
  story.py check ID                    is the script complete?
  story.py make ID [--takes N]         make each scene, look at it, try again if the action did not happen, then join them
  story.py redo ID SCENE               throw away the clips of one scene; "make" then makes new ones
  story.py use ID SCENE SEED           the owner chooses a clip, also one the check refused
  story.py join ID                     join the chosen clips again
  story.py show ID                     the state of every scene

Add --channel NAME for another channel. It never approves or posts anything.
"""
import argparse, difflib, fcntl, hashlib, json, os, re, signal, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
import meme

NEGATIVE = ("subtitles, captions, on-screen text, letters, watermark, username, logo, extra limbs, extra paws, extra fingers, two cats, deformed face, "
            "melting objects, objects appearing, objects vanishing, camera shake, scene cut, background music, talking animal, cat with human voice, narrator")
SEE, SAY = 0.45, 2.7                          # a line needs about this many seconds of air, and people say this many words a second


def check(m):
    """What is missing or impossible in a script. An incomplete story never reaches the owner or the video model."""
    bad = [f"no {k}" for k in ("caption", "title", "description", "logline", "place") if not isinstance(m.get(k), str) or len(m[k].strip()) < 3]
    cast, sc = m.get("cast"), m.get("scenes")
    if not isinstance(cast, list) or not cast or any(not isinstance(p, dict) or not p.get("name") or len(str(p.get("look") or "")) < 15 for p in cast):
        return bad+["the cast needs a name and a full look for everyone"]
    if not isinstance(sc, list) or not 3 <= len(sc) <= 5:
        return bad+["a story has 3 to 5 scenes"]
    names, spoken = {p["name"]: p for p in cast}, 0
    for n, s in enumerate(sc, 1):
        if not isinstance(s, dict) or len(str(s.get("see") or "")) < 40:
            bad.append(f"scene {n} does not say exactly what we see"); continue
        if len(str(s.get("must") or "")) < 10:
            bad.append(f"scene {n} has no proof: what must be visible when it worked?")
        sec, who, line = s.get("seconds"), s.get("who") or "", s.get("line") or ""
        if not isinstance(sec, (int, float)) or not 2 <= sec <= 8:
            bad.append(f"scene {n} must take 2 to 8 seconds"); continue
        if line:
            spoken += 1
            if who not in names:
                bad.append(f"scene {n}: nobody called {who or '?'} is in the cast")
            elif not names[who].get("voice"):
                bad.append(f"scene {n}: {who} speaks but has no voice")
            if '"' in line or len(line.split())/SAY+SEE > sec:
                bad.append(f"scene {n}: the line is too long for {sec} seconds, or has quote marks")
    total = sum(s["seconds"] for s in sc if isinstance(s, dict) and isinstance(s.get("seconds"), (int, float)))
    if not 12 <= total <= 20:
        bad.append(f"the story takes {total:g} seconds; it must be 12 to 20")
    if not spoken:
        bad.append("nobody says anything")
    if len(str(m.get("caption"))) > 60:
        bad.append("the name is longer than 60 letters")
    low = json.dumps([m.get("place"), cast, sc]).lower()
    return bad+[f'the script says "{b}", which makes the model draw fake usernames' for b in meme.BANNED if b in low]


def prompt(m, n):
    s, there = m["scenes"][n-1], m["scenes"][n-1].get("cast")
    cast = [p for p in m["cast"] if not there or p["name"] in there]
    out = ["Real-looking film footage, one continuous shot, locked camera, natural light.", m["place"].rstrip(".")+"."]
    out += [f"{p['name']}: {p['look'].rstrip('.')}." for p in cast]
    out.append(s["see"].strip())
    if s.get("line"):
        v = next(p for p in m["cast"] if p["name"] == s["who"])["voice"]
        out.append(f"{s['who']} looks natural and says in {v.rstrip('.')}, clearly and only once: \"{s['line']}\" Nobody else speaks.")
    else:
        out.append("Nobody speaks.")
    out.append("The animal never talks and never moves its mouth like a person; it only makes real animal sounds.")
    out.append(f"Sound: {s.get('sound') or 'quiet room'}. No music.")
    return " ".join(out)


def folder(i, n):
    return meme.WORK/i/f"s{n}"


def load_json(f, empty):
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return empty


def chosen(i):
    return load_json(meme.WORK/i/"scenes.json", {})


def choose(i, n, seed):
    (meme.WORK/i/"needs-you").unlink(missing_ok=True); (meme.WORK/i/"tries.json").unlink(missing_ok=True)
    c = chosen(i)
    c.pop(str(n), None) if seed is None else c.update({str(n): seed})
    f = meme.WORK/i/"scenes.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(c))


def source(i, m, n):
    """What a clip was made from. When the words, or the clip before it, change, old clips no longer count."""
    before = ""
    if n > 1 and m["scenes"][n-1].get("start") != "new":
        k = picked(i, m, n-1)
        if not k:
            return None                       # the scene before it is not ready
        before = source(i, m, n-1)+str(k["seed"])
    return hashlib.sha256(f"{prompt(m, n)}|{m['scenes'][n-1]['seconds']}|{before}".encode()).hexdigest()[:16]


def clips(i, m, n):
    src = source(i, m, n)
    out = [load_json(f, {}) for f in sorted(folder(i, n).glob("take_t*.json"))]
    return [x for x in out if src and x.get("source") == src and (folder(i, n)/f"take_t{x['seed']}.mp4").exists()]


def picked(i, m, n):
    seed = chosen(i).get(str(n))
    return next((x for x in clips(i, m, n) if x["seed"] == seed), None)


def look_at(i, m, n, f, seed, end_before):
    """Claude looks at 12 pictures of the clip, and the computer listens to it. Returns (ok, why, words)."""
    from PIL import Image, ImageDraw
    d, s, p, cw, ch = folder(i, n), m["scenes"][n-1], meme.probe(f), 300, 546
    im = Image.new("RGB", (cw*6, (ch+26)*2), "white")
    for k in range(12):
        t, one = (p["dur"]-0.1)*k/11, d/"_one.png"
        meme.ff("-ss", f"{t:.2f}", "-i", f, "-frames:v", 1, "-vf", f"scale={cw}:{ch}", one)
        x, y = k % 6*cw, k//6*(ch+26)
        im.paste(Image.open(one), (x, y+26)); ImageDraw.Draw(im).text((x+6, y+2), f"{t:.1f}s", fill="black", font=meme.font(20))
        one.unlink()
    im.save(d/f"frames_t{seed}.jpg", quality=88)
    words = hear(f)
    if s.get("line") and words is not None:
        said = " ".join(w["word"] for w in words)
        flat = lambda t: re.sub(r"[^\w ]", "", t.lower()).split()
        if difflib.SequenceMatcher(None, flat(s["line"]), flat(said)).ratio() < .7:
            return False, f"The line is wrong. We hear: {said.strip() or 'nothing'}", words
    import brain
    v = brain.ask(f"""Read the picture frames_t{seed}.jpg in this folder. It shows 12 moments, in order, of one short AI video clip.{' The first moment must continue the picture '+end_before+'; read that too.' if end_before else ''}
First describe for yourself what really happens, as if you do not know the plan. Then compare with the plan. Be strict: the owner is angry about clips in which the action does not happen.
PLAN: {s['see']}
PROOF THAT MUST BE VISIBLE: {s['must']}
WHO IS THERE: {json.dumps([{k: p[k] for k in ('name', 'look')} for p in m['cast']], ensure_ascii=False)}
Refuse it if the proof is not visible, if a person or animal has extra or melting parts, if things appear from nothing, or if someone looks like a different person than planned.
Answer with only one JSON object: {{"happens": "what really happens, one sentence", "proof_visible": true or false, "broken": "what looks wrong, or empty", "ok": true or false, "why": "one short plain sentence for the owner"}}""", "Read", 300, cwd=d)
    if not isinstance(v, dict):
        raise RuntimeError("the checker gave no usable answer")
    ok = v.get("ok") is True and v.get("proof_visible") is True
    return ok, str(v.get("why") or v.get("happens") or "")[:300], words


def hear(f):
    """The spoken words with times, or None when the free local listener is not installed (story.py setup)."""
    py = meme.config().get("hear_python") or str(meme.HERE/".hear/bin/python")
    if not os.access(meme.path(py), os.X_OK):
        return None
    code = ("import sys,json\nfrom faster_whisper import WhisperModel\n"
            "s,_=WhisperModel('base',device='cpu',compute_type='int8').transcribe(sys.argv[1],word_timestamps=True)\n"
            "print(json.dumps([{'word':w.word.strip(),'from':w.start,'to':w.end} for x in s for w in x.words]))")
    r = subprocess.run([meme.path(py), "-c", code, str(f)], capture_output=True, text=True, timeout=300)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else None
    except (ValueError, IndexError):
        return None


def last_picture(i, m, n):
    """The end of the chosen clip becomes the start of the next one, so the cat, the room and the cup stay the same."""
    k = picked(i, m, n)
    out = folder(i, n)/f"end_t{k['seed']}.png"
    if not out.exists():
        meme.ff("-sseof", "-0.2", "-i", folder(i, n)/f"take_t{k['seed']}.mp4", "-update", 1, out)
    return out


def free_memory():
    """Hermes's own model holds about 27 GB. Give it back before a clip, unless Hermes is answering right now. It loads again by itself."""
    try:
        k = json.loads((Path(os.environ.get("HERMES_HOME") or Path.home()/".hermes")/"runtimes/llamacpp/server.json").read_text())
        base = k["base_url"].rstrip("/").removesuffix("/v1")
        if not base.startswith("http://127.0.0.1:"):
            return
        def ask(p, body=None):
            r = urllib.request.Request(base+p, json.dumps(body).encode() if body else None, {"Authorization": "Bearer "+k["api_key"], "Content-Type": "application/json"})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as h:
                return json.loads(h.read())
        for x in ask("/models")["data"]:
            if x["status"]["value"] in ("loaded", "ready") and not any(s["is_processing"] for s in ask("/slots?"+urllib.parse.urlencode({"model": x["id"], "autoload": "false"}))):
                ask("/models/unload", {"model": x["id"]})
    except (OSError, ValueError, KeyError, TypeError):
        pass                                              # Hermes is off or different: the video does not depend on it


def render(i, m, n, seed, c):
    d = folder(i, n)
    d.mkdir(parents=True, exist_ok=True)
    out, tmp, start, made = d/f"take_t{seed}.mp4", d/f"part_{seed}.mp4", None, d/f"take_t{seed}.from"
    if n > 1 and m["scenes"][n-1].get("start") != "new":
        start = last_picture(i, m, n-1)
    if out.exists() and made.exists() and made.read_text() == source(i, m, n): return out, start      # it was made before, but Claude could not look at it
    free_memory()
    tmp.unlink(missing_ok=True)
    cmd = [meme.path(c["ltx"]), "generate", "--prompt", prompt(m, n), "--negative-prompt", NEGATIVE, "--distilled", "--nag",
           "-H", str(meme.H), "-W", str(meme.W), "-f", str(meme.frames(m["scenes"][n-1]["seconds"])), "--frame-rate", str(meme.FPS),
           "--seed", str(seed), "--model", meme.path(c["model"]), "-o", str(tmp), *(["--image", str(start)] if start else [])]
    if c.get("gpu_lock"):
        cmd = [meme.path(c["gpu_lock"]), "run"]+cmd
    env = {**os.environ, **{k: meme.path(v) if v.startswith("~") else v for k, v in c.get("env", {}).items()}}
    with open(d/f"take_t{seed}.log", "w") as log:
        rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env).returncode
    if rc == 75:                              # the guard of the memory, not a fault of the clip
        tmp.unlink(missing_ok=True); raise meme.Later("the clip was stopped, because too little memory was free. The finished clips are kept")
    if rc or not meme.probe(tmp):
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"the video maker failed on scene {n}: {(d/f'take_t{seed}.log').read_text().strip()[-300:]}")
    tmp.rename(out); made.write_text(source(i, m, n))
    return out, start


def make(i, n_takes=4, end=None, say=print):
    """True when the whole video is joined and waits for the owner."""
    import brain
    m, c = meme.load(i), meme.config()
    if check(m):
        raise RuntimeError("; ".join(check(m)))
    for n, s in enumerate(m["scenes"], 1):
        if picked(i, m, n):
            say(f"Scene {n}: ready."); continue
        tried = len(clips(i, m, n))
        while not picked(i, m, n):
            if tried >= n_takes:
                say(f"Scene {n}: {tried} clips and none is good. Watch them, choose one, or change the scene."); return False
            if end and time.time() > end:
                say("Time is up. Press Make to go on later."); return False
            used = [int(f.stem[6:]) for f in folder(i, n).glob("take_t*.json")]
            seed = max(used, default=10)+1
            say(f"Scene {n}: making clip {tried+1} of at most {n_takes}.")
            t = time.time()
            f, start = render(i, m, n, seed, c)
            say(f"Scene {n}: checking clip {tried+1} ({time.time()-t:.0f} s to make).")
            before = None
            if start:
                before = folder(i, n)/"before.png"
                meme.ff("-i", start, "-vf", "scale=300:-2", before)
            try:
                ok, why, words = look_at(i, m, n, f, seed, before.name if before else None)
            except brain.Tired: raise        # nobody could look now. The clip stays and is looked at later
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                ok, why, words = None, f"Not checked: {e}", None
            f.with_suffix(".json").write_text(json.dumps({"seed": seed, "source": source(i, m, n), "ok": ok, "why": why, "words": words}, ensure_ascii=False))
            tried += 1
            if ok:
                choose(i, n, seed)
            say(f"Scene {n}, clip {tried}: {'good' if ok else 'refused' if ok is False else 'needs your eyes'}. {why}")
            if ok is None:                    # nobody checked it, so the owner must; more clips would not help
                return False
    join(i)
    say("The video is joined. It waits for you.")
    return True


def join(i):
    m = meme.load(i)
    parts = [picked(i, m, n) for n in range(1, len(m["scenes"])+1)]
    if not all(parts):
        raise RuntimeError(f"scene {parts.index(None)+1} has no chosen clip")
    d, ins, graph, tags = meme.WORK/i, [], [], ""
    for n, (s, k) in enumerate(zip(m["scenes"], parts)):
        f = folder(i, n+1)/f"take_t{k['seed']}.mp4"
        p, words, png = meme.probe(f), k.get("words") or [], d/f"_line{n}.png"
        a = 1/meme.FPS if n and s.get("start") != "new" else 0           # its first picture is the last one of the scene before
        meme.caption_image(s.get("line") or "", 0.73, png)
        t0, t1 = (max(0, spoken_from(f, words)-.1), words[-1]["to"]+.5) if words else (0.15, p["dur"])
        ins += ["-i", f, "-i", png]
        graph.append(f"[{2*n}:v]fps={meme.FPS},scale={meme.OUT_W}:-2:flags=lanczos,crop={meme.OUT_W}:{meme.OUT_H},setsar=1[b{n}];"
                     f"[b{n}][{2*n+1}:v]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})',trim=start={a:.4f},setpts=PTS-STARTPTS,format=yuv420p[v{n}]")
        long = p["dur"]-a
        graph.append((f"[{2*n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=start={a:.4f},asetpts=PTS-STARTPTS," if p["audio"] else "anullsrc=r=48000:cl=stereo,")
                     + f"apad,atrim=duration={long:.4f},afade=t=in:d={MELT/2},afade=t=out:st={long-MELT/2:.3f}:d={MELT/2}[a{n}]")      # a soft edge: a hard cut is heard as a click
        tags += f"[v{n}][a{n}]"
    graph.append(f"{tags}concat=n={len(parts)}:v=1:a=1[v][x];[x]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
    part = d/"joining.mp4"
    meme.ff(*ins, "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", 17, "-preset", "slow",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", part)
    for n in range(len(parts)):
        (d/f"_line{n}.png").unlink()
    part.replace(d/"final.mp4")
    (d/"approval.json").unlink(missing_ok=True); (d/"dropped.txt").unlink(missing_ok=True)
    (d/"pick.json").write_text(json.dumps({"take": "scenes "+", ".join(f"{n}: clip {k['seed']}" for n, k in enumerate(parts, 1)), "from": 0, "to": 0}))
    (d/"joined.txt").write_text(joined_from(i, m))


MELT = 0.12


def spoken_from(f, words):
    """The listener often says a line begins at 0. The first real sound in the voice band is the truth."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-t", f"{words[0]['to']+.3:.2f}", "-i", str(f), "-af", "highpass=f=200,lowpass=f=3500,silencedetect=n=-32dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True).stderr
    quiet = [(float(a), float(b)) for a, b in re.findall(r"silence_start: (-?[\d.]+).*?silence_end: ([\d.]+)", r, re.S)]
    t = words[0]["from"]
    for a, b in quiet:                        # a pause around the time the listener gave: the line begins when it ends
        if a <= t+.05 and t < b <= words[0]["to"]: t = b
    return t


def joined_from(i, m):
    n = len(m["scenes"])
    return json.dumps([[source(i, m, x), chosen(i).get(str(x)), m["scenes"][x-1].get("line")] for x in range(1, n+1)])


def fresh(i, m):
    """Does the joined video still match the script and the chosen clips?"""
    if m.get("kind") == "film":
        import film
        return film.fresh(i)
    f = meme.WORK/i/"joined.txt"
    return (meme.WORK/i/"final.mp4").exists() and f.exists() and f.read_text() == joined_from(i, m) and not meme.damaged(i)


def redo(i, n):
    m = meme.load(i)
    old = folder(i, n)/"old"
    for k in clips(i, m, n):                  # kept, so nothing is lost by a wrong click
        old.mkdir(exist_ok=True)
        for f in folder(i, n).glob(f"take_t{k['seed']}.*"):
            f.rename(old/f.name)
    # the next seed must be new, or the same clip comes back
    f = folder(i, n)
    f.mkdir(parents=True, exist_ok=True)
    top = max([int(x.stem[6:]) for x in old.glob("take_t*.json")] or [10])
    (f/f"take_t{top}.json").write_text(json.dumps({"seed": top, "source": "old"}))
    choose(i, n, None)


def use(i, n, seed):
    if seed not in [k["seed"] for k in clips(i, meme.load(i), n)]:
        raise RuntimeError("that clip does not belong to the script as it is now")
    choose(i, n, seed)
    m = meme.load(i)
    if all(picked(i, m, x) for x in range(1, len(m["scenes"])+1)):
        join(i)


def typed(add="", done=""):
    """Sentences that are not a story yet, so nothing is lost when the app closes."""
    import brain
    f = meme.WORK/"typed.json"
    t = [x for x in load_json(f, []) if x != done]+([add] if add and add not in load_json(f, []) else [])
    brain.write(f, t)                         # whole or not at all: on a full disk the old list stays


def idea(thought, say=print):
    import brain, channels
    i = load_json(meme.WORK/"became.json", {}).get(thought)
    if i and (meme.QUEUE/f"{i}.json").exists() and not (meme.WORK/i/"dropped.txt").exists(): say(f"STORY {i}"); return i           # the job was stopped and begins again: it goes on with its video and makes no second one
    typed(add=thought)
    if channels.info(meme.CHANNEL).get("kind") == "film":
        import filmbrain
        i = filmbrain.quick(thought, say); became(thought, i); say(f"STORY {i}"); typed(done=thought); return i      # from here on the app knows which video it is, so "Try again" goes on with it
    x = brain.room(thought, say)
    i = brain.accept(x, liked=False)
    became(thought, i); typed(done=thought)
    say(f"STORY {i}")
    say(f"The story: {x['logline']}")
    return i


def became(thought, i=""):
    """Which video a typed sentence became, until its job has ended."""
    if not thought: return
    import brain
    f = meme.WORK/"became.json"; d = {k: v for k, v in load_json(f, {}).items() if k != thought}
    if i or f.exists(): brain.write(f, {**d, **({thought: i} if i else {})})


def patient(work, say, pause=1800):
    """A used up Claude plan, no internet or too little memory is no fault of the video. The line waits and goes on, it does not lose one video after the other."""
    import brain
    while True:
        try: return work()
        except Exception as e:
            if meme.full(e): e = meme.Later(meme.FULL)      # a full disk is no fault of the video either
            if not isinstance(e, (brain.Tired, meme.Later)): raise
            n = brain.nap(e, pause); say(f"{str(e).rstrip('.')}. I go on by myself {brain.again(e, pause)}.")
            if n in (300, pause): time.sleep(n); continue
            end = time.time()+n                      # a long nap goes by the clock: a Mac that slept in between must not sleep longer after it
            while time.time() < end: time.sleep(max(1, min(60, end-time.time()))); brain.news()


def stop(*a):
    """The app, the team and the Mac end a job with a plain signal. Nobody may catch this and go on with the next video."""
    signal.signal(signal.SIGTERM, signal.SIG_IGN); raise KeyboardInterrupt


def stopped():
    """That is no fault, and the owner reads no word of Python."""
    try: print("Stopped. What is finished stays.", flush=True)
    except OSError: pass                             # whoever read it has ended already
    sys.exit(130)


def finish(i, say=print):
    """Makes the video. When the disk is full it waits like everything else: it does not fail."""
    try: return finish_(i, say)
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        if meme.full(e): raise meme.Later(meme.FULL) from e
        raise


def finish_(i, say):
    """Does nothing when someone else on the team finished exactly this video while we waited for the Mac."""
    if meme.load(i).get("kind") == "film":
        import filmbrain
        return filmbrain.finish(i, say)
    f = meme.WORK/i/"finished"
    if (meme.WORK/i/"final.mp4").exists() and f.exists() and f.read_text() == meme.fingerprint(i):
        return True
    good = until_good(i, say)
    if good:
        f.write_text(meme.fingerprint(i))
    return good


def until_good(i, say=print, rounds=3):
    """Makes a story until it is good. A scene that the video model cannot do is written in a simpler way, not left to the owner."""
    import brain
    unseen = meme.WORK/i/"unseen"                    # joined, but nobody could watch it yet: then it is not ready, and is not joined again
    for r in range(rounds):
        if unseen.exists() and fresh(i, meme.load(i)) or make(i, 4, say=say):
            if unseen.exists() and meme.approved(i): unseen.unlink(); return True           # the owner was quicker
            say("Watching the whole video."); unseen.touch()
            try:
                v = whole(i)
            except brain.Tired: raise
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                unseen.unlink(); say(f"The whole video was not checked: {e}"); return True
            unseen.unlink(); (meme.WORK/i/"seen.json").write_text(json.dumps(v, ensure_ascii=False))
            n = v.get("bad_scene")
            if v.get("ok") is True or not isinstance(n, int) or not 1 <= n <= len(meme.load(i)["scenes"]) or r == rounds-1:
                return True
            say(f"Scene {n} spoils it: {v.get('why', '')} Making it again.")
            if v.get("room") is True:                # the same words would give the same room
                try: brain.change("story", i, f"Only the place must change, and what the scenes say about the furniture. A viewer of the finished video says: {v.get('why', '')} Room and furniture must fit the people and the joke. Leave everything else alone.", say, note=False); continue
                except brain.Tired: raise
                except RuntimeError as e: say(f"The room stays as it is: {e}")
            redo(i, n)
            continue
        m = meme.load(i)
        n = next((n for n in range(1, len(m["scenes"])+1) if not picked(i, m, n)), None)
        bad = [k["why"] for k in clips(i, m, n) if k["ok"] is False] if n else []
        if not bad or r == rounds-1:
            break
        say(f"Scene {n} is too hard to show. Writing it in a simpler way.")
        brain.change("story", i, f"Only scene {n} must change. The video model failed {len(bad)} times on it. What went wrong: {' / '.join(bad)[:900]}. Show the same moment with a simpler, bigger, slower action, or show its result. Keep the joke and leave the other scenes alone.", say, note=False, only=n)
    meme.needs_owner(i, "; ".join(bad))
    say("I could not make this one well enough.")
    return False


def whole(i):
    """A fresh Claude sees the finished video without the script, like a viewer without sound."""
    import brain
    from PIL import Image, ImageDraw
    m, f, d = meme.load(i), meme.WORK/i/"final.mp4", meme.WORK/i
    dur, cw, ch, t = meme.probe(f)["dur"], 250, 444, 0
    im = Image.new("RGB", (cw*8, (ch+26)*2), "white")
    ends = []
    for s in m["scenes"]:
        t += s["seconds"]; ends.append(t)
    for k in range(16):
        t, one = (dur-0.2)*k/15, d/"_one.png"
        meme.ff("-ss", f"{t:.2f}", "-i", f, "-frames:v", 1, "-vf", f"scale={cw}:{ch}", one)
        n = next((j for j, e in enumerate(ends, 1) if t < e), len(ends))
        x, y = k % 8*cw, k//8*(ch+26)
        im.paste(Image.open(one), (x, y+26)); ImageDraw.Draw(im).text((x+6, y+2), f"scene {n}  {t:.1f}s", fill="black", font=meme.font(18))
        one.unlink()
    im.save(d/"whole.jpg", quality=88)
    v = brain.ask("""Read the picture whole.jpg in this folder: 16 moments, in order, of one short video of a cat with a human job. You do not know the script.
Tell what happens as a normal viewer would. Then look for what spoils it: an action that does not really happen, a cat, person or room that changes from scene to scene, extra or melting parts, an ending that does not land, a room or furniture that looks cheap or does not fit the people and the joke (an important boss has a good heavy table). Small flaws that a viewer would not notice are fine.
Answer with only one JSON object: {"happens": "the story you saw, two sentences", "ok": true or false, "bad_scene": number of the one scene that must be made again, or null, "room": true when the room or the furniture spoils it, else false, "why": "one short plain sentence"}""", "Read", 300, cwd=d)
    if not isinstance(v, dict):
        raise RuntimeError("the checker gave no usable answer")
    return v


def locked(wait=False, say=print):
    """One video at a time on this Mac, together with the night job."""
    f = meme.HERE/"work/auto.lock"
    f.parent.mkdir(exist_ok=True)
    h = open(f, "w")
    try:
        fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        if not wait: meme.die("the Mac is already making a video")
        say("Waits for the other video."); fcntl.flock(h, fcntl.LOCK_EX)
    return h


def claim(i, wait=False):
    """Holds one video, so the app and the team never make the same one twice. None when somebody else has it."""
    d = meme.HERE/"work/claims"; d.mkdir(parents=True, exist_ok=True)
    h = open(d/f"{meme.CHANNEL}-{i}", "w")
    try: fcntl.flock(h, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB)); return h
    except BlockingIOError: h.close()


def hold(i, say=print):
    """What the maker of this video needs for itself. A clip needs the whole Mac. A film only takes the Mac while it is drawn (filmbrain.drawing), so the next one can be written meanwhile."""
    if meme.load(i).get("kind") != "film": return locked(wait=True, say=say)
    h = claim(i)
    if not h: say("Waits for the team, which is making this video."); h = claim(i, wait=True)      # then finish() sees a finished film and has nothing to do
    return h


def turn(i, work, say):
    """One try. A story takes the Mac only while it is made: when it waits for Claude, the others go on."""
    h = hold(i, say)
    try: return work()
    finally: h.close()


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    for k in ("check", "make", "redo", "use", "join", "show"):
        x = s.add_parser(k); x.add_argument("id")
        if k == "make": x.add_argument("--takes", type=int, default=4)
        if k in ("redo", "use"): x.add_argument("scene", type=int)
        if k == "use": x.add_argument("seed", type=int)
    s.add_parser("idea").add_argument("thought")
    x = s.add_parser("better"); x.add_argument("id"); x.add_argument("wish")
    s.add_parser("finish").add_argument("id")
    s.add_parser("setup")
    o = a.parse_args()
    if o.cmd == "setup":
        v = meme.HERE/".hear"
        subprocess.run([sys.executable, "-m", "venv", str(v)], check=True)
        subprocess.run([str(v/"bin/pip"), "install", "-q", "faster-whisper"], check=True)
        print("The free local listener is installed. It loads its speech model once, the first time."); sys.exit()
    out = lambda t: print(t, flush=True); signal.signal(signal.SIGTERM, stop)
    if o.cmd in ("idea", "finish", "better"):
        thought = " ".join(o.thought.split()) if o.cmd == "idea" else ""
        try:
            if o.cmd == "better":
                import brain
                patient(lambda: brain.change("story", o.id, o.wish, out), out)
            i = patient(lambda: idea(thought, out), out) if o.cmd == "idea" else o.id
            film_ = meme.load(i).get("kind") == "film"
            if o.cmd == "finish" and film_:      # the others in the line do not have to wait for a video that is being made anyway
                lock = patient(lambda: claim(i), out)
                if not lock: out("The team is making this video already."); sys.exit(0)
            elif film_: lock = patient(lambda: hold(i, out), out)
            good = patient(lambda: finish(i, out) if film_ else turn(i, lambda: finish(i, out), out), out)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            became(thought); meme.die(str(e))
        except KeyboardInterrupt: stopped()      # what the sentence became is still known, so the next start goes on with it
        try: became(thought)
        except OSError: pass                     # the disk is full, but the video is ready
        sys.exit(0 if good else 3)
    m = meme.load(o.id)
    if "scenes" not in m:
        meme.die(f"{o.id} is an old one-shot clip, not a story")
    try:
        if o.cmd == "check": print("; ".join(check(m)) or "The script is complete.")
        elif o.cmd == "make": patient(lambda: turn(o.id, lambda: make(o.id, o.takes, say=out), out), out)
        elif o.cmd == "redo": redo(o.id, o.scene); print("Ready for new clips.")
        elif o.cmd == "use": use(o.id, o.scene, o.seed); print("Chosen.")
        elif o.cmd == "join": join(o.id); print("Joined.")
        else:
            for n, x in enumerate(m["scenes"], 1):
                k = picked(o.id, m, n)
                print(f"{n}. {'clip '+str(k['seed']) if k else 'no clip yet'}  {x.get('who') or ''} {x.get('line') or ''}")
    except RuntimeError as e:
        meme.die(str(e))
    except KeyboardInterrupt: stopped()
