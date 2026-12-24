// The cartoon stage: the least brave man, his goose, other people, places, things and a real map. film/CARTOON.md says how a picture is written.
// As in kit.js, every picture is a pure function of time. People are drawn in a box of 1022, their feet stand on y 962.
let K, g, W, H, S, tall, PARTS, LAND;
const PI = Math.PI, INK = "#0a0a0a", C = { skin: "#ebbda3", nose: "#d47a70", hair: "#c88f3a", iron: "#8a92a0", white: "#fcfcfc", red: "#be3c38", leather: "#7c4c38", gold: "#d6a43e", orange: "#f08a2c", feather: "#7e7c7a", wood: "#7d5542", teal: "#449691", tongue: "#d67070", collar: "#963a3a", ink: INK };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, io = x => (x = clamp(x), x * x * (3 - 2 * x)), out = x => 1 - (1 - clamp(x)) ** 3;
const pop = u => u <= 0 ? 0 : 1 - Math.exp(-u * 11) * Math.cos(u * 24);         // comes quickly, goes a little too far, settles
const paths = {};
export async function load(kit) { K = kit; if (!PARTS) { PARTS = await (await fetch("cartoon/parts.json")).json(); for (const n in PARTS) paths[n] = PARTS[n].map(([c, d]) => [c, new Path2D(d)]); } }
export async function loadMap(kit) { await load(kit); LAND ||= await (await fetch("cartoon/land.json")).json(); }
function begin() { ({ g, W, H, S, tall } = K.now()); }
const part = (n, swap = {}) => { for (const [c, p] of paths[n]) { g.fillStyle = swap[c] || C[c] || c; g.fill(p, "evenodd"); } };
const at = (x, y, deg, f, sx = 1, sy = sx) => { g.save(); g.translate(x, y); g.rotate(deg * PI / 180); g.scale(sx, sy); f(); g.restore(); };
function curve(p, close) {                                                       // a smooth line through points
  const q = new Path2D(), n = p.length, P = i => close ? p[(i + n) % n] : p[clamp(i, 0, n - 1)]; q.moveTo(...p[0]);
  for (let i = 0; i < (close ? n : n - 1); i++) { const a = P(i - 1), b = P(i), c = P(i + 1), d = P(i + 2); q.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]); }
  if (close) q.closePath(); return q;
}
const poly = (p, close = true) => { const q = new Path2D(); p.forEach((a, i) => q[i ? "lineTo" : "moveTo"](...a)); if (close) q.closePath(); return q; };
function shape(q, fill, w = 11, ink = INK) { g.lineJoin = g.lineCap = "round"; if (fill) { g.fillStyle = fill; g.fill(q); } if (w) { g.strokeStyle = ink; g.lineWidth = w; g.stroke(q); } }
const oval = (x, y, a, b = a, r = 0) => { const q = new Path2D(); q.ellipse(x, y, a, b, r, 0, 7); return q; };
const box = (x, y, w, h, r = 6) => { const q = new Path2D(); q.roundRect(x, y, w, h, r); return q; };
const ink = (p, w = 9, c = INK, smooth = true) => shape(smooth ? curve(p) : poly(p, false), null, w, c);
function limb(p, fill, w = 56) { const q = curve(p); g.lineCap = "butt"; g.lineJoin = "round"; g.strokeStyle = INK; g.lineWidth = w; g.stroke(q); g.lineCap = "round"; g.strokeStyle = fill; g.lineWidth = w - 21; g.stroke(q); }

// --- what they can wear and what faces they can make ---
const WEAR = {
  roman: { top: "mail", skirt: C.red, belt: C.leather, hat: "helmet", hatc: C.iron, socks: 1 }, tunic: { top: "#b98a52", skirt: "#b98a52", belt: C.leather, hat: "none", socks: 1 },
  viking: { top: "#5c7d5a", skirt: "#4a664a", belt: C.leather, hat: "fur", hatc: "#7a5638", fur: "#d9c7a4", trousers: "#6b5a48" }, clerk: { top: "#2f4a73", skirt: "#2f4a73", belt: "", vest: "#f1ece0", hat: "bicorne", hatc: "#23262e", trousers: "#f1ece0" },
  venetian: { top: "#8c2f45", skirt: "#6f2237", belt: C.gold, hat: "beret", hatc: "#c23b3b", trousers: "#3d4d78" }, builder: { top: "#4e6f9e", skirt: "#41608c", belt: "#d8c9a5", hat: "straw", hatc: "#dcb765", trousers: "#6f7f94" },
  peasant: { top: "#9c7b4d", skirt: "#86683f", belt: "#5a4028", hat: "hood", hatc: "#6b7d4a", trousers: "#7a6a58" }, soldier: { top: "#a63d36", skirt: "#a63d36", belt: "#f1ece0", vest: "#f1ece0", hat: "bicorne", hatc: "#23262e", trousers: "#f1ece0" },
  emperor: { top: "#7a3b8f", skirt: "#f1ece0", belt: C.gold, hat: "laurel", hatc: "#6a9a4a", cape: "#7a3b8f" }, king: { top: "#a3323a", skirt: "#a3323a", belt: C.gold, hat: "crown", hatc: "#e3b341", cape: "#a3323a", fur: "#f4efe2" },
  chief: { top: "#7d6b4a", skirt: "#5f7a52", belt: C.leather, hat: "none", fur: "#8a6f4d", paint: "#3f79b5", trousers: "#5f7a52" }, scholar: { top: "#e9e1cc", skirt: "#e9e1cc", belt: "#9a8a6a", hat: "none" }, sailor: { top: "#f1ece0", skirt: "#33547d", belt: "#33547d", hat: "beret", hatc: "#33547d", trousers: "#33547d" },
  modern: { top: "#d98b3a", skirt: "#d98b3a", belt: "", hat: "none", trousers: "#41608c" },
};
export const FACES = {                                                           // lid: how closed, brow 0 sure to 1 worried, up: how high, smile -1 to 1, open: mouth when silent, look: pupils
  calm: { lid: .18, brow: .35, smile: .3, look: [.5, .2] }, proud: { lid: .44, brow: 0, smile: 1, look: [.5, 0] }, happy: { lid: .1, brow: .45, up: 1, smile: 1, open: .35, look: [.5, 0] }, scared: { lid: 0, brow: 1, smile: -.7, look: [1.1, .6], small: 3, sweat: 1 }, scream: { scream: 1, brow: 1.1, up: 1.2, look: [.7, .1], small: 5, sweat: 1 },
  shocked: { lid: 0, brow: .9, up: 1, smile: -.2, open: .5, round: 1, look: [.7, 0], small: 4 }, sad: { lid: .4, brow: 1, smile: -1, look: [.3, .8] }, angry: { lid: .3, brow: -.6, smile: -.8, look: [.8, 0] }, sneaky: { lid: .5, brow: -.2, smile: .9, look: [1.2, 0] }, tired: { lid: .66, brow: .7, smile: -.5, look: [.3, .7] }, thinking: { lid: .25, brow: .2, up: .5, smile: -.1, look: [.7, -1] },
};
const ARMS = {                                                                   // two angles, upper arm and forearm (0 to the front, 90 down): an arm can turn but never gets longer. Then the hand, its turn, in front of the body or not
  rest: [64, 92, "relax", 0, 0], heart: [66, 206, "flat", 0, 1], out: [42, -4, "open", -8, 0], up: [6, -72, "open", 0, 0], hip: [24, 138, "fist", 14, 1], think: [28, 228, "chin", 0, 1], shrug: [54, -32, "open", 14, 0], point: [14, -4, "point", 0, 0], carry: [58, 4, "flat", 0, 0], cover: [-14, 212, "flat", 0, 1], salute: [-30, 244, "flat", 0, 1], wave: [-6, -78, "open", 0, 0],
};
const NEAR = { rest: [116, 80, "relax", 0], hold: [112, 214, "fist", 0], up: [172, 254, "open", 0], shrug: [128, 212, "open", -14], hip: [148, 28, "fist", -14], back: [106, 58, "relax", 0] };

