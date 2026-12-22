---
name: bibu-make-episode
description: Research, write, fact-check and render one Before It Blew Up video, then report for approval. Never publishes.
version: 1.0.0
metadata:
  hermes:
    tags: [youtube, tiktok, video]
    related_skills: [bibu-publish, bibu-trends]
---
# Make one episode

Work in `{{STUDIO}}`. Read `AGENTS.md`, `knowledge/brand.md` and `knowledge/hooks.md` first.

1. **Choose.** Open `plans/month-1.md`. Take the next item by date, long video or Short, whose folder in `episodes/` has no `output/report.txt`. Folder names are listed at the end of the plan. Short-only episodes skip the long script and the long render. If three reports are already waiting for an answer, stop and remind the owner instead.
2. **Research.** Open and read at least four sources, including an interview with the person if there is one. Note where they disagree.
3. **Start.** `./studio.sh new <slug>`, then edit `episodes/<slug>/episode.json`. See `episodes/harold/episode.json` for a finished example.
4. **Title.** Write 10 titles of 6 to 12 words. Keep only ones the video fully delivers. Pick one.
5. **Hook, first 60 seconds.** 0-5s: the most surprising true fact, matching the thumbnail. 5-20s: one exact number or detail. 20-40s: what they will learn. 40-60s: a contradiction that reopens the question. No greeting.
6. **Script.** 1,200 to 1,500 words in 30 to 45 scenes for the long video; 90 to 130 words in 6 to 9 scenes for the Short. Short spoken sentences. A new question or turn every 60 to 90 seconds. Write years as words. End with The Bill (what the meme paid, what it cost), then point to the next case.
7. **Pictures.** Cards: `title`, `fact`, `number` (with `label`), `quote` (with `who`), `receipt` (with `rows`), `image` (with `image` and `rights`). `title` and `fact` take an `icon`: smile, camera, laptop, search, photo, globe, speech, ballot, house, clock, money, rules, stage, tools, flame, people. Do not repeat a card and icon pair back to back.
8. **Fact-check.** Reread the script line by line. Every claim must be in `facts` with links. Cut what you cannot support. Quotes must be word for word.
9. **Make.** `./studio.sh check <slug>`; fix every MUST FIX. Then `./studio.sh render <slug>` and `./studio.sh render <slug> --short`.
10. **Report.** `./studio.sh report <slug>`. Send its full text to the owner, then on separate lines `MEDIA:` followed by the full path of `output/short.mp4` and of `output/thumbnail.png`. Say where the long video is saved.

Stop there. Publishing is a separate skill and needs the owner's reply.
