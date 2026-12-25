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

**Never again (found by the checker in the first film):**
- The picture shows what the voice names, at that moment. A launch has the shuttle, a shower has water, "astronomers crowd around" has people. A title never stands over another thing.
- "It", "they" and "this" are things too: what is meant is big in the picture and has its label from the first moment. On a phone a thing smaller than a tenth of the picture is only a dot.
- An arrow that pushes a swinging thing points the way the thing moves at that moment. Let it tilt in steps with moves of its own (not with swing), and end each arrow with "until" when it turns back.
- Words of a person over a photo name the speaker: "Said by Prof. Farquharson". Never write who took a photo when the source does not say it.
- No picture begins empty: for stripes, sizes and lists the first thing begins at -0.5.
- The first picture of the film is what YouTube shows before anybody hears a word. It does not fade in from black: the thing stands there at once, large, and is already moving ("at": -1 lets a move or a title begin before the film does).
- Nothing stands still for 3 seconds. Give the camera a first move at 0 ("at": 0, "for": 3 or more), and let things arrive when they are named.
- Words stay for 1.2 seconds or more. When the word comes late in the shot, make the pause longer.
- A group can not fade. Its parts fade, or it comes from outside the picture.
- The same thing has the same parts, material, place and shape in every shot. A shot begins where the one before it ended.
- Arms and rods that turn together turn by the same angle, so they never cross.
- When a thing is named for the first time, one sees it whole, closed and alone. The cut and the things on it come later, in the shot that explains them, or the answer is given away.
- A round thing is seen from slightly above, so that its whole round rim shows. From the side, or cut open, a cylinder looks like a square. A dial says on its face what it measures.
- A real photo of a room full of people needs a way to the thing: move the view to it until it is large, and put a mark around it.
- A thing that waits for its word is outside the picture, or its parts have "fade": 0. A corner of it at the edge looks like a mistake.
- Nothing floats by mistake. What is not in space stands on the floor, lies on a table or hangs on something that one sees.
- Every heading, label and note says only what the voice or the facts say: no name, number or year of your own.
- Two parts never share a surface (the same hole, size or cut at the same place): they flicker. Make one a little bigger.
- Light and tools go around solid things, never through them. A label is only true when the picture already shows it.
- The short is drawn on a tall screen. Everything in a picture can have "tall": {...}, its own values for that screen, such as another camera or "dx" and "dy" of a label. They change nothing in the wide film.
- The thumbnail shows the thing its words speak about. A number belongs to the part that had it. "camera" and "hide" in thumb choose the view.
- The same device keeps the same state (also the same mistake) until the story changes it.
- Check the physics: a mirror that is too flat at the edge brings the edge light together FARTHER away.