// --- a head: eyes, brows, a mouth that talks ---
function eyes(f, blink, px, py) {
  const lid = Math.max(blink, f.lid || 0), r = 12 - (f.small || 0);
  for (const [cx, cy, a, b, k, rr] of [[404, 246, 23, 30, 1, 11], [354, 261, 27, 31, 0, 12]]) {
    g.save(); const q = oval(cx, cy, a, b); if (k) { const c = new Path2D(); c.rect(300, 190, 200, 70); g.clip(c); } shape(q, C.white, 0); g.save(); g.clip(q); shape(oval(cx + (px + (k ? 0 : .02)) * (k ? 7 : 13), cy + py * 9, r - (k ? 1 : 0)), INK, 0);
    if (lid > 0) { const y = cy - b + lid * b * 2; g.fillStyle = skinOf; g.fillRect(cx - 60, cy - 60, 120, y - cy + 60); ink([[cx - 40, y + 3], [cx + 40, y - 3]], 8, INK, false); }
    g.restore(); shape(q, null, 10); g.restore();
  }
}
function brows(b, up, hair) {
  const u = -12 * (up || 0), w = clamp(b), m = clamp(-b); g.save(); g.translate(0, u);
  ink([[306 - 2 * w, 212 + 32 * w - 6 * m], [337, 212 + 2 * w + 2 * m], [371 - 6 * w, 226 - 34 * w + 12 * m]], 15, hair); ink([[395, 214 - 16 * w + 14 * m], [415, 206 + 1 * w + 2 * m], [436, 197 + 25 * w - 6 * m]], 13, hair); g.restore();
}
let skinOf = C.skin;
function lower(o, wide, f, teeth, beard) {                                       // chin, lips and two good teeth. o: how open
  const dy = 34 * o, sm = f.smile ?? .3, jaw = [[270, 366], [281, 398], [300, 430 + dy * .35], [340, 452 + dy * .8], [392, 460 + dy], [434, 446 + dy], [455, 416 + dy * .9], [459, 386 + dy * .5], [470, 352], [477, 330], [470, 306]];
  const face_ = curve(jaw); face_.lineTo(452, 306); face_.lineTo(284, 300); face_.lineTo(262, 340); shape(face_, skinOf, 0); ink(jaw, 11);
  if (beard) { const c = [[276, 360], [270, 410], [292, 470 + dy], [350, 520 + dy], [410, 524 + dy], [458, 470 + dy], [466, 396], [470, 352], [400, 336], [330, 346]]; shape(curve(c, true), beard); }
  const L = 342 + (1 - wide) * 24, R = 462 - (1 - wide) * 10, y0 = 372 - 11 * sm, up = [[L, y0], [L + 24, 366 - (sm < 0 ? 5 * -sm : 0)], [400, 358], [R, 362]], low = [[R, 362], [R - 8, 376 + dy * 1.35], [404, 384 + dy * 1.95], [L + 24, 378 + dy * 1.3], [L, y0]];
  if (f.scream) { const m = curve([[326, 352], [372, 340], [430, 340], [464, 352], [468, 392], [448, 446 + dy * .3], [404, 468 + dy * .32], [360, 450 + dy * .3], [334, 402]], true); shape(m, "#160e12", 9); g.save(); g.clip(m); shape(curve([[352, 470 + dy * .3], [372, 424 + dy * .2], [402, 436 + dy * .2], [430, 420 + dy * .2], [452, 470 + dy * .3]], true), C.tongue, 7); for (const x of [380, 420]) shape(box(x, 330, 39, 50, 4), C.white, 8); g.restore(); shape(m, null, 11); return; }
  if (o > .06) { const q = curve(up), z = curve(low); const m = new Path2D(q); m.addPath(z); const whole = curve([...up, ...low.slice(1, -1)], true); shape(whole, "#160e12", 0); g.save(); g.clip(whole); shape(oval(400, 402 + dy * 2, 40, 10 + dy * .8), C.tongue, 0); g.restore(); ink(low, 9); }
  ink(up, 9); if (sm > .4 && wide > .6) ink([[L - 9, y0 - 11], [L - 3, y0 + 1], [L - 7, y0 + 17]], 7); if (sm < -.3) ink([[L - 7, y0 + 13], [L - 1, y0 + 2]], 7);
  if (teeth) for (const x of [391, 391 + 30 * teeth]) shape(box(x, 357, 29 * teeth, 34 * teeth, 4), C.white, 8); else if (o > .06) { g.save(); shape(box(372, 360, 74, 13, 3), C.white, 0); g.restore(); }
}
function hat(kind, c, fur) {
  const rim = [[182, 306], [220, 262], [290, 212], [350, 178], [396, 152]];
  if (kind === "fur") { for (const [x, y] of [[186, 300], [214, 272], [244, 248], [276, 226], [308, 206], [340, 188], [372, 170], [398, 156]]) shape(oval(x, y, 27), fur, 10); for (const [x, y] of [[186, 300], [214, 272], [244, 248], [276, 226], [308, 206], [340, 188], [372, 170], [398, 156]]) shape(oval(x, y, 22), fur, 0); }
  if (kind === "bicorne") { shape(curve([[96, 330], [120, 220], [200, 90], [300, 44], [400, 60], [470, 130], [478, 170], [400, 172], [300, 214], [200, 284]], true), c); ink([[122, 306], [210, 200], [320, 130], [452, 150]], 8, "#d6b24a"); shape(oval(352, 116, 24), "#be3c38", 8); shape(oval(352, 116, 13), C.white, 0); }
  if (kind === "beret") { shape(curve([[170, 290], [138, 220], [170, 130], [260, 84], [370, 92], [420, 140], [400, 172], [300, 206], [214, 268]], true), c); ink([[196, 232], [250, 180], [330, 150]], 7); }
  if (kind === "straw") { shape(poly([[236, 26], [84, 352], [512, 118]]), c); for (const k of [.3, .55, .8]) ink([[mix(236, 84, k), mix(26, 352, k)], [mix(236, 310, k), mix(26, 250, k)], [mix(236, 512, k), mix(26, 118, k)]], 6, "#a8843c"); shape(poly([[236, 26], [84, 352], [512, 118]]), null); }
  if (kind === "hood") { shape(curve([[176, 330], [146, 230], [180, 120], [270, 66], [376, 96], [420, 150], [398, 176], [310, 206], [262, 270], [262, 356], [214, 420], [168, 400]], true), c); }
  if (kind === "crown") { shape(poly([[190, 290], [150, 150], [222, 196], [248, 90], [306, 160], [366, 56], [392, 140], [404, 168], [300, 214]]), c); for (const [x, y] of [[150, 150], [248, 90], [366, 56]]) shape(oval(x, y, 13), "#be3c38", 7); ink(rim.slice(0, 5), 9); }
  if (kind === "laurel") for (let i = 0; i < 7; i++) { const k = i / 6, x = mix(190, 420, k), y = mix(286, 160, k) - 34 * Math.sin(k * PI); at(x, y, -30 - 10 * i, () => { shape(oval(0, -16, 11, 24, .5), c, 7); shape(oval(10, 12, 11, 24, -.5), c, 7); }); }
}
function headOf(p, f, t, o, wide, blink) {
  const w = p.w; skinOf = p.skin;
  if (p.hero) {
    shape(curve([[236, 326], [200, 366], [198, 396], [220, 394], [232, 416], [254, 404], [270, 418], [286, 392], [290, 340]], true), C.hair); shape(oval(246, 318, 31, 35), skinOf); ink([[238, 332], [234, 312], [248, 302], [258, 314]], 7);
    const top = new Path2D("M268 372 L266 250 L330 160 L424 140 C442 160 446 196 448 236 L456 310 L380 350 Z"); shape(top, skinOf, 0); ink([[428, 150], [442, 190], [448, 240]], 11); lower(f.scream ? 1.75 : o, f.scream ? 1 : wide, f, f.scream ? 1.35 : 1); shape(curve([[230, 280], [262, 236], [304, 214], [308, 262], [294, 312], [276, 296], [258, 282]], true), C.hair);
    eyes(f, blink, ...f.look); brows(f.brow ?? 1, f.up ?? .6, INK); shape(oval(460, 270, 45, 33, -.12), C.nose); ink([[444, 306], [420, 306], [400, 296], [394, 284]], 9);
    if (w.hat === "helmet") { at(305, 224, -32, () => { shape(oval(0, -150, 25, 24), w.hatc); shape(new Path2D("M-146 4 C-152 -100 -86 -148 0 -148 C86 -148 152 -100 146 4 Z"), w.hatc); shape(box(-160, -12, 320, 30, 15), "#a3abb8"); }); } else at(305, 224, -32, () => shape(new Path2D("M-138 20 C-142 -92 -80 -132 0 -132 C80 -132 140 -92 136 6 C90 -22 -60 -30 -138 20 Z"), C.hair));
    shape(curve([[420, 160], [436, 122], [468, 104], [486, 120], [468, 148], [440, 170]], true), C.hair); shape(curve([[422, 170], [462, 150], [498, 154], [500, 176], [468, 188], [434, 184]], true), C.hair);
    if (w.hat !== "helmet") hat(w.hat, w.hatc, w.fur);
  } else {
    const n = p.kind, hair = p.hair, long = n === "woman" || n === "chief";
    if (long) shape(curve([[250, 150], [180, 230], [176, 360], [190, 480], [250, 500], [300, 440], [300, 300]], true), hair);
    shape(curve([[276, 380], [252, 300], [250, 210], [290, 130], [360, 104], [430, 130], [458, 200], [466, 260], [470, 310], [400, 340]], true), skinOf); lower(f.scream ? 1.9 : o, wide, f, false, p.beard && hair); g.save(); g.fillStyle = skinOf; g.fill(curve([[290, 350], [268, 300], [268, 220], [300, 150], [360, 122], [420, 144], [444, 200], [450, 300], [400, 344]], true)); g.restore();
    if (!p.beard) 0; shape(oval(262, 318, 27, 34), skinOf); ink([[254, 306], [270, 314], [262, 332]], 6);
    if (w.paint) { ink([[300, 306], [330, 322], [352, 312]], 9, w.paint); ink([[300, 330], [330, 344]], 9, w.paint); }
    eyes(f, blink, ...f.look); brows(f.brow ?? .5, f.up, hair === "#e9e4da" ? "#cfc8ba" : hair);
    shape(p.nose === "long" ? curve([[428, 236], [452, 262], [520, 296], [508, 318], [430, 312]], true) : p.nose === "hook" ? curve([[430, 226], [470, 240], [500, 290], [480, 326], [462, 306], [428, 306]], true) : oval(456, 284, 32, 27), p.kind === "woman" ? "#e2a08c" : "#d98d78");
    if (p.beard) ink([[380, 344], [420, 332], [462, 346]], 20, hair);
    if (w.hat === "none" || w.hat === "laurel" || w.hat === "crown") { if (p.bald) 0; else shape(curve(long ? [[240, 300], [222, 200], [270, 100], [370, 76], [452, 120], [462, 176], [400, 150], [330, 180], [286, 230], [280, 310]] : [[238, 300], [226, 200], [272, 104], [366, 78], [446, 116], [456, 170], [390, 146], [312, 168], [276, 230], [270, 296]], true), hair); }
    if (w.hat === "helmet") { shape(curve([[176, 306], [170, 210], [214, 120], [290, 84], [372, 100], [420, 150], [310, 206], [230, 266]], true), w.hatc); shape(curve([[170, 316], [240, 254], [330, 200], [430, 152], [436, 176], [340, 222], [250, 280], [190, 330]], true), C.gold); at(300, 92, -28, () => shape(curve([[-110, 22], [-60, -44], [40, -50], [120, 6], [60, 4], [-20, 4]], true), "#be3c38")); }
    else if (w.hat === "fur") { shape(curve([[180, 300], [172, 200], [220, 110], [300, 84], [380, 110], [410, 160]], true), w.hatc); hat("fur", w.hatc, w.fur || "#d9c7a4"); }
    else hat(w.hat, w.hatc, w.fur);
  }
}

// --- a body: one skeleton, every limb is one piece from the joint to the fingers, the outline goes around all of it ---
const D2 = PI / 180, go = (p, deg, l) => [p[0] + Math.cos(deg * D2) * l, p[1] + Math.sin(deg * D2) * l], SHO = { far: [460, 526], near: [280, 526] }, UP = 90, FORE = 86, THIGH = 74, SHIN = 110, BOOT = 62;
const bent = (a, b, c, r = 34) => { const q = new Path2D(), x = Math.atan2(a[1] - b[1], a[0] - b[0]) - Math.atan2(c[1] - b[1], c[0] - b[0]), half = Math.acos(clamp(Math.cos(x), -1, 1)) / 2; r = Math.max(.1, Math.min(r, .9 * Math.tan(half) * Math.min(Math.hypot(a[0] - b[0], a[1] - b[1]), Math.hypot(c[0] - b[0], c[1] - b[1]))));   // a tight fold gets a tight corner
  q.moveTo(...a); q.arcTo(...b, ...c, r); q.lineTo(...c); return q; };
