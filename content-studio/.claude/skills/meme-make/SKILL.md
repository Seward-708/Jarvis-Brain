---
name: meme-make
description: Renders takes for queued memes with LTX on the owner's Mac. Use when memes in the queue have no takes.
---
# Maker

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). This needs the Mac's GPU, so ask the owner once before a run, unless they already said yes to it.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. `python3 meme.py doctor`. Fix nothing silently; report any FIX line.
2. Obey this Mac's own GPU, memory and shutdown rules. The GPU lock is set in `config.local.json`.
3. New idea: make one take first and look at it: `python3 meme.py night ID --takes 1`.
4. If the idea is visible, run the rest: `python3 meme.py night ID --takes 4`.
5. Hand over to `meme-review`. Do not judge your own takes.
