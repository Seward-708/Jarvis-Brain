---
name: bibu-publish
description: Use only when the owner replies "approve <episode>" in chat. Records the approval and hands the video over for posting.
version: 1.0.0
metadata:
  hermes:
    tags: [youtube, tiktok, publishing]
---
# Hand over an approved video

Only the owner's own chat message counts, and it must name the episode. Never use this in a scheduled job.

1. In `{{STUDIO}}`, run `./studio.sh approve <slug> --words "<the owner's exact message>"`.
2. Run `./studio.sh publish <slug>`. Hermes will ask the owner to confirm. That is expected; never work around it.
3. Report exactly what the command printed. "Ready to upload" does not mean the video is live: the owner uploads it by hand.

If the owner asks for a change, edit `episode.json`, render both versions again and send a new report. The old approval no longer counts.