const line2 = (q, w, c, cap = "round") => { g.lineCap = cap; g.lineJoin = "round"; g.strokeStyle = c; g.lineWidth = w; g.stroke(q); };
const HAND = {
  chin: [[[6, 0, 26, 2, 44], [24, -14, 50, -34, 16]], [[30, 0, 45, 0], [28, 13, 42, 13]]],                                                                   // from the wrist to the front: [x, y, x, y, thick], then the thin lines. The thumb is up
  relax: [[[6, 0, 26, 0, 40], [30, 2, 50, 9, 34], [14, -12, 38, -21, 16]], [[44, -1, 60, 3], [42, 12, 58, 17]]], flat: [[[6, 0, 30, 0, 42], [34, -13, 64, -13, 16], [36, 1, 72, 2, 16], [34, 15, 62, 16, 16], [12, -14, 30, -38, 16]], [[42, -6, 62, -6], [42, 9, 62, 9]]],
  open: [[[6, 0, 28, 0, 42], [32, -14, 66, -34, 16], [38, -2, 80, -6, 16], [34, 12, 70, 24, 16], [12, 12, 28, 42, 16]], []], fist: [[[8, 0, 28, 0, 50]], [[30, -13, 48, -13], [32, 0, 51, 0], [30, 13, 48, 13], [10, -14, 24, -8]]], point: [[[8, 2, 26, 2, 46], [30, -13, 80, -15, 16]], [[28, 0, 46, 0], [28, 13, 44, 13], [28, -4, 40, -5]]],
};
const MAIL = () => MAIL.q ||= (() => { const q = new Path2D(); for (let r = 0; r < 26; r++) for (let i = 0; i < 26; i++) { const x = 90 + i * 24 + (r % 2 ? 12 : 0), y = 430 + r * 15; q.moveTo(x + 10, y); q.arc(x, y, 10, .15, PI - .15); } return q; })();
function fabric(q, c) { if (c === "mail") { g.fillStyle = C.iron; g.fill(q); g.save(); g.clip(q); line2(MAIL(), 4.5, "#3a3f49"); g.restore(); } else { g.fillStyle = c; g.fill(q); } }
function arm(side, a, w) {                                                       // a: upper angle, forearm angle, hand, turn. Returns the middle of the hand
  const long = w.trousers || w.vest, s = SHO[side], e = go(s, a[0], UP), r = go(e, a[1], FORE), dir = a[1] + a[3], c = Math.cos(dir * D2), flip = side === "far" ? (c > -.35 ? 1 : -1) : (c > .35 ? 1 : -1), q = bent(s, e, r), [bits, lines_] = HAND[a[2]] || HAND.relax, sl = long ? w.top : skinOf;
  const hand = f => at(r[0], r[1], dir, f, 1, flip), seg = ([x, y, X, Y]) => { const z = new Path2D(); z.moveTo(x, y); z.lineTo(X, Y); return z; };
  line2(q, long ? 62 : 58, INK); hand(() => { for (const b of bits) line2(seg(b), b[4] + 21, INK); }); line2(q, long ? 42 : 37, sl); hand(() => { for (const b of bits) line2(seg(b), b[4], skinOf); for (const b of lines_) line2(seg(b), 5.5, INK); });
  const cuff = () => { if (!long) return; const k = go(e, a[1], FORE - 4), n = [Math.cos((a[1] + 90) * D2) * 24, Math.sin((a[1] + 90) * D2) * 24]; ink([[k[0] - n[0], k[1] - n[1]], [k[0] + n[0], k[1] + n[1]]], 9, INK, false); }; cuff();
  const v = go([0, 0], a[0], 1), n = [-v[1], v[0]], P = (x, y) => [s[0] + v[0] * x + n[0] * y, s[1] + v[1] * x + n[1] * y];
  if (!long) { const z = new Path2D(); z.moveTo(...P(0, -35)); z.lineTo(...P(56, -39)); z.quadraticCurveTo(...P(66, 0), ...P(56, 39)); z.lineTo(...P(0, 35)); z.arc(...s, 35, (a[0] + 90) * D2, (a[0] + 270) * D2); z.closePath(); line2(z, 21, INK); fabric(z, w.top); }
  if (a[4]) { joinOf(side, w); const b = f => bent(P(f, 0), e, r, 26); line2(b(70), long ? 62 : 58, INK, "butt"); hand(() => { for (const x of bits) line2(seg(x), x[4] + 21, INK); }); line2(b(long ? 40 : 70), long ? 42 : 37, sl, "butt"); hand(() => { for (const x of bits) line2(seg(x), x[4], skinOf); for (const x of lines_) line2(seg(x), 5.5, INK); }); cuff(); }   // folded in front of the body: the forearm lies over the sleeve
  return go(r, dir, 40);
}
const TOP = () => TOP.q ||= new Path2D("M322 482 C290 486 258 492 248 520 C240 552 262 594 260 634 C258 662 252 684 248 706 Q368 736 490 706 C486 684 480 662 478 634 C476 594 498 552 490 520 C480 492 448 486 416 482 Q369 506 322 482 Z");
function torsoOf(p) {
  const w = p.w, q = TOP(), sk = new Path2D("M256 680 C252 704 244 724 238 744 Q368 776 500 744 C494 724 486 704 482 680 Z"); shape(sk, w.skirt); for (const [x, d] of [[292, -6], [340, -2], [396, 2], [446, 6]]) ink([[x, 722], [x + d, 752]], 6);
  shape(q, null, 21); fabric(q, w.top); g.save(); g.clip(q); if (w.vest) { shape(curve([[338, 470], [318, 560], [324, 740], [414, 740], [420, 560], [400, 470]], true), w.vest, 8); for (const y of [540, 584]) shape(oval(369, y, 7), C.gold, 4); }
  if (w.belt) { shape(new Path2D("M230 622 Q368 654 510 622 L510 656 Q368 688 230 656 Z"), w.belt, 9); shape(box(376, 632, 48, 44, 8), C.gold, 8); shape(box(390, 645, 20, 18, 3), w.belt, 6); } g.restore();
}
function joinOf(side, w) { if (w.trousers || w.vest) return; const s = SHO[side], q = new Path2D(), x = s[0] + (side === "near" ? 26 : -26); q.ellipse(x, s[1] - 6, 42, 36, 0, 0, 7); g.save(); g.clip(TOP()); fabric(q, w.top); g.restore(); }   // sleeve and shirt are one cloth
function neckOf(p) { const w = p.w; g.fillStyle = skinOf; g.fill(new Path2D("M338 420 L338 486 Q369 510 400 486 L400 420 Z")); ink([[338, 440], [338, 487]], 10.5, INK, false); ink([[400, 440], [400, 487]], 10.5, INK, false); const q = new Path2D("M326 482 Q369 520 412 482"); line2(q, 10.5, INK); if (w.fur) for (let i = 0; i < 8; i++) shape(oval(mix(276, 462, i / 7), 492 + 24 * Math.sin(i / 7 * PI), 24, 20), w.fur, 8); }
const GAIT = { walk: [2, 26, 8, 44], sneak: [16, 30, 34, 62] }, RUN = [[36, 106, 34], [58, 24, -30], [6, 16, 0], [-44, 32, 46]];   // a run is four drawings: the leg swings through, reaches out, stands, pushes off
const nth = x => Math.floor(x * 12 + 1e-4), drawing = ph => Math.round(ph * 2 / PI);   // twelve drawings a second, each one held: fear and speed have no soft steps between
function step(m, far, ph) {                                                      // hip, knee and ankle of one leg, and how the shoe is turned
  const A = GAIT[m]; let hip = [far ? 424 : 306, 716], th = far ? 5 : 3, kn = far ? 6 : 5, ti = 0; if (m === "run") { hip = [far ? 388 : 352, 716]; [th, kn, ti] = RUN[drawing(ph) + (far ? 2 : 0) & 3]; } else if (A) { const u = ph + (far ? PI : 0); hip = [far ? 388 : 352, 716]; th = A[0] + A[1] * Math.sin(u); kn = A[2] + A[3] * Math.max(0, Math.cos(u)) ** 1.2; ti = -(th - kn) * .75 - 14 * Math.max(0, Math.sin(u)); }
  const k = go(hip, 90 - th, THIGH), a = go(k, 90 - th + kn, SHIN), z = Math.sin(ti * D2); return { hip, k, a, ti, low: a[1] + BOOT * Math.cos(ti * D2) + Math.max(-34 * z, 88 * z) };
}
function legsOf(p, m, ph, knock = 0) {                                          // knock: his knees shake, hips and feet stay
  const w = p.w, tr = w.trousers, shoe = p.hero ? C.leather : "#5d4638";
  for (const far of [1, 0]) {
    const l = step(m, far, ph); l.k[0] += knock; const up = m === "stand" && far ? 7 : 0, c = p.hero ? far ? C.teal : C.red : "#a08c70"; g.save(); g.translate(0, -up); const q = bent(l.hip, l.k, l.a, 40); line2(q, tr ? 66 : 57, INK); line2(q, tr ? 45 : 36, tr || skinOf);
    if (!tr) { const v = [(l.a[0] - l.k[0]) / SHIN, (l.a[1] - l.k[1]) / SHIN], n = [-v[1], v[0]], P = (s, x) => [l.k[0] + v[0] * s + n[0] * x, l.k[1] + v[1] * s + n[1] * x], bar = (s, e, x) => { const z = new Path2D(); z.moveTo(...P(s, x || 0)); z.lineTo(...P(e, x || 0)); return z; }; line2(bar(26, 108), 37, C.white, "butt"); for (let s = 26; s < 108; s += 26) line2(bar(s, s + 13), 37, c, "butt"); ink([P(26, -24), P(26, 24)], 9, INK, false); }
    at(l.a[0], l.a[1], l.ti, () => { shape(new Path2D("M-27 -10 L-30 20 C-40 30 -42 48 -36 60 L84 60 C106 58 104 32 80 23 C60 16 42 12 30 -6 L28 -10 Z"), shoe); shape(box(-40, 48, 140, 16, 7), "#3b241b", 8); shape(box(-34, -20, 68, 20, 9), shoe, 9); ink([[34, 12], [46, 2]], 6); ink([[50, 19], [60, 8]], 6); }); g.restore();
  }
}
function lowest(m, ph) { return Math.max(step(m, 0, ph).low, step(m, 1, ph).low); }
const bobOf = (m, ph) => m === "stand" ? 0 : m === "run" ? 962 - lowest("run", PI) - (drawing(ph) & 1 ? 18 : 0) : 962 - lowest(m, ph);   // in the long stride of a run both feet are in the air
function figure(p, o) {                                                          // the whole person, in the right order from back to front
  const w = p.w; skinOf = p.skin; if (w.cape) { const q = Math.sin(o.t * 2.3) * 12; shape(curve([[270, 500], [236, 600], [206 + q, 780], [190 + q, 892], [350 + q, 906], [500 + q * .5, 888], [496, 700], [476, 500]], true), w.cape); }
  if (!o.bust) legsOf(p, o.go || "stand", o.ph || 0, o.knock); let hf, hn; const carry = h => o.carry && at(h[0] + 14, h[1] - 14, 0, () => thing(o.carry, o.t, 1, 1.1));
  if (!o.far[4]) { hf = arm("far", o.far, w); carry(hf); } if (o.nearBack) arm("near", o.near, w); torsoOf(p); neckOf(p); if (!o.far[4]) 0;
  at(348, 474, o.nod || 0, () => { g.translate(-335, -478); headOf(p, o.f, o.t, o.o, o.wide, o.bl); });
  if (o.hold) held(o.hold, o.t); if (!o.nearBack) { hn = arm("near", o.near, w); joinOf("near", w); } if (o.far[4]) { hf = arm("far", o.far, w); carry(hf); }
}

