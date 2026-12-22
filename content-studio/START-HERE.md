> **Paused.** This is the old slideshow studio. The channel now makes one-shot cat memes: see [memes/README.md](memes/README.md). Do not turn on the daily schedule.

# Set up your Mac

Everything here is free and runs on your Mac. No API keys, no subscriptions. Telegram (free) carries the reports to your phone, and research uses free web search.

Do these in order. Copy each command into the **Terminal** app and press Return.

## 1. Install the video studio
Unzip the folder so it sits in your home folder as `content-studio`. Then:

```bash
cd ~/content-studio
bash setup.sh
```

This installs ffmpeg, a private copy of Python and the free voice (about 350 MB). If it says Homebrew is missing, install it from https://brew.sh first.

Test it. This makes the Harold Short:

```bash
./studio.sh render harold --short
open episodes/harold/output/short.mp4
```

## 2. Install Hermes
```bash
curl -fsSL https://hermesagent.com/install.sh | bash
```

Open a **new** Terminal window, then:

```bash
hermes model
```

Choose **Local models**, then the one marked ★. Hermes picks what fits your Mac's memory, downloads it (many GB) and starts it. No account or key.

A local model writes weaker scripts and makes more mistakes than a big cloud one, so read every report's facts before you approve.

## 3. Connect Telegram
In Telegram, message **@BotFather**, send `/newbot` and copy the token it gives you. Then:

```bash
hermes gateway setup
hermes gateway install
```

Choose Telegram, paste the token, and allow only your own account. Then open your new bot in Telegram, say hello, and send `/sethome` so reports come to that chat.

## 4. Turn the channel on
```bash
cd ~/content-studio
bash connect-hermes.sh
```

It adds the skills, tests the approval lock and creates the schedule: a new video at 8:00 every day and a review at 9:00 on Mondays. Your Mac must be on, awake and plugged in.

## 5. Try it
Send your bot: **"Send me the report for harold."** Then reply `approve harold`. Hermes asks once more before it hands the video over.

---

## How posting works

After you approve, the videos and the text to paste go into `ready-to-post`. You upload them to YouTube and TikTok yourself. That is free, and nothing can go out by accident.

## Optional: a better voice with VoiceStudio

The studio starts with **Kokoro**, which needs no setup. **VoiceStudio** is a free app that can design a voice only your channel has.

1. Install it (needs an Apple Silicon Mac and about 10 GB free):
   ```bash
   brew tap debpalash/tap
   brew trust --cask debpalash/tap/voicestudio
   brew install --cask debpalash/tap/voicestudio
   ```
2. In its **Model Catalogue**, install **VoxCPM2** and select it.
3. Design a voice, for example "calm male narrator, dry humour, American accent", and save it with a name.
4. In `config.json`, set `engine` to `voicestudio` and `voicestudio_voice` to that name.
5. Keep the app open while videos are made, including at 8:00.

**Don't use VoiceStudio's default voice, OmniVoice.** Its licence forbids commercial use, and you plan to earn from this channel. The studio refuses it. Skip VoiceStudio Pro and Cloud too: you don't need them.

## Commands

| Command | What it does |
|---|---|
| `./studio.sh doctor` | Checks the installation |
| `./studio.sh render <name>` | Makes the long video (add `--short` for the Short) |
| `./studio.sh report <name>` | Shows the approval report |
| `hermes cron list` | Shows the schedule |
| `hermes cron pause <id>` | Stops a scheduled job |

## Good to know
- Approval is tied to the exact video. If anything changes, you must approve again.
- The lock stops normal publishing commands. It isn't a perfect wall, but nothing here is connected to your YouTube or TikTok account.
- Change `kokoro_voice` in `config.json` to try other free voices, such as `am_fenrir`, `af_heart` or `bm_george`.
