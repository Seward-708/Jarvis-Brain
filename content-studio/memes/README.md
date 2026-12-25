# Meme studio

**Who does what: [TEAM.md](TEAM.md).** Open Claude Code in the `content-studio` folder and type `/meme-team`.

Stories of 12 to 20 seconds: 3 to 5 scenes, people who speak, a cat that only makes cat sounds, and a new job for the cat every time.
Free and local: LTX-2.3 on your Mac, ffmpeg and Pillow. Claude writes and checks. **Nothing goes out without your yes to that exact video.**

## Channel Studio, the app
Double-click `Install Channel Studio.command` (one folder up) once. After that, open **Channel Studio** from Applications.

Type one sentence, for example "the cat is a doctor and does not listen", and press Enter. Everything else happens by itself:

1. Fifteen jokes, a cold reader picks, a full story, a strict judge, a better last line ([BRAIN.md](BRAIN.md)).
2. The Mac makes each scene. Claude looks at every clip: did it really happen? If not, again. After 4 bad clips the scene is written in a simpler way.
3. The whole video is watched once more without the script. A scene that spoils it is made again.
4. The finished video shows up. **You** press Yes, or say what is wrong and press "Send to the team". After your Yes it goes to YouTube and TikTok on its day in the plan, or now.

If something breaks: open Settings, press "Copy the problem for Claude", and paste it into the chat. "Newest version" on the old pages (the link is in Settings) updates the app.

Before an update by hand: copy the whole folder to another place (on a Mac: `cp -Rc content-studio content-studio-before`), and never start the app from that copy. Lay the new files over the old ones and delete nothing. In a half-made film whose pictures you repaired by hand, write `"approved": true` into its plan (`queue/ID.json`), so the Checker does not have them drawn again.
To go back: lay only the old program files over the folder and keep the current `channels/`, `work/` and `ready-to-post/`. The old copies of these folders do not know what is online already, and a video could go out twice.
The old pages show the studio behind it: read and edit scripts, choose clips, enter views, channels, night job.

Closing the window does not stop the work.

The same without the app: `python3 story.py idea "one sentence"`. Step by step: `python3 brain.py think`, `python3 brain.py show`, `python3 story.py make ID`, `python3 story.py show ID`, then `meme.py report`, `approve` and `pack`.
`python3 story.py setup` installs a free local listener. With it, a clip in which the wrong words are spoken is refused, and subtitles follow the voice.

The six old one-shot clips still work with `meme.py night`, `pick` and `report`.

## The team (OFF until you switch it on)
Press **Switch the team on** on the page Team. It then works by itself while the Mac is awake and logged in:

Researcher, Writer, Judge, Maker, Checker, **your yes to the finished video**, Uploader, Analyst. Hermes is the boss you talk to.

- It chooses the ideas that the plan needs. When you want to choose them yourself, say so on the page Team.
- It takes care that no story comes twice: it knows the videos and ideas of all your channels, and the ones you refused. What you type yourself is always made. When there is a video about it already, you read that in the chat of the app.
- It makes what the plan needs next and rests when enough finished videos wait for you. A video that did not come out well is tried again by itself, twice. Then it asks you.
- A video that you started goes on by itself after a restart of the Mac, also when the app is closed and the team is on.
- "Only at night" is a choice in Settings. The same without the app: `company.py on`, `off`, `status`.
- Two channels are worked on at the same time: one film is written and checked while the Mac draws the other. The Mac draws one at a time.
- Every film with chapters gets subtitles, a short opening of the channel after its first chapter and a closing with a place for the next film. The program adds them by itself. Their words and pictures stand in `film/own/CHANNEL.json`, written like any other shot; the voice speaks them once for all films.
- When the Claude plan is used up, or there is no internet, everything waits and goes on by itself as soon as it works again. No video and no question is lost.
- The team always works at the effort "high", whatever you have set for your own chats, and never with "ultracode". `"effort": "medium"` in `config.local.json` makes it lighter.
- It replaces the night job below.

