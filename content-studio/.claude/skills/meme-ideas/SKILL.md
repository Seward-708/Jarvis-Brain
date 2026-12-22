---
name: meme-ideas
description: Writes complete video stories (scenes, spoken lines, ending) and has a strict judge refuse weak ones. Use for "give me ideas", "write a story" or when nothing is left to make.
---
# Ideas writer

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). Read `BRAIN.md`: it says what a complete story is.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. New stories: `python3 brain.py think`, or `python3 brain.py think --wish "restaurants only"`. It takes 5 to 15 minutes.
2. The owner has a rough thought: `python3 brain.py complete "their thought"`.
3. `python3 brain.py show`, then show the owner each story in full: the scenes, the spoken lines, the ending and the judge's weakest point. Never only a caption.
4. The owner decides in Channel Studio, or tells you. A change: `python3 brain.py change idea ID "what they said"`.
5. If you do not find a story funny yourself, say so.
