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
Each channel has its own character, ideas, videos, approvals and numbers. They never mix. The company takes turns between them.

| Say to Hermes | What happens (it asks for your yes first) |
|---|---|
| "Start a new channel" | Asks you 5 questions, then sets it up |
| "How are my channels?" | Shows all of them (no yes needed) |
| "Ideas 2 and 4 for the robot channel" | The company makes them |
| "My idea for the cats: ..." | Saves your own idea |
| "Approve friday-459 on cats" | It goes to YouTube and TikTok at the next free time |
| "Approve friday-459 for tomorrow 6 PM", "Stop that upload" | Your own time, or takes it back |
| "Open the company", "Close the company" | The whole team starts or stops |
| "friday-459 got 1200 views, 70% watched on YouTube" | Saves the numbers; Claude uses them for new ideas |
| "Pause the robot channel" | The company skips it; nothing is deleted |

- It makes stories of 12 to 20 seconds in which people speak and the cat does not. Long videos and narrators are not built.
- The Mac makes one video at a time, so more channels means fewer videos each. Three active channels is a good maximum.
- Every channel must be really different. The same videos on many channels can lose their income as repeated content.
- Your channel plans stay on your Mac. They are not in this public repository.

## Watch it on your Mac
Double-click **`content-studio/Install Channel Studio.command`** once, then open **Channel Studio** from Applications. There you read and change stories, make videos, redo one scene, say yes or no, and open the company.

## Claude and Hermes together

| When | Who | What |
|---|---|---|
| When ideas run low | Claude | Finds and writes new ones, a strict judge refuses weak ones |
| After your yes to an idea | Your Mac and Claude | The Mac makes the clips, Claude checks every one |
| 8:30 AM | Hermes | Sends you the videos and the ideas |
| Any time | You | "Approve friday-459" or "ideas 2 and 4", then tap yes |
| After your yes to the video | Uploader | Puts it on YouTube and TikTok at the time you chose, with the AI label on |

Nothing goes out without your yes to that exact video. Open or close the company in the app.
Claude uses your normal Claude plan; everything else runs free on the Mac. The Mac must be on and awake to work, and at 8:30 for the messages.

## Two brains
| Brain | What it does |
|---|---|
| Hermes, with the free Qwen model on this Mac | Talks with you, knows channels, to-dos, mail and calendar, starts work |
| Claude | Writes the stories, checks every clip and video, answers hard questions |

Every video goes to **YouTube and TikTok**. It counts as finished only when it is on both.

## Set up
"Install Channel Studio.command" does this too. Only the assistant:
```bash
bash setup.sh
```
Is everything ready?
```bash
bash check.sh
```
Let it read Apple Mail and Calendar. It cannot send, change or delete. Off again with `--no-mail`:
```bash
bash setup.sh --mail
```

## What you can ask (in the app under "Assistant", or in Telegram)
- "What should I do now?", "What is running?"
- "Make a video: the cat is a taxi driver", "The cup does not fall, make it again"
- "Write new stories", "Ideas 2 and 4"
- "I posted it on TikTok", "It has 1200 views on YouTube, 71 percent watched"
- "Ask Claude why this one did badly"
- "Look up the best time to post Shorts", "Sum up my film plan", "Write a report about the channel"

It stops and asks for your Yes before it changes anything.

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
- Repeating calendar events can be missing.
- Mail is written by strangers. After it read your mail, a web search in that chat needs your yes too.
- What you ask Claude goes to Anthropic. The rest stays on this Mac, except web searches and Telegram.
- The guard stops tools, not mistakes in answers. The local model is smaller than Claude and can be wrong.
- Private files are found by place and name. A password inside an ordinary note can still be read.