// --- the state of one person at a time: read from the acts ---
const FAST = { walk: .34, run: .95, sneak: .22, flee: 1, chase: .92 }, SPOT = .5;           // before he is gone his legs run on the spot
const JUMP = [[.083, 1.05, .92, 0], [.167, .96, 1.06, 27], [.25, .97, 1.04, 62], [.333, .98, 1.02, 53], [.375, 1, 1, 27], [.458, 1.06, .91, 0], [.542, 1.02, .97, 0]];   // until, how wide, how tall, how high: he ducks, his face changes in the air, he lands flat
const away = u => 2160 * u * u + 174 * u, until = d => (Math.sqrt(174 * 174 + 8640 * d) - 174) / 4320;                                                                   // how far he is after u seconds, in the units of the figure
function state(c, t) {
  const s = { x: c.x ?? .5, dir: c.look === "left" ? -1 : 1, face: c.face || "calm", arm: c.arm || "rest", armWas: c.arm || "rest", armAt: -9, faceAt: -9, go: "stand", ph: 0, y: 0, turn: 0, shake: 0, lean: 0, hold: c.hold || "", carry: c.carry || "", o: 1, drops: [], fat: 1, long: 1 };
  for (const a of c.acts) {
    const u = t - a.at; if (u < 0) break;
    if (a.look) s.dir = a.look === "left" ? -1 : 1;
    const hard = a.do === "jump" || a.do === "flee", late = a.do === "jump" && u < JUMP[0][0] - 1e-3;
    if (a.face && !late) { s.face = a.face; s.faceAt = hard ? -9 : a.at; }
    if (a.arm && !late) { s.armWas = s.arm; s.arm = a.arm; s.armAt = hard ? -9 : a.at; }
    if ("carry" in a) s.carry = a.carry; if (a.hold !== undefined) { if (!a.hold && s.hold) s.drops.push([s.hold, s.x, s.dir, a.at]); s.hold = a.hold; }
    if (a.do === "flee" && s.hold) { s.drops.push([s.hold, s.x, s.dir, a.at, Math.sign((a.to ?? (s.dir > 0 ? -.35 : 1.35)) - s.x) || s.dir]); s.hold = ""; }
    if (FAST[a.do]) {
      const flee = a.do === "flee", gone = flee || a.do === "chase", back = flee ? 70 : 0, to = a.to ?? (gone ? (s.dir > 0 === flee ? -.35 : 1.35) : s.x), dist = to - s.x, px = Math.abs(dist) * W / U(), wait = flee ? SPOT : 0, len = gone ? until((px + back) / FAST[a.do]) : a.for ?? Math.max(.4, Math.abs(dist) / FAST[a.do]); s.dir = Math.sign(dist) || s.dir; s.y = s.shake = 0; s.fat = s.long = 1;
      const v = Math.max(0, u - wait), k = clamp(v / len), e = gone ? (Math.min(away(v) * FAST[a.do], px + back) - back * io(u / wait || 1)) / (px || 1) : a.do === "run" ? k : clamp(k * 1.06 - .03);
      if (u < wait + len) { s.go = a.do === "walk" ? "walk" : a.do === "sneak" ? "sneak" : "run"; s.ph = s.go === "run" ? (1 + Math.floor(nth(u) * (gone ? 1 : clamp(px / 330 / len / 3, .6, 1)))) * PI / 2 : e * px / { walk: 170, sneak: 150 }[s.go] * 2 * PI; if (s.go === "run") s.lean = .1; if (flee) { s.lean = u < wait ? -.1 : .22; s.face = a.face || "scream"; s.faceAt = s.armAt = -9; s.arm = "up"; s.awake = true; } }
      s.x += dist * e; if (gone && k >= 1) s.o = 0; if (u < wait + len) break; continue;
    }
    if (a.do === "jump") { const j = JUMP.find(j => u < j[0] - 1e-3); s.awake = u < 1.2; if (j) [, s.fat, s.long, s.y] = j; else if (u < 1.8 && /scared|scream/.test(s.face)) s.shake = 1; }
    if (a.do === "hop") { const n = a.for || 1; if (u < n) s.y = 46 * Math.abs(Math.sin(u * 9)); }
    if (a.do === "shake") { if (u < (a.for || 1.5)) s.shake = 1; }
    if (a.do === "faint") { const k = clamp((u - .1) / .42); s.turn = -88 * k * k + (k >= 1 ? 5 * Math.exp(-(u - .52) * 8) * Math.abs(Math.sin((u - .52) * 20)) : 0); }
    if (a.do === "stand") s.turn = -88 * (1 - io(u / .5)) * (s.turn ? 1 : 0);
    if (a.do === "leave") s.o = 1 - clamp(u / .3); if (a.do === "enter") s.o = clamp(u / .15);
  }
  return s;
}
const U = () => (tall ? .88 : .62) * S * (tall ? W / 1080 / S : 1), GY = () => H * (tall ? .7 : .875);
function words(sh, t) {                                                          // the mouth follows the spoken words
  const w = (sh.words || []).find(([, a, b]) => t >= a - .02 && t < b); if (!w) return [0, .9];
  const v = w[0].toLowerCase().match(/[aeiouy]+/g) || ["e"], k = clamp((t - w[1]) / (w[2] - w[1])) * v.length, i = Math.min(v.length - 1, Math.floor(k)), s = v[i];
  return [Math.sin(PI * clamp(k - i)) ** .7 * (/[ao]/.test(s) ? 1 : /e/.test(s) ? .7 : .5), /[ou]/.test(s) ? .25 : 1];
}
const SKIN = ["#ebbda3", "#dba585", "#c98d68", "#a9714e"], HAIR = ["#5a4030", "#2c2622", "#a5552e", "#e9e4da", "#8a6a3c"], NOSE = ["round", "long", "hook"];
function looks(c, i = 0) {
  const r = K.noise((c.id || "x").split("").reduce((a, q) => a * 31 + q.charCodeAt(0) | 0, 7 + i * 97) >>> 0 || 5), hero = c.who === "hero", pick = l => l[Math.floor(r() * l.length)], w = WEAR[c.wear] || (hero ? WEAR.roman : WEAR.tunic), z = [r(), r(), r(), r()];
  return { hero, kind: c.wear === "chief" ? "chief" : c.who, w: { ...w, ...(c.color && !hero ? { top: c.color, skirt: c.color } : {}) }, skin: hero ? C.skin : SKIN[Math.floor(z[0] * 3)], hair: c.hair || (c.wear === "chief" ? "#a5552e" : pick(HAIR)), beard: !hero && c.who !== "woman" && (c.beard ?? z[1] < .4), nose: c.who === "woman" ? "round" : pick(NOSE), bald: z[2] < .15, sx: hero ? 1 : .94 + .16 * z[3], sy: hero ? 1 : .92 + .18 * z[2], seed: z[0] * 9 };
}
function person(c, t, sh, talk, p, s, X, y0, u) {
  const f = FACES[s.face] || FACES.calm, [o, wide] = talk ? words(sh, t) : [0, .9], bl = s.awake ? 0 : (t + p.seed) % 3.1 < .11 || t - s.faceAt < .07 && t > .1 ? .85 : 0, br = Math.sin(t * 3.1 + p.seed), run = s.go === "run", side = nth(t) % 2 ? 1 : -1;
  const k = clamp((t - s.armAt) / .26), e = k < 1 ? clamp(pop(k * .34) / pop(.34), 0, 1.08) : 1, nearOf = a => s.hold ? NEAR.hold : a === "up" ? NEAR.up : a === "shrug" ? NEAR.shrug : c.behind ? NEAR.back : NEAR.rest;
  const turn = (a, b) => { const n = e < .5 ? a : b; return [mix(a[0], b[0], e), mix(a[1], b[1], e), n[2], mix(a[3], b[3], e), n[4]]; }, beat = talk ? 7 * o : 1.6 * br, A = ARMS[s.arm] ? s.arm : "rest", B = ARMS[s.armWas] ? s.armWas : "rest";
  let far = turn(ARMS[B], ARMS[A]), near = turn(nearOf(B), nearOf(A)); far[0] -= beat * .5; far[1] -= beat * (Math.cos(far[1] * D2) >= 0 ? 1 : -1); if (!s.hold) near[1] += beat * .5;
  if (s.arm === "wave") far[1] = -82 + 24 * Math.sin(t * 12);
  if (s.go !== "stand" && s.arm !== "up") { const q = Math.sin(s.ph), r = run ? 1 : .55; if (A === "rest") far = [82 + 44 * q * r, 82 + 44 * q * r - (run ? 78 : 24), run ? "fist" : "relax", 0, 0]; if (!s.hold) near = [88 - 44 * q * r, 88 - 44 * q * r - (run ? 78 : 24), run ? "fist" : "relax", 0]; }
  if (s.face === "scream" && s.arm === "up") { const q = run ? side : Math.sin(t * 34); far[0] += 7 * q; far[1] += 13 * q; if (!s.hold) { near[0] += 7 * q; near[1] += 13 * q; } }
  const hunch = s.go === "sneak" ? .16 : 0;
  g.save(); g.globalAlpha *= s.o; g.translate(X, y0 - s.y * u); g.rotate(s.turn * PI / 180 * s.dir); g.transform(1, 0, -(s.lean + hunch) * s.dir, 1, 0, 0); g.scale(u * s.dir * s.fat, u * (s.long + .008 * br)); g.scale(p.sx, p.sy); g.translate(-369, -962);
  g.translate(0, bobOf(s.go, s.ph));
  const nod = (s.face === "proud" ? -6 : s.face === "sad" || s.face === "tired" ? 7 : 0) + (talk ? 2.4 * o * Math.sin(t * 13) : 0) + 1.2 * br + (s.face === "thinking" ? -5 : 0);
  figure(p, { t, go: s.go, ph: s.ph, knock: s.shake * 13 * side, far, near, nearBack: c.behind && !s.hold, hold: s.hold, carry: s.carry, f, o: Math.max(o, f.open || 0), wide: f.round ? .3 : wide, bl, nod });
  if (f.sweat) for (let i = 0; i < 4; i++) { const v = ((t * 1.3 + i * .27) % 1), x = 200 + i * 80 + (i - 1.5) * 60 * v; shape(curve([[x, 80 - 90 * v + 170 * v * v - 16], [x + 9, 86 - 90 * v + 170 * v * v], [x, 96 - 90 * v + 170 * v * v], [x - 9, 86 - 90 * v + 170 * v * v]], true), "#9fd4ee", 4); }
  g.restore(); return { x: X, y: y0 - 890 * u * p.sy - s.y * u, u, dir: s.dir };
}
function held(h, t) {                                                            // in the near hand, which is at about 144, 548
  if (h === "spear") { ink([[150, 966], [140, 60]], 30, INK, false); ink([[150, 966], [140, 60]], 11, C.wood, false); shape(new Path2D("M139 -70 C176 -10 172 30 156 62 L124 62 C106 30 104 -10 139 -70 Z"), "#aab2be"); ink([[139, -30], [140, 50]], 6, "#5a616e", false); shape(box(120, 58, 40, 24, 6), C.iron, 9); return; }
  if (h === "torch") { ink([[148, 640], [138, 420]], 28); ink([[148, 640], [138, 420]], 11, C.wood); at(137, 392, 0, () => flame(t, 1)); return; }
  if (h === "flag") { ink([[150, 962], [138, 40]], 26); ink([[150, 962], [138, 40]], 9, C.wood); const q = i => 12 * Math.sin(t * 5 + i); shape(curve([[136, 60], [50, 50 + q(0)], [-40, 70 + q(1)], [-130, 56 + q(2)], [-122, 190 + q(2)], [-30, 200 + q(1)], [54, 186 + q(0)], [138, 196]], true), "#be3c38"); return; }
  at(142, 520, 0, () => thing(h, t, 1, 1.2));
}
const WING = () => curve([[716, 776], [722, 700], [748, 622], [792, 556], [806, 600], [846, 570], [848, 622], [890, 604], [880, 660], [912, 662], [886, 716], [862, 776], [800, 806]], true);
function goose(c, t, s, X, y0, u) {
  const honk = c.acts.filter(a => a.do === "honk" && t >= a.at).pop(), k = honk ? Math.max(0, 1 - Math.abs(t - honk.at - .16) / .2) : 0, run = s.go === "run", up = run && drawing(s.ph) % 2 === 0, going = s.go !== "stand" && !run, st = going ? Math.sin(s.ph) : 0, peck = c.acts.filter(a => a.do === "peck" && t >= a.at).pop(), q = peck ? Math.max(0, Math.sin(clamp((t - peck.at) / .5) * PI)) : 0;
  g.save(); g.globalAlpha *= s.o; g.translate(X, y0 - (s.y + (up ? 80 : run ? 8 : 0)) * u - (going ? 9 * Math.abs(st) * u : 0)); g.rotate((s.turn + (run ? up ? -7 : 5 : 0)) * PI / 180 * s.dir); g.scale(-u * s.dir * (1 + .05 * k), u * (1 - .06 * k + .012 * Math.sin(t * 5))); at(0, 0, 5 * st, () => { g.translate(-800, -962);
    if (run && !up) at(34, -10, 0, () => shape(WING(), "#ded9cf", 13)); at(786, 890, run ? up ? -38 : 24 : 0, () => { g.translate(6 * st - 786, -890); part("gfeet"); }); const lean = -26 * k - 58 * q + (run ? -30 : 3 * Math.sin(t * 1.7)) + (going ? 6 * Math.sin(s.ph * 2) : 0);
    at(712, 712, lean, () => { g.translate(-712, -712); g.save(); g.lineCap = "round"; g.strokeStyle = INK; g.lineWidth = 64; g.beginPath(); g.moveTo(708, 690); g.lineTo(712, 726); g.stroke(); g.strokeStyle = C.white; g.lineWidth = 44; g.stroke(); g.restore(); at(628, 560, -28 * k, () => { g.translate(-628, -560); part("gbeak"); }); part("gneck"); });
    part("gbody"); if (run && !up) { shape(oval(798, 790, 84, 46), C.white, 0); shape(WING(), C.white, 13); ink([[770, 700], [800, 640]], 8, INK, false); ink([[806, 716], [836, 664]], 8, INK, false); } }); g.restore();
  return { x: X - 170 * u * -s.dir, y: y0 - 460 * u, u, dir: s.dir };
}
function sheep(c, t, s, X, y0, u) {
  const st = s.go !== "stand" ? Math.sin(s.ph) : 0; g.save(); g.globalAlpha *= s.o; g.translate(X, y0 - s.y * u - 6 * Math.abs(st) * u); g.scale(u * s.dir, u);
  for (const x of [-90, -50, 50, 90]) ink([[x, -90], [x + 16 * st * (x % 20 ? 1 : -1), -8]], 26); for (let i = 0; i < 11; i++) { const a = i / 11 * 2 * PI; shape(oval(Math.cos(a) * 125, -165 + Math.sin(a) * 66, 46), "#f2ecdf"); } shape(oval(0, -165, 135, 78), "#f2ecdf", 0);
  at(158, -210, 4 * Math.sin(t * 2), () => { shape(oval(0, 0, 46, 56, -.3), "#3a3430"); shape(oval(-42, -20, 24, 12, .5), "#3a3430"); shape(oval(12, -14, 11), C.white, 0); shape(oval(15, -13, 5), INK, 0); }); g.restore(); return { x: X + 150 * u * s.dir, y: y0 - 270 * u, u, dir: s.dir };
}

