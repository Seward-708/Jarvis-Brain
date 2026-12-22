#!/usr/bin/env python3
"""Before It Blew Up video studio.

  studio.py doctor                 check that everything needed is installed
  studio.py new <slug>             start a new episode folder
  studio.py check <slug>           check script, facts and rights before rendering
  studio.py render <slug> [--short] make the video (16:9, or 9:16 with --short)
  studio.py report <slug>          write the approval report
  studio.py approve <slug> --words "..."   record YOUR approval
  studio.py publish <slug>         after approval only: put the files in ready-to-post
"""
import argparse, datetime, hashlib, json, os, re, shutil
import subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

import icons

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes"
PAPER, INK, RED, GREY = "#F6F1E4", "#1B1B1B", "#C8321F", "#8A8371"
FPS, RATE = 30, 24000


def die(msg):
    sys.exit(f"STOP: {msg}")


def config():
    return json.loads((ROOT / "config.json").read_text())


def episode(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        die("episode names use only small letters, numbers and dashes")
    d = EPISODES / slug
    f = d / "episode.json"
    if not f.exists():
        die(f"no episode at {f}")
    try:
        return d, json.loads(f.read_text())
    except json.JSONDecodeError as e:
        die(f"{f} is not valid JSON: {e}")


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if p.returncode:
        die(f"{cmd[0]} failed:\n{p.stderr[-1500:]}")
    return p.stdout


# ---------------------------------------------------------------- checks
def problems(d, ep):
    """Return (blocking problems, warnings)."""
    bad, warn = [], []
    only_short = ep.get("format") == "short"
    for k in ("title", "description", "tags", "scenes", "short", "facts"):
        if not ep.get(k) and not (only_short and k == "scenes"):
            bad.append(f"'{k}' is missing")
    if bad:
        return bad, warn
    if not 2 <= len(ep["title"]) <= 100:
        bad.append("title must be 2-100 characters")
    short = ep["short"]
    if len(short.get("title", "")) > 90 or not short.get("title"):
        bad.append("short title must be 1-90 characters")
    for i, f in enumerate(ep["facts"], 1):
        n = len(set(f.get("sources", [])))
        if n == 0:
            bad.append(f"fact {i} has no source: {f.get('claim', '')[:70]}")
        elif n == 1 and not f.get("single_source_ok"):
            bad.append(f"fact {i} has only one source: {f.get('claim', '')[:70]}")
        elif n == 1:
            warn.append(f"fact {i} rests on one source: {f.get('claim', '')[:70]}")
    for name, scenes in (("long", ep.get("scenes", [])), ("short", short.get("scenes", []))):
        if name == "long" and only_short:
            continue
        if not scenes:
            bad.append(f"{name} has no scenes")
        for i, s in enumerate(scenes, 1):
            if not s.get("say", "").strip():
                bad.append(f"{name} scene {i} has no narration")
            if s.get("card") not in CARDS:
                bad.append(f"{name} scene {i}: unknown card '{s.get('card')}'")
            if s.get("icon") and s["icon"] not in icons.ICONS:
                bad.append(f"{name} scene {i}: unknown icon '{s['icon']}'")
            if s.get("card") == "image":
                p = (d / s.get("image", "")).resolve()
                if not p.is_file() or d.resolve() not in p.parents:
                    bad.append(f"{name} scene {i}: image not found in episode folder")
                if not s.get("rights"):
                    bad.append(f"{name} scene {i}: write who owns the image in 'rights'")
    words = sum(len(s.get("say", "").split()) for s in ep.get("scenes", []))
    if words < 1100 and not only_short:
        warn.append(f"long script is {words} words; 8-10 minutes needs about 1,200-1,500")
    return bad, warn


# ---------------------------------------------------------------- voice
_kokoro = None


VOICESTUDIO = "http://127.0.0.1:3900"          # this Mac only
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))
# VoiceStudio's own default voice model (OmniVoice) may not be used to earn money.
# Only engines whose licence allows it are listed here.
MONEY_OK = {"voxcpm2"}