## Uploads
YouTube and TikTok, through [Buffer](https://buffer.com) and its free plan. TikTok lets only checked companies post in public, and Buffer is one.
1. Make a free Buffer account and connect your YouTube channel and your TikTok account there.
2. In Buffer: Settings, API, make a key. Paste it in Settings, the round button at the top right. It is saved only on this Mac (`~/.config/channel-studio/buffer.key`), never in this folder.

- Your Yes sets the time: the next free time, as soon as possible, or a time you choose. The video goes to Buffer right away, so the Mac may sleep when it goes out.
- Buffer's free plan: 3 accounts, 10 waiting posts for each, and two YouTube videos a day. Two channels on both sites are 4 accounts: connect TikTok for both channels first, and use your own YouTube sign-in for YouTube. An account that is missing never stops the others, and the app says what you put online by hand.
- The AI label is always on, "made for kids" is off, YouTube gets it as a public Short.
- "Stop the upload" takes it back until it is out. A video that changes after your yes is taken back by itself.
- When an answer gets lost, it looks in Buffer first and never sends a second one on a guess. An account that Buffer lost is named in Settings. After you connected it there again, press "Read my accounts again".
- To change a video after your yes, take the yes back first.
- Views come back through Buffer; once a week the Analyst turns them into short lessons for the Writer.

## The older night job
Turn it on in Channel settings, or:
```bash
python3 auto.py on
```
Every night at 01:30 it makes up to 2 stories you chose and checks every scene. It stops when 3 videos wait for you, and writes new stories when none are left. It cannot approve or post. The Mac must be awake and logged in; writing and checking use some of your Claude plan. Change `start`, `stories_per_night` or `reviewer` in `config.local.json`, then run `on` again.
```bash
python3 auto.py off
```
On a Mac where Pillow is only in LTX's Python, use that Python instead of `python3` in every command here.

## More channels
`python3 channels.py list`, `new`, `pause`, `resume`. For another channel add `--channel NAME` to any `meme.py` command. The cats live in this folder, the others in `../channels/NAME/` (never committed). `auto.py run` visits every active channel and writes `work/all-channels.html`.

## Setup on a new Mac
1. Copy your own paths into `config.local.json` (it stays on your Mac): `ltx`, `model`, `gpu_lock`, `env`.
2. Run `python3 meme.py doctor`. Every line should say OK.
3. Run every `test_*.py` file. They need no GPU.

## Rules for Claude
- Only the owner's own message counts as approval. Never write `approval.json` yourself.
- A clean technical check does not mean good. Look at every take, and say when none is good enough.
- No real or famous people, brands, copied characters or copied clips.
- Never automate a browser to post. Uploads go only through `publisher.py` and `youtube.py`, only after the owner's yes. Never use MiniMax H3 here: its free licence excludes the US.
- Do not write "smartphone", "TikTok" or "vertical video" in a prompt: the model then draws fake usernames.
- A story needs a question, an action with a visible result, and an ending nobody expected. See BRAIN.md.

## Numbers
Followers, views and watch hours come in by themselves, once a day (`counts.py`). Nobody types them.
- TikTok: followers and views, from the page TikTok makes for showing a profile on other websites. It starts after the step "Make the TikTok account" is ticked. TikTok does not tell this way how long people watch.
- YouTube: subscribers, views and watch hours, with the owner's own sign-in, where `youtube.py` is installed. Watch hours need the YouTube Analytics API and its permission (`yt-analytics.readonly`).
- A number that can not be read stays away and the page says why. It never guesses.

## Your phone

In Channel Studio open Settings, "Your phone", then "Link it", and scan the code. A code works for ten minutes, then the page shows a new one. The phone shows the same dashboard, live from the Mac, on the same Wi-Fi. No account and no cloud.
A phone gets in only with its own secret (`phone.py`). Remove a phone, or switch it off, on the same page. Use it on your home Wi-Fi, not on public Wi-Fi: the connection is not encrypted.