// --- things ---
function flame(t, k) { for (const [c, z] of [["#f08a2c", 1], ["#ffd45a", .55]]) { const w = Math.sin(t * 17) * 8, v = Math.sin(t * 23 + 1) * 10; shape(curve([[0, -96 * z + v], [34 * z + w * .4, -34 * z], [24 * z, 14], [-24 * z, 14], [-36 * z + w * .4, -30 * z], [-10 * z, -50 * z]].map(([x, y]) => [x * k, y * k]), true), c, z === 1 ? 9 : 0); } }
const THING = {                                                                  // each stands on 0,0 and is about 200 high
  crate: () => { shape(box(-90, -160, 180, 160), "#b07d48"); ink([[-90, -160], [90, 0]], 8, INK, false); shape(box(-90, -160, 180, 28), "#c4935a"); shape(box(-90, -28, 180, 28), "#c4935a"); }, barrel: () => { shape(curve([[-62, 0], [-84, -90], [-62, -180], [62, -180], [84, -90], [62, 0]], true), "#a06a3c"); for (const y of [-138, -44]) ink([[-76, y], [0, y + 8], [76, y]], 16, "#5a5f6a"); },
  sack: () => { shape(curve([[-74, 0], [-86, -70], [-34, -130], [-40, -168], [40, -168], [34, -130], [86, -70], [74, 0]], true), "#c9ad7c"); ink([[-34, -132], [34, -132]], 12, "#7a5a34", false); }, scroll: () => { shape(box(-60, -140, 120, 130, 4), "#f3e6c4"); shape(box(-72, -156, 144, 28, 14), "#e0cc9c"); shape(box(-72, -22, 144, 28, 14), "#e0cc9c"); for (const y of [-112, -88, -64, -40]) ink([[-40, y], [36, y]], 6, "#7c6a48", false); },
  letter: () => { shape(box(-70, -100, 140, 96, 4), "#c9a06a"); for (const y of [-80, -60, -40]) ink([[-50, y], [46, y + 3]], 5, "#4a3520", false); ink([[-20, -20], [24, -18]], 5, "#4a3520", false); }, fire: t => { ink([[-60, -4], [50, -26]], 26); ink([[-60, -4], [50, -26]], 12, C.wood); ink([[60, -4], [-50, -26]], 26); ink([[60, -4], [-50, -26]], 12, C.wood); at(0, -30, 0, () => flame(t, 1.5)); },
  tent: () => { shape(poly([[0, -330], [-260, 0], [260, 0]]), "#d8c39a"); shape(poly([[0, -330], [-60, 0], [70, 0]]), "#7a6444"); ink([[0, -330], [-20, -366]], 12); ink([[0, -330], [20, -366]], 12); }, socks: () => { for (const [x, c] of [[-46, C.red], [40, C.teal]]) at(x, 0, x < 0 ? -6 : 6, () => { const q = curve([[-26, -170], [26, -170], [26, -70], [66, -34], [62, -2], [10, -2], [-26, -30]], true); shape(q, c); g.save(); g.clip(q); for (const y of [-140, -104, -68, -32]) ink([[-40, y], [80, y]], 15, C.white, false); g.restore(); shape(q, null); }); },
  pants: () => { shape(poly([[-96, -140], [96, -140], [110, -30], [40, -22], [0, -72], [-40, -22], [-110, -30]]), "#f6f1e4"); ink([[-96, -116], [96, -116]], 7, "#a49a84", false); for (const [x, y] of [[-60, -80], [56, -84], [0, -98]]) shape(oval(x, y, 9), "#d98a8a", 0); }, coins: () => { for (const [x, n] of [[-60, 4], [0, 7], [60, 3]]) for (let i = 0; i < n; i++) shape(oval(x, -14 - i * 20, 34, 13), "#e9b83f", 7); }, coin: t => { shape(oval(0, -60, 58 * Math.abs(Math.cos(t * 2.4)) + 6, 58), "#e9b83f", 10); shape(oval(0, -60, 38 * Math.abs(Math.cos(t * 2.4)) + 3, 40), null, 6, "#a87a1c"); },
  stone: () => shape(curve([[-92, 0], [-100, -60], [-60, -118], [20, -126], [88, -88], [98, -20], [84, 0]], true), "#a6a9ac"), pebble: () => { shape(curve([[-24, -34], [-6, -52], [22, -46], [28, -22], [4, -12], [-20, -18]], true), "#a6a9ac", 9); }, block: () => { shape(box(-110, -110, 220, 110, 8), "#b3aea2"); ink([[-80, -78], [-30, -82]], 6, "#7f7a6e"); ink([[20, -36], [76, -34]], 6, "#7f7a6e"); }, shield: () => { shape(curve([[-70, -220], [0, -236], [70, -220], [74, -110], [70, 0], [0, 14], [-70, 0], [-74, -110]], true), "#be3c38"); shape(oval(0, -110, 26), "#e3b341"); for (const r of [40, 140, 220, 320]) at(0, -110, r, () => ink([[34, 0], [74, 0]], 9, "#e3b341", false)); },
  sword: () => { at(0, 0, 0, () => { shape(poly([[-14, -60], [-14, -210], [0, -240], [14, -210], [14, -60]]), "#ccd3dc"); shape(box(-40, -64, 80, 18, 8), "#d6a43e"); shape(box(-11, -48, 22, 50, 8), C.leather); }); }, shovel: () => { ink([[0, -10], [0, -200]], 24); ink([[0, -10], [0, -200]], 10, C.wood); shape(curve([[-36, -70], [36, -70], [32, 0], [0, 24], [-32, 0]], true), "#8a92a0"); }, bucket: () => { shape(poly([[-62, -120], [62, -120], [46, 0], [-46, 0]]), "#a06a3c"); ink([[-56, -80], [56, -80]], 12, "#5a5f6a", false); ink([[-62, -120], [0, -190], [62, -120]], 8); },
  crown: () => shape(poly([[-80, 0], [-96, -120], [-44, -70], [0, -140], [44, -70], [96, -120], [80, 0]]), "#e3b341"), quill: () => { shape(curve([[0, 0], [16, -90], [60, -190], [84, -230], [70, -140], [34, -60]], true), "#f6f1e4", 8); ink([[0, 0], [64, -190]], 5); }, bread: () => { shape(curve([[-90, 0], [-100, -50], [-40, -92], [40, -92], [100, -50], [90, 0]], true), "#d79a4e"); for (const x of [-46, 0, 46]) ink([[x - 14, -72], [x + 14, -44]], 8, "#8c5a24", false); },
  chest: () => { shape(box(-110, -90, 220, 90), "#8a5a34"); shape(curve([[-110, -90], [-100, -150], [0, -170], [100, -150], [110, -90]]), "#a06a3c"); shape(box(-22, -110, 44, 50), "#e3b341"); }, table: () => { ink([[-130, -110], [-130, 0]], 26); ink([[130, -110], [130, 0]], 26); shape(box(-170, -140, 340, 34), "#a06a3c"); }, throne: () => { shape(box(-100, -400, 200, 400, 20), "#a3323a"); shape(box(-130, -170, 260, 170, 14), "#d6a43e"); shape(oval(0, -400, 40), "#d6a43e"); },
  sign: () => { ink([[0, 0], [0, -210]], 26); ink([[0, 0], [0, -210]], 11, C.wood); shape(box(-130, -260, 260, 110, 8), "#c4935a"); }, tree: t => { const w = Math.sin(t * 1.3) * 5; ink([[0, 0], [0, -190]], 52); ink([[0, 0], [0, -190]], 32, C.wood); for (const [x, y, r] of [[-86, -250, 90], [86, -260, 86], [0, -350, 112]]) shape(oval(x + w, y, r), "#6f9a5a"); for (const [x, y, r] of [[-86, -250, 82], [86, -260, 78], [0, -340, 100]]) shape(oval(x + w, y, r), "#6f9a5a", 0); },
  ship: t => { at(0, 0, 2.4 * Math.sin(t * 1.4), () => { ink([[0, -60], [0, -470]], 24); ink([[0, -60], [0, -470]], 10, C.wood); const b = 16 * Math.sin(t * 1.9); shape(curve([[-150, -430], [0, -444], [150, -430], [172 + b, -290], [150, -160], [0, -150], [-150, -160], [-140 + b, -290]], true), "#f1ece0"); g.save(); g.clip(curve([[-150, -430], [0, -444], [150, -430], [172 + b, -290], [150, -160], [0, -150], [-150, -160], [-140 + b, -290]], true)); for (const x of [-110, 0, 110]) { g.fillStyle = "#be3c38"; g.fillRect(x - 28, -460, 56, 330); } g.restore(); shape(curve([[-300, -190], [-270, -80], [-190, 10], [190, 10], [270, -80], [310, -210], [250, -110], [150, -70], [-150, -70], [-240, -100]], true), "#8a5a34"); for (const x of [-140, -70, 0, 70, 140]) shape(oval(x, -58, 28), x % 140 ? "#e3b341" : "#449691", 8); }); },
  cart: () => { shape(poly([[-190, -200], [190, -200], [160, -90], [-160, -90]]), "#a06a3c"); ink([[180, -140], [330, -110]], 18); for (const x of [-90, 90]) { shape(oval(x, -60, 60), "#c4935a"); shape(oval(x, -60, 12), INK, 0); for (let i = 0; i < 4; i++) at(x, -60, i * 45, () => ink([[-54, 0], [54, 0]], 7, INK, false)); } }, house: () => { shape(box(-170, -210, 340, 210, 4), "#d9c7a0"); shape(poly([[-220, -200], [0, -390], [220, -200]]), "#8a5a34"); shape(box(-40, -130, 80, 130, 4), "#5d4130"); }, bell: () => { shape(curve([[-70, 0], [-50, -60], [-40, -140], [0, -170], [40, -140], [50, -60], [70, 0]], true), "#e3b341"); shape(oval(0, 8, 15), "#7a5a1c", 6); },
  bone: () => { ink([[-60, -30], [60, -50]], 34); ink([[-60, -30], [60, -50]], 18, "#f1ece0"); }, cat: t => { shape(curve([[-60, 0], [-70, -90], [-30, -140], [30, -140], [70, -90], [60, 0]], true), "#8a7b6a"); shape(curve([[-52, -140], [-60, -210], [-24, -182], [24, -182], [60, -210], [52, -140], [0, -110]], true), "#8a7b6a"); for (const x of [-20, 20]) shape(oval(x, -154, 9), "#ffd45a", 4); ink([[60, -20], [110, -60 + 14 * Math.sin(t * 4)], [96, -110]], 16); }, tulip: () => { ink([[0, 0], [0, -120]], 12, "#4a7a3c"); shape(curve([[0, -110], [-46, -150], [-40, -210], [-16, -180], [0, -214], [16, -180], [40, -210], [46, -150]], true), "#d9534a"); }, vase: () => shape(curve([[-40, 0], [-76, -80], [-30, -160], [-44, -200], [44, -200], [30, -160], [76, -80], [40, 0]], true), "#c56a3c"), wall: () => 0,
};
export const thing = (n, t, k = 1, z = 1) => { if (!THING[n]) return; g.save(); g.scale(k * z, z); g.lineCap = g.lineJoin = "round"; THING[n](t); g.restore(); };
function prop(p, t) {                                                            // returns where it is, for labels
  const u0 = U() * 1.15 * (p.size || 1); let x = p.x ?? .5, y = p.y || 0, o = 1, turn = p.turn || 0, z = 1, k = 1, sh = 0;
  for (const a of p.acts) {
    const u = t - a.at, d = a.for ?? { drop: .45, move: 1.4, pop: .5, fall: .6, build: 3, fade: .5, rise: 1, shake: 1 }[a.do]; if (a.do === "drop" && u < 0 || a.do === "pop" && u < 0 || a.do === "build" && u < 0) { o = 0; continue; } if (u < 0) continue; const e = clamp(u / d);
    if (a.do === "drop") { o = 1; y += (1 - e * e) * 1.1; if (e >= 1) z = 1 - .12 * Math.exp(-(u - d) * 12) * Math.cos((u - d) * 40); } if (a.do === "pop") { o = 1; z = Math.max(.01, pop(u)); } if (a.do === "move") { x = mix(x, a.to ?? x, io(e)); y = mix(y, a.y ?? y, io(e)); if (a.size) z *= mix(1, a.size, io(e)); } if (a.do === "fall") turn += 86 * e * e * (a.to < x ? -1 : 1); if (a.do === "build") { o = 1; k = e; } if (a.do === "fade") o *= 1 - e; if (a.do === "rise") y += .35 * io(e) * (a.y ?? 1); if (a.do === "shake" && u < d) sh = 8 * Math.sin(t * 60);
  }
  const X = x * W, Y = GY() - y * H + (p.front ? 40 * S : 0); if (o > 0) { g.save(); g.globalAlpha *= o;
    if (p.what === "wall") rampart(X, Y, u0, k, p); else if (p.what === "line") 0; else at(X + sh * u0, Y, turn, () => { g.scale(u0 * z * (z > 1 ? 1 / z : 1), u0 * z); thing(p.what, t, p.look === "left" ? -1 : 1); if (p.text) { g.scale(1 / (u0 * z), 1 / (u0 * z)); K.text(p.text, 0, (p.what === "sign" ? -205 : -80) * u0 * z, { size: (p.what === "sign" ? 34 : 30) * u0 / S / .75, w: 700, at: "center", color: "#2a1c10" }); } }); g.restore(); }
  return { x: X, y: Y - 150 * u0, o };
}
function rampart(X, Y, u, k, p) {                                                // a wall of stones that grows from left to right
  const n = p.n || 9, b = 104 * u, h = 58 * u, rows = p.rows || 4, turf = p.turf; for (let r = 0; r < rows; r++) for (let c = 0; c < n; c++) { const q = clamp((k * (n + rows * .8) - c - r * .8) / .5); if (q <= 0) continue; const x = X + (c - n / 2 + (r % 2 ? .5 : 0)) * b, y = Y - (r + 1) * h - (1 - q) ** 2 * 260 * u; shape(box(x, y, b - 3 * u, h - 3 * u, 8 * u), turf ? ["#7d9a56", "#6f8b4b", "#88a55f"][(r * 2 + c) % 3] : ["#b6b1a4", "#a8a396", "#c0bbae"][(r * 2 + c) % 3], 8 * u); }
}

