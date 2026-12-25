# How a cartoon film is written

**The channel.** Real history, told by the least brave man who ever lived. He was there, every time, in every century, usually behind something. The same man with the same face and the same voice is in every video; only his clothes change. The viewer comes for one question and leaves with the true answer and a laugh.

**A good story has**
1. **One question** that a person would type: "Why did Rome never conquer Scotland?"
2. **A real cause that surprises**: money, mud, a bad map, a stubborn king. Something one can act on a stage or draw on a map.
3. **A turn**: what most people believe is not what happened.
4. **People who decide**, by name, only with what the sources say about them.
5. **Good sources**: the ancient text, the museum, the official site, the historian. No source, no sentence.

Never: suffering as a joke (no massacres, slavery, famine or executions for laughs), a people drawn as stupid, living people, politics of today, guesses told as facts, invented quotes.

**The voice is the man.** First person, "I" and "we". He brags, and the picture shows the truth: "I stood in the first row", and we see him behind a barrel. He is vain, lazy, scared and likeable. He never lies about history, only about himself. So every sentence about the past is exactly true and has a source; every sentence about him is a joke and claims nothing. What historians only think, he calls "probably" or "most likely". Short sentences, words a ten year old knows. No "in this video", no "let's dive in". About 150 words are one minute.

**The joke rules.** One joke for each picture, mostly without words. The joke is the difference between what he says and what one sees. A joke that needs explaining is thrown away. The goose is his only real enemy: it comes one to three times in a video, never as the reason for a historical event, and he always loses. The last line belongs to him.

**The shape.** The question in the first sentence, with him already in trouble in the first picture. No greeting. Then what happened, in order, each step with one reason to stay. Then the true answer in one plain sentence. At the end he says that he is made up and the rest is true. In a long film the first chapter is one minute and gives the question, the joke and half of the answer. The opening and the closing are added by the program; never write them. Give "next" as the title of the next film, at most 70 letters. Never use "slip".

# How the pictures are written

The film is one JSON object:
{"kind": "film", "caption": "...", "title": "...", "description": "...", "logline": "...", "sources": [{"title": "...", "url": "https://..."}], "chapters": [{"title": "...", "mood": "calm | tense | bright", "shots": [SHOT, ...]}], "thumb": {"shot": 1, "words": "at most 4", "tone": "wrong"}, "short": {"shots": [1, 13], "title": "...", "description": "..."}}

SHOT = {"say": "what he says, 5 to 48 words", "src": [1], "show": PICTURE, "heads": [{"text": "a few big words", "at": CUE, "until": CUE}], "pause": 0.45}

Only the two kinds below. He is in at least four of five pictures. Something happens when a word is said; a picture in which people only stand is refused. Change the place or the camera in every shot.

**CUE**: words that the voice says in this shot ("the wall"), so it happens exactly then. "the wall +0.5" is half a second later. A number is seconds after the shot begins. "for" is how long it takes.