def voicestudio_ok(v):
    if v["voicestudio_engine"] not in MONEY_OK:
        die(f"VoiceStudio engine '{v['voicestudio_engine']}' is not cleared for a channel that earns money. "
            f"Use: {', '.join(sorted(MONEY_OK))}")
    if not v["voicestudio_voice"]:
        die("put the name of your saved VoiceStudio voice in config.json (voicestudio_voice)")


def speak(text, out, cfg):
    """Write 24 kHz mono wav. Engine: kokoro (free, local) or voicestudio (free, local app)."""
    global _kokoro
    engine = cfg["voice"]["engine"]
    if engine == "kokoro":
        import soundfile as sf
        if _kokoro is None:
            from kokoro_onnx import Kokoro
            m = ROOT / "models"
            _kokoro = Kokoro(str(m / "kokoro-v1.0.onnx"), str(m / "voices-v1.0.bin"))
        audio, rate = _kokoro.create(text, voice=cfg["voice"]["kokoro_voice"],
                                     speed=cfg["voice"]["speed"], lang="en-us")
        sf.write(out, audio, rate)
    elif engine == "voicestudio":
        v = cfg["voice"]
        voicestudio_ok(v)
        body = {"model": v["voicestudio_engine"], "voice": v["voicestudio_voice"], "input": text,
                "speed": v["speed"], "response_format": "wav"}
        req = urllib.request.Request(VOICESTUDIO + "/v1/audio/speech", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        raw = Path(out).with_suffix(".raw.wav")
        try:
            raw.write_bytes(LOCAL.open(req, timeout=900).read())
        except urllib.error.HTTPError as e:
            die(f"VoiceStudio said {e.code}: {e.read()[:400].decode(errors='replace')}")
        except urllib.error.URLError:
            die("VoiceStudio is not running. Open the app, then try again.")
        run(["ffmpeg", "-y", "-i", raw, "-ar", RATE, "-ac", 1, out])
    else:
        die(f"unknown voice engine '{engine}'")


def seconds(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", path]))


def phrases(text, limit):
    """Split narration into caption-sized pieces at natural breaks."""
    out = []
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        words, cur = sent.split(), []
        for i, w in enumerate(words):
            cur.append(w)
            left = len(words) - i - 1
            if left and ((len(cur) >= limit) or (w[-1] in ",;:" and len(cur) >= limit // 2)) and left > 1:
                out.append(" ".join(cur)); cur = []
        if cur:
            out.append(" ".join(cur))
    return out


# ---------------------------------------------------------------- pictures
def font(size, bold=True):
    from PIL import ImageFont
    names = (["/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"] if bold else
             ["/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"])
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, int(size))
    return ImageFont.load_default(int(size))


def wrap(draw, text, fnt, width):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for w in para.split():
            t = f"{cur} {w}".strip()
            if cur and draw.textlength(t, font=fnt) > width:
                lines.append(cur); cur = w
            else:
                cur = t
        lines.append(cur)
    return lines


def block(draw, text, box, size, fill=INK, bold=True, align="center"):
    """Draw text as large as fits inside box (x, y, w, h)."""
    x, y, w, h = box
    while True:
        f = font(size, bold)
        lines = wrap(draw, text, f, w)
        lh = size * 1.22
        if size <= 18 or (lh * len(lines) <= h and all(draw.textlength(l, font=f) <= w for l in lines)):
            break
        size *= 0.93
    ty = y + (h - lh * len(lines)) / 2
    for l in lines:
        tx = x + (w - draw.textlength(l, font=f)) / 2 if align == "center" else x
        draw.text((tx, ty), l, font=f, fill=fill)
        ty += lh


def detective(draw, cx, base, s):
    """The channel mascot: hat, coat, magnifying glass. (cx, base)=feet, s=height."""
    u, lw = s / 100, max(2, int(s / 55))
    P = lambda x, y: (cx + x * u, base - y * u)
    draw.polygon([P(-26, 0), P(-17, 48), P(17, 48), P(26, 0)], fill=INK)
    draw.polygon([P(-6, 48), P(6, 48), P(0, 30)], fill=PAPER)
    draw.line([P(0, 46), P(0, 32)], fill=RED, width=lw * 2)
    a, b = P(-15, 80), P(15, 46)
    draw.ellipse([a, b], fill=PAPER, outline=INK, width=lw)
    for ex in (-6, 6):
        a, b = P(ex - 1.8, 67), P(ex + 1.8, 62)
        draw.ellipse([a, b], fill=INK)
    draw.arc([P(-5, 60), P(6, 53)], 20, 150, fill=INK, width=lw)
    draw.rounded_rectangle([P(-25, 80), P(25, 75)], radius=3 * u, fill=INK)
    draw.polygon([P(-15, 80), P(-12, 97), P(-3, 94), P(3, 94), P(12, 97), P(15, 80)], fill=INK)
    draw.rectangle([P(-15, 84), P(15, 80)], fill=RED)
    draw.line([P(16, 38), P(31, 48)], fill=INK, width=lw * 4)
    draw.line([P(31, 48), P(35, 56)], fill=RED, width=lw * 3)
    draw.ellipse([P(29, 78), P(51, 56)], outline=INK, width=lw * 2)
    draw.arc([P(33, 74), P(47, 60)], 190, 260, fill=GREY, width=lw)


def base_card(W, H, seed):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(im)
    step = int(min(W, H) / 18)
    for y in range(step, H, step):
        dr.line([(0, y), (W, y)], fill="#EDE6D3", width=2)
    m = int(min(W, H) * .035)
    dr.rectangle([m, m, W - m, H - m], outline=INK, width=4)
    dr.text((m * 2, m * 1.6), "CASE FILE", font=font(min(W, H) * .028, False), fill=RED)
    return im, dr


def card_title(im, dr, W, H, s):
    """Big line of text beside a drawing (the detective if no icon is named)."""
    tall = H > W
    if tall:
        block(dr, s["text"], (W*.1, H*.08, W*.8, H*.25), W*.12)
    else:
        block(dr, s["text"], (W*.08, H*.14, W*.50, H*.60), H*.12, align="left")
    if s.get("icon"):
        icons.draw(s["icon"], dr, W*(.5 if tall else .77), H*(.52 if tall else .43), min(W*.62, H*.56))
    else:
        detective(dr, W*(.47 if tall else .75), H*(.70 if tall else .79), H*(.33 if tall else .60))


def card_fact(im, dr, W, H, s):
    tall = H > W
    if not s.get("icon"):
        block(dr, s["text"], (W*.12, H*.18, W*.76, H*.42), min(W, H)*.1)
        dr.line([(W*.42, H*.68), (W*.58, H*.68)], fill=RED, width=8)
    elif tall:
        icons.draw(s["icon"], dr, W*.5, H*.27, W*.56)
        block(dr, s["text"], (W*.1, H*.46, W*.8, H*.22), W*.095)
    else:
        left = s.get("side") == "left"
        icons.draw(s["icon"], dr, W*(.25 if left else .75), H*.44, H*.46)
        block(dr, s["text"], (W*(.44 if left else .08), H*.16, W*.48, H*.56), H*.095, align="left")


def card_number(im, dr, W, H, s):
    y = .2 if H > W else .14
    block(dr, s["text"], (W*.08, H*y, W*.84, H*.3), min(W, H)*.3, fill=RED)
    block(dr, s.get("label", ""), (W*.12, H*(y+.32), W*.76, H*.16), min(W, H)*.065)


def card_quote(im, dr, W, H, s):
    y = .2 if H > W else .15
    dr.text((W*.09, H*(y-.06)), "\u201c", font=font(min(W, H)*.25), fill=RED)
    block(dr, s["text"], (W*.15, H*(y+.05), W*.7, H*.36), min(W, H)*.08)
    block(dr, "\u2014 " + s.get("who", ""), (W*.15, H*(y+.44), W*.7, H*.07), min(W, H)*.045, fill=GREY)


def card_receipt(im, dr, W, H, s):
    tall = H > W
    w, h = (W*.76, H*.56) if tall else (W*.42, H*.74)
    x, y = (W-w)/2, H*(.12 if tall else .07)
    dr.rectangle([x+10, y+10, x+w+10, y+h+10], fill="#D8D0BB")
    dr.rectangle([x, y, x+w, y+h], fill="white", outline=INK, width=3)
    n = 24
    for i in range(n):
        x0 = x + w*i/n
        dr.polygon([(x0, y+h-1), (x0+w/n, y+h-1), (x0+w/n/2, y+h+w/n*.7)], fill="white", outline=INK)
    block(dr, "THE BILL", (x, y+h*.04, w, h*.13), h*.1, fill=RED)
    rows = s["rows"]
    rh = min(h*.74/len(rows), h*.2)
    for i, (a, b) in enumerate(rows):
        ry = y + h*.2 + i*rh
        dr.line([(x+w*.06, ry), (x+w*.94, ry)], fill=GREY, width=2)
        block(dr, a, (x+w*.06, ry, w*.40, rh), rh*.3, bold=False, align="left")
        block(dr, b, (x+w*.50, ry, w*.44, rh), rh*.3, bold=False, align="left")


def card_image(im, dr, W, H, s):
    from PIL import Image, ImageOps
    pic = Image.open(s["_path"]).convert("RGB")
    w, h = int(W*.84), int(H*(.5 if H > W else .66))
    pic = ImageOps.contain(pic, (w, h))
    x, y = (W-pic.width)//2, int(H*.1) + (h-pic.height)//2
    dr.rectangle([x-14, y-14, x+pic.width+14, y+pic.height+14], fill="white", outline=INK, width=3)
    im.paste(pic, (x, y))
    dr.text((x, y+pic.height+18), s["rights"][:90], font=font(min(W, H)*.02, False), fill=GREY)


CARDS = {"title": card_title, "fact": card_fact, "number": card_number,
         "quote": card_quote, "receipt": card_receipt, "image": card_image}


def draw_scene(s, W, H, i, d):
    im, dr = base_card(W, H, i)
    if s["card"] == "image":
        s = {**s, "_path": d / s["image"]}
    CARDS[s["card"]](im, dr, W, H, s)
    return im


def caption(im, text, W, H):
    from PIL import ImageDraw
    im = im.copy()
    dr = ImageDraw.Draw(im)
    tall = H > W
    size = W*.062 if tall else H*.048
    f = font(size)
    lines = wrap(dr, text, f, W*.78)
    lh = size*1.3
    top = H*(.77 if tall else .885) - lh*len(lines)/2
    wide = max(dr.textlength(l, font=f) for l in lines)
    dr.rounded_rectangle([(W-wide)/2-size*.6, top-size*.3, (W+wide)/2+size*.6, top+lh*len(lines)+size*.2],
                         radius=size*.3, fill=INK)
    for l in lines:
        dr.text(((W-dr.textlength(l, font=f))/2, top), l, font=f, fill="white")
        top += lh
    return im


# ---------------------------------------------------------------- render
def render(slug, short):
    cfg = config()
    d, ep = episode(slug)
    bad, warn = problems(d, ep)
    if bad:
        die("fix these first:\n - " + "\n - ".join(bad))
    if ep.get("format") == "short" and not short:
        die("this episode is Short-only; add --short")
    scenes = ep["short"]["scenes"] if short else ep["scenes"]
    W, H = (1080, 1920) if short else (1920, 1080)
    out = d / "output"
    out.mkdir(exist_ok=True)
    name = "short" if short else "long"
    (d / "approval.json").unlink(missing_ok=True)   # a new render always needs a new OK
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        wavs, frames, srt, clock, n = [], [], [], 0.0, 0
        for i, s in enumerate(scenes):
            art = draw_scene(s, W, H, i, d)
            wav = t / f"s{i}.wav"
            speak(s["say"], wav, cfg)
            gap = float(s.get("pause", .35))
            padded = t / f"p{i}.wav"
            run(["ffmpeg", "-y", "-i", wav, "-af", f"apad=pad_dur={gap}", "-ar", 48000, "-ac", 2, padded])
            length = seconds(padded)
            wavs.append(padded)
            bits = phrases(s["say"], 5 if short else 9)
            weight = [len(b) + 6 * b[-1:].count(".") + 3 for b in bits]
            spoken = length - gap
            for j, b in enumerate(bits):
                dur = spoken * weight[j] / sum(weight) + (gap if j == len(bits)-1 else 0)
                p = t / f"f{n:05d}.png"; n += 1
                caption(art, b, W, H).save(p, compress_level=1)
                frames.append((p, dur))
                srt.append((clock, clock + dur, b)); clock += dur
            print(f"  scene {i+1}/{len(scenes)} done", flush=True)
        (t/"a.txt").write_text("".join(f"file '{w}'\n" for w in wavs))
        (t/"v.txt").write_text("".join(f"file '{p}'\nduration {x:.4f}\n" for p, x in frames)
                               + f"file '{frames[-1][0]}'\n")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", 0, "-i", t/"v.txt",
             "-f", "concat", "-safe", 0, "-i", t/"a.txt",
             "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", 20,
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", 48000, "-c:a", "aac", "-b:a", "192k",
             "-t", f"{clock:.3f}", "-movflags", "+faststart", out/f"{name}.mp4"])

    def ts(x):
        ms = int(round(x*1000))
        return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    (out/f"{name}.srt").write_text("".join(
        f"{i}\n{ts(a)} --> {ts(b)}\n{x}\n\n" for i, (a, b, x) in enumerate(srt, 1)))
    if not short:
        th = ep.get("thumbnail", {"text": ep["title"]})
        im, dr = base_card(1280, 720, 0)
        card_title(im, dr, 1280, 720, th)
        im.save(out/"thumbnail.png")
    print(f"Made {out/f'{name}.mp4'} ({clock:.0f} seconds)")


# ---------------------------------------------------------------- approval + hand-off
def fingerprint(d):
    """Changes if the script, video or thumbnail changes after approval."""
    h = hashlib.sha256()
    files = [d/"episode.json"] + sorted((d/"output").glob("*.mp4")) + sorted((d/"output").glob("*.png"))
    for f in files:
        h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()


def videos(d):
    return [v for v in ("long", "short") if (d/"output"/f"{v}.mp4").exists()]


def report(slug):
    d, ep = episode(slug)
    bad, warn = problems(d, ep)
    vids = videos(d)
    if not vids:
        die("render a video first")
    imgs = [s for s in ep.get("scenes", []) + ep["short"]["scenes"] if s["card"] == "image"]
    L = [f"VIDEO READY - needs your OK: {slug}", "", f"Title: {ep['title']}",
         f"Short: {ep['short']['title']}",
         "Length: " + ", ".join(f"{v} {seconds(d/'output'/f'{v}.mp4'):.0f}s" for v in vids),
         f"Planned: {ep.get('publish_at', 'not set')}",
         f"AI label: {'ON' if ep.get('made_with_ai') else 'off'}",
         f"Outside images: {len(imgs)}" + "".join(f"\n  - {s['image']}: {s['rights']}" for s in imgs),
         f"Facts: {len(ep['facts'])}"]
    L += [f"  - {f['claim']} [{', '.join(f['sources'])}]" for f in ep["facts"]]
    L += ["", "MUST FIX: " + "; ".join(bad) if bad else "Checks: passed"]
    L += [f"Note: {w}" for w in warn]
    L += ["", "After your OK: files go to the ready-to-post folder; you upload them",
          f"Reply: approve {slug}  |  edit: <what to change>  |  reject"]
    text = "\n".join(L)
    (d/"output"/"report.txt").write_text(text + "\n")
    print(text)


def approve(slug, words):
    d, ep = episode(slug)
    bad, _ = problems(d, ep)
    if bad:
        die("cannot approve: " + "; ".join(bad))
    if not videos(d):
        die("nothing rendered yet")
    if "approve" not in words.lower() or slug not in words:
        die(f"the approval message must say: approve {slug}")
    (d/"approval.json").write_text(json.dumps(
        {"words": words, "when": datetime.datetime.now().astimezone().isoformat(),
         "fingerprint": fingerprint(d)}, indent=1))
    print("Approval saved. Any change to the video cancels it.")


def publish(slug):
    d, ep = episode(slug)
    f = d/"approval.json"
    if not f.exists():
        die("not approved. Show the report and wait for the owner's reply.")
    if json.loads(f.read_text())["fingerprint"] != fingerprint(d):
        die("the video changed after it was approved. It needs a new approval.")
    dest = ROOT/"ready-to-post"/slug
    if dest.exists():
        shutil.rmtree(dest)          # never mix files from an older version
    dest.mkdir(parents=True)
    for x in (d/"output").iterdir():
        shutil.copy2(x, dest)
    text = ""
    if ep.get("format") != "short":
        text = f"LONG VIDEO\n{ep['title']}\n\n{ep['description']}\n\nTags: {', '.join(ep['tags'])}\n\n"
    (dest/"text-to-paste.txt").write_text(
        text + f"SHORT / TIKTOK\n{ep['short']['title']}\n\n{ep['short']['description']}\n\n"
        f"AI label: {'turn ON' if ep.get('made_with_ai') else 'not needed'}\n")
    print(f"Ready to upload by hand: {dest}")


def new(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        die("episode names use only small letters, numbers and dashes")
    d = EPISODES/slug
    if d.exists():
        die("that episode already exists")
    d.mkdir(parents=True)
    shutil.copy(ROOT/"studio"/"template.json", d/"episode.json")
    print(d/"episode.json")


def doctor():
    cfg = config()
    ok = True
    def line(good, text, fix=""):
        nonlocal ok
        ok &= bool(good)
        print(("OK    " if good else "FIX   ") + text + ("" if good or not fix else f"  ->  {fix}"))
    line(shutil.which("ffmpeg"), "ffmpeg", "brew install ffmpeg")
    for m in ("PIL", "soundfile", "kokoro_onnx"):
        try:
            __import__(m); line(True, m)
        except Exception as e:
            line(False, f"{m} ({type(e).__name__})", "run setup.sh again")
    if cfg["voice"]["engine"] == "kokoro":
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            line((ROOT/"models"/f).exists(), f, "run setup.sh again")
    if cfg["voice"]["engine"] == "voicestudio":
        try:
            LOCAL.open(VOICESTUDIO + "/health", timeout=5).read(); up = True
        except OSError:
            up = False
        line(up, "VoiceStudio is running", "open the VoiceStudio app")
    line(shutil.which("hermes"), "Hermes", "see START-HERE.md")
    sys.exit(0 if ok else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["doctor", "new", "check", "render", "report", "approve", "publish"])
    p.add_argument("slug", nargs="?")
    p.add_argument("--short", action="store_true")
    p.add_argument("--words", default="")
    a = p.parse_args()
    if a.command == "doctor":
        return doctor()
    if not a.slug:
        die("say which episode")
    if a.command == "new": new(a.slug)
    if a.command == "render": render(a.slug, a.short)
    if a.command == "report": report(a.slug)
    if a.command == "approve": approve(a.slug, a.words)
    if a.command == "publish": publish(a.slug)
    if a.command == "check":
        bad, warn = problems(*episode(a.slug))
        for b in bad: print("MUST FIX:", b)
        for w in warn: print("Note:", w)
        print("Failed" if bad else "Passed")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
