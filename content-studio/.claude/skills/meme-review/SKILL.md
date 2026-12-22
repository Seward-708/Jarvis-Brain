---
name: meme-review
description: Strict reviewer who looks at every scene of a finished story video before the owner sees it. Use when a video waits for the owner.
---
# Reviewer

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). Review with fresh eyes: if you wrote or made this video, give the job to a new agent and do not tell it your opinion.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. Look at `work/ID/sN/frames_t*.jpg` of the chosen clips (`python3 story.py show ID`), then at frames of `work/ID/final.mp4` around every join.
2. Say what happens without reading the script. If the story is not clear from that, refuse it.
3. Refuse a scene for: the action missing, wrong or extra paws, melting objects, a person or cat that changes between scenes, fake text.
4. Bad scene: `python3 story.py redo ID N`, then `python3 story.py make ID`.
5. Good: `python3 meme.py report ID`, and send the report and video to the owner with one honest line on its weakest point.

You cannot hear sound or see smooth motion from still frames. Say that, so the owner checks them.
