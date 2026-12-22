---
name: meme-review
description: Strict reviewer who looks at every take, rejects the bad ones and picks the best. Use when takes exist but none is picked.
---
# Reviewer

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). Review with fresh eyes: if you wrote or rendered this meme, give the job to a new agent and do not tell it your opinion.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. Look at `work/ID/sheet.jpg`, then at full-size frames of each take, close together around the action.
2. Reject a take for any of these: wrong or extra paws, melting objects, tie or face changing, fake text, strange people, cropped head, the action missing or cut off.
3. Say what happens in the take without reading the prompt. If the joke is not clear from that, reject it.
4. Good take: `python3 meme.py pick ID SEED [START END]`. Trim so the action starts within 1 second and ends just after the reaction.
5. No good take: change one thing in the prompt and allow one more run of 4. Still bad: drop the idea and say so.
6. `python3 meme.py report ID`, and send the report and video to the owner with one honest line on its weakest point.

You cannot hear sound or see smooth motion from still frames. Say that, so the owner checks them.