// --- places: sky, far, middle, ground. The camera moves the far things less ---
const SKY = { day: ["#bcd0da", "#e6e8dc"], rain: ["#8b9aa5", "#b9c1c0"], dusk: ["#6d5a86", "#f0a878"], night: ["#141c38", "#3b4a72"], snow: ["#b4c0cc", "#e4e9ec"], mist: ["#c3cccd", "#dfe3df"] };
const PLACE = {
  wall: { far: "hills", mid: "battlement", ground: "#a59c92" }, hills: { far: "hills", ground: "#8aa564" }, camp: { far: "hills", mid: "tents", ground: "#a9905e" }, sea: { far: "sea", ground: "sea" }, shore: { far: "sea", ground: "#d9c08e" }, ice: { far: "ice", ground: "#e9eff2" }, farm: { far: "hills", mid: "farm", ground: "#9aaa5c" }, forest: { far: "forest", ground: "#6f8a52" },
  room: { far: "room", ground: "#9a7048", inside: 1 }, palace: { far: "palace", ground: "#d8cbb4", inside: 1 }, city: { far: "city", ground: "#b9ab94" }, venice: { far: "venice", ground: "#b9ab94" }, desert: { far: "dunes", ground: "#dcb878" }, mountains: { far: "ice", ground: "#8f9a74", warm: 1 }, blank: { far: "", ground: "" },
};
function ridge(y, amp, n, c, l, seed, dx) { const r = K.noise(seed), p = [[-W * .3, H]]; for (let i = 0; i <= n; i++) p.push([(-.25 + 1.5 * i / n) * W + dx, y + (r() - .5) * amp]); p.push([W * 1.3, H]); shape(poly(p), c, 0); ink(p.slice(1, -1), 5 * S, l, false); }
function cloud(x, y, z, c) { g.fillStyle = c; for (const [a, b, r] of [[-62, 10, 38], [0, -10, 54], [64, 12, 40]]) { g.beginPath(); g.arc(x + a * z, y + b * z, r * z, 0, 7); g.fill(); } }
function place(q, t, cx) {
  const p = PLACE[q.place] || PLACE.hills, sky = q.sky || "day", [a, b] = SKY[sky] || SKY.day, G = GY(), P = k => (.5 - cx) * W * k, z = S * (tall ? .95 : 1), dark = sky === "night";
  const v = g.createLinearGradient(0, 0, 0, G); v.addColorStop(0, a); v.addColorStop(1, b); g.fillStyle = v; g.fillRect(-W * .2, -H * .2, W * 1.4, H * 1.4);
  if (!p.inside && q.place !== "blank") {
    if (dark) { const r = K.noise(5); for (let i = 0; i < 90; i++) { g.fillStyle = `rgba(255,255,240,${.3 + .6 * r()})`; g.beginPath(); g.arc(r() * W, r() * G * .7, (1 + 2 * r()) * S, 0, 7); g.fill(); } shape(oval(W * .8 + P(.04), H * .16, 62 * z), "#f4ecd0", 0); shape(oval(W * .8 + 26 * z + P(.04), H * .15, 54 * z), a, 0); }
    else if (sky === "day" || sky === "dusk") shape(oval(W * .84 + P(.04), H * (sky === "dusk" ? .34 : .13), 70 * z), sky === "dusk" ? "#ffd9a0" : "#fff3c8", 0);
    const cl = { day: "rgba(255,255,255,.72)", rain: "rgba(110,122,134,.8)", snow: "rgba(236,240,244,.85)", dusk: "rgba(255,214,190,.5)", night: "rgba(80,94,140,.4)", mist: "rgba(240,243,240,.6)" }[sky]; for (const [x, y, k] of [[.16, .16, 1], [.52, .1, .8], [.78, .22, 1.25], [1.05, .13, 1]]) cloud(((x * W + t * 9 * S * k) % (W * 1.25)) - W * .1 + P(.06), y * H, k * z * (sky === "rain" ? 1.5 : 1), cl);
  }
  const m = dark ? .5 : sky === "rain" ? .85 : 1, D = h => { const c = [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * m + (sky === "dusk" ? [30, 0, 10][(i - 1) / 2] : 0))); return `rgb(${c})`; };
  if (p.far === "hills") { ridge(G - 300 * z, 150 * z, 7, D("#a0b296"), D("#7f9378"), 11, P(.12)); ridge(G - 190 * z, 110 * z, 6, D("#84996f"), D("#66795a"), 4, P(.25)); }
  if (p.far === "ice") { const w = p.warm; for (const [k, y, s] of [[.1, 470, 21], [.22, 330, 8]]) { const r = K.noise(s); for (let i = 0; i < 6; i++) { const x = (i / 5 * 1.3 - .15) * W + P(k), h = (y - 90 + 200 * r()) * z, b2 = (190 + 80 * r()) * z; shape(poly([[x - b2, G], [x, G - h], [x + b2, G]]), D(w ? "#8b8f86" : k < .2 ? "#9fb0bf" : "#b7c6d1"), 5 * S, D("#74848f")); shape(poly([[x - b2 * .3, G - h * .7], [x, G - h], [x + b2 * .3, G - h * .7], [x + b2 * .12, G - h * .62], [x, G - h * .72], [x - b2 * .14, G - h * .6]]), D("#f6fafc"), 0); } } }
  if (p.far === "dunes") { ridge(G - 210 * z, 120 * z, 5, D("#e6c88c"), D("#c4a266"), 9, P(.12)); ridge(G - 110 * z, 70 * z, 5, D("#e0bd7e"), D("#bb975a"), 3, P(.25)); }
  if (p.far === "forest") for (const [k, y, c, n, s] of [[.1, 60, "#7d9a78", 13, 3], [.24, 20, "#5f7f58", 10, 8]]) { const r = K.noise(s); for (let i = 0; i < n; i++) { const x = (i / (n - 1) * 1.3 - .15) * W + P(k), h = (360 + 200 * r()) * z; ink([[x, G], [x, G - h * .4]], 22 * z, D("#5d4636"), false); for (const q of [.3, .52, .74]) shape(poly([[x - 90 * z * (1.2 - q), G - h * q], [x, G - h * (q + .34)], [x + 90 * z * (1.2 - q), G - h * q]]), D(c), 5 * S, D("#3f5a3c")); } }
  if (p.far === "sea") { const y = G - (q.place === "sea" ? 170 : 210) * z; shape(box(-W * .3, y, W * 1.6, H, 0), D("#5b8fa8"), 0); for (let r = 0; r < 4; r++) for (let i = -1; i < 14; i++) { const x = i * 170 * z + (r % 2 ? 80 * z : 0) + (Math.sin(t * .9 + r) * 26) * z + P(.2 + r * .06), Y = y + (24 + r * 46) * z; ink([[x - 34 * z, Y], [x, Y - 12 * z], [x + 34 * z, Y]], 5 * S, D("#8fb9cb")); } }
  if (p.far === "city" || p.far === "venice") { const r = K.noise(p.far === "city" ? 14 : 23), col = p.far === "city" ? ["#d9b98c", "#cfa87c", "#e0c9a2", "#c59a78"] : ["#d98f6c", "#e0b07c", "#cf7f6a", "#e6c79a"]; for (let i = 0; i < 9; i++) { const w = (190 + 60 * r()) * z, x = (i / 8 * 1.35 - .17) * W + P(.16), h = (300 + 230 * r()) * z; shape(box(x - w / 2, G - h, w, h, 4), D(col[i % 4]), 5 * S, D("#6b5240")); shape(poly([[x - w * .58, G - h], [x, G - h - 70 * z], [x + w * .58, G - h]]), D("#a8553c"), 5 * S, D("#6b5240")); for (let a = 0; a < 3; a++) for (let b2 = 0; b2 < Math.floor(h / 120 / z); b2++) { const lit = dark && r() > .4; shape(box(x - w * .34 + a * w * .27, G - h + 34 * z + b2 * 105 * z, 30 * z, 52 * z, p.far === "venice" ? 15 * z : 3), lit ? "#ffd98a" : D("#6a5a55"), 3 * S, D("#4a3a34")); } } if (p.far === "venice") { shape(box(-W * .3, G - 90 * z, W * 1.6, 90 * z, 0), D("#5a94a0"), 5 * S, D("#2f5a66")); for (let i = 0; i < 12; i++) { const x = i * 190 * z + Math.sin(t + i) * 14 * z; ink([[x, G - 44 * z], [x + 40 * z, G - 50 * z], [x + 80 * z, G - 44 * z]], 5 * S, D("#9cc8cf")); } } }
  if (p.far === "room") { shape(box(-W * .3, -H * .2, W * 1.6, H * 1.3, 0), "#b9a27c", 0); for (let i = -2; i < 12; i++) ink([[i * 200 * z + P(.15), -99], [i * 200 * z + P(.15), G]], 4 * S, "#9b855f", false); const x = W * .5 + P(.15), y = H * (tall ? .24 : .28), w = 210 * z; shape(box(x - w / 2, y - w * .65, w, w * 1.3, 12), a, 14 * S, "#5d4130"); cloud(x + 10 * z * Math.sin(t * .4), y, .5 * z, "rgba(255,255,255,.7)"); ink([[x, y - w * .65], [x, y + w * .65]], 9 * S, "#5d4130", false); ink([[x - w / 2, y], [x + w / 2, y]], 9 * S, "#5d4130", false); }
  if (p.far === "palace") { shape(box(-W * .3, -H * .2, W * 1.6, H * 1.3, 0), "#d9c9ac", 0); for (let i = -1; i < 6; i++) { const x = (i * .24 + .02) * W * (tall ? 1.7 : 1) + P(.15), w = 92 * z; shape(box(x - w / 2, H * -.05, w, G + H * .05, 0), "#efe6d2", 5 * S, "#9b8a6a"); for (const k of [-.22, 0, .22]) ink([[x + k * w, 0], [x + k * w, G - 30 * z]], 4 * S, "#c9bb9b", false); shape(box(x - w * .7, G - 44 * z, w * 1.4, 44 * z, 4), "#e4d8bf", 5 * S, "#9b8a6a"); } for (const i of [0, 1, 2]) { const x = (.14 + i * .24 * (tall ? 1.7 : 1)) * W + P(.15); shape(curve([[x - 60 * z, H * .06], [x, H * .13], [x + 60 * z, H * .06], [x + 50 * z, H * .3], [x, H * .34], [x - 50 * z, H * .3]], true), "#a3323a", 5 * S, "#6a1f26"); } }
  if (p.mid === "battlement") {
    const u = 330 * z, o = P(.6) % u, top = G - 250 * z, r = K.noise(77), rows = (x, w, y, n) => { for (let i = 0; i < n; i++) { const Y = y + i * 42 * z; ink([[x, Y], [x + w, Y]], 3.5 * S, D("#7c8180"), false); for (let j = 0; j < w / (88 * z); j++) { const X = x + (j + (i % 2 ? .5 : .12)) * 88 * z; if (X < x + w - 6 * z && X > x) ink([[X, Y], [X, Y + 42 * z]], 3.5 * S, D("#7c8180"), false); } } };
    shape(box(-W * .3, G - 168 * z, W * 1.6, 180 * z, 0), D("#a6abaa"), 6 * S, D("#565b58"));
    for (let x = -u * 2 + o; x < W * 1.25; x += u) { shape(box(x, top, u * .58, 92 * z, 5), D("#b1b6b5"), 6 * S, D("#565b58")); rows(x, u * .58, top + 42 * z, 1); shape(box(x - 8 * z, top - 14 * z, u * .58 + 16 * z, 22 * z, 5), D("#c3c7c5"), 5 * S, D("#565b58")); }
    g.save(); g.beginPath(); g.rect(-W * .3, G - 165 * z, W * 1.6, 140 * z); g.clip(); g.translate(P(.6) % (176 * z), 0); rows(-W * .4, W * 1.9, G - 140 * z, 4); g.restore();
    for (let i = 0; i < 7; i++) { const x = (i * .19 - .1) * W + P(.6), y = G - (50 + 90 * r()) * z; shape(curve([[x, y], [x + 30 * z, y - 16 * z], [x + 58 * z, y + 4 * z], [x + 26 * z, y + 15 * z]], true), D("#8fa275"), 0); }
  }
  if (p.mid === "tents") for (const [x, k] of [[.08, .8], [.36, .62], [.92, .85]]) at(x * W + P(.4), G + 4 * S, 0, () => { g.scale(U() * k * 1.3, U() * k * 1.3); thing("tent", t); });
  if (p.mid === "farm") { at(W * .8 + P(.4), G + 4 * S, 0, () => { g.scale(U() * .95, U() * .95); thing("house", t); }); for (let i = -1; i < 9; i++) { const x = i * 150 * z + P(.5); ink([[x, G], [x, G - 92 * z]], 14 * z, D("#6b4e36"), false); } ink([[-W * .2, G - 66 * z], [W * 1.2, G - 66 * z]], 11 * z, D("#6b4e36"), false); }
  if (p.ground === "sea") { shape(box(-W * .3, G - 4, W * 1.6, H, 0), D("#3f7690"), 0); for (let i = -1; i < 12; i++) { const x = i * 200 * z + Math.sin(t * 1.2) * 34 * z; ink([[x, G + 26 * z], [x + 50 * z, G + 10 * z], [x + 100 * z, G + 26 * z]], 6 * S, D("#9cc8d8")); } }
  else if (p.ground) { shape(box(-W * .3, G - 26 * z, W * 1.6, H, 0), D(p.ground), 6 * S, D("#5c5248")); if (p.mid === "battlement" || q.place === "city" || q.place === "venice") for (let r = 0; r < 9; r++) { const y = G - 26 * z + r * 62 * z; ink([[-W * .2, y], [W * 1.2, y]], 4 * S, D("#7d756c"), false); for (let i = -1; i < 9; i++) { const x = i * 290 * z + (r * 110 % 230) * z + P(1); ink([[x, y], [x - 12 * z, y + 62 * z]], 4 * S, D("#7d756c"), false); } } else { const r = K.noise(31); for (let i = 0; i < 26; i++) { const x = (r() * 1.4 - .2) * W + P(1) * .4, y = G + r() * (H - G) * .9; if (p.inside) ink([[x, y], [x + 90 * z, y]], 4 * S, D("#8b7a62"), false); else ink([[x, y], [x + 8 * z, y - 15 * z], [x + 18 * z, y]], 4 * S, D("#5c6a44")); } } }
}
function weather(q, t) {
  const sky = q.sky; if (sky === "rain") { g.strokeStyle = "rgba(225,238,246,.5)"; g.lineWidth = 3 * S; g.lineCap = "round"; const r = K.noise(9); g.beginPath(); for (let i = 0; i < 130; i++) { const x = r() * W * 1.2, y = (r() * H + t * (1500 + 500 * r()) * S) % (H * 1.1); g.moveTo(x - y * .12, y); g.lineTo(x - y * .12 - 6 * S, y + 46 * S); } g.stroke(); }
  if (sky === "snow") { const r = K.noise(9); g.fillStyle = "rgba(255,255,255,.9)"; for (let i = 0; i < 110; i++) { const x = r() * W, v = 90 + 120 * r(), y = (r() * H + t * v * S) % H; g.beginPath(); g.arc((x + 30 * S * Math.sin(t + i)) % W, y, (3 + 5 * r()) * S, 0, 7); g.fill(); } }
  if (sky === "mist" || q.mist) for (const [y, a, v] of [[.52, .34, 22], [.66, .42, -16], [.8, .36, 28]]) { const G = g.createLinearGradient(0, (y - .1) * H, 0, (y + .1) * H); G.addColorStop(0, "rgba(236,240,238,0)"); G.addColorStop(.5, `rgba(236,240,238,${a})`); G.addColorStop(1, "rgba(236,240,238,0)"); g.fillStyle = G; g.fillRect(0, (y - .1) * H + Math.sin(t * .5 + v) * 14 * S, W, .2 * H); }
}
function bubble(b, a, t) {
  const o = K.vis(t, b.at, b.until); if (o <= 0) return; const size = tall ? 42 : 40, z = pop(t - b.at) || .01, max = (tall ? .52 : .3) * W, w = Math.min(max, K.wide(b.text, size, 700)) + 56 * S, rows = Math.ceil(K.wide(b.text, size, 700) * 1.08 / max), h = (rows * size * 1.18 + 44) * S;
  const x = clamp(a.x + a.dir * 190 * a.u, w / 2 + 20 * S, W - w / 2 - 20 * S), y = clamp(a.y - h / 2 - 10 * S, h / 2 + (tall ? H * .16 : 24 * S), H * .7); g.save(); g.globalAlpha = o; g.translate(x, y); g.scale(z, z); const px = clamp((a.x + a.dir * 90 * a.u) - x, -w / 2 + 40 * S, w / 2 - 40 * S);
  const q = box(-w / 2, -h / 2, w, h, 30 * S); q.moveTo(px - 20 * S, h / 2 - 3 * S); q.lineTo(px - 8 * a.dir * S, h / 2 + 44 * S); q.lineTo(px + 24 * S, h / 2 - 3 * S); shape(q, null, 14 * S); shape(q, "#fffdf6", 0); g.shadowColor = "transparent"; K.plain(b.text, 0, 0, size, "#16120e", max); g.restore();
}
function mark(x, y, dx, dy, s, col, t, a, b) {                                   // a paper label with a line to the thing
  const o = K.vis(t, a, b); if (o <= 0) return; const size = tall ? 40 : 38, w = K.wide(s, size, 700) + 44 * S, h = 66 * S, X = clamp(x + dx * S, w / 2 + 16 * S, W - w / 2 - 16 * S), Y = clamp(y + dy * S, h / 2 + 16 * S, H * (tall ? .74 : .97) - h / 2), k = pop(t - a) || .01;
  g.save(); g.globalAlpha = o; ink([[x, y], [mix(x, X, clamp(k)), mix(y, Y, clamp(k))]], 7 * S, INK, false); shape(oval(x, y, 9 * S), col, 5 * S); g.translate(X, Y); g.scale(k, k); shape(box(-w / 2, -h / 2, w, h, 9 * S), "#fff8e6", 7 * S); K.plain(s, 0, 2 * S, size, "#1a140e", 0); g.restore();
}
export const falls = left => Math.min(2.4, Math.max(.8, left - 1));                // when the spear falls, counted from the moment he lets go; film.py has the same line for the sound
function left(h, t, x, dir, k, ran, rest, u, G) {                                // what he let go of. After an escape a spear stands there alone, starts to wobble, falls and bounces twice
  const F = ran ? falls(rest) : .3, q = k - F; g.save(); g.translate(x, G + 14 * S); g.scale(u * dir, u);
  if (h === "spear" || h === "flag") {
    const room = z => (z > 0 ? W - x : x) / u + z * dir * 219, z = ran ? room(ran) > 1040 || room(ran) > room(-ran) ? ran : -ran : -dir, w = clamp((q + .9) / .9);
    const f = q < 0 ? 3 * Math.sin(k * 26) * Math.exp(-k * 6) + (ran ? 5 * w * w * Math.sin(q * 15) : 0) : q < .4 ? 88 * (q / .4) ** 2 : 88 - (q < .56 ? 9 * Math.sin((q - .4) / .16 * PI) : q < .68 ? 3.5 * Math.sin((q - .56) / .12 * PI) : 0);
    at(-219, 0, q < 0 ? f : f * z * dir, () => { g.translate(-150, -966); held(h, t); });
  } else { const v = clamp(k / .34); at(-225, -430 + 390 * v * v, -84 * v, () => { g.translate(-142, -536); held(h, t); }); }
  g.restore();
}
const byTime = x => { for (const c of x || []) c.acts = (c.acts || []).slice().sort((a, b) => a.at - b.at); };
function ready(q) { if (q._ok) return; const all = {}; for (const c of [...(q.cast || []), ...(q.props || [])]) { c.acts = []; all[c.id] = c; } for (const a of q.acts || []) all[a.who]?.acts.push(a); byTime(q.cast); byTime(q.props); Object.defineProperty(q, "_ok", { value: 1 }); }
function view(q, t) {                                                            // the same words as for a photo: middle x, y and the part w that one sees
  let v = { x: .5, y: .5, w: 1, ...(q.camera?.[0] || {}) }; for (const c of (q.camera || []).slice(1)) if (t >= c.at) { const k = io((t - c.at) / (c.for || 1.2)); v = { x: mix(v.x, c.x ?? v.x, k), y: mix(v.y, c.y ?? v.y, k), w: mix(v.w, c.w ?? v.w, k) }; }
  const w = clamp(v.w, .25, 1); return { x: clamp(v.x, w / 2, 1 - w / 2), y: clamp(v.y, w / 2, 1 - w / 2), w };
}
export function stage(t, d, q, b, sh) {
  begin(); ready(q); const v = view(q, t), where = {}, talk = q.talk === false ? "" : q.talk || (q.cast || []).find(c => c.who === "hero")?.id;
  const jolt = Math.max(0, ...(q.acts || []).filter(a => a.do === "honk" && t >= a.at || a.do === "drop" && t >= a.at + .45).map(a => Math.exp(-(t - a.at - (a.do === "drop" ? .45 : 0)) * 8))) * 9 * S * Math.sin(t * 88);
  g.save(); g.translate(W / 2 + jolt, H / 2); g.scale(1 / v.w, 1 / v.w); g.translate(-v.x * W, -v.y * H); place(q, t, v.x); const G = GY(), u = U();
  for (const p of (q.props || []).filter(p => !p.front)) where[p.id] = prop(p, t);
  const row = (q.cast || []).map(c => [c, state(c, t)]).sort((a, z) => (a[0].back ? 0 : 1) - (z[0].back ? 0 : 1) || (a[0].who === "hero") - (z[0].who === "hero"));
  for (const [c, s] of row) {
    for (const [h, x, dir, a, ran] of s.drops) left(h, t, x * W, dir, t - a, ran, d - a, u, G);
    const n = c.n || 1, z = c.size || 1; for (let i = n - 1; i >= 0; i--) {
      const p = b["p" + c.id + i] ||= looks(c, i), back = n > 1 ? i % 3 : 0, X = (s.x + (n > 1 ? (i / (n - 1) - .5) * (c.spread || .5) : 0)) * W, k = u * z * (1 - back * .1) * (c.back ? .72 : 1), y0 = G - back * 26 * S - (c.back ? 54 * S : 0) - (c.y || 0) * H, si = n > 1 ? { ...s, ph: s.ph + i * 1.9 } : s;
      if (s.o <= 0) continue; if (!c.y && s.y < 90) { g.fillStyle = "rgba(20,16,10,.2)"; g.beginPath(); g.ellipse(X, y0 + 2 * S, (c.who === "goose" ? 120 : 150) * k, 15 * k, 0, 0, 7); g.fill(); }
      const w = c.who === "goose" ? goose(c, t, si, X, y0, k * .92) : c.who === "sheep" ? sheep(c, t, si, X, y0, k) : person(c, t, sh, c.id === talk && i === 0, p, si, X, y0, k); if (!i) where[c.id] = { ...w, o: s.o };
    }
    if (s.go === "run") for (let i = 0; i < 6; i++) { const k = ((t * 2.4 + i / 6) % 1), x = s.x * W - s.dir * (40 + 150 * k) * S; g.globalAlpha = 1 - k; shape(oval(x, G - (8 + 40 * k + i % 3 * 12) * S, (8 + 20 * k) * S), "#ebe8e0", 3 * S, "#8a867c"); g.globalAlpha = 1; }
  }
  for (const a of (q.acts || []).filter(a => a.do === "flee" && t >= a.at + SPOT && t < a.at + SPOT + .94)) { const c = q.cast.find(c => c.id === a.who), s = state(c, a.at), k = (t - a.at - SPOT) / .94; for (let i = 0; i < 7; i++) { g.globalAlpha = 1 - k * k; shape(oval((s.x - s.dir * i * .035 * (tall ? 1.6 : 1)) * W, G - (14 + i % 3 * 24 + 60 * k) * S, (22 + 7 * i) * (.4 + k) * S), "#ebe8e0", 4 * S, "#8a867c"); } g.globalAlpha = 1; }
  for (const p of (q.props || []).filter(p => p.front)) where[p.id] = prop(p, t); g.restore();
  if (!PLACE[q.place]?.inside) weather(q, t); const X = p => ({ x: (p.x - v.x * W) / v.w + W / 2, y: (p.y - v.y * H) / v.w + H / 2, u: (p.u || u) / v.w, dir: p.dir || 1 });
  for (const a of (q.acts || []).filter(a => a.do === "honk" && t >= a.at && t < a.at + .8)) { const w = where[a.who]; if (!w) continue; const p = X(w), k = pop(t - a.at), size = (a.small ? 54 : tall ? 120 : 124); g.save(); g.globalAlpha = 1 - clamp((t - a.at - .6) / .2); g.translate(clamp(p.x - p.dir * 60 * p.u, W * (tall ? .24 : .12), W * (tall ? .76 : .88)), Math.max(H * (tall ? .2 : .13), a.small ? p.y - 96 * S : Math.min(p.y - 96 * S, p.y - (tall ? 610 : 340) * p.u))); g.rotate(-.12 * p.dir); g.scale(k, k); K.loud(a.small ? "honk." : "HONK!", size); g.restore(); }
  for (const x of q.bubbles || []) if (where[x.who]?.o > 0) bubble(x, X(where[x.who]), t);
  for (const l of q.labels || []) { const p = typeof l.on === "string" ? where[l.on] && X(where[l.on]) : X({ x: l.on[0] * W, y: l.on[1] * H }); if (p && p.x > -30 * S && p.x < W + 30 * S && p.y > -30 * S && p.y < H) mark(p.x, p.y, l.dx ?? 130, l.dy ?? -60, l.text, K.tone(l.tone), t, l.at, l.until); }
}

