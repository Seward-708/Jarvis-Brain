# My Hermes assistant

A private assistant on your Mac. It reads and answers. **It asks before everything else.** Tested on Hermes 1.0.8.

| You chose | How it works |
|---|---|
| Simple English, short | `SOUL.md` |
| Telegram on your phone | You make the bot (below) |
| Only read and answer | The `ask-first` guard. If the guard breaks, Hermes blocks the action |
| Whole home folder | It can read it, except places with passwords, keys, browser data, Mail and Messages |
| Morning and evening message | 8:30 AM and 8:30 PM, when the Mac is on and awake |
| Free on the Mac | The local Qwen model; no paid AI |
| Email and calendar | **Not connected yet** |

## Several channels
Each channel has its own character, ideas, videos, approvals and numbers. They never mix. One night job takes turns between them.

| Say to Hermes | What happens (it asks for your yes first) |
|---|---|
| "Start a new channel" | Asks you 5 questions, then sets it up |
| "How are my channels?" | Shows all of them (no yes needed) |
| "Ideas 2 and 4 for the robot channel" | They are made on the next night run |
| "My idea for the cats: ..." | Saves your own idea |
| "Approve friday-459 on cats" | Prepares the upload folder |
| "friday-459 got 1200 views, 70% watched on YouTube" | Saves the numbers; Claude uses them for new ideas |
| "Pause the robot channel" | The night job skips it; nothing is deleted |

- It makes short one-shot clips with a caption. Long videos and talking narrators are not built.
- The night time (3 hours) is shared, so more channels means fewer videos each. Three active channels is a good maximum.
- Every channel must be really different. The same videos on many channels can lose their income as repeated content.
- Your channel plans stay on your Mac. They are not in this public repository.

## Watch it on your Mac
Double-click **`content-studio/Open Channel Watch.command`**. It shows every channel: videos waiting, ideas, last night and numbers. It only looks and refreshes by itself. "Copy my yes" copies the words to send to Hermes or Claude. It works only on this Mac, not on your phone; there, ask Hermes "How are my channels?".

## Claude and Hermes together

| When | Who | What |
|---|---|---|
| 1:30 AM | Claude | Turns the ideas you picked into memes |
| Night | Your Mac | Makes the clips |
| Night | Claude | Checks every take and drops bad ones. Low on ideas? Writes 5 new ones |
| 8:30 AM | Hermes | Sends you the videos and the ideas |
| Any time | You | "Approve friday-459" or "ideas 2 and 4", then tap yes |
| After your yes | Hermes | Prepares the upload folder |
| When you like | You | Upload it by hand with the AI label on |

Nothing is ever posted by itself. Turn the night job on: `python3 ../content-studio/memes/auto.py on`. Off: `off`.
Claude uses your normal Claude plan; everything else runs free on the Mac. The Mac must be on and awake at 1:30 and 8:30.

## Set up
```bash
bash setup.sh
```
```bash
python3 test_guard.py
```

## What you can ask
- "Look up the best time to post Shorts" (skill `look-up`)
- "Sum up my film plan" (skill `sum-up`)
- "Write a report about the channel" (skill `write-report`)
- "What's next today?", "Show me the memes", "Ideas 2 and 4"

## Engines
```bash
bash install-engines.sh
```
All free, no accounts:

| Engine | For |
|---|---|
| Qwen on the Mac | Thinking |
| Whisper | Understanding your voice messages (about 500 MB, downloaded with the first one) |
| Piper | Speaking, on the Mac |
| DuckDuckGo search | Looking things up. The search words go to the internet |
| python-telegram-bot | Telegram |

Check them any time: `bash check-engines.sh`. LTX, ffmpeg and Pillow belong to the meme studio and are already set up. Hermes's browser, screen control and paid services are left out on purpose.

## Telegram (only you can do this)
1. In Telegram, message **@BotFather**, send `/newbot`, and copy the token. Never paste it into a chat with an AI.
2. Run this on the Mac, choose Telegram, paste the token there, and allow only your own account:
   ```bash
   hermes gateway setup
   ```
   ```bash
   hermes gateway install
   ```
3. Say hello to your bot and send `/sethome`.
4. Turn on the morning and evening messages:
   ```bash
   bash setup.sh --schedule
   ```

When it asks for a yes, read what it wants to do first. Choose **once**, not "always". Never use `/yolo`: it turns the asking off.

Undo everything: `bash setup.sh --undo`

## Limits
- The guard stops tools, not mistakes in answers. The local model is smaller than Claude and can be wrong.
- Private files are found by place and name. A password inside an ordinary note can still be read.
