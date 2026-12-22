# Meme studio

**Who does what: [TEAM.md](TEAM.md).** Open Claude Code in the `content-studio` folder and type `/meme-team`.

Stories of 12 to 20 seconds: 3 to 5 scenes, people who speak, a cat that only makes cat sounds, and a new job for the cat every time.
Free and local: LTX-2.3 on your Mac, ffmpeg and Pillow. Claude writes and checks. **It never uploads anything.**

## Channel Studio, the app
Double-click `Install Channel Studio.command` (one folder up) once. After that, open **Channel Studio** from Applications.

| What you do there | What happens |
|---|---|
| Write stories | A writer makes 8 full stories, a strict judge refuses the weak ones ([BRAIN.md](BRAIN.md)). Or you give a rough thought. |
| Read a story | Say yes, edit it, tell the writer what to change, or say no with a reason. It learns from that. |
| Make this video | The Mac makes it scene by scene. After every clip Claude looks: did the cup really fall? If not, it tries again, up to 4 times. |
| Fix a scene | Watch the clips, choose one, or make only that scene again. |
| Yes, this one is good | The file, title and description are ready. **You** upload it with the AI label on. |
| Numbers | You type in the views; the writer reads them before new stories. |

Closing the app stops the work. Finished clips are kept, and "Make" goes on from there.

The same without the app: `python3 brain.py think`, `python3 brain.py show`, `python3 story.py make ID`, `python3 story.py show ID`, then `meme.py report`, `approve` and `pack`.
`python3 story.py setup` installs a free local listener. With it, a clip in which the wrong words are spoken is refused, and subtitles follow the voice.

The six old one-shot clips still work with `meme.py night`, `pick` and `report`.

## Nightly automation (OFF until you turn it on)
Turn it on in Channel settings, or:
```bash
python3 auto.py on
```
Every night at 01:30 it makes up to 2 stories you chose and checks every scene. It stops when 3 videos wait for you, and writes new stories when none are left. It cannot approve or post. The Mac must be awake and logged in; writing and checking use some of your Claude plan. Change `start`, `stories_per_night` or `reviewer` in `config.local.json`, then run `on` again.
```bash
python3 auto.py off
```
On a Mac where Pillow is only in LTX's Python, use that Python instead of `python3` in every command here.

## More channels
`python3 channels.py list`, `new`, `pause`, `resume`. For another channel add `--channel NAME` to any `meme.py` command. The cats live in this folder, the others in `../channels/NAME/` (never committed). `auto.py run` visits every active channel and writes `work/all-channels.html`.

## Setup on a new Mac
1. Copy your own paths into `config.local.json` (it stays on your Mac): `ltx`, `model`, `gpu_lock`, `env`.
2. Run `python3 meme.py doctor`. Every line should say OK.
3. Run every `test_*.py` file. They need no GPU.

## Rules for Claude
- Only the owner's own message counts as approval. Never write `approval.json` yourself.
- A clean technical check does not mean good. Look at every take, and say when none is good enough.
- No real or famous people, brands, copied characters or copied clips.
- Never automate a browser to post. Never use MiniMax H3 here: its free licence excludes the US.
- Do not write "smartphone", "TikTok" or "vertical video" in a prompt: the model then draws fake usernames.
- A story needs a question, an action with a visible result, and an ending nobody expected. See BRAIN.md.
