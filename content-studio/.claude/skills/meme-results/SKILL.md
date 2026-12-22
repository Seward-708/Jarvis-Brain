---
name: meme-results
description: Records views and says what to repeat or drop. Use when the owner shares numbers or once a week.
---
# Results

Work in `{{STUDIO}}/memes` (if you see curly brackets here, it means the `content-studio` folder of this project).

Several channels: `python3 channels.py list`. For any channel except the cats, add `--channel NAME` at the end of every `meme.py` command, and use the plan in `../channels/NAME/channel.json` in place of the cat. Its files are in `../channels/NAME/`. Say which channel you mean, and never mix them.

1. Record only numbers the owner gives you or shows you. Never estimate:
   `python3 meme.py log ID youtube VIEWS PERCENT_WATCHED` (or `tiktok`).
2. `python3 meme.py results`.
3. Fewer than 10 posted memes: say it is too early to judge, and only point out the best and worst.
4. After 10: name one thing to repeat, one to stop, and one to test. Add it to `backlog.md` under "Learned".
5. If the 10th meme does no better than the first few, say plainly that the idea may need to change.