## PICTURE kinds
**scene**, real 3D, the main kind (more than half of all shots):
{"type": "scene", "parts": [...], "moves": [...], "camera": [...], "rays": [...], "labels": [...], "dims": [...], "floor": -0.5, "stars": true}
- "floor" is the height of the ground: it catches the shadows and shows a soft pool of light. Give it to every scene in which people or things stand, and put their feet exactly on it. Leave it away for space and for things that float.
- "sky": "day", "dusk" or "night" draws a sky, a horizon and the light that belongs to it. Give it to every scene that happens outside. Without it the background is dark navy, and a bright day looks like night. Indoors, in space and for a thing alone leave it away. "light": [x, y, z] moves the sun: x to the right, y up, z to the viewer.
- y is up, the camera looks from +z. Choose sizes from 0.1 to 10 and keep true proportions where they matter.
- part: {"id": "lens", "shape": ..., "mat": ..., "pos": [x,y,z], "turn": [degrees], "scale": 1, "fade": 1, "in": "id of a group that carries it", "copies": {"n": 6, "around": 1.2} or {"n": 6, "step": [0.4,0,0]}}
- shapes: box size[x,y,z] ("hole": 0.2 cuts a round hole of that radius through its thinnest side, "hole": [0.4, 0.3] one with corners, "through": "y" chooses another side: a wall with a round opening, a frame, a belt of tape around a square thing; "open": ["front", "top"] takes away sides, so that one looks into a room, a tank or a square can cut open: left right bottom top back front, "wall": 0.02 is how thick the others are) | bag size[x,y,z] | ball r ("crumple": 0.6 makes it a wad of cloth or paper: a towel, a rag, a thrown away letter; 0.3 with rock is a stone) | cyl r h (r2 upper radius, hole inner radius) | ring r w | dish r depth thick hole (sag lowers the edge) | lens r thick | lathe profile[[r,y],...] turned around y, a closed outline, counter-clockwise | tube pts[[x,y,z],...] r ("smooth": true makes a round line through the points: use it for cables, air, water and turning arrows, and also for a ray that follows a cable. Five or more points with only soft bends are drawn round anyway, unless "smooth" is false; "arrow": true puts a head at the end: use it for every push and direction; "ribs": true makes it a hose, open at both ends with a dark mouth: turn the mouth that takes in air or water to the viewer, and let a hose that goes on leave the picture far past its edge. When a thing that moves holds an end of a hose, cable or rope, write that end as {"on": "collar", "x": 0, "y": 0.1, "z": 0}, a place on that part measured from its middle: the hose bends along by itself. So one hose is enough, never fade one into another) | spring r h w turns | strip size[length, thickness, width] | group. "sweep": [160, 380] leaves the front open, so one looks inside: use it for everything hollow.
- strip: everything long that bends in one piece, such as a bridge deck, a road, a wing, a belt or a flag. Never build that from a row of boxes. It lies along x and is held at both ends. "twist": 25 tilts it by so many degrees, "rise": 0.3 lifts it, "waves": 1 (the middle goes most) or 2 (the two halves go opposite ways). "ripples": 8 lets "rise" go up and down in 8 short waves, while "twist" keeps its own "waves". "span": [0.4, 0.6] draws only that piece of it, so a broken deck is three strips with the same size, waves and moves. "off": [y, z] puts it beside the middle line, for side walls. "with": "deck" fixes a strip to another strip: it moves along by itself and needs no moves. A rod that hangs on it has a point {"on": "deck", "x": -3, "z": 0.6} in its pts and follows it: its end sits on the outside of the road, or on top of the side wall there, with a small knot. Labels and measures on a strip follow it too.
- bag: a soft bag, open at the bottom. With mat plastic it is clear and shows what is in it, so give it a little more size than the thing. "suck": 0.2 draws the middle of its top down by 0.2, and a move changes it: {"part": "bag", "at": CUE, "for": 1.2, "suck": 0.25}. When the whole bag sinks onto what is in it, one move gives it less height and lowers it by half of that, so that its lower edge stays: from "size": [1.7, 1.6, 1.7] at "pos": [0, 0.5, 0] to "size": [1.7, 1.0, 1.7], "pos": [0, 0.2, 0]. No second bag, no frame around it. "round": 0.05 gives it the tight corners of a square box under it (0.2 without it). Tape that seals it is the same bag once more, with the same size, pos and round, "mat": "grey" and "band": [-0.3, -0.18]: only that strip of it, measured from its middle. So it sticks flat on every fold and goes around the corners; "open": ["front"] leaves a side out in a cut view. A bent card is a strip of paper with "rise". A screen that lets air through is two rows of thin boxes with "copies", one along x and one along z.
- person: {"id": "prof", "shape": "person", "h": 1.8, "wear": "suit", "pos": [x, floor, z], "turn": [0, 40, 0]}, without "mat": a simple friendly figure. Its feet stand at pos and it looks to +z, to the viewer; turn 90 looks to the right, -90 to the left. "wear": shirt (white shirt and tie, an engineer of NASA) suit (old suit with hat) coat (white, laboratory) worker (vest and helmet) crew (astronaut inside the ship) astronaut (space suit, outside). "pose": stand, sit (put a seat 0.25 x h high under it), kneel, float (weightless, pos is then the middle of the body). "hair": short bob bald, "tone" of the hair: dark brown grey blond red, "skin": light tan brown dark, "hat": "none".
  - It walks with real steps when a move changes its pos, and looks where it goes ("walk": false for somebody whom a boat or a lift carries). "right" and "left" are places for its hands, [x,y,z] or {"part": "filter", "off": [0.1,0,0]}: the arm reaches there, the body bends to low things, and the hand stays on the thing when it moves. "look" is a place for its eyes. Moves change them: {"part": "prof", "at": CUE, "for": 0.8, "right": {"part": "lever"}}, and "right": "down" lets the arm hang. The shoulder is 0.74 x h high and a hand comes 0.32 x h far from it: put the person close enough.
  - Show a person when the voice speaks of somebody who does, sees or says something, with the thing in their hands. The thing stays the main thing: at most three people.
