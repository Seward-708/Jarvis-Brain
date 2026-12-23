# How a film is written

**The channel.** True stories of space and engineering, 10 to 12 minutes, told with moving drawings. The viewer comes for one question and leaves understanding how the thing really worked.

**A good story has**
1. **One question** that a person would type or wonder about: "Why was Hubble blurry?"
2. **A small physical cause** one can draw: a chip of coating, a wrong bolt, a metre taken for a foot.
3. **People who could have stopped it**, or who saved it, and the exact moment.
4. **A turn**: what most people believe is not what happened, or the clue was there all the time.
5. **Primary sources**: the accident report, the agency, the museum, the paper. No source, no sentence.

Never: victims as decoration, conspiracy, guesses told as facts, private people, politics, anything about a person that two good sources do not say.

**The voice.** Short sentences, one thought each. Say the surprising thing first. Explain with a thing from daily life. No "in this video", no "let's dive in", no questions one after another, no drama words (shocking, insane, terrifying). Numbers as people say them: "one point three millimeters". What is probable is called probable: "most likely". About 150 words are one minute.

**The shape.** The first chapter is one minute and gives the whole mystery with its answer in outline, so nobody feels cheated. Then 5 to 7 chapters. Each ends with a reason to stay. The last one gives the lesson in two sentences and names the next film.

**Our sign.** The channel shows small mistakes, so the picture itself breaks: at "slip" its right half drops a little, with a sound. Use it exactly once in a film, in the first chapter, on the words that name the mistake. The opening after the first chapter and the closing are added by the program; never write them. Give "next" as the title of the next film, at most 70 letters.

# How the pictures are written

The film is one JSON object:
{"kind": "film", "caption": "Why was Hubble blurry?", "title": "...", "description": "...", "logline": "...", "sources": [{"title": "...", "url": "https://..."}], "pictures": {"m100": {"url": "https://images-assets.nasa.gov/...", "credit": "NASA, ESA"}},
 "chapters": [{"title": "The wrong shape", "mood": "calm | tense | bright", "shots": [SHOT, ...]}], "thumb": {"shot": 1, "words": "1.3 mm off", "tone": "wrong"}, "short": {"shots": [1, 13], "title": "...", "description": "..."}}

SHOT = {"say": "what the voice says, 5 to 48 words", "src": [1], "show": PICTURE, "heads": [{"text": "few words at the top", "at": CUE, "until": CUE, "tone": "wrong"}], "note": "small words at the bottom", "pause": 0.45, "slip": CUE}

**One shot, one idea, 3 to 12 seconds. Something must move because the voice says so. Never a still picture, never a drift over a photo without a reason.**

**The owner approved this look and this voice (am_michael). Do not change them.** Text on a plain background feels like a slideshow: use list, graph, sizes, time, number and quote only when a thing cannot show it, never for more than 8 seconds, never two in a row. "Money, time and a closed room" is a growing coin, a clock and a door that shuts, not three lines of text.

**CUE**: words that the voice says in this shot ("too flat"), so the picture moves exactly then. "too flat +0.5" is half a second later. A number is seconds after the shot begins. "for" is how long a movement takes.
**tone**: right (blue, what should be), wrong (red, the mistake), ink (cream, neutral), gold, soft. Blue and red never mean anything else.

## PICTURE kinds
**scene**, real 3D, the main kind (more than half of all shots):
{"type": "scene", "parts": [...], "moves": [...], "camera": [...], "rays": [...], "labels": [...], "dims": [...], "floor": -0.5, "stars": true}
- y is up, the camera looks from +z. Choose sizes from 0.1 to 10 and keep true proportions where they matter.
- part: {"id": "lens", "shape": ..., "mat": ..., "pos": [x,y,z], "turn": [degrees], "scale": 1, "fade": 1, "in": "id of a group that carries it", "copies": {"n": 6, "around": 1.2} or {"n": 6, "step": [0.4,0,0]}}
- shapes: box size[x,y,z] | ball r | cyl r h (r2 upper radius, hole inner radius) | ring r w | dish r depth thick hole (sag lowers the edge) | lens r thick | lathe profile[[r,y],...] turned around y, a closed outline, counter-clockwise | tube pts[[x,y,z],...] r | spring r h w turns | group. "sweep": [160, 380] leaves the front open, so one looks inside: use it for everything hollow.
- mat: steel brass silver mirror gold copper black dark white grey glass orange concrete rock wood water earth moon skin cloth paper, and glowing: right wrong light
- move: {"part": "lens", "at": CUE, "for": 1.4, and one of "pos", "by" (relative), "turn", "spin" (degrees per second), "scale", "fade", "circle": {"r": 0.7, "turns": 2}, or any size of the shape such as "sag" or "h"}. "sound": "none" or "break". To begin somewhere else, move there at 0 with "for": 0.05.
- camera: first {"eye": [x,y,z], "look": [x,y,z], "lens": 42}, then {"at": CUE, "for": 2.5, "eye": ..., "look": ...}. Go to what the voice talks about. Everything named must be in the picture.
- ray: {"pts": [[x,y,z],...], "at": CUE, "for": 1.6, "tone": "right", "r": 0.014, "until": CUE}: light, force or flow that travels along a path.
- label: {"on": [x,y,z] or {"part": "lens", "off": [x,y,z]}, "text": "at most 4 words", "at": CUE, "until": CUE, "dx": 130, "dy": -60, "tone": "right"}. Put labels on the dark background, beside the thing.
- dim: {"a": place, "b": place, "text": "1.3 mm", "at": CUE, "side": "left"}: a measure between two places.
**photo**: {"type": "photo", "img": "name", "view": {"x": .5, "y": .5, "w": 1}, "moves": [{"at": CUE, "x": .3, "y": .4, "w": .4}], "marks": [{"at": CUE, "x": .3, "y": .4, "r": .05, "text": "..."}], "then": "other name", "wipe": {"at": CUE}, "blur": {"at": CUE, "px": 30}}. x, y, w and r are parts of the picture from 0 to 1. Only real NASA or Wikimedia pictures that you opened. Point at something.
**share**: a thing cut into n parts: n, whole, big, small, cut CUE, lit CUE, skin "hair" or "metal"
**sizes**: true comparison: title, items [{name, value, label, at, tone}]
**graph**: title, x {name, range, ticks}, y {name, range}, lines [{name, pts, at, for, tone, dash}]. Only real numbers, or say in the note that it is a sketch.
**time**: title, from, to, events [{when (a number), label, text, at, tone}]
**list**: title, items [{text, at, mark CUE, ok true or false}]
**number**: value, unit, text, at, decimals, tone
**quote**: text (exact words from the source, and the voice says them), who
**stripes**: optical test pictures: disks [{name, says, bend 0 to 1, bendAt, at, aside, tone}]
