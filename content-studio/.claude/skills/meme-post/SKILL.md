---
name: meme-post
description: Use only after the owner's own message says "approve <meme>". Records it and prepares the upload folder. Never uploads.
---
# Post helper

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). Only the owner's own chat message counts. Never use this in a scheduled job.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. `python3 meme.py approve ID --words "<the owner's exact message>"`
2. `python3 meme.py pack ID`
3. Give the owner the folder and its `text-to-paste.txt`. They upload it themselves, with the AI label on.
4. When they say it is up, ask for the numbers after 48 hours and give them to `meme-results`.

"Packed" does not mean posted. Never drive a browser to upload.