- hand: {"shape": "hand", "h": 0.4, "pose": "flat", "wear": "crew", "side": "left"}, without "mat": one big hand for a close look. pos is the wrist, h goes from there to the finger tips, the fingers point up and the palm looks to the viewer. Turn it so that the arm comes from the edge of the picture. "pose": flat, push (bent at the wrist, the arm comes from behind the palm: "turn": [0,90,0] pushes to the right with the arm from the left), point, grip (holds a bar or an edge).
- mat: steel brass silver mirror gold copper black dark white grey glass orange concrete rock wood water earth moon skin cloth (blue) linen (a white towel, a sail, a bandage) paper plastic (clear, for bags and windows), and glowing: right wrong light
- move: {"part": "lens", "at": CUE, "for": 1.4, and one of "pos", "by" (relative), "turn", "spin" (degrees per second), "scale", "fade", "circle": {"r": 0.7, "turns": 2}, or any size of the shape such as "sag", "h" or "twist"}. "swing": {"twist": 25, "every": 2.5} goes back and forth by itself to the end of the shot ("for" ends it sooner); it takes twist, rise, turn or by. Never write a row of moves for that. "sound": "none" or "break". To begin somewhere else, move there at 0 with "for": 0.05.
- camera: first {"eye": [x,y,z], "look": [x,y,z], "lens": 42}, then {"at": CUE, "for": 2.5, "eye": ..., "look": ...}. Go to what the voice talks about. Everything named must be in the picture. A flight from one place to the next takes at most 1 second and starts when the voice comes to the new thing, not before; put the places 3 to 5 apart, so that the old thing is still there when the new one comes, and never fly through empty space. The answer comes in the view of the question: a hole that one saw from below is closed from below, not in a cut from the side.
- ray: {"pts": [[x,y,z],...], "at": CUE, "for": 1.6, "tone": "right", "r": 0.014, "until": CUE, "smooth": true, "arrow": true}: light, force or flow that travels along a path.
- label: {"on": [x,y,z] or {"part": "lens", "off": [x,y,z]}, "text": "at most 4 words", "at": CUE, "until": CUE, "dx": 130, "dy": -60, "tone": "right"}. Put labels on the dark background, beside the thing.
- dim: {"a": place, "b": place, "text": "1.3 mm", "at": CUE, "side": "left"}: a measure between two places. Its words stand beside the line; on a line from left to right they stand over its middle ("dy": 60 puts them under it).
- photo over the drawing: "photo": {"img": "name", "at": CUE, "until": CUE, "view": {"x": .5, "y": .5, "w": 1}, "marks": [{"at": CUE, "x": .3, "y": .4, "r": .05, "text": "..."}]} in a scene: at that word the real photo goes over the drawing (without "until" it stays to the end of the shot). Its maker is named by itself. **The best proof there is: the drawing explains the thing, then the photo shows that it was really so.** When the script wants a photo and drawings in one line, do it like this. The photo stays 2.5 seconds or more; make the pause longer for it. Not in the shot that slips.
**photo**: {"type": "photo", "img": "name", "view": {"x": .5, "y": .5, "w": 1}, "moves": [{"at": CUE, "x": .3, "y": .4, "w": .4}], "marks": [{"at": CUE, "x": .3, "y": .4, "r": .05, "text": "..."}], "then": "other name", "wipe": {"at": CUE}, "blur": {"at": CUE, "px": 30}}. x, y, w and r are parts of the picture from 0 to 1. Only real NASA or Wikimedia pictures that you opened. Point at something. An upright video shows a wide photo from edge to edge in the middle, with a soft copy of it above and below; only when "fill" is true it cuts the photo to its middle part and fills the whole height, good for a sky or a planet.
**share**: a thing cut into n parts: n, whole, big, small, cut CUE, lit CUE, skin "hair" or "metal"
**sizes**: true comparison: title, items [{name, value, label, at, tone}]
**graph**: title, x {name, range, ticks}, y {name, range}, lines [{name, pts, at, for, tone, dash}]. Only real numbers, or say in the note that it is a sketch.
**time**: title, from, to, events [{when (a number), label, text, at, tone}]
**list**: title, items [{text, at, mark CUE, ok true or false}]
**number**: value, unit, text, at, decimals, tone
**quote**: text (exact words from the source, and the voice says them), who
**stripes**: optical test pictures: disks [{name, says, bend 0 to 1, bendAt, at, aside, tone}]
