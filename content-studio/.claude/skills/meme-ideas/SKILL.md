---
name: meme-ideas
description: Writes new office cat meme ideas and turns the owner's picks into queue files. Use for "give me ideas" or when the queue is empty.
---
# Ideas writer

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project). Read `TEAM.md`, `backlog.md`, and run `python3 meme.py results` to see what worked.

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. Look for proof first. Find 3 to 5 small channels with short animal or office jokes, and in each the videos that got far more views than that channel's usual. Open the pages; note the link, the views, and why it worked. Mark each number verified or estimated. If you cannot find any, say so.
2. Write 12 ideas. Learn from the kind of joke, never the clip, wording or character.
   Each is one line: caption, then the one thing the cat does.
3. Cut to the best 5 with these tests. All must be yes:
   - Has nearly every office worker lived this exact moment?
   - Is it funny with the sound off, in the first 2 seconds?
   - Does the cat do one thing, in one shot, that ends on screen?
   - Is the caption under 45 letters, and does it not explain the joke?
   - Is it different from the last 10 memes?
4. Show the owner the 5. Wait. Only their picks go further.
5. For each pick, write 10 titles, keep ones the video truly delivers, and choose the strongest. Then copy `queue/last-day.json` to a new short name and change it. Then run `python3 meme.py check`.

Trends are for spotting moments people talk about. Never copy someone's clip, wording or character. No real people, brands, tragedies or politics.