// --- the map: real coasts, drawn as on old paper ---
export function map(t, d, q, b, sh) {
  begin(); let v = { ...q.view }; for (const m of q.moves || []) if (t >= m.at) { const k = io((t - m.at) / (m.for || 1.6)); for (const n of ["lon", "lat", "span"]) v[n] = mix(v[n], m[n] ?? v[n], k); }
  const z = W / v.span / (tall ? 1 : 1.6), c = Math.cos(v.lat * PI / 180), kx = z, ky = z / c, P = ([lo, la]) => [(lo - v.lon) * kx + W / 2, (v.lat - la) * ky + H * (tall ? .46 : .5)], half = v.span * (tall ? .6 : .95), hl = H / ky * .6;
  g.fillStyle = "#8fb4bd"; g.fillRect(0, 0, W, H); for (let r = 0; r < 14; r++) for (let i = 0; i < 9; i++) { const x = i * 240 * S + (r % 2 ? 120 * S : 0) + 10 * S * Math.sin(t + r), y = r * (tall ? 150 : 90) * S; ink([[x, y], [x + 18 * S, y - 7 * S], [x + 36 * S, y]], 4 * S, "#a9c8cf"); }
  const land = new Path2D(); for (const r of LAND) { let a = 1e9, o = -1e9, e = 1e9, f = -1e9; for (let i = 0; i < r.length; i += 2) { a = Math.min(a, r[i]); o = Math.max(o, r[i]); e = Math.min(e, r[i + 1]); f = Math.max(f, r[i + 1]); } if (o < (v.lon - half) * 100 || a > (v.lon + half) * 100 || f < (v.lat - hl * 1.3) * 100 || e > (v.lat + hl * 1.3) * 100) continue; for (let i = 0; i < r.length; i += 2) { const [x, y] = P([r[i] / 100, r[i + 1] / 100]); land[i ? "lineTo" : "moveTo"](x, y); } land.closePath(); }
  g.save(); g.translate(7 * S, 9 * S); shape(land, "rgba(30,60,70,.35)", 0); g.restore(); shape(land, "#ead9ae", 9 * S, "#3b2f20");
  for (const a of q.areas || []) { const k = K.tw(t, a.at, a.for || .7); if (k <= 0) continue; g.save(); g.clip(land); g.globalAlpha = .62 * k * (1 - clamp((t - (a.until ?? 1e9)) / .6)); shape(poly(a.pts.map(P)), K.tone(a.tone, "wrong"), 0); g.restore(); shape(land, null, 6 * S, "#3b2f20"); }
  for (const l of q.lines || []) { if (t < l.at) continue; const p = l.pts.map(P), L = p.slice(1).map((a, i) => Math.hypot(a[0] - p[i][0], a[1] - p[i][1])), all = L.reduce((a, x) => a + x, 0); let left = all * io((t - l.at) / (l.for || 1.4)); const got = [p[0]]; L.forEach((x, i) => { if (left <= 0) return; const k = Math.min(1, left / x); got.push([mix(p[i][0], p[i + 1][0], k), mix(p[i][1], p[i + 1][1], k)]); left -= x; }); g.globalAlpha = 1 - clamp((t - (l.until ?? 1e9)) / .5); const col = K.tone(l.tone, "wrong");
    if (l.kind === "wall") { ink(got, 24 * S, INK, false); ink(got, 13 * S, l.turf ? "#8fb062" : "#d9d5c8", false); g.setLineDash([3 * S, 19 * S]); g.lineCap = "butt"; g.strokeStyle = INK; g.lineWidth = 24 * S; g.stroke(poly(got, false)); g.setLineDash([]); } else { ink(got, 15 * S, INK, false); ink(got, 8 * S, col, false); if (l.arrow !== false && got.length > 1) { const [a, z2] = got.slice(-2), an = Math.atan2(z2[1] - a[1], z2[0] - a[0]); at(z2[0], z2[1], an * 180 / PI, () => shape(poly([[26 * S, 0], [-20 * S, -24 * S], [-20 * S, 24 * S]]), col, 7 * S)); } } g.globalAlpha = 1; }
  if (q.walker) { const w = q.walker, p = w.pts.map(P), k = clamp((t - w.at) / (w.for || 2)), n = p.length - 1, i = Math.min(n - 1, Math.floor(k * n)), a = p[i], e = p[i + 1] || a, u = k * n - i, x = mix(a[0], e[0], u), y = mix(a[1], e[1], u), dir = e[0] >= a[0] ? 1 : -1, s = state({ acts: [], face: w.face || "calm" }, t); if (k > 0 && k < 1) { s.go = "walk"; s.ph = t * 9; } s.dir = dir; const P0 = looks({ id: "w", who: "hero", wear: w.wear }); if (t >= (w.show ?? 0)) person({ acts: [] }, t, sh, q.talk !== false && !w.silent, P0, s, x, y, (w.size || .3) * S); }
  for (const s of q.spots || []) { const [x, y] = P([s.lon, s.lat]), k = pop(t - s.at) * (1 - clamp((t - (s.until ?? 1e9)) / .3)); if (k <= 0) continue; at(x, y, 0, () => { shape(oval(0, 0, 13), K.tone(s.tone, "wrong"), 6); }, k * S); if (s.text) mark(x, y, s.dx ?? 90, s.dy ?? -50, s.text, K.tone(s.tone, "ink"), t, s.at, s.until); }
}

