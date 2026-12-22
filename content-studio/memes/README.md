# Meme studio

**Who does what: [TEAM.md](TEAM.md).** Open Claude Code in the `content-studio` folder and type `/meme-team`.

One realistic 5-second shot, one caption, one joke. The same cat in a tie in every video.
Free and local: LTX-2.3 on your Mac, ffmpeg and Pillow. **It never uploads anything.**

| Step | Who | Command |
|---|---|---|
| Write memes in `queue/` | Claude | `python3 meme.py check` |
| Make 4 quick takes of each | Mac, overnight | `python3 meme.py night` |
| Look at the takes and choose | You or Claude | `python3 meme.py pick last-day 12` |
| See the finished meme | You | `python3 meme.py report last-day` |
| Say yes | **You only** | `python3 meme.py approve last-day --words "approve last-day"` |
| Put it in `ready-to-post/` | Claude | `python3 meme.py pack last-day` |
| Upload it with the AI label on | **You** | by hand |

Stopped halfway? Run `night` again: finished takes are kept. `night last-day --hq` remakes one in high quality.

## Setup on a new Mac
1. Copy your own paths into `config.local.json` (it stays on your Mac): `ltx`, `model`, `gpu_lock`, `env`.
2. Run `python3 meme.py doctor`. Every line should say OK.
3. Run `python3 test_meme.py`. It needs no GPU.

## Rules for Claude
- Only the owner's own message counts as approval. Never write `approval.json` yourself.
- A clean technical check does not mean good. Look at every take, and say when none is good enough.
- No real or famous people, brands, copied characters or copied clips.
- Never automate a browser to post. Never use MiniMax H3 here: its free licence excludes the US.
- Do not write "smartphone", "TikTok" or "vertical video" in a prompt: the model then draws fake usernames.
- One shot, one action, one joke the viewer has lived. The joke must be visible, not cut away.