## stage: people in a place
{"type": "stage", "place": "camp", "sky": "rain", "cast": [...], "props": [...], "acts": [...], "bubbles": [...], "labels": [...], "camera": [...]}
- **x** goes from 0 (left) to 1 (right). A person is about 0.14 wide. Leave 0.17 between two people. In a tall video everything is wider, so use at most two people and one thing, between 0.2 and 0.8.
- place: wall (on Hadrian's wall) hills camp sea (only water: people, houses and barrels stand here on a ship, with "on") shore (sand in front, the sea with its ships behind: for people at the water) ice farm forest room palace city venice desert mountains field blank. sky: day rain dusk night snow mist.
- cast: {"id": "me", "who": "hero", "x": 0.3, "wear": "roman", "face": "proud", "arm": "heart", "hold": "spear", "look": "right"}
  - who: hero (the man; exactly one, he speaks) man woman goose sheep. "n": 6 with "spread": 0.5 makes a crowd. "back": true stands further away. "size": 1.2.
  - wear: roman tunic viking clerk (Napoleon's time) venetian builder (Chinese worker) peasant soldier (about 1800) emperor king chief (painted warrior) scholar sailor modern. "color": "#445566" gives other clothes to a man or woman.
  - from 1900 to 1945: "wear": digger (Australian soldier, wide hat with one side up) farmer (blue shirt, wide hat). "hold": rifle fork (for hay). "arm": "aim" with the rifle: he aims at what stands in front of him.
  - "who": emu, a bird as tall as a man, 0.2 wide (in a tall video 0.45, so there one emu at size 1, or some at "size": 0.6): walk run flee jump shake leave enter, and peck: it bends down and eats for "for" seconds. It has faces too. "wear": "roman" puts that hat on its head. A crowd: "n": 7, "spread": 0.9. Behind "wheat" that stands in front one sees only necks and heads.
  - face: calm proud happy scared scream shocked sad angry sneaky tired thinking. arm: rest heart out up hip think shrug point carry cover salute wave. hold: spear torch flag sword pistol. "carry": any thing below, best a small one (stone, sack, letter, bucket); he looks towards the middle then, not at the near edge.
- props: {"id": "b", "what": "barrel", "x": 0.5, "size": 1, "front": true}. "front" stands before the people, so he can hide behind it. "y": 0.3 lifts it: only for what may float in the air (a letter, a coin, a crown) or lies on something. Nothing heavy hangs in the air, and a ship swims: far away on the sea it has "y": 0.05 to 0.1. A house of "size" 1 is only half as high as a man, one that a man can live in has "size" 2.2 and more; nothing beside a house is higher than it. sign, scroll, letter, stone, crate and grave can have a short "text": one or two words on a thing of "size" 1.4 and more, smaller ones nobody can read. Better a label.
  - what: crate barrel sack scroll letter fire tent socks pants coins coin stone pebble block grave shield sword shovel bucket crown quill bread chest table throne sign tree ship cart house bell bone cat tulip vase wall. wall is a wall of stones: "n" stones wide, "rows" high, "turf": true for grass. grave is a gravestone with room for a name or a year: for a death he goes with "leave" and the grave comes with "pop".
  - and: wheat (ripe, a patch 0.15 wide and half as high as a man; the place "field" is a whole field of it) bush post (one thin post) fence gun (machine gun of 1932, it points to the right; "shake" when it shoots) truck (of 1930, 0.3 wide) train (little steam train with an open wagon, 0.35 wide) newspaper ("text" is the headline, one or two words) suitcase medal feather pond (a small lake on the ground) puff (cloud of smoke or dust) bang (flash of a shot). gun, truck and train look to the right, with "look": "left" to the left. In a tall video truck and train are 0.75 wide at size 1.
- and: walnut apple nuts (a heap of walnuts) opensack (a sack that lies open on the ground, walnuts in its mouth, the mouth is on the right) wagon (a farmer's cart with three sacks, 0.4 wide, in a tall video 0.85) gate (the gate of an old city with two towers: at "size" 2.1 it is higher than a man and as wide as the picture, everybody stands in front of it) pistol (an old one, it points to the right).
- many small things: {"id": "w", "what": "walnut", "n": 14, "x": 0.4, "spread": 0.6} with the act roll: they come out of one place one after another and each rolls to a place of its own around "to". Good after a sack falls open.
- acts, in order: {"who": "me", "at": CUE, "do": "walk", "to": 0.6, "for": 1.2, "face": "scared", "arm": "up", "look": "left"}. face, arm, look, hold and carry can change without "do".
  - people: walk run sneak (all need "to") flee (his run: he lets go of the spear, runs on the spot for half a second, then he is gone; it needs 2 seconds, and a goose that honked runs after him by itself) jump (the fright: he ducks, his new face comes in the air, he lands and his knees shake; put "face" and "arm" into this act) hop (for joy) shake (his knees) faint stand leave enter. dive ("to": where his chest lands): he throws himself forward on his belly, half a second in the air, his face stays up, and he stays there; with "at": -0.3 he already flies in the first picture. ride ("to"): moves without steps. On a truck, a train or a ship use "on" (below) and no ride. goose: honk (big letters come by themselves; "small": true) peck walk run chase (after him, out of the picture).
  - on a thing: {"id": "g", "what": "gun", "on": "t"} or {"id": "s", "who": "man", "n": 3, "size": 0.6, "on": "t"} stands on the truck, on the open wagon of the train, on a cart, a ship, a table or a crate, also in its size, and goes along with it. No "x", no "y" and no ride for it; several share the room, people stand behind the things, and a gun on a truck looks over the cab by itself. The thing comes first in props. A bang or a puff "on" the gun, or "on" the man who aims with his rifle, comes out of the barrel. A truck can have a "driver": "digger" (what he wears), one sees his head in the window.
  - things: drop (falls from above) pop (appears) move ("to", "y", "size") fall build (a wall grows) fade rise shake roll ("to", "y", "size": it rolls on the ground; "y" under 0 and a larger "size" bring it towards the viewer).
- bubbles: {"who": "king", "text": "How much?", "at": CUE, "until": CUE}, at most 7 words, never an invented quote of a real person: only a joke that nobody can take for a quote.
- labels: {"on": "king", "text": "Emperor Hadrian", "at": CUE}: names, years and numbers. The true fact is written there while he brags. "on" is the id of a person or a thing on this stage (the king, the wall, the house, the letter): the line then ends exactly on it, also when it moves. Give a point [x, y] only for what has no id, like the sea or the sky; y goes from 0 (top) to 1 (bottom). "dx" and "dy" are a wish where the words stand, seen from there: 130 to the right and -60 up is normal. The program itself moves labels and bubbles to a free place, away from faces and from each other. So leave some empty sky, and give at most two labels at the same time.
- camera: [{"x": 0.5, "y": 0.5, "w": 1}, {"at": CUE, "x": 0.3, "y": 0.55, "w": 0.5, "for": 0.8}]. x, y is the middle, w the part of the picture one sees. A face fills it at w 0.4. The program moves and widens the view by itself until everybody who stands in it is whole and nobody's hat is under the big words. So a close view works only with one person: put the others far away or let them go first.

## stronger pictures: "look"
A film ("look": "painted" beside "kind") or one stage ("look" in show) can have a stronger look. Without it everything is drawn as before.
- bright: flat, but with a strong sky, warm ground, a white edge around the man and lines of speed. painted: the figures get light and shadow and stand in a painted place with depth, sunbeams and blur. paper: the figures are paper cut-outs in a real 3D place with real shadows; walnut, apple, nuts, opensack, wagon and gate are solid there, every other thing is a paper cut-out. painted and paper have a place of their own only with the thing "gate"; other places keep their flat background.
- Everything stands in one row from far to near: "y" 0.05 is far away behind the others, "y" -0.05 with "size" 1.6 is the man very large in front, "y" -0.2 with "size" 2 is a walnut right before the viewer.
- The camera does exactly what you write; the program does not move it. Nobody's face under the big words (the upper quarter) or under the spoken words (at 0.8). "turn": -10 to 10 lets the camera go a little around the scene, only in paper.
- The first picture is not black: he is already in the middle of something there. Let the acts of the first shot begin before 0.
- heads: {"text": "A city for walnuts?", "at": 0, "until": 2.3, "big": true} are very big words over the whole width. Only once, in the first two seconds, two to five words.

## map: the real coast of the world
{"type": "map", "view": {"lon": -3.5, "lat": 55.5, "span": 14}, "moves": [{"at": CUE, "lon": 0, "lat": 48, "span": 30}], "lines": [...], "areas": [...], "spots": [...], "walker": {...}}
- span is how many degrees one sees from left to right in a tall video; a wide one shows more at the sides and less above and below. Keep what matters near the middle. Positions are [longitude, latitude], real and checked: York is [-1.08, 53.96].
- lines: {"pts": [[lon,lat],...], "at": CUE, "tone": "wrong", "kind": "wall"} an arrow, or a wall that is built ("turf": true for grass). areas: {"pts": [...], "tone": "wrong", "at": CUE, "until": CUE} colours land only. spots: {"lon": .., "lat": .., "text": "York", "at": CUE}. The program finds a free place for every name; a place outside the view gets none, so move the view first.
- walker: {"pts": [[lon,lat],...], "at": CUE, "for": 2, "wear": "roman", "size": 0.3, "face": "scared"}: he walks over the map.
At most one map in three shots.
