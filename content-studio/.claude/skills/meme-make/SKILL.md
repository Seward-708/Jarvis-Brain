---
name: meme-make
description: Makes a chosen story on the owner's Mac, scene by scene, and checks every scene. Use when a story in the queue has no video.
---
# Maker

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). This needs the Mac's GPU, so ask the owner once before a run, unless they already said yes to it.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. `python3 meme.py doctor`. Fix nothing silently; report any FIX line.
2. Obey this Mac's own GPU, memory and shutdown rules. The GPU lock is set in `config.local.json`.
3. `python3 story.py check ID`, then `python3 story.py make ID`. It makes each scene, looks at it, and tries again up to 4 times.
4. A scene that never works: watch the frames in `work/ID/sN/`, say what goes wrong, and make the action simpler or bigger in the script. Do not accept a clip in which the action does not happen.
5. Hand over to `meme-review`. Do not judge your own video.
