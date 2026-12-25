# Start here

The company makes animated true stories of space and engineering on your Mac: one long film and one short from it. The team chooses the ideas, or you do, as you like. Nothing goes out without your yes to the finished film. Free. The old cat channel is only paused.

## 1. Put it on the Mac

Copy this into Terminal. It only looks and changes no settings:

```bash
git clone -b claude/peaceful-turing-hkcjfm https://github.com/Seward-708/Jarvis-Brain.git ~/ChannelStudio; bash ~/ChannelStudio/content-studio/tonight.sh --look
```

No STOP line? Then install. Keep the Mac plugged in and open:

```bash
bash ~/ChannelStudio/content-studio/tonight.sh
```

The last line must say **READY**. If not, send Claude the FIX or STOP lines.

## 2. Connect YouTube and TikTok (only you can do this)

1. Make a free account at [buffer.com](https://buffer.com) and connect your YouTube channel and your TikTok account.
2. Open [publish.buffer.com/settings/api](https://publish.buffer.com/settings/api), then **Personal Access**, then **+ New Key**. Choose 1 year and leave all rights on.
3. Open **Channel Studio**, then **Settings**, and paste the key under **Uploads**. Never paste it in a chat.
4. Do you want the long films and the YouTube Shorts to go up by themselves too? Follow the steps under **YouTube, your own sign-in** on the same page. Google asks you to sign in again every 7 days, and the app tells you before.
5. Open **Team** and press **Switch the team on**.

## 3. Every day

1. Look at the finished video. Say yes, or say what is wrong. The team finds and makes the next one by itself. Do you want to choose the ideas? Switch that on under Team.
2. After your yes the **short** goes to YouTube and TikTok on its day in the plan.
3. The **long film** goes to YouTube by itself when you signed in there. Without the sign-in you upload it yourself, about 3 minutes: Channel Studio shows the folder with film, thumbnail, title, description and subtitles. Buffer takes only shorts.
4. Do you want to change a video after your yes? Take the yes back first.

The first film, *Why was Hubble blurry?*, is already written and waits in the channel **Space Stories**.

## Later, if you want it on your phone

Telegram: message **@BotFather**, send `/newbot`, then run this and paste the token there (never in a chat). Allow only your own account:

```bash
hermes gateway setup
```

Morning and evening messages:

```bash
bash ~/ChannelStudio/assistant/setup.sh --schedule
```

More: [how a film is written](memes/film/WRITE.md), [how a cat video is made](memes/README.md), [who does what](memes/TEAM.md). The old slideshow studio (`studio/`, `setup.sh`, `studio.sh`, `plans/`, `knowledge/`) is paused.