// --- our opening: he stands proud, the word LEAST is missing, then the goose comes ---
export const HONK = 2.0;
export function opening(t, d, q, b, sh) {
  const words_ = q.name.split(" "), i = words_.findIndex(w => /^least$/i.test(w)), gag = i >= 0, S0 = b.s ||= { place: "wall", sky: "day", talk: false, cast: [{ id: "me", who: "hero", x: .3, hold: "spear", face: "proud", arm: "heart" }, { id: "goose", who: "goose", x: 1.15, look: "left" }], acts: [{ who: "goose", at: .9, do: "walk", to: .56, for: .95 }, { who: "me", at: 1.7, face: "scared", arm: "rest" }, { who: "goose", at: HONK, do: "honk" }, { who: "me", at: HONK, do: "jump", face: "scream", arm: "up" }, { who: "me", at: HONK + .95, do: "flee" }, { who: "goose", at: HONK + 1.74, do: "chase" }] };
  stage(t, d, S0, b, sh); let size = tall ? 96 : 132; while (K.wide(q.name, size, 700) > W * .9) size -= 4; const y = H * (tall ? .2 : .17), full = K.wide(q.name, size, 700), at_ = HONK + .25, gapK = gag ? clamp(pop(t - at_), 0, 1.1) : 1, sp = K.wide(" ", size, 700), lw = gag ? K.wide(words_[i], size, 700) + sp : 0; let x = W / 2 - (full - lw * (1 - gapK)) / 2;
  words_.forEach((w, n) => { const me = gag && n === i, a = me ? at_ : .3 + n * .12, k = pop(t - a), wd = K.wide(w, size, 700); if (k > 0) { g.save(); g.translate(x + (me ? wd * .5 : 0), y); g.scale(me ? Math.min(k, 1.05) : 1, me ? Math.min(k, 1.05) : 1); K.loud(w, size, me ? "#ff7850" : "#fff8ea", me ? "center" : "left", me ? 1 : clamp((t - a) / .12)); g.restore(); } x += me ? lw * gapK : wd + sp; });
  if (q.line) { g.save(); g.translate(W / 2, y + size * S * .95); K.loud(q.line, tall ? 36 : 42, "#ffe3a0", "center", clamp((t - HONK - 1.2) / .3)); g.restore(); }
}
export function ending(t, d, q, b, sh) {                                         // he looks out from the side; the right half is free for the next film
  const S0 = b.s ||= { place: "wall", sky: "dusk", talk: false, cast: [{ id: "me", who: "hero", x: .2, hold: "spear", face: "calm", arm: "wave" }, { id: "goose", who: "goose", x: -.2, look: "right", size: .9 }], acts: [{ who: "me", at: 2.4, face: "proud", arm: "heart" }, { who: "goose", at: 5.2, do: "walk", to: .02, for: 1.6 }, { who: "me", at: 7, face: "scared", look: "left", arm: "rest" }, { who: "goose", at: 8, do: "honk", small: true }, { who: "me", at: 8, do: "jump", face: "scream", arm: "up" }, { who: "me", at: 9.2, face: "scared", arm: "rest", do: "shake", for: 4 }] };
  stage(t, d, S0, b, sh); g.save(); g.translate(60 * S, H * .1); K.loud(q.name, 46, "#fff8ea", "left"); g.restore();
  if (q.next) { K.text("Next film", W * .56, H * .13, { size: 30, w: 500, color: "#ffe3a0", o: K.tw(t, 2), back: true }); K.text(q.next, W * .56, H * .22, { size: 46, w: 700, o: K.tw(t, 2.15), max: W * .4, back: true }); }
}

function burst(x, y) { g.fillStyle = "#f6c23e"; g.fillRect(0, 0, W, H); g.fillStyle = "#f9d061"; for (let i = 0; i < 12; i++) { g.beginPath(); g.moveTo(x, y); g.arc(x, y, W * 1.3, i * PI / 6, i * PI / 6 + PI / 12); g.fill(); } }
function bust(x, y, k, face, wear, t) { const p = looks({ id: "me", who: "hero", wear }), f = FACES[face] || FACES.scream; at(x, y, 0, () => figure(p, { t, bust: 1, far: [58, 74, "relax", 0, 0], near: [122, 106, "relax", 0], f, o: f.open || 0, wide: 1, bl: 0 }), k); }
export function thumb(sh) {                                                      // the picture before the click: his face and few words
  begin(); const me = (sh.show.cast || []).find(c => c.who === "hero") || {}; burst(W * .74, H * .6); bust(W * .49, -H * .03, S * 1.72, sh.thumbFace || "scream", me.wear, 1);
  let z = 210; const w = sh.thumb.split(" "); while (z > 80 && (w.some(x => K.wide(x, z, 700) > W * .5) || z * 1.12 * S * lines(sh.thumb, z, W * .52) > H * .86)) z -= 8; g.save(); g.translate(W * .04, H * .5); K.loud(sh.thumb, z, "#fff8ea", "left", 1, W * .52); g.restore();
}
const lines = (s, z, max) => { let n = 1, r = ""; for (const w of s.split(" ")) { const q = (r + " " + w).trim(); if (r && K.wide(q, z, 700) > max) { n++; r = w; } else r = q; } return n; };
export function card(t, d, q, b, sh) {                                           // the profile picture and the banner of the channel
  begin(); if (q.what === "profile") { burst(W * .5, H * .62); bust(-W * .035, 0, W / 800 * 1.36, "scream", "roman", 1); return; }
  stage(t, d, b.s ||= { place: "wall", sky: "day", talk: false, cast: [{ id: "me", who: "hero", x: .125, hold: "spear", face: "proud", arm: "heart" }, { id: "goose", who: "goose", x: .885, y: .2, look: "left" }], acts: [], props: [{ id: "c", what: "crate", x: .885, size: 1.75 }] }, b, sh);
  let size = 150; while (K.wide(q.name, size, 700) > W * .56) size -= 4; const words_ = q.name.split(" "), sp = K.wide(" ", size, 700); let x = W / 2 - K.wide(q.name, size, 700) / 2; for (const w of words_) { g.save(); g.translate(x, H * .47); K.loud(w, size, /^least$/i.test(w) ? "#ff7850" : "#fff8ea", "left"); g.restore(); x += K.wide(w, size, 700) + sp; }
  g.save(); g.translate(W / 2, H * .47 + size * S * .98); K.loud(q.line, 50, "#ffe3a0"); g.restore();
}
