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

## Set up
```bash
bash setup.sh
```
```bash
python3 test_guard.py
```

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
