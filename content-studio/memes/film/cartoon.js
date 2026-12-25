// The cartoon stage: the least brave man, his goose, other people, places, things and a real map. film/CARTOON.md says how a picture is written.
// As in kit.js, every picture is a pure function of time. People are drawn in a box of 1022, their feet stand on y 962.
import * as WORLD from "./world.js";
let K, g, W, H, S, tall, PARTS, LAND;
const PI = Math.PI, INK = "#0a0a0a", C = { skin: "#ebbda3", nose: "#d47a70", hair: "#c88f3a", iron: "#8a92a0", white: "#fcfcfc", red: "#be3c38", leather: "#7c4c38", gold: "#d6a43e", orange: "#f08a2c", feather: "#7e7c7a", wood: "#7d5542", teal: "#449691", tongue: "#d67070", collar: "#963a3a", ink: INK };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, io = x => (x = clamp(x), x * x * (3 - 2 * x)), out = x => 1 - (1 - clamp(x)) ** 3;
const pop = u => u <= 0 ? 0 : 1 - Math.exp(-u * 11) * Math.cos(u * 24);         // comes quickly, goes a little too far, settles
const paths = {};
export async function load(kit) { K = kit; if (!PARTS) { PARTS = await (await fetch("cartoon/parts.json")).json(); for (const n in PARTS) paths[n] = PARTS[n].map(([c, d]) => [c, new Path2D(d)]); } }
export async function loadMap(kit) { await load(kit); LAND ||= (await (await fetch("cartoon/land.json")).json()).map(coast); }
export function coast(r) {                                                       // a line that goes over the 180th meridian goes on there, and does not jump back around the whole world. Around the South Pole it is closed at the pole
  const p = []; let add = 0; for (let i = 0; i < r.length; i += 2) { const d = i ? r[i] + add - p.at(-1)[0] : 0; if (Math.abs(d) > 18000) add -= 36000 * Math.sign(d); p.push([r[i] + add, r[i + 1]]); }
  if (Math.abs(p.at(-1)[0] - p[0][0]) > 18000) { const pole = 9000 * Math.sign(p[0][1]), end = p[0][0] + 36000 * Math.sign(p.at(-1)[0] - p[0][0]); p.push([end, p[0][1]], [end, pole], [p[0][0], pole]); }
  const x = p.map(a => a[0]), y = p.map(a => a[1]), min = a => a.reduce((m, v) => Math.min(m, v)), max = a => a.reduce((m, v) => Math.max(m, v)); return { p, a: min(x), o: max(x), e: min(y), f: max(y) };
}
function begin() { ({ g, W, H, S, tall } = K.now()); }
const part = (n, swap = {}) => { for (const [c, p] of paths[n]) { g.fillStyle = swap[c] || C[c] || c; g.fill(p, "evenodd"); } };
const at = (x, y, deg, f, sx = 1, sy = sx) => { g.save(); g.translate(x, y); g.rotate(deg * PI / 180); g.scale(sx, sy); f(); g.restore(); };
function curve(p, close) {                                                       // a smooth line through points
  const q = new Path2D(), n = p.length, P = i => close ? p[(i + n) % n] : p[clamp(i, 0, n - 1)]; q.moveTo(...p[0]);
  for (let i = 0; i < (close ? n : n - 1); i++) { const a = P(i - 1), b = P(i), c = P(i + 1), d = P(i + 2); q.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]); }
  if (close) q.closePath(); return q;
}
const poly = (p, close = true) => { const q = new Path2D(); p.forEach((a, i) => q[i ? "lineTo" : "moveTo"](...a)); if (close) q.closePath(); return q; };
let pen = 1;                                                                     // a thing drawn very large keeps a normal line around it
function shape(q, fill, w = 11, ink = INK) { if (fill) w *= pen; g.lineJoin = g.lineCap = "round"; if (fill) { g.fillStyle = fill; g.fill(q); } if (w) { g.strokeStyle = ink; g.lineWidth = w; g.stroke(q); } }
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
Object.assign(WEAR, {                                                            // about 1900 to 1945
  digger: { top: "#9a8a58", skirt: "#8c7c4e", belt: C.leather, hat: "slouch", hatc: "#a08b58", trousers: "#857648" }, farmer: { top: "#6f8fa6", skirt: "#6f8fa6", belt: "", hat: "felt", hatc: "#b08a56", trousers: "#6a5a48" },
});
export const FACES = {                                                           // lid: how closed, brow 0 sure to 1 worried, up: how high, smile -1 to 1, open: mouth when silent, look: pupils
  calm: { lid: .18, brow: .35, smile: .3, look: [.5, .2] }, proud: { lid: .44, brow: 0, smile: 1, look: [.5, 0] }, happy: { lid: .1, brow: .45, up: 1, smile: 1, open: .35, look: [.5, 0] }, scared: { lid: 0, brow: 1, smile: -.7, look: [1.1, .6], small: 3, sweat: 1 }, scream: { scream: 1, brow: 1.1, up: 1.2, look: [.7, .1], small: 5, sweat: 1 },
  shocked: { lid: 0, brow: .9, up: 1, smile: -.2, open: .5, round: 1, look: [.7, 0], small: 4 }, sad: { lid: .4, brow: 1, smile: -1, look: [.3, .8] }, angry: { lid: .3, brow: -.6, smile: -.8, look: [.8, 0] }, sneaky: { lid: .5, brow: -.2, smile: .9, look: [1.2, 0] }, tired: { lid: .66, brow: .7, smile: -.5, look: [.3, .7] }, thinking: { lid: .25, brow: .2, up: .5, smile: -.1, look: [.7, -1] },
};
const ARMS = {                                                                   // two angles, upper arm and forearm (0 to the front, 90 down): an arm can turn but never gets longer. Then the hand, its turn, in front of the body or not
  rest: [64, 92, "relax", 0, 0], heart: [66, 206, "flat", 0, 1], out: [42, -4, "open", -8, 0], up: [6, -72, "open", 0, 0], hip: [24, 138, "fist", 14, 1], think: [28, 228, "chin", 0, 1], shrug: [54, -32, "open", 14, 0], point: [14, -4, "point", 0, 0], carry: [58, 4, "flat", 0, 0], cover: [-14, 212, "flat", 0, 1], salute: [-30, 244, "flat", 0, 1], wave: [-6, -78, "open", 0, 0],
};
Object.assign(ARMS, { aim: [10, -15, "fist", 0, 0] });                            // both hands on a rifle
const AIM = [50, -25, "fist", 0];
const LIE = { rest: [-70, -44, "open", -38, -86, "open"], up: [-104, -128, "open", -40, -90, "open"], heart: [-30, -100, "flat", -20, -120, "flat"], carry: [-84, -112, "flat", -34, -80, "open"], wave: [-100, -140, "open", -38, -86, "open"] };      // on his belly: forward is what was up before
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
  if (kind === "slouch" || kind === "felt") at(305, 224, -32, () => {             // a wide hat; the soldier wears one side up
    if (kind === "slouch") { shape(curve([[-60, -40], [-34, -176], [44, -214], [130, -196], [186, -120], [176, 0]], true), c); ink([[4, -176], [60, -192], [126, -172]], 6, "#6b5a34"); shape(oval(120, -152, 19), C.gold, 7); }
    shape(curve([[-144, 8], [-134, -84], [-78, -146], [0, -128], [76, -150], [138, -86], [150, 8]], true), c); shape(poly([[-144, -22], [148, -22], [152, 10], [-146, 10]]), kind === "felt" ? "#5d4638" : "#6b5a34", 8); shape(oval(4, 14, 222, 31), c);
  });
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
  if (!o.bust) legsOf(p, o.go || "stand", o.ph || 0, o.knock); let hf, hn; const carry = h => o.carry && (o.carry === "suitcase" ? at(h[0] + 4, h[1] + 178, 2 * Math.sin(o.t * 2), () => thing(o.carry, o.t, 1, 1.1)) : at(h[0] + 14, h[1] - 14, 0, () => thing(o.carry, o.t, 1, 1.1)));      // a suitcase hangs on its handle
  const grip = h => o.grip && at(h[0], h[1], o.grip[1], () => { g.translate(0, o.grip[0] === "sword" ? 30 : 40); thing(o.grip[0], o.t, 1, o.grip[0] === "sword" ? 1.75 : 1.35); });
  if (!o.far[4]) { if (o.grip) { const h = arm("far", o.far, w); grip(h); } hf = arm("far", o.far, w); carry(hf); } if (o.nearBack) arm("near", o.near, w); torsoOf(p); neckOf(p); if (!o.far[4]) 0;
  at(348, 474, o.nod || 0, () => { g.translate(-335, -478); headOf(p, o.f, o.t, o.o, o.wide, o.bl); });
  if (o.hold) held(o.hold, o.t); if (!o.nearBack) { hn = arm("near", o.near, w); joinOf("near", w); } if (o.far[4]) { hf = arm("far", o.far, w); carry(hf); }
}

// --- the state of one person at a time: read from the acts ---
const FAST = { walk: .34, run: .95, sneak: .22, flee: 1, chase: .92 }, SPOT = .5;           // before he is gone his legs run on the spot
const JUMP = [[.083, 1.05, .92, 0], [.167, .96, 1.06, 27], [.25, .97, 1.04, 62], [.333, .98, 1.02, 53], [.375, 1, 1, 27], [.458, 1.06, .91, 0], [.542, 1.02, .97, 0]];   // until, how wide, how tall, how high: he ducks, his face changes in the air, he lands flat
const DIVE = .5, LIES = 118;                                                     // how long he flies, and how high his middle line lies over the ground on his belly
const strides = u => 2 * PI * (4.2 * u + 2.2 * u * u);                                                                                                                    // an emu on the spot: its long legs have smooth steps, not held drawings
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
      if (u < wait + len) { s.go = a.do === "walk" ? "walk" : a.do === "sneak" ? "sneak" : "run"; s.ph = s.go === "run" && c.who !== "emu" ? (1 + Math.floor(nth(u) * (gone ? 1 : clamp(px / 330 / len / 3, .6, 1)))) * PI / 2 : strides(flee ? Math.min(u, wait) : 0) + Math.max(0, e * px + (u < wait ? 0 : back)) / ({ walk: 170, sneak: 150 }[s.go] || 330) * 2 * PI; if (s.go === "run") s.lean = .1; if (flee) { s.lean = u < wait ? -.1 : .22; s.face = a.face || "scream"; s.faceAt = s.armAt = -9; s.arm = "up"; s.awake = true; } }
      s.x += dist * e; if (gone && k >= 1) s.o = 0; if (u < wait + len) break; continue;
    }
    if (a.do === "jump") { const j = JUMP.find(j => u < j[0] - 1e-3); s.awake = u < 1.2; if (j) [, s.fat, s.long, s.y] = j; else if (u < 1.8 && /scared|scream/.test(s.face)) s.shake = 1; }
    if (a.do === "dive") {                                                       // he throws himself forward and lands on his belly, his face up. "to" is the place of his chest; before the act begins he already flies when "at" is less than 0
      const k = clamp(u / DIVE), x1 = (a.to ?? s.x + s.dir * .3) - s.dir * 560 * U() * (c.size || 1) / W; s.go = k < 1 ? "run" : "stand"; s.ph = PI * 1.5; s.x = mix(s.x, x1, k); s.turn = mix(18, 84, Math.min(1, k * 1.15) ** 1.4); s.y = 250 / Math.max(1, c.size || 1) * Math.sin(PI * Math.min(1, k * .86 + .14)) * (1 - k * .35) + LIES * io(k); s.flat = 1; s.awake = u < 1;
      if (u >= DIVE) { const v = u - DIVE, b = Math.exp(-v * 7) * Math.abs(Math.sin(v * 15)); s.y = LIES + 46 * b + 7 * Math.abs(Math.sin(v * 4.2)); s.turn = 84 - 5 * b; } if (k < 1) break; continue;
    }
    if (a.do === "ride") s.x = mix(s.x, a.to ?? s.x, io(clamp(u / (a.for ?? 1.4))));             // on something that moves, at its speed, without steps
    if (a.do === "hop") { const n = a.for || 1; if (u < n) s.y = 46 * Math.abs(Math.sin(u * 9)); }
    if (a.do === "shake") { if (u < (a.for || 1.5)) s.shake = 1; }
    if (a.do === "faint") { const k = clamp((u - .1) / .42); s.turn = -88 * k * k + (k >= 1 ? 5 * Math.exp(-(u - .52) * 8) * Math.abs(Math.sin((u - .52) * 20)) : 0); }
    if (a.do === "stand") s.turn = -88 * (1 - io(u / .5)) * (s.turn ? 1 : 0);
    if (a.do === "leave") s.o = 1 - clamp(u / .3); if (a.do === "enter") s.o = clamp(u / .15);
  }
  return s;
}
function inside(s, X, k, t) {                                                    // who carries something near the edge steps back, so that all of it is seen
  if (!s.carry || !SIZE[s.carry] || s.go !== "stand" || s.x < .03 || s.x > .97) return X; const need = (280 + SIZE[s.carry][0] * 1.1) * k + 24 * S;
  return mix(X, s.dir > 0 ? Math.min(X, W - need) : Math.max(X, need), io(clamp((t - s.armAt) / .35)));
}
const TIP = { goose: [170, 460], sheep: [150, 270], emu: [175, 985] }, tip = (who, X, y0, u, s, sy = 1) => { const [a, up] = TIP[who] || [0, 890 * sy]; return { x: X + a * u * s.dir, y: y0 - (up + s.y) * u, u, dir: s.dir }; };      // the top of the head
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
  const aims = s.arm === "aim" && s.hold === "rifle"; if (aims) s = { ...s, hold: "aimed" };
  const f = FACES[s.face] || FACES.calm, [o, wide] = talk ? words(sh, t) : [0, .9], bl = s.awake ? 0 : (t + p.seed) % 3.1 < .11 || t - s.faceAt < .07 && t > .1 ? .85 : 0, br = Math.sin(t * 3.1 + p.seed), run = s.go === "run", side = nth(t) % 2 ? 1 : -1;
  const k = clamp((t - s.armAt) / .26), e = k < 1 ? clamp(pop(k * .34) / pop(.34), 0, 1.08) : 1, nearOf = a => s.hold ? NEAR.hold : a === "up" ? NEAR.up : a === "shrug" ? NEAR.shrug : c.behind ? NEAR.back : NEAR.rest;
  const turn = (a, b) => { const n = e < .5 ? a : b; return [mix(a[0], b[0], e), mix(a[1], b[1], e), n[2], mix(a[3], b[3], e), n[4]]; }, beat = talk ? 7 * o : 1.6 * br, A = ARMS[s.arm] ? s.arm : "rest", B = ARMS[s.armWas] ? s.armWas : "rest";
  let far = turn(ARMS[B], ARMS[A]), near = turn(nearOf(B), nearOf(A)); far[0] -= beat * .5; far[1] -= beat * (Math.cos(far[1] * D2) >= 0 ? 1 : -1); if (!s.hold) near[1] += beat * .5;
  if (s.arm === "wave") far[1] = -82 + 24 * Math.sin(t * 12);
  if (aims) near = AIM; const raised = /sword|pistol/.test(s.hold) && /up|point/.test(s.arm); if (raised) { far = s.arm === "up" ? [-58, -86 + 5 * Math.sin(t * 7 + p.seed), "fist", 0, 0] : [10, -6, "fist", 0, 0]; near = NEAR.hip; s = { ...s, hold: "", grip: [s.hold, s.arm === "up" ? 12 + 7 * Math.sin(t * 7 + p.seed) : s.hold === "sword" ? 84 : 0] }; }      // the weapon is in the raised hand, or points at what stands in front
  if (s.go !== "stand" && s.arm !== "up") { const q = Math.sin(s.ph), r = run ? 1 : .55; if (A === "rest") far = [82 + 44 * q * r, 82 + 44 * q * r - (run ? 78 : 24), run ? "fist" : "relax", 0, 0]; if (!s.hold) near = [88 - 44 * q * r, 88 - 44 * q * r - (run ? 78 : 24), run ? "fist" : "relax", 0]; }
  if (s.face === "scream" && s.arm === "up") { const q = run ? side : Math.sin(t * 34); far[0] += 7 * q; far[1] += 13 * q; if (!s.hold) { near[0] += 7 * q; near[1] += 13 * q; } }
  if (s.flat) { const q = LIE[s.arm] || LIE.rest, w = 5 * Math.sin(t * 9), v = .75 * (84 - s.turn); far = [q[0] + v + (s.arm === "wave" ? 3 * w : 0), q[1] + v + w, q[2], 0, 1]; near = [q[3] + v, q[4] + v - w, q[5], 0]; }
  const hunch = s.go === "sneak" ? .16 : 0;
  g.save(); g.globalAlpha *= s.o; g.translate(X, y0 - s.y * u); g.rotate(s.turn * PI / 180 * s.dir); g.transform(1, 0, -(s.lean + hunch) * s.dir, 1, 0, 0); g.scale(u * s.dir * s.fat, u * (s.long + .008 * br)); g.scale(p.sx, p.sy); g.translate(-369, -962);
  g.translate(0, bobOf(s.go, s.ph));
  const nod = (s.face === "proud" ? -6 : s.face === "sad" || s.face === "tired" ? 7 : 0) + (talk ? 2.4 * o * Math.sin(t * 13) : 0) + 1.2 * br + (s.face === "thinking" ? -5 : 0) - (s.flat ? .9 * s.turn : 0);
  figure(p, { t, go: s.go, ph: s.ph, knock: s.shake * 13 * side, far, near, nearBack: c.behind && !s.hold, hold: s.hold, grip: s.grip, carry: s.carry, f, o: Math.max(o, f.open || 0), wide: f.round ? .3 : wide, bl, nod });
  if (f.sweat) for (let i = 0; i < 4; i++) { const v = ((t * 1.3 + i * .27) % 1), x = 200 + i * 80 + (i - 1.5) * 60 * v; shape(curve([[x, 80 - 90 * v + 170 * v * v - 16], [x + 9, 86 - 90 * v + 170 * v * v], [x, 96 - 90 * v + 170 * v * v], [x - 9, 86 - 90 * v + 170 * v * v]], true), "#9fd4ee", 4); }
  g.restore(); return s.flat ? tip(c.who, X + 480 * u * s.dir, y0, u, { ...s, y: 0 }, .62) : tip(c.who, X, y0, u, s, p.sy);
}
function held(h, t) {                                                            // in the near hand, which is at about 144, 548
  if (h === "spear") { ink([[150, 966], [140, 60]], 30, INK, false); ink([[150, 966], [140, 60]], 11, C.wood, false); shape(new Path2D("M139 -70 C176 -10 172 30 156 62 L124 62 C106 30 104 -10 139 -70 Z"), "#aab2be"); ink([[139, -30], [140, 50]], 6, "#5a616e", false); shape(box(120, 58, 40, 24, 6), C.iron, 9); return; }
  if (h === "torch") { ink([[148, 640], [138, 420]], 28); ink([[148, 640], [138, 420]], 11, C.wood); at(137, 392, 0, () => flame(t, 1)); return; }
  if (h === "flag") { ink([[150, 962], [138, 40]], 26); ink([[150, 962], [138, 40]], 9, C.wood); const q = i => 12 * Math.sin(t * 5 + i); shape(curve([[136, 60], [50, 50 + q(0)], [-40, 70 + q(1)], [-130, 56 + q(2)], [-122, 190 + q(2)], [-30, 200 + q(1)], [54, 186 + q(0)], [138, 196]], true), "#be3c38"); return; }
  if (h === "fork") { ink([[150, 966], [140, 220]], 28, INK, false); ink([[150, 966], [140, 220]], 10, C.wood, false); for (const q of [[[90, 90], [92, 200], [138, 236]], [[190, 90], [186, 200], [140, 236]], [[139, 70], [139, 236]]]) ink(q, 22); for (const q of [[[90, 90], [92, 200], [138, 236]], [[190, 90], [186, 200], [140, 236]], [[139, 70], [139, 236]]]) ink(q, 7, "#aab2be"); return; }
  if (h === "sword") { at(144, 572, 8, () => thing(h, t, 1, 1.5)); return; } if (h === "pistol") { at(206, 572, -6, () => thing(h, t, 1, 1.35)); return; }
  if (h === "rifle") { at(146, 600, -91, () => rifle()); return; } if (h === "aimed") { at(486, 512, -4, () => rifle()); return; }
  at(142, 520, 0, () => thing(h, t, 1, 1.2));
}
function rifle() { ink([[60, -8], [350, -8]], 27, INK, false); ink([[60, -8], [350, -8]], 9, "#7b8390", false); shape(curve([[-176, 14], [-170, 62], [-120, 48], [-46, 22], [190, 14], [196, -8], [-30, -12], [-60, -14]], true), "#8a5a34", 10); ink([[-28, 24], [-14, 42], [8, 22]], 8); shape(box(330, -32, 12, 16, 3), "#7b8390", 6); }
const WING = () => curve([[716, 776], [722, 700], [748, 622], [792, 556], [806, 600], [846, 570], [848, 622], [890, 604], [880, 660], [912, 662], [886, 716], [862, 776], [800, 806]], true);
function goose(c, t, s, X, y0, u) {
  const honk = c.acts.filter(a => a.do === "honk" && t >= a.at).pop(), k = honk ? Math.max(0, 1 - Math.abs(t - honk.at - .16) / .2) : 0, run = s.go === "run", up = run && drawing(s.ph) % 2 === 0, going = s.go !== "stand" && !run, st = going ? Math.sin(s.ph) : 0, peck = c.acts.filter(a => a.do === "peck" && t >= a.at).pop(), q = peck ? Math.max(0, Math.sin(clamp((t - peck.at) / .5) * PI)) : 0;
  g.save(); g.globalAlpha *= s.o; g.translate(X, y0 - (s.y + (up ? 80 : run ? 8 : 0)) * u - (going ? 9 * Math.abs(st) * u : 0)); g.rotate((s.turn + (run ? up ? -7 : 5 : 0)) * PI / 180 * s.dir); g.scale(-u * s.dir * (1 + .05 * k), u * (1 - .06 * k + .012 * Math.sin(t * 5))); at(0, 0, 5 * st, () => { g.translate(-800, -962);
    if (run && !up) at(34, -10, 0, () => shape(WING(), "#ded9cf", 13)); at(786, 890, run ? up ? -38 : 24 : 0, () => { g.translate(6 * st - 786, -890); part("gfeet"); }); const lean = -26 * k - 58 * q + (run ? -30 : 3 * Math.sin(t * 1.7)) + (going ? 6 * Math.sin(s.ph * 2) : 0);
    at(712, 712, lean, () => { g.translate(-712, -712); g.save(); g.lineCap = "round"; g.strokeStyle = INK; g.lineWidth = 64; g.beginPath(); g.moveTo(708, 690); g.lineTo(712, 726); g.stroke(); g.strokeStyle = C.white; g.lineWidth = 44; g.stroke(); g.restore(); at(628, 560, -28 * k, () => { g.translate(-628, -560); part("gbeak"); }); part("gneck"); });
    part("gbody"); if (run && !up) { shape(oval(798, 790, 84, 46), C.white, 0); shape(WING(), C.white, 13); ink([[770, 700], [800, 640]], 8, INK, false); ink([[806, 716], [836, 664]], 8, INK, false); } }); g.restore();
  return tip(c.who, X, y0, u, s);
}
function sheep(c, t, s, X, y0, u) {
  const st = s.go !== "stand" ? Math.sin(s.ph) : 0; g.save(); g.globalAlpha *= s.o; g.translate(X, y0 - s.y * u - 6 * Math.abs(st) * u); g.scale(u * s.dir, u);
  for (const x of [-90, -50, 50, 90]) ink([[x, -90], [x + 16 * st * (x % 20 ? 1 : -1), -8]], 26); for (let i = 0; i < 11; i++) { const a = i / 11 * 2 * PI; shape(oval(Math.cos(a) * 125, -165 + Math.sin(a) * 66, 46), "#f2ecdf"); } shape(oval(0, -165, 135, 78), "#f2ecdf", 0);
  at(158, -210, 4 * Math.sin(t * 2), () => { shape(oval(0, 0, 46, 56, -.3), "#3a3430"); shape(oval(-42, -20, 24, 12, .5), "#3a3430"); shape(oval(12, -14, 11), C.white, 0); shape(oval(15, -13, 5), INK, 0); }); g.restore(); return tip(c.who, X, y0, u, s);
}

function emu(c, t, s, X, y0, u, seed = 0) {                                      // as tall as a man: shaggy feathers on long legs, a bare blue neck, a look of deep thought. peck: it eats
  const f = FACES[s.face] || FACES.calm, run = s.go === "run", going = s.go !== "stand", z = t + seed, eat = c.acts.filter(a => a.do === "peck" && t >= a.at).pop(), e = eat ? t - eat.at : 99, d = eat?.for || .9, k = e < d ? io(e / .22) * io((d - e) / .22) : 0;
  const a0 = s.ph * .55, bob = going ? (run ? 18 : 8) * Math.abs(Math.sin(a0)) : 0, tilt = 24 * k + (run ? 8 : 0), skin = "#8fa6ba", coat = ["#7b6350", "#866c56", "#705a49"][Math.floor(seed * 7) % 3];
  g.save(); g.globalAlpha *= s.o; g.translate(X + 7 * s.shake * Math.sin(t * 62) * u, y0 - s.y * u); g.rotate(s.turn * D2 * s.dir); g.scale(u * s.dir * s.fat, u * s.long);
  for (const far of [1, 0]) {                                                    // the heel bends to the back, as birds do it
    const a = a0 + (far ? PI : 0), up = going ? Math.max(0, Math.sin(a)) : 0, h = [far ? 44 : -34, -412 - bob], F = [h[0] + (going ? (run ? -150 : -78) * Math.cos(a) : 6), -26 - (run ? 130 : 56) * up], L = clamp(Math.hypot(F[0] - h[0], F[1] - h[1]), 60, 424), w = Math.atan2(F[1] - h[1], F[0] - h[0]) + Math.acos(clamp((40000 + L * L - 51076) / (400 * L), -1, 1)), j = [h[0] + 200 * Math.cos(w), h[1] + 200 * Math.sin(w)], leg = far ? "#756c60" : "#938a7b", q = bent(h, j, F, 26);
    at(F[0], F[1], 46 * up, () => { for (const p of [[[-34, 12], [0, 2]], [[0, 0], [44, 2], [74, 14]], [[0, 0], [28, 10], [46, 20]]]) { ink(p, 34); ink(p, 13, leg); } }); line2(q, 44, INK); line2(q, 23, leg);
  }
  at(0, -430 - bob, tilt + (going ? 2.5 * Math.sin(a0 * 2) : 0), () => { g.translate(0, 430);
    const r = K.noise(3 + Math.floor(seed * 40)), q = new Path2D(); q.moveTo(170, -556); q.bezierCurveTo(156, -650, 60, -704, -60, -698); q.bezierCurveTo(-190, -690, -276, -610, -304, -478);
    for (let i = 0; i <= 10; i++) { const x = mix(-312, 132, i / 10), v = 5 * Math.sin(z * 3 + i) + (going ? 9 * Math.sin(a0 * 2 + i * .6) : 0); q.lineTo(x + 6 + v * .5, -372 - 26 * r() + v); q.lineTo(x + 32, -432 - 12 * r()); } q.quadraticCurveTo(202, -492, 170, -556); q.closePath(); shape(q, coat);
    g.save(); g.clip(q); for (let i = 0; i < 26; i++) { const x = -270 + 420 * r(), y = -670 + 220 * r(); ink([[x, y], [x - 10, y + 26], [x - 32, y + 50]], 8, i % 3 ? "#5b4738" : "#a58a70"); } g.restore(); shape(q, null);
    const B = [126, -604], an = mix(run ? -62 : -80, 62 - tilt, k) + 3 * Math.sin(z * 1.4) + (going ? 5 * Math.sin(a0 * 2 + 1) : 0) + (k > .9 ? 5 * Math.sin(e * 15) : 0), v = go([0, 0], an, 1), n = [-v[1], v[0]], P = (l, o) => [B[0] + v[0] * l + n[0] * o, B[1] + v[1] * l + n[1] * o], T = P(300, 0);
    limb([P(14, 0), P(100, 14), P(206, -10), T], skin, 68); for (const l of [150, 186, 222, 258]) ink([P(l, -14), P(l - 14, 4)], 6, "#3c4650");
    at(B[0], B[1], an + 90, () => { const p = [[-66, -30], [-54, -104], [-36, -72], [-22, -126], [-4, -80], [14, -130], [26, -76], [46, -108], [56, -30], [47, 40]]; g.fillStyle = coat; g.fill(poly([[-96, 70], [-80, 20], ...p, [30, 80]])); shape(poly(p, false), null); });
    at(T[0], T[1], mix(run ? 4 : 0, 60 - tilt, k), () => {
      for (const [x, b] of [[-28, -30], [-12, -12], [4, 4], [18, 18], [30, 32]]) ink([[x, -40], [x + b * .5, -72 - 5 * Math.sin(z * 5 + x)], [x + b * 1.3, -98]], 8);
      shape(curve([[46, -30], [98, -22], [146, 4], [138, 16], [92, 20], [46, 22]], true), "#5d554e"); ink([[56, 2], [98, 4], [138, 11]], 6); ink([[92, -9], [103, -7]], 5);
      shape(curve([[-50, 12], [-52, -22], [-20, -54], [24, -52], [58, -30], [62, 4], [34, 28], [-14, 36]], true), skin); const o = oval(14, -18, 26, 27), lid = clamp((f.lid ?? 0) + (f.small ? 0 : .24) + ((z * .9) % 2.7 < .1 ? .8 : 0), 0, .95);
      shape(o, "#f3b03c", 0); shape(oval(16 + 8 * clamp(f.look?.[0] ?? 0, -1, 1), -16 + 7 * (f.look?.[1] ?? 0), f.small ? 6 : 11), INK, 0); g.save(); g.clip(o); shape(box(-20, -48, 70, 56 * lid, 0), "#7389a0", 0); ink([[-20, -48 + 56 * lid], [50, -48 + 56 * lid]], 6, INK, false); g.restore(); shape(o, null, 8);
      if (f.brow < 0) ink([[-16, -58], [44, -40]], 11); const hatOf = WEAR[c.wear]; if (hatOf && hatOf.hat !== "none") at(2, -34, 26, () => { g.translate(-305, -224); if (hatOf.hat === "helmet") at(305, 224, -32, () => { shape(oval(0, -150, 25, 24), hatOf.hatc); shape(new Path2D("M-146 4 C-152 -100 -86 -148 0 -148 C86 -148 152 -100 146 4 Z"), hatOf.hatc); shape(box(-160, -12, 320, 30, 15), "#a3abb8"); }); else hat(hatOf.hat, hatOf.hatc, hatOf.fur); }, .52);
    });
  }); g.restore(); return tip(c.who, X, y0, u, s);
}

// --- things ---
function flame(t, k) { for (const [c, z] of [["#f08a2c", 1], ["#ffd45a", .55]]) { const w = Math.sin(t * 17) * 8, v = Math.sin(t * 23 + 1) * 10; shape(curve([[0, -96 * z + v], [34 * z + w * .4, -34 * z], [24 * z, 14], [-24 * z, 14], [-36 * z + w * .4, -30 * z], [-10 * z, -50 * z]].map(([x, y]) => [x * k, y * k]), true), c, z === 1 ? 9 : 0); } }
const THING = {                                                                  // each stands on 0,0 and is about 200 high
  crate: () => { shape(box(-90, -160, 180, 160), "#b07d48"); ink([[-90, -160], [90, 0]], 8, INK, false); shape(box(-90, -160, 180, 28), "#c4935a"); shape(box(-90, -28, 180, 28), "#c4935a"); }, barrel: () => { shape(curve([[-62, 0], [-84, -90], [-62, -180], [62, -180], [84, -90], [62, 0]], true), "#a06a3c"); for (const y of [-138, -44]) ink([[-76, y], [0, y + 8], [76, y]], 16, "#5a5f6a"); },
  sack: () => { shape(curve([[-74, 0], [-86, -70], [-34, -130], [-40, -168], [40, -168], [34, -130], [86, -70], [74, 0]], true), "#c9ad7c"); ink([[-34, -132], [34, -132]], 12, "#7a5a34", false); }, scroll: () => { shape(box(-60, -140, 120, 130, 4), "#f3e6c4"); shape(box(-72, -156, 144, 28, 14), "#e0cc9c"); shape(box(-72, -22, 144, 28, 14), "#e0cc9c"); if (!written) for (const y of [-112, -88, -64, -40]) ink([[-40, y], [36, y]], 6, "#7c6a48", false); },
  letter: () => { shape(box(-70, -100, 140, 96, 4), "#c9a06a"); if (written) return; for (const y of [-80, -60, -40]) ink([[-50, y], [46, y + 3]], 5, "#4a3520", false); ink([[-20, -20], [24, -18]], 5, "#4a3520", false); }, fire: t => { ink([[-60, -4], [50, -26]], 26); ink([[-60, -4], [50, -26]], 12, C.wood); ink([[60, -4], [-50, -26]], 26); ink([[60, -4], [-50, -26]], 12, C.wood); at(0, -30, 0, () => flame(t, 1.5)); },
  tent: () => { shape(poly([[0, -330], [-260, 0], [260, 0]]), "#d8c39a"); shape(poly([[0, -330], [-60, 0], [70, 0]]), "#7a6444"); ink([[0, -330], [-20, -366]], 12); ink([[0, -330], [20, -366]], 12); }, socks: () => { for (const [x, c] of [[-46, C.red], [40, C.teal]]) at(x, 0, x < 0 ? -6 : 6, () => { const q = curve([[-26, -170], [26, -170], [26, -70], [66, -34], [62, -2], [10, -2], [-26, -30]], true); shape(q, c); g.save(); g.clip(q); for (const y of [-140, -104, -68, -32]) ink([[-40, y], [80, y]], 15, C.white, false); g.restore(); shape(q, null); }); },
  pants: () => { shape(poly([[-96, -140], [96, -140], [110, -30], [40, -22], [0, -72], [-40, -22], [-110, -30]]), "#f6f1e4"); ink([[-96, -116], [96, -116]], 7, "#a49a84", false); for (const [x, y] of [[-60, -80], [56, -84], [0, -98]]) shape(oval(x, y, 9), "#d98a8a", 0); }, coins: () => { for (const [x, n] of [[-60, 4], [0, 7], [60, 3]]) for (let i = 0; i < n; i++) shape(oval(x, -14 - i * 20, 34, 13), "#e9b83f", 7); }, coin: t => { shape(oval(0, -60, 58 * Math.abs(Math.cos(t * 2.4)) + 6, 58), "#e9b83f", 10); shape(oval(0, -60, 38 * Math.abs(Math.cos(t * 2.4)) + 3, 40), null, 6, "#a87a1c"); },
  stone: () => shape(curve([[-92, 0], [-100, -60], [-60, -118], [20, -126], [88, -88], [98, -20], [84, 0]], true), "#a6a9ac"), pebble: () => { shape(curve([[-24, -34], [-6, -52], [22, -46], [28, -22], [4, -12], [-20, -18]], true), "#a6a9ac", 9); }, block: () => { shape(box(-110, -110, 220, 110, 8), "#b3aea2"); ink([[-80, -78], [-30, -82]], 6, "#7f7a6e"); ink([[20, -36], [76, -34]], 6, "#7f7a6e"); }, shield: () => { shape(curve([[-70, -220], [0, -236], [70, -220], [74, -110], [70, 0], [0, 14], [-70, 0], [-74, -110]], true), "#be3c38"); shape(oval(0, -110, 26), "#e3b341"); for (const r of [40, 140, 220, 320]) at(0, -110, r, () => ink([[34, 0], [74, 0]], 9, "#e3b341", false)); },
  sword: () => { at(0, 0, 0, () => { shape(poly([[-14, -60], [-14, -210], [0, -240], [14, -210], [14, -60]]), "#ccd3dc"); shape(box(-40, -64, 80, 18, 8), "#d6a43e"); shape(box(-11, -48, 22, 50, 8), C.leather); }); }, shovel: () => { ink([[0, -10], [0, -200]], 24); ink([[0, -10], [0, -200]], 10, C.wood); shape(curve([[-36, -70], [36, -70], [32, 0], [0, 24], [-32, 0]], true), "#8a92a0"); }, bucket: () => { shape(poly([[-62, -120], [62, -120], [46, 0], [-46, 0]]), "#a06a3c"); ink([[-56, -80], [56, -80]], 12, "#5a5f6a", false); ink([[-62, -120], [0, -190], [62, -120]], 8); },
  grave: () => { shape(curve([[-150, 6], [-120, -22], [0, -34], [120, -22], [150, 6]]), "#7d6a4c"); shape(curve([[-84, -14], [-86, -150], [-62, -214], [0, -236], [62, -214], [86, -150], [84, -14]], true), "#b9b8b2"); ink([[-50, -168], [0, -196], [50, -168]], 7, "#8d8b84"); ink([[-46, -52], [46, -52]], 7, "#8d8b84", false); },
  crown: () => shape(poly([[-80, 0], [-96, -120], [-44, -70], [0, -140], [44, -70], [96, -120], [80, 0]]), "#e3b341"), quill: () => { shape(curve([[0, 0], [16, -90], [60, -190], [84, -230], [70, -140], [34, -60]], true), "#f6f1e4", 8); ink([[0, 0], [64, -190]], 5); }, bread: () => { shape(curve([[-90, 0], [-100, -50], [-40, -92], [40, -92], [100, -50], [90, 0]], true), "#d79a4e"); for (const x of [-46, 0, 46]) ink([[x - 14, -72], [x + 14, -44]], 8, "#8c5a24", false); },
  chest: () => { shape(box(-110, -90, 220, 90), "#8a5a34"); shape(curve([[-110, -90], [-100, -150], [0, -170], [100, -150], [110, -90]]), "#a06a3c"); shape(box(-22, -110, 44, 50), "#e3b341"); }, table: () => { ink([[-130, -110], [-130, 0]], 26); ink([[130, -110], [130, 0]], 26); shape(box(-170, -140, 340, 34), "#a06a3c"); }, throne: () => { shape(box(-100, -400, 200, 400, 20), "#a3323a"); shape(box(-130, -170, 260, 170, 14), "#d6a43e"); shape(oval(0, -400, 40), "#d6a43e"); },
  sign: () => { ink([[0, 0], [0, -210]], 26); ink([[0, 0], [0, -210]], 11, C.wood); shape(box(-130, -260, 260, 110, 8), "#c4935a"); }, tree: t => { const w = Math.sin(t * 1.3) * 5; ink([[0, 0], [0, -190]], 52); ink([[0, 0], [0, -190]], 32, C.wood); for (const [x, y, r] of [[-86, -250, 90], [86, -260, 86], [0, -350, 112]]) shape(oval(x + w, y, r), "#6f9a5a"); for (const [x, y, r] of [[-86, -250, 82], [86, -260, 78], [0, -340, 100]]) shape(oval(x + w, y, r), "#6f9a5a", 0); },
  ship: t => { at(0, 0, 2.4 * Math.sin(t * 1.4), () => { ink([[0, -60], [0, -470]], 24); ink([[0, -60], [0, -470]], 10, C.wood); const b = 16 * Math.sin(t * 1.9); shape(curve([[-150, -430], [0, -444], [150, -430], [172 + b, -290], [150, -160], [0, -150], [-150, -160], [-140 + b, -290]], true), "#f1ece0"); g.save(); g.clip(curve([[-150, -430], [0, -444], [150, -430], [172 + b, -290], [150, -160], [0, -150], [-150, -160], [-140 + b, -290]], true)); for (const x of [-110, 0, 110]) { g.fillStyle = "#be3c38"; g.fillRect(x - 28, -460, 56, 330); } g.restore(); shape(curve([[-300, -190], [-270, -80], [-190, 10], [190, 10], [270, -80], [310, -210], [250, -110], [150, -70], [-150, -70], [-240, -100]], true), "#8a5a34"); for (const x of [-140, -70, 0, 70, 140]) shape(oval(x, -58, 28), x % 140 ? "#e3b341" : "#449691", 8); }); },
  cart: () => { shape(poly([[-190, -200], [190, -200], [160, -90], [-160, -90]]), "#a06a3c"); ink([[180, -140], [330, -110]], 18); for (const x of [-90, 90]) { shape(oval(x, -60, 60), "#c4935a"); shape(oval(x, -60, 12), INK, 0); for (let i = 0; i < 4; i++) at(x, -60, i * 45, () => ink([[-54, 0], [54, 0]], 7, INK, false)); } }, house: () => { shape(box(-170, -210, 340, 210, 4), "#d9c7a0"); shape(poly([[-220, -200], [0, -390], [220, -200]]), "#8a5a34"); shape(box(-40, -130, 80, 130, 4), "#5d4130"); }, bell: () => { shape(curve([[-70, 0], [-50, -60], [-40, -140], [0, -170], [40, -140], [50, -60], [70, 0]], true), "#e3b341"); shape(oval(0, 8, 15), "#7a5a1c", 6); },
  bone: () => { ink([[-60, -30], [60, -50]], 34); ink([[-60, -30], [60, -50]], 18, "#f1ece0"); }, cat: t => { shape(curve([[-60, 0], [-70, -90], [-30, -140], [30, -140], [70, -90], [60, 0]], true), "#8a7b6a"); shape(curve([[-52, -140], [-60, -210], [-24, -182], [24, -182], [60, -210], [52, -140], [0, -110]], true), "#8a7b6a"); for (const x of [-20, 20]) shape(oval(x, -154, 9), "#ffd45a", 4); ink([[60, -20], [110, -60 + 14 * Math.sin(t * 4)], [96, -110]], 16); }, tulip: () => { ink([[0, 0], [0, -120]], 12, "#4a7a3c"); shape(curve([[0, -110], [-46, -150], [-40, -210], [-16, -180], [0, -214], [16, -180], [40, -210], [46, -150]], true), "#d9534a"); }, vase: () => shape(curve([[-40, 0], [-76, -80], [-30, -160], [-44, -200], [44, -200], [30, -160], [76, -80], [40, 0]], true), "#c56a3c"), wall: () => 0,
};
let roll = 0;                                                                    // how far a thing with wheels has come, so they turn
const wheel = (x, y, r, tyre = "#3a3836", rim = "#cdbb93", k = 1) => { shape(oval(x, y, r), tyre); shape(oval(x, y, r * .64), rim, 7); at(x, y, roll / r / k / D2, () => { for (let i = 0; i < 4; i++) at(0, 0, i * 45, () => ink([[-r * .6, 0], [r * .6, 0]], 7, INK, false)); }); shape(oval(x, y, r * .17), "#5a5f6a", 6); };
const lump = (L, c) => { for (const [x, y, r] of L) shape(oval(x, y, r), c); for (const [x, y, r] of L) shape(oval(x, y, r - 5), c, 0); };
Object.assign(THING, {
  wheat: t => { const r = K.noise(12); for (let i = 0; i < 19; i++) { const x = ((i * 7) % 19 - 9) * 21 + 8 * r(), h = 270 + 80 * r(), w = 13 * Math.sin(t * 1.5 + x * .012 + i * .2), p = [[x, 0], [x + w * .3, -h * .55], [x + w, -h]]; ink(p, 21); ink(p, 11, i % 4 ? "#d2a645" : "#c08f35"); at(x + w, -h, w * .5, () => { shape(oval(0, -30, 18, 42), i % 3 ? "#f0cb66" : "#dfb24a", 7); for (const y of [-52, -34, -16]) ink([[-9, y - 7], [0, y], [9, y - 7]], 5, "#9a6f24", false); ink([[0, -70], [-5, -98]], 5); ink([[5, -66], [13, -92]], 5); }); } },
  bush: t => { const w = 3 * Math.sin(t * 1.6); lump([[-104, -62, 70], [104, -64, 68], [-52 + w, -138, 78], [54 + w, -144, 76], [0, -76, 84]], "#7d9a62"); for (const [x, y] of [[-70, -150], [20, -120], [80, -90], [-30, -70], [48, -180]]) ink([[x - 12, y], [x, y - 11], [x + 12, y]], 6, "#587045"); },
  post: () => { shape(poly([[-19, 0], [-17, -300], [0, -316], [18, -298], [20, 0]]), "#9a7a58"); ink([[-5, -250], [-3, -190]], 5, "#6b5138"); ink([[6, -130], [5, -60]], 5, "#6b5138"); },
  fence: () => { for (const y of [-214, -142, -70]) ink([[-230, y], [-115, y + 9], [0, y], [115, y + 9], [230, y]], 7, "#4a4f58"); for (const x of [-226, 0, 226]) at(x, 0, x / 90, () => shape(poly([[-15, 0], [-14, -246], [0, -258], [14, -244], [16, 0]]), "#9a7a58")); },
  gun: () => { for (const [x, c] of [[78, "#4c535e"], [-84, "#4c535e"], [4, "#5f6672"]]) { ink([[0, -122], [x, -6]], 27, INK, false); ink([[0, -122], [x, -6]], 9, c, false); } shape(poly([[-206, -158], [-104, -170], [-92, -132], [-196, -96]]), "#8a5a34"); ink([[-74, -128], [-88, -88]], 25); ink([[-74, -128], [-88, -88]], 8, "#8a5a34"); shape(box(-112, -176, 126, 48, 8), "#5f6672"); shape(box(8, -172, 176, 42, 20), "#7b8390"); for (const x of [44, 80, 116, 150]) ink([[x, -160], [x, -144]], 6); shape(box(180, -160, 32, 18, 5), "#4c535e", 9); shape(oval(-34, -192, 68, 18), "#4c535e"); shape(box(-46, -214, 24, 14, 5), "#4c535e", 7); },
  truck: () => at(0, 0, 0, () => { shape(box(-286, -196, 284, 84, 5), "#a06a3c"); for (const x of [-230, -174, -118, -62]) ink([[x, -190], [x, -118]], 7, "#6b4526", false); ink([[-280, -154], [-8, -154]], 6, "#6b4526", false); shape(box(-292, -120, 560, 24, 6), "#4c535e"); shape(poly([[-6, -112], [-6, -300], [104, -300], [138, -204], [138, -112]]), "#4f8078"); shape(poly([[16, -278], [92, -278], [116, -206], [16, -206]]), "#d3e6ec", 8); shape(box(-24, -322, 146, 26, 10), "#3c625c"); shape(curve([[134, -112], [134, -204], [180, -214], [252, -208], [262, -112]], true), "#4f8078"); for (const x of [168, 194, 220]) ink([[x, -190], [x, -140]], 6, "#335650", false); shape(box(252, -216, 26, 112, 8), "#c9a24a"); shape(oval(276, -194, 21), "#fff0c0"); for (const x of [-190, 196]) { ink([[x - 92, -74], [x - 60, -124], [x, -142], [x + 60, -124], [x + 92, -74]], 32); ink([[x - 92, -74], [x - 60, -124], [x, -142], [x + 60, -124], [x + 92, -74]], 12, "#3c625c"); wheel(x, -64, 64, undefined, undefined, 1.3); } }, 1.3),
  train: t => { for (let i = 0; i < 5; i++) { const k = (t * .45 + i / 5) % 1; g.save(); g.globalAlpha *= 1 - k; shape(oval(296 - 210 * k + 12 * Math.sin(i * 9), -350 - 150 * k, 22 + 46 * k), "#efece4", 6, "#8d8a84"); g.restore(); }
    shape(box(-452, -150, 396, 56, 6), "#8a5a34"); for (const x of [-396, -340, -284, -228, -172, -116]) ink([[x, -144], [x, -100]], 6, "#5d3c22", false); ink([[-62, -92], [0, -92]], 24); shape(box(-10, -128, 420, 38, 8), "#3b3f47"); shape(box(120, -250, 240, 128, 34), "#3f7a62"); for (const x of [176, 236]) ink([[x, -246], [x, -128]], 9, "#d6a43e", false); shape(box(350, -256, 46, 140, 14), "#3b3f47"); shape(poly([[282, -248], [272, -338], [328, -338], [318, -248]]), "#3b3f47"); shape(box(262, -352, 76, 22, 8), "#3b3f47"); shape(curve([[180, -248], [184, -284], [206, -296], [228, -284], [232, -248]]), "#d6a43e"); shape(box(-14, -330, 144, 210, 6), "#be3c38"); shape(box(16, -300, 84, 78, 8), "#d3e6ec", 9); shape(box(-34, -354, 184, 28, 10), "#3b3f47"); shape(oval(400, -210, 18), "#fff0c0", 8); shape(poly([[396, -92], [456, -6], [380, -6]]), "#be3c38");
    for (const x of [-376, -130]) wheel(x, -44, 44, "#4c535e"); for (const x of [58, 186]) wheel(x, -62, 62, "#4c535e", "#be3c38"); wheel(318, -40, 40, "#4c535e"); const w = roll / 62, x = 34 * Math.cos(w), y = 34 * Math.sin(w); ink([[58 + x, -62 + y], [186 + x, -62 + y]], 20, INK, false); ink([[58 + x, -62 + y], [186 + x, -62 + y]], 7, "#ccd3dc", false); },
  newspaper: () => { shape(box(-104, -262, 208, 262, 4), "#e4dcc6"); shape(box(-112, -254, 208, 258, 4), "#f6f1e2"); ink([[-92, -196], [76, -196]], 7, INK, false); shape(box(-92, -178, 86, 84, 2), "#d9d2bd", 6); for (let i = 0; i < 5; i++) ink([[12, -170 + i * 19], [78, -170 + i * 19]], 5, "#8b8578", false); for (let i = 0; i < 4; i++) ink([[-92, -72 + i * 18], [78, -72 + i * 18]], 5, "#8b8578", false); },
  suitcase: () => { ink([[-34, -132], [-30, -164], [30, -164], [34, -132]], 24); ink([[-34, -132], [-30, -164], [30, -164], [34, -132]], 8, C.leather); shape(box(-104, -136, 208, 136, 16), "#a86c3e"); for (const x of [-58, 58]) shape(box(x - 12, -136, 24, 136, 2), "#7a4a28", 8); shape(box(-16, -92, 32, 24, 4), C.gold, 7); },
  medal: () => { shape(poly([[-34, -146], [34, -146], [20, -72], [-20, -72]]), "#be3c38"); ink([[0, -140], [0, -80]], 14, "#f6f1e4", false); shape(oval(0, -40, 40), "#e9b83f"); shape(poly([0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => { const a = i * PI / 5 - PI / 2, r = i % 2 ? 10 : 24; return [r * Math.cos(a), -40 + r * Math.sin(a)]; })), "#fbe08a", 5); },
  feather: () => { shape(curve([[2, 0], [-14, -50], [-34, -110], [-20, -170], [10, -206], [26, -150], [22, -80]], true), "#7b6350", 9); ink([[4, 8], [0, -80], [8, -180]], 6); for (const y of [-60, -96, -132]) ink([[0, y], [-20, y - 16]], 5); },
  pond: t => { shape(oval(0, -10, 352, 50), "#a98a58"); shape(oval(0, -12, 316, 36), "#5b8fa8", 8); for (const [x, y] of [[-170, -16], [-40, -2], [70, -24], [190, -10]]) ink([[x - 34 + 8 * Math.sin(t + x), y], [x, y - 7], [x + 34, y]], 6, "#a9d0de"); },
  puff: t => { const w = 5 * Math.sin(t * 3); lump([[-84 - w, -70, 58], [82 + w, -74, 56], [-34, -132 - w, 66], [44, -136 + w, 60], [0, -62, 70]], "#ebe8e0"); },
  bang: t => { const s = z => poly(Array.from({ length: 18 }, (_, i) => { const a = i * PI / 9, r = (i % 2 ? 52 : i % 4 ? 96 : 116) * z * (1 + .05 * Math.sin(t * 40 + i)); return [r * Math.cos(a), -100 + r * Math.sin(a)]; })); shape(s(1), "#f08a2c"); shape(s(.6), "#ffe27a", 0); },
});
// the market cart, the city gate and what falls out of a sack
const nut = (x, y, r, a = 0, c = "#c58f52") => at(x, y, a, () => { shape(curve([[-31, 4], [-27, -20], [-9, -33], [0, -36], [9, -33], [27, -20], [31, 4], [20, 26], [0, 33], [-20, 26]], true), c, 9); shape(curve([[-23, -4], [-17, -21], [-5, -27], [-10, -10], [-16, 2]], true), "#dcae73", 0); ink([[1, -35], [5, -12], [-2, 10], [1, 32]], 6, "#6e4422"); ink([[-20, 8], [-12, 3], [-9, 14]], 4.5, "#8a5a2e"); ink([[14, -18], [20, -8], [13, 2]], 4.5, "#8a5a2e"); ink([[12, 13], [19, 9]], 4.5, "#8a5a2e"); }, r / 34);
const plump = (x, y, k, c = "#c9ad7c", a = 0) => at(x, y, a, () => { shape(curve([[-70, 0], [-88, -48], [-66, -102], [-26, -122], [-44, -160], [-10, -150], [16, -162], [42, -152], [26, -122], [66, -102], [88, -48], [70, 0]], true), c); ink([[-28, -121], [0, -115], [28, -121]], 11, "#7a5a34"); ink([[-52, -84], [-60, -54]], 6, "#9c8252"); ink([[44, -92], [56, -66], [54, -44]], 6, "#9c8252"); ink([[-16, -96], [-20, -76]], 6, "#9c8252"); }, k);
const spokes = (x, y, r) => { shape(oval(x, y, r), "#7d5542"); shape(oval(x, y, r * .76), "#5b4a3c", 8); shape(oval(x, y, r * .76), null, 8); at(x, y, roll / r * 180 / PI, () => { for (let i = 0; i < 5; i++) at(0, 0, i * 36, () => { ink([[-r * .8, 0], [r * .8, 0]], 20, INK, false); ink([[-r * .8, 0], [r * .8, 0]], 8, "#b98a52", false); }); }); shape(oval(x, y, r * .2), "#a06a3c", 9); };
const crenels = (x, y, w, h, n, c) => { const q = new Path2D(), b = w / (n * 2 - 1); q.moveTo(x, y); for (let i = 0; i < n; i++) { q.lineTo(x + i * 2 * b, y - h); q.lineTo(x + (i * 2 + 1) * b, y - h); q.lineTo(x + (i * 2 + 1) * b, y); if (i < n - 1) q.lineTo(x + (i * 2 + 2) * b, y); } q.closePath(); shape(q, c, 8); };
const stones = (x, y, w, h, seed) => { const r = K.noise(seed); for (let i = 0; i < w * h / 5200; i++) { const a = x + r() * (w - 40), b = y + r() * (h - 24); ink([[a, b + 14], [a, b], [a + 26 + 10 * r(), b]], 4.5, "#a39b88", false); } };
Object.assign(THING, {
  walnut: () => nut(0, -33, 34), apple: () => { shape(curve([[0, -56], [-20, -66], [-36, -48], [-32, -16], [-14, 0], [0, -4], [14, 0], [32, -16], [36, -48], [20, -66]], true), "#cf4238", 9); shape(oval(-17, -44, 6, 10, .5), "#ee8d7c", 0); ink([[0, -56], [4, -78]], 7, "#5d4130"); shape(curve([[4, -70], [20, -88], [40, -84], [24, -68]], true), "#6f9a45", 6); },
  nuts: () => { for (const [x, y, a] of [[-96, -30, 20], [96, -30, -30], [-34, -31, -12], [34, -31, 40], [-64, -76, 60], [2, -78, 10], [64, -76, -20], [-30, -120, -40], [32, -122, 25], [0, -160, 5]]) nut(x, y, 34, a, x % 3 ? "#c58f52" : "#b9824a"); },
  opensack: () => { shape(curve([[-150, -8], [-164, -70], [-120, -118], [-40, -126], [40, -108], [96, -118], [120, -62], [100, -4], [30, 2], [-80, 4]], true), "#c9ad7c"); ink([[-120, -92], [-88, -78], [-60, -84]], 6, "#9c8252"); ink([[-104, -36], [-60, -30], [-16, -40]], 6, "#9c8252"); shape(oval(100, -60, 30, 60, -.08), "#4a3520"); g.save(); g.clip(oval(100, -60, 26, 55, -.08)); nut(92, -22, 28, 20); nut(112, -46, 26, -30); nut(90, -70, 26, 60); g.restore(); shape(oval(100, -60, 30, 60, -.08), null, 13, "#b0925c"); shape(oval(100, -60, 37, 67, -.08), null, 7); nut(150, -26, 26, 15); nut(196, -24, 24, -40); },
  wagon: () => {
    ink([[150, -122], [330, -84]], 30, INK, false); ink([[150, -122], [330, -84]], 13, "#a06a3c", false); for (const [x, y, k, c, a] of [[-120, -196, 1.05, "#bfa06c", -6], [104, -196, 1.02, "#bfa06c", 7], [-10, -214, 1.12, "#d3b887", 0]]) plump(x, y, k, c, a);
    shape(poly([[-226, -224], [214, -224], [192, -110], [-200, -110]]), "#b07d48"); for (const y of [-186, -148]) ink([[-216, y], [205, y]], 7, "#7a5228", false); for (const x of [-196, 0, 180]) { ink([[x, -246], [x * .93, -104]], 30, INK, false); ink([[x, -246], [x * .93, -104]], 12, "#8a5a34", false); } spokes(-8, -84, 84);
  },
  gate: () => {
    shape(box(-128, -470, 256, 470, 4), "#d8cfba"); stones(-110, -440, 220, 130, 41); crenels(-134, -468, 268, 40, 4, "#e4dcc8"); shape(box(-140, -474, 280, 22, 4), "#c6bba2", 8);
    const arch = curve([[-98, 0], [-98, -200], [-78, -262], [0, -300], [78, -262], [98, -200], [98, 0]]); shape(arch, "#4b4038"); g.save(); g.clip(arch); shape(poly([[-98, 0], [-98, -300], [98, -300], [98, 0]]), "#3a322c", 0); for (let x = -72; x <= 72; x += 36) { ink([[x, -310], [x, -206]], 17, INK, false); ink([[x, -310], [x, -206]], 6, "#8a92a0", false); shape(poly([[x - 9, -206], [x + 9, -206], [x, -182]]), "#8a92a0", 6); } ink([[-100, -238], [100, -238]], 17, INK, false); ink([[-100, -238], [100, -238]], 6, "#8a92a0", false); g.restore(); shape(arch, null, 26, "#b7ab90"); shape(arch, null, 9);
    for (const k of [-1, 1]) at(k * 206, 0, 0, () => { shape(box(-92, -540, 184, 540, 4), "#cfc5ad"); stones(-78, -510, 150, 490, 50 + k); g.save(); g.clip(box(-92, -540, 184, 540, 4)); g.fillStyle = "rgba(70,52,34,.16)"; g.fillRect(34, -540, 60, 540); g.restore(); crenels(-104, -536, 208, 44, 3, "#ddd4be"); shape(box(-110, -542, 220, 24, 4), "#c6bba2", 8); for (const y of [-430, -210]) { shape(box(-11, y, 22, 74, 10), "#4b4038", 8); } });
  },
  pistol: () => { shape(curve([[-92, -6], [-100, -30], [-74, -44], [-40, -62], [90, -66], [92, -50], [-6, -42], [-30, -30], [-52, -4], [-72, 8]], true), "#8a5a34", 9); shape(box(-34, -78, 134, 19, 5), "#9aa3b0", 8); shape(oval(-84, -14, 15), C.gold, 7); ink([[-28, -40], [-22, -22], [-4, -40]], 7); shape(curve([[-42, -74], [-52, -96], [-34, -98], [-26, -80]], true), "#7b8390", 7); },
});
let written = false;                                                             // a letter with real words has no drawn lines under them
export const thing = (n, t, k = 1, z = 1) => { if (!THING[n]) return; g.save(); g.scale(k * z, z); g.lineCap = g.lineJoin = "round"; THING[n](t); g.restore(); };
const SIZE = { crate: [90, 160], barrel: [84, 180], sack: [86, 168], scroll: [72, 156], letter: [70, 100], fire: [60, 120], tent: [260, 330], socks: [80, 170], pants: [110, 140], coins: [94, 150], coin: [58, 118], stone: [98, 122], pebble: [28, 50], block: [110, 110], grave: [150, 236], shield: [74, 230], sword: [40, 240], shovel: [36, 200], bucket: [62, 160], crown: [96, 130], quill: [84, 225], bread: [100, 90],
  chest: [110, 168], table: [170, 140], throne: [130, 435], sign: [130, 260], tree: [172, 455], ship: [300, 440], cart: [190, 200], house: [220, 385], bell: [70, 170], bone: [60, 55], cat: [70, 180], tulip: [46, 205], vase: [76, 200] };      // half as wide, and as high, as it is drawn: a label ends on the top of a thing
Object.assign(SIZE, { wheat: [208, 400], bush: [172, 222], post: [22, 312], fence: [240, 256], gun: [210, 214], truck: [380, 418], train: [456, 356], newspaper: [108, 262], suitcase: [104, 168], medal: [40, 146], feather: [30, 206], pond: [352, 58], puff: [140, 204], bang: [112, 212], walnut: [34, 66], apple: [40, 88], nuts: [130, 194], opensack: [165, 127], wagon: [230, 398], gate: [316, 584], pistol: [104, 100] });
function lay(p, t) {                                                             // where a thing is at this moment, also for labels
  const u0 = U() * 1.15 * (p.size || 1); let x = p.x ?? .5, y = p.y || 0, o = 1, turn = p.turn || 0, z = 1, k = 1, sh = 0;
  for (const a of p.acts) {
    const u = t - a.at, d = a.for ?? { drop: .45, move: 1.4, pop: .5, fall: .6, build: 3, fade: .5, rise: 1, shake: 1, roll: 1.4 }[a.do]; if (a.do === "drop" && u < 0 || a.do === "pop" && u < 0 || a.do === "build" && u < 0) { o = 0; continue; } if (u < 0) continue; const e = clamp(u / d);
    if (a.do === "drop") { o = 1; y += (1 - e * e) * 1.1; if (e >= 1) z = 1 - .12 * Math.exp(-(u - d) * 12) * Math.cos((u - d) * 40); } if (a.do === "pop") { o = 1; z = Math.max(.01, pop(u)); } if (a.do === "move") { x = mix(x, a.to ?? x, io(e)); y = mix(y, a.y ?? y, io(e)); if (a.size) z *= mix(1, a.size, io(e)); } if (a.do === "roll") { const was = x, e2 = out(e); x = mix(x, a.to ?? x, e2); y = mix(y, a.y ?? y, e2) + .02 * (1 - e) * Math.abs(Math.sin(e * 14)); if (a.size) z *= mix(1, a.size, e2); turn += (x - was || (y - (p.y || 0)) * -1) * W / u0 / 34 * 57; } if (a.do === "fall") turn += 86 * e * e * (a.to < x ? -1 : 1); if (a.do === "build") { o = 1; k = e; } if (a.do === "fade") o *= 1 - e; if (a.do === "rise") y += .35 * io(e) * (a.y ?? 1); if (a.do === "shake" && u < d) sh = 8 * Math.sin(t * 60);
  }
  const [half, high] = p.what === "wall" ? [(p.n || 9) * 52, (p.rows || 4) * 58] : SIZE[p.what] || [90, 150], q = p.base ? upon(p, 0, t) : { X: x * W, Y: GY() - y * H + (p.front ? 40 * S : 0), o: 1 };
  return { X: q.X, Y: q.Y, u0, turn, z, k, sh, x: q.X, y: q.Y - (high - 10) * u0 * z, o: o * q.o, half: half * u0, high: high - 10, wide: half, long: p.what === "wall", dir: p.look === "left" ? -1 : 1 };
}
const DECK = { truck: [-187, 168, 150, 250, 1], train: [-254, 100, 160, 144, 1], cart: [0, 104, 130, 196, 1], wagon: [-10, 215, 130, 390, 1], ship: [0, 74, 190, 74] };      // the middle of the room for people and things, its floor, half of its length, the edge on which things stand. 1: a low wall hides their boots
const ROUND = { walnut: 33, apple: 34 };                                         // they turn around their middle when they roll
const SHOTS = { bang: 1, puff: 1 };                                              // these come out of the barrel of a gun, or of the rifle of a man who aims
const mount = p => p.what === "gun" && p.base?.what === "truck" ? Math.max(0, 204 * (p.base.size || 1) / (p.size || 1) - 151) : 0;      // a gun on a truck stands so high that it looks over the cab
const front = p => p.base ? !!p.base.who || !!SHOTS[p.what] || front(p.base) : !!p.front;                                                                  // who rides is in front or behind together with the truck
function upon(c, i, t) {                                                         // its place on the thing that carries it: all who are there share the room
  if (SHOTS[c.what] && (c.base.who || c.base.what === "gun")) { const z = U() * 1.15 * (c.size || 1), s = c.base.who && state(c.base, t), f = s ? spot(c.base, s, mid(c.base), t) : lay(c.base, t), [x, y, u, dir] = s ? [f.X, f.y0, f.k, s.dir] : [f.X, f.Y, f.u0, f.dir]; return { X: x + dir * ((s ? 470 : 214) * u + 66 * z), Y: y - (s ? 482 : 151) * u + 100 * z, o: 1 }; }
  const b = lay(c.base, t), one = !!c.who, [middle, floor, half, edge] = DECK[c.base.what] || [0, b.high, b.wide * .7, b.high], load = c.base.load.filter(x => !!x.who === one), all = load.reduce((a, x) => a + (x.n || 1), 0); let j = i; for (const x of load) { if (x === c) break; j += x.n || 1; } const both = load.length < c.base.load.length ? (one ? -.45 : .45) * half * b.dir : 0;      // people stand behind the things
  return { X: b.X + b.u0 * (b.dir * middle + both + (all > 1 ? (j / (all - 1) - .5) * (both ? 1 : 1.5) * half : 0) + b.sh), Y: b.Y - (one ? floor : edge) * b.u0 * b.z - mount(c) * U() * 1.15 * (c.size || 1), o: b.o };
}
const poured = (p, i) => {                                                      // one of many that roll out of a sack: each has its own way and its own time
  const r = K.noise(i * 7919 + 13), n = p.n, w = p.spread ?? .5, [a, b, c, d] = [r(), r(), r(), r()]; return p.pour?.[i] || ((p.pour ||= [])[i] = { ...p, n: 1, pour: 0, turn: 360 * c, acts: p.acts.map(x => x.do !== "roll" ? x : { ...x, at: x.at + (x.over ?? .6) * i / n, for: (x.for ?? 1.4) * (.8 + .4 * d), to: (x.to ?? p.x ?? .5) + ((i * .618 + a * .2) % 1 - .5) * w, y: (x.y ?? p.y ?? 0) + (b - .5) * .14 * w, size: (x.size ?? 1) * (.86 + .28 * d) }) });
};
function prop(p, t) {
  if (p.n > 1 && p.what !== "wall") { const L = lay(p, t), all = Array.from({ length: p.n }, (_, i) => poured(p, i)).map(q => [q, lay(q, t)]).filter(([q]) => !p.acts.length || t >= Math.min(...q.acts.map(a => a.at))).sort((a, b) => a[1].Y - b[1].Y); for (const [q] of all) prop(q, t); return L; }
  const L = lay(p, t), { X, Y, u0, turn, z, k, sh, o } = L; roll = X / u0 * L.dir;
  if (o > 0) { g.save(); g.globalAlpha *= o;
    if (p.what === "wall") rampart(X, Y, u0, k, p); else if (p.what === "line") 0; else at(X + sh * u0, Y - (ROUND[p.what] || 0) * u0 * z, turn, () => { g.scale(u0 * z * (z > 1 && !ROUND[p.what] ? 1 / z : 1), u0 * z); g.translate(0, ROUND[p.what] || 0); pen = 1 / Math.max(1, (p.size || 1) / 1.3); const up = mount(p); if (up > 4) shape(box(-62, -8, 124, up + 14, 6), C.wood); written = !!p.text; thing(p.what, t, L.dir); written = false; if (p.driver && p.what === "truck") driver(p, t, L.dir); pen = 1; if (p.text) { g.scale(1 / (u0 * z), 1 / (u0 * z)); const y1 = (p.what === "sign" ? -205 : p.what === "grave" ? -100 : p.what === "newspaper" ? -224 : p.what === "letter" ? -52 : -80) * u0 * z, room = ({ sign: 236, scroll: 106, letter: 124, grave: 146 }[p.what] || 160) * u0 * z, words = String(p.text).split(/\s+/); let size = (p.what === "sign" ? 34 : 30) * u0 / S / .75;
      const two = words.length > 1 && K.wide(p.text, size, 700) > room * 1.25; if (two) size *= .78; for (let i = 0; i < 40 && (two ? Math.max(K.wide(p.text, size, 700) / 1.75, ...words.map(q => K.wide(q, size, 700))) : K.wide(p.text, size, 700)) > room; i++) size *= .96; K.text(p.text, 0, y1, { size, w: 700, at: "center", color: "#2a1c10", max: two ? room : 0, line: 1.05 }); } }); g.restore(); }
  return L;
}
function under(x, y, where) {                                                    // a pointer that ends in the air above a thing comes down onto it. High up it means the sky
  if (y < .3 * H) return { x, y }; let top; for (const w of Object.values(where)) if (w.half && w.o > .05 && Math.abs(x - w.x) <= w.half && w.y > y && w.y - y < .34 * H && !(top?.y <= w.y)) top = w; return top ? { x: top.long ? x : top.x, y: top.y } : { x, y };
}
function rampart(X, Y, u, k, p) {                                                // a wall of stones that grows from left to right
  const n = p.n || 9, b = 104 * u, h = 58 * u, rows = p.rows || 4, turf = p.turf; for (let r = 0; r < rows; r++) for (let c = 0; c < n; c++) { const q = clamp((k * (n + rows * .8) - c - r * .8) / .5); if (q <= 0) continue; const x = X + (c - n / 2 + (r % 2 ? .5 : 0)) * b, y = Y - (r + 1) * h - (1 - q) ** 2 * 260 * u; shape(box(x, y, b - 3 * u, h - 3 * u, 8 * u), (turf ? ["#6a9a45", "#5f8d3c", "#75a64f"] : ["#b6b1a4", "#a8a396", "#c0bbae"])[(r * 2 + c) % 3], 8 * u); if (turf) { shape(box(x + 4 * u, y + h * .7, b - 11 * u, h * .3 - 7 * u, 4 * u), "#7e643f", 0); if (r === rows - 1) for (let i = 0; i < 6; i++) { const a = x + (i + .5) * b / 6; ink([[a, y + 4 * u], [a + (i % 3 - 1) * 9 * u, y - (20 + 7 * ((i * 5 + c) % 3)) * u]], 7 * u, "#5f8a3c", false); } } }
}

// --- places: sky, far, middle, ground. The camera moves the far things less ---
const SKY = { day: ["#bcd0da", "#e6e8dc"], rain: ["#8b9aa5", "#b9c1c0"], dusk: ["#6d5a86", "#f0a878"], night: ["#141c38", "#3b4a72"], snow: ["#b4c0cc", "#e4e9ec"], mist: ["#c3cccd", "#dfe3df"] };
const PLACE = {
  wall: { far: "hills", mid: "battlement", ground: "#a59c92" }, hills: { far: "hills", ground: "#8aa564" }, camp: { far: "hills", mid: "tents", ground: "#a9905e" }, sea: { far: "sea", ground: "sea" }, shore: { far: "sea", ground: "#d9c08e" }, ice: { far: "ice", ground: "#e9eff2" }, farm: { far: "hills", mid: "farm", ground: "#9aaa5c" }, forest: { far: "forest", ground: "#6f8a52" },
  room: { far: "room", ground: "#9a7048", inside: 1 }, palace: { far: "palace", ground: "#d8cbb4", inside: 1 }, city: { far: "city", ground: "#b9ab94" }, venice: { far: "venice", ground: "#b9ab94" }, desert: { far: "dunes", ground: "#dcb878" }, mountains: { far: "ice", ground: "#8f9a74", warm: 1 }, blank: { far: "", ground: "" },
};
Object.assign(PLACE, { field: { far: "field", ground: "#d3b066" } });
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
  if (p.far === "field") {                                                        // ripe wheat up to the sky, the wind goes over it
    ridge(G - 214 * z, 46 * z, 9, D("#93a27c"), D("#75855f"), 6, P(.1)); for (const [x, h] of [[.1, 1], [.24, .7], [.66, .85], [.93, 1.1]]) { const X = x * W + P(.1), Y = G - 196 * z; ink([[X, Y], [X, Y - 62 * h * z]], 11 * z, D("#6b5a48"), false); shape(oval(X, Y - 84 * h * z, 56 * h * z, 32 * h * z), D("#7f9668"), 4 * S, D("#5c6f4a")); }
    shape(box(-W * .3, G - 190 * z, W * 1.6, 200 * z, 0), D("#dcb653"), 5 * S, D("#a67e30")); for (let r = 0; r < 5; r++) { const y = G - (172 - r * 38) * z, a = new Path2D(), b = new Path2D(), n = 30 * z; for (let i = -6; i < W * 1.25 / n; i++) { const x = i * n + (r % 2) * n / 2 + P(.14 + r * .05) % n, w = 7 * z * Math.sin(t * 1.7 + i * .3 + r); a.moveTo(x, y + 34 * z); a.lineTo(x + w * .5, y + 6 * z); b.moveTo(x + w * .5, y + 6 * z); b.lineTo(x + w, y - 16 * z); } g.lineCap = "round"; g.strokeStyle = D("#a67e30"); g.lineWidth = 4 * S; g.stroke(a); g.lineWidth = 15 * z; g.stroke(b); g.strokeStyle = D("#eccb6c"); g.lineWidth = 9 * z; g.stroke(b); }
  }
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
  if (p.mid === "tents") for (const [x, k] of [[.08, .8], [.36, .62], [.92, .85]]) at(x * W + P(.4), G - 24 * z, 0, () => { g.scale(U() * k * 1.3, U() * k * 1.3); thing("tent", t); });
  if (p.mid === "farm") { at(W * .8 + P(.4), G - 24 * z, 0, () => { g.scale(U() * .95, U() * .95); thing("house", t); }); for (let i = -1; i < 9; i++) { const x = i * 150 * z + P(.5); ink([[x, G], [x, G - 92 * z]], 14 * z, D("#6b4e36"), false); } ink([[-W * .2, G - 66 * z], [W * 1.2, G - 66 * z]], 11 * z, D("#6b4e36"), false); }
  if (p.ground === "sea") { shape(box(-W * .3, G - 4, W * 1.6, H, 0), D("#3f7690"), 0); for (let i = -1; i < 12; i++) { const x = i * 200 * z + Math.sin(t * 1.2) * 34 * z; ink([[x, G + 26 * z], [x + 50 * z, G + 10 * z], [x + 100 * z, G + 26 * z]], 6 * S, D("#9cc8d8")); } }
  else if (p.ground) { shape(box(-W * .3, G - 26 * z, W * 1.6, H, 0), D(p.ground), 6 * S, D("#5c5248")); if (p.mid === "battlement" || q.place === "city" || q.place === "venice") for (let r = 0; r < 9; r++) { const y = G - 26 * z + r * 62 * z; ink([[-W * .2, y], [W * 1.2, y]], 4 * S, D("#7d756c"), false); for (let i = -1; i < 9; i++) { const x = i * 290 * z + (r * 110 % 230) * z + P(1); ink([[x, y], [x - 12 * z, y + 62 * z]], 4 * S, D("#7d756c"), false); } } else { const r = K.noise(31); for (let i = 0; i < 26; i++) { const x = (r() * 1.4 - .2) * W + P(1) * .4, y = G + r() * (H - G) * .9; if (p.inside) ink([[x, y], [x + 90 * z, y]], 4 * S, D("#8b7a62"), false); else ink([[x, y], [x + 8 * z, y - 15 * z], [x + 18 * z, y]], 4 * S, D("#5c6a44")); } } }
}
function weather(q, t) {
  const sky = q.sky; if (sky === "rain") { g.strokeStyle = "rgba(225,238,246,.5)"; g.lineWidth = 3 * S; g.lineCap = "round"; const r = K.noise(9); g.beginPath(); for (let i = 0; i < 130; i++) { const x = r() * W * 1.2, y = (r() * H + t * (1500 + 500 * r()) * S) % (H * 1.1); g.moveTo(x - y * .12, y); g.lineTo(x - y * .12 - 6 * S, y + 46 * S); } g.stroke(); }
  if (sky === "snow") { const r = K.noise(9); g.fillStyle = "rgba(255,255,255,.9)"; for (let i = 0; i < 110; i++) { const x = r() * W, v = 90 + 120 * r(), y = (r() * H + t * v * S) % H; g.beginPath(); g.arc((x + 30 * S * Math.sin(t + i)) % W, y, (3 + 5 * r()) * S, 0, 7); g.fill(); } }
  if (sky === "mist" || q.mist) for (const [y, a, v] of [[.52, .34, 22], [.66, .42, -16], [.8, .36, 28]]) { const G = g.createLinearGradient(0, (y - .1) * H, 0, (y + .1) * H); G.addColorStop(0, "rgba(236,240,238,0)"); G.addColorStop(.5, `rgba(236,240,238,${a})`); G.addColorStop(1, "rgba(236,240,238,0)"); g.fillStyle = G; g.fillRect(0, (y - .1) * H + Math.sin(t * .5 + v) * 14 * S, W, .2 * H); }
}
function bubble(b, a, t, c) {
  const o = K.vis(t, b.at, b.until); if (o <= 0) return; const { size, max, w, h } = cloudOf(b.text), z = pop(t - b.at) || .01, [x, y] = talks(a, { w, h }, c), q = box(-w / 2, -h / 2, w, h, 30 * S), mx = a.x + a.dir * 90 * a.u - x, my = a.y + 330 * a.u - y; g.save(); g.globalAlpha = o; g.translate(x, y); g.scale(z, z);
  if (my > h / 2 + 30 * S) { const px = clamp(mx, -w / 2 + 40 * S, w / 2 - 40 * S); q.moveTo(px - 20 * S, h / 2 - 3 * S); q.lineTo(px - 8 * a.dir * S, h / 2 + 44 * S); q.lineTo(px + 24 * S, h / 2 - 3 * S); }
  else { const k = Math.sign(mx) || 1, py = clamp(my, -h / 2 + 34 * S, h / 2 - 34 * S); q.moveTo(k * (w / 2 - 3 * S), py - 18 * S); q.lineTo(k * (w / 2 + 40 * S), py + 10 * S); q.lineTo(k * (w / 2 - 3 * S), py + 20 * S); }
  shape(q, null, 14 * S); shape(q, "#fffdf6", 0); g.shadowColor = "transparent"; K.plain(b.text, 0, 0, size, "#16120e", max); g.restore();
}
const LETTER = () => tall ? 43 : 38;                                             // the letters of a label: 2.2 percent of the height is the least one can read on a phone
function mark(x, y, dx, dy, s, col, t, a, b) {                                   // a paper label with a line to the thing
  const o = K.vis(t, a, b); if (o <= 0) return; const size = LETTER(), w = K.wide(s, size, 700) + 44 * S, h = 66 * S, X = clamp(x + dx * S, w / 2 + 16 * S, W - w / 2 - 16 * S), Y = clamp(y + dy * S, h / 2 + 16 * S, H * (tall ? .74 : .97) - h / 2), k = pop(t - a) || .01;
  g.save(); g.globalAlpha = o; ink([[x, y], [mix(x, X, clamp(k)), mix(y, Y, clamp(k))]], 7 * S, INK, false); shape(oval(x, y, 9 * S), col, 5 * S); g.translate(X, Y); g.scale(k, k); shape(box(-w / 2, -h / 2, w, h, 9 * S), "#fff8e6", 7 * S); K.plain(s, 0, 2 * S, size, "#1a140e", 0); g.restore();
}
// --- who stands where, without drawing it. The cameraman and the words need it before anything is drawn ---
function spot(c, s, i, t) {                                                      // the middle of a person, the ground under him, and his size
  const n = c.n || 1, back = n > 1 ? i % 3 : 0, k = U() * (c.size || 1) * (1 - back * .1) * (c.back ? .72 : 1), G = GY(); if (c.base) { const q = upon(c, i, t); return { k, X: q.X, y0: q.Y, o: q.o }; }
  return { k, X: inside(s, (s.x + (n > 1 ? (i / (n - 1) - .5) * (c.spread || .5) : 0)) * W, k, t), y0: Math.max(G - 22 * S, G + (n > 1 ? 16 : 0) * S - back * 19 * S - (c.back ? 22 : 0) * S) - (c.y || 0) * H, o: 1 };
}
const waits = (c, s, X, k) => { const r = (FACE[c.who]?.[2] || 245) * k; return !c.base && !s.flat && s.go === "stand" && (X + r < 6 * S || X - r > W - 6 * S); };      // he stands outside, before he comes in
const mid = c => Math.round(((c.n || 1) - 1) / 2);                               // a label of a crowd points at the one in its middle
const FACE = { emu: [112, 850, 324, 970], goose: [96, 296, 258, 414], sheep: [100, 130, 214, 250] }, TRUNK = { emu: [-314, 0, 215, 720], goose: [-178, 0, 236, 330], sheep: [-176, 0, 176, 240] };      // measured from behind to the front, from the ground up
const REACH = { out: 345, point: 368, carry: 322, wave: 290, aim: 486 }, BRIM = { straw: 290, bicorne: 302, slouch: 262 }, HELD = { spear: 268, torch: 268, fork: 292, rifle: 300, flag: 505 };      // how far a hand comes out in front, a hat at the back, and what he holds
function folk(q, t, b) {
  const all = []; for (const c of q.cast || []) { const s = state(c, t), n = c.n || 1, eats = c.acts.some(a => a.do === "peck" && t >= a.at && t < a.at + (a.for || .9)); if (s.o < .3) continue;
    for (let i = 0; i < n; i++) { const { k, X, y0, o } = spot(c, s, i, t); if (o < .3 || waits(c, s, X, k)) continue; const man = !FACE[c.who], z = c.who === "goose" ? k * .92 : k, sy = man ? (b["p" + c.id + i] ||= looks(c, i)).sy : 1, wide = { shrug: 316, up: 276 }[s.arm] || 0;
      const put = ([a, lo, e, hi]) => [X + (s.dir > 0 ? a : -e) * z, y0 - (hi * sy + s.y) * z, X + (s.dir > 0 ? e : -a) * z, y0 - (lo * sy + s.y) * z];
      if (s.flat) { all.push({ c, i, s, u: z, face: put([330, 90, 690, 420]), head: put([280, 60, 700, 560]), body: put([0, 0, 760, 330]), tip: { ...tip(c.who, X + 480 * z * s.dir, y0, z, { ...s, y: 0 }, .62) }, still: s.go === "stand" }); continue; }
      all.push({ c, i, s, u: z, face: put(FACE[c.who] ? eats && c.who === "emu" ? [240, 40, 520, 330] : FACE[c.who] : [-150, 485, 215, 800]), head: put(man ? [-(BRIM[(WEAR[c.wear] || {}).hat] || 252), 480, 194, (WEAR[c.wear] || {}).hat === "slouch" ? 1030 : 985] : FACE[c.who]), body: put(man ? [-Math.max(168, wide, s.arm === "aim" ? 0 : HELD[s.hold] || 0), 0, Math.max(200, wide, REACH[s.arm] || 0), 500] : TRUNK[c.who]), tip: tip(c.who, X, y0, z, s, sy), still: s.go === "stand" && !s.spin }); } }
  return all;
}
const rows = (s, size, max) => Math.max(1, Math.ceil(K.wide(s, size, 700) * 1.08 / max));
const roofs = sh => (sh.heads || []).map(h => ({ a: h.at, b: h.until ?? 1e9, y: tall ? H * .13 + (rows(h.text, 84, W * .88) * 47 + 14) * S : 134 * S, r: tall ? W : Math.min(W * .8, K.wide(h.text, 60, 700)) + 80 * S }));      // how far down a title comes
const cloudOf = s => { const size = tall ? 43 : 40, max = (tall ? .52 : .3) * W, n = rows(s, size, max); return { size, max, w: Math.min(max, K.wide(s, size, 700)) + 56 * S, h: (n * size * 1.18 + 44) * S }; };                           // the size of a bubble
function framed(q, d, sh, b) {                                                   // the cameraman: whoever stands in the picture is whole at the sides, and his hat is under the title
  if (b.cam) return b.cam; if (q.look) { let v = { x: .5, y: .5, w: 1 }; return b.cam = (q.camera?.length ? q.camera : [{}]).map((c, j) => ({ ...(v = { x: c.x ?? v.x, y: c.y ?? v.y, w: c.w ?? v.w }), at: j ? c.at : 0, for: j ? c.for || 1.2 : 0 })); }      // in the strong looks the writer holds the camera
  const keys = [], top = roofs(sh); let v = { x: .5, y: .5, w: 1 };
  for (const [j, c] of (q.camera?.length ? q.camera : [{}]).entries()) { const w = clamp(c.w ?? v.w, .25, 1); v = { x: clamp(c.x ?? v.x, w / 2, 1 - w / 2), y: clamp(c.y ?? v.y, w / 2, 1 - w / 2), w }; keys.push({ ...v, at: j ? c.at : 0, for: j ? c.for || 1.2 : 0 }); }
  keys.forEach((c, j) => {
    const to = keys[j + 1]?.at ?? d, from = Math.min(c.at + c.for, Math.max(c.at, to - .5)), seen = new Map(), n = Math.max(2, Math.ceil((to - from) / .25)), sees = (a, e) => e > (c.x - c.w / 2) * W && a < (c.x + c.w / 2) * W; let life = 0;
    for (let i = 0; i <= n; i++) { const t = mix(from, to, i / n), men = folk(q, t, b); if (men.some(f => !(f.still && (f.c.n || 1) < 5) && sees(f.body[0], f.body[2])) || (q.props || []).some(p => { const L = lay(p, t), r = L.half || 90 * L.u0; return L.o > .3 && sees(L.X - r, L.X + r); })) life = 1; for (const f of men) if (f.still && (f.c.n || 1) < 5) {                                              // of a big crowd one never sees all
      const m = seen.get(f.c.id + f.i) || { id: f.c.id, l: 9, r: -9, top: 9, foot: 0, n: 0 }; m.l = Math.min(m.l, Math.min(f.head[0], f.body[0]) / W); m.r = Math.max(m.r, Math.max(f.head[2], f.body[2]) / W); m.top = Math.min(m.top, (f.head[1] + f.s.y * f.u) / H); m.foot = Math.max(m.foot, f.body[3] / H); m.n++; seen.set(f.c.id + f.i, m); } }
    for (const p of q.props || []) if (p.load && DECK[p.what] && seen.has(p.load[0].id + "0") ) { const m = seen.get(p.load[0].id + "0"), L = lay(p, to); m.l = Math.min(m.l, (L.X - L.half) / W); m.r = Math.max(m.r, (L.X + L.half) / W); }      // who rides is shown with all of the truck
    const all = [...seen.values()].filter(m => m.n > 1).map(m => ({ ...m, part: (Math.min(m.r, c.x + c.w / 2) - Math.max(m.l, c.x - c.w / 2)) / (m.r - m.l) })), part = (m, x, w) => (Math.min(m.r, x + w / 2) - Math.max(m.l, x - w / 2)) / (m.r - m.l); let mine = all.filter(m => m.part >= .35), rest = all.filter(m => m.part > 0 && m.part < .35);
    if (!mine.length) { mine = rest.filter(m => m.part >= .12); rest = rest.filter(m => m.part < .12); }                                                           // a view between two people shows them both
    if (!mine.length && !life) { mine = all; rest = []; }                                                                                                                         // a view of nothing at all shows who is there
    if (!mine.length) { const lo = Math.max(0, ...rest.filter(m => m.l + m.r < 2 * c.x).map(m => m.r)), hi = Math.min(1, ...rest.filter(m => m.l + m.r > 2 * c.x).map(m => m.l)); if (rest.length && hi - lo > .25) { c.w = Math.min(c.w, hi - lo); c.x = clamp(c.x, lo + c.w / 2, hi - c.w / 2); } return; }
    let roof = tall ? .1 : .035; for (const h of top) if (h.a < to && h.b > from) roof = Math.max(roof, h.y / H + .01); for (const x of q.bubbles || []) if (x.at < to && (x.until ?? 1e9) > from && mine.concat(rest).some(m => m.id === x.who)) roof = Math.max(roof, (tall ? .15 : .02) + (cloudOf(x.text).h + 40 * S) / H);
    const G = GY() / H, floor = tall ? .775 : .94, stands = (G - c.y + c.w / 2) / c.w <= floor, most = tall ? 1.36 : 1.12, air = .02, x0 = c.x, w0 = c.w; let hat;
    for (let again = 0; again < 5; again++) {
      const L = Math.min(...mine.map(m => m.l)) - air, R = Math.max(...mine.map(m => m.r)) + air; hat = Math.min(...mine.map(m => m.top));
      c.w = clamp(Math.max(w0, R - L, stands ? (G - hat) / (floor - roof) : 0), .25, most);                                                                         // a view that shows the ground goes on showing it
      c.x = clamp(x0, Math.min(.5, c.w / 2), Math.max(.5, 1 - c.w / 2)); const lo = R - c.w / 2, hi = L + c.w / 2; if (lo > hi) c.x = (L + R) / 2; else { c.x = clamp(c.x, lo, hi); for (const m of rest) c.x = m.l + m.r > 2 * c.x ? Math.max(lo, Math.min(c.x, m.l - c.w / 2)) : Math.min(hi, Math.max(c.x, m.r + c.w / 2)); }
      c.x = clamp(c.x, Math.min(.5, c.w / 2 - .18), Math.max(.5, 1 - c.w / 2 + .18));
      const cut = all.filter(m => !mine.includes(m) && part(m, c.x, c.w) > .06); if (!cut.length || Math.max(R, ...cut.map(m => m.r + air)) - Math.min(L, ...cut.map(m => m.l - air)) > most) break; mine = mine.concat(cut); rest = rest.filter(m => !cut.includes(m));      // who cannot be left out comes in
    }
    if (c.w > 1) c.y = .5; c.y = Math.min(c.y, hat + c.w * (.5 - roof)); if (stands) c.y = Math.max(c.y, G - c.w * (floor - .5)); c.y = clamp(c.y, c.w / 2 - .18, 1 - c.w / 2 + .18);
  });
  return b.cam = keys;
}
const hits = (a, b, m = 0) => a[0] < b[2] + m && a[2] > b[0] - m && a[1] < b[3] + m && a[3] > b[1] - m;
function spots(q, d, sh, b) {                                                    // every label and bubble gets a place where it covers no face, no title and no other words. What the writer wished stays, if it is free
  if (b.spots) return b.spots; const out = b.spots = new Map(), T = [], top = roofs(sh), n = Math.max(4, Math.ceil(d / .2));
  for (let i = 0; i <= n; i++) { const t = d * i / n, v = view(q, t, b.cam), P = ([a, e, c, f]) => [(a - v.x * W) / v.w + W / 2, (e - v.y * H) / v.w + H / 2, (c - v.x * W) / v.w + W / 2, (f - v.y * H) / v.w + H / 2];
    T.push({ t, v, folk: folk(q, t, b).map(f => ({ id: f.c.id, i: f.i, c: f.c, tip: f.tip, face: P(f.face), head: P(f.head), body: P(f.body) })), where: Object.fromEntries((q.props || []).map(p => [p.id, lay(p, t)])), used: [], roof: Math.max(tall ? .12 * H : 0, ...top.filter(h => t >= h.a - .1 && t < h.b + .1).map(h => h.y)) }); }
  const words_ = [...(q.bubbles || []).map(x => ({ x, bubble: 1, on: x.who, ...cloudOf(x.text) })), ...(q.labels || []).slice().sort((a, z) => a.at - z.at).map(x => ({ x, on: x.on, w: K.wide(x.text, LETTER(), 700) + 44 * S, h: 66 * S }))];
  for (const x of words_) {
    x.T = T.filter(m => m.t >= x.x.at - .1 && m.t <= (x.x.until ?? d) + .1).map(m => { const f = typeof x.on === "string" && m.folk.find(f => f.id === x.on && f.i === mid(f.c)), L = !f && (typeof x.on === "string" ? m.where[x.on] : under(x.on[0] * W, x.on[1] * H, m.where)), p = f ? f.tip : L && !(L.o < .05) ? L : null; return p && { m, own: f, x: (p.x - m.v.x * W) / m.v.w + W / 2, y: (p.y - m.v.y * H) / m.v.w + H / 2, u: (p.u || U()) / m.v.w, dir: p.dir || 1 }; }).filter(p => p && p.x > -30 * S && p.x < W + 30 * S && p.y > -30 * S && p.y < H); if (!x.T.length) continue;
    const wish = x.bubble ? null : [x.x.dx ?? 130, x.x.dy ?? -60], set = x.bubble ? talks : stands, first = set(x.T[0], x, wish), wx = (first[0] - x.T[0].x) / S, wy = (first[1] - x.T[0].y) / S;
    const cost = (c, all) => { let sum = 0; for (const p of x.T) { const [X, Y] = set(p, x, c), B = [X - x.w / 2, Y - x.h / 2, X + x.w / 2, Y + x.h / 2]; let k = Y - x.h / 2 < p.m.roof ? 40 : 0; if (tall && Y + x.h / 2 > H * .735) k += 30;
      for (const f of p.m.folk) { if (hits(B, f.face, 12 * S)) k += 100; else if (hits(B, f.head)) k += 30; if (hits(B, f.body)) k += 8; if (f !== p.own) for (let i = 1; i < 8; i++) { const a = mix(p.x, X, i / 8), e = mix(p.y, Y, i / 8); if (a > f.face[0] && a < f.face[2] && e > f.face[1] && e < f.face[3]) { k += 40; break; } } }
      for (const e of p.m.used) if (hits(B, e, 10 * S)) k += 100; if (hits(B, [p.x, p.y, p.x, p.y], x.bubble ? 0 : 14 * S)) k += 25; sum += k + (all ? .02 * Math.hypot((X - p.x) / S - wx, (Y - p.y) / S - wy) + (x.bubble ? .06 : .012) * Math.hypot(X - p.x, Y - p.y) / S : 0); } return sum / x.T.length; };
    let best = wish, least = cost(wish) < 1 ? 0 : cost(wish, 1); if (least) for (let dx = -460; dx <= 460; dx += 46) for (let dy = -560; dy <= 200; dy += 40) { const k = cost([dx, dy], 1); if (k < least - .01) { least = k; best = [dx, dy]; } }
    out.set(x.x, best); for (const p of x.T) { const [X, Y] = set(p, x, best); p.m.used.push([X - x.w / 2, Y - x.h / 2, X + x.w / 2, Y + x.h / 2]); }
  }
  return out;
}
const stands = (p, x, [dx, dy]) => [clamp(p.x + dx * S, x.w / 2 + 16 * S, W - x.w / 2 - 16 * S), clamp(p.y + dy * S, x.h / 2 + 16 * S, H * (tall ? .74 : .97) - x.h / 2)];      // the middle of a label
const talks = (p, x, c) => c ? [clamp(p.x + c[0] * S, x.w / 2 + 20 * S, W - x.w / 2 - 20 * S), clamp(p.y + c[1] * S, x.h / 2 + 24 * S, H * .7)] : [clamp(p.x + p.dir * 190 * p.u, x.w / 2 + 20 * S, W - x.w / 2 - 20 * S), clamp(p.y - x.h / 2 - 10 * S, x.h / 2 + (tall ? H * .16 : 24 * S), H * .7)];      // and of a bubble
export const falls = left => Math.min(2.4, Math.max(.8, left - 1));                // when the spear falls, counted from the moment he lets go; film.py has the same line for the sound
function left(h, t, x, dir, k, ran, rest, u, G) {                                // what he let go of. After an escape a spear stands there alone, starts to wobble, falls and bounces twice
  const F = ran ? falls(rest) : .3, q = k - F; g.save(); g.translate(x, G + 14 * S); g.scale(u * dir, u);
  if (h === "spear" || h === "flag" || h === "fork") {
    const room = z => (z > 0 ? W - x : x) / u + z * dir * 219, z = ran ? room(ran) > 1040 || room(ran) > room(-ran) ? ran : -ran : -dir, w = clamp((q + .9) / .9);
    const f = q < 0 ? 3 * Math.sin(k * 26) * Math.exp(-k * 6) + (ran ? 5 * w * w * Math.sin(q * 15) : 0) : q < .4 ? 88 * (q / .4) ** 2 : 88 - (q < .56 ? 9 * Math.sin((q - .4) / .16 * PI) : q < .68 ? 3.5 * Math.sin((q - .56) / .12 * PI) : 0);
    at(-219, 0, q < 0 ? f : f * z * dir, () => { g.translate(-150, -966); held(h, t); });
  } else { const v = clamp(k / .34); at(-225, -430 + 390 * v * v, -84 * v, () => { g.translate(-142, -536); held(h, t); }); }
  g.restore();
}
const byTime = x => { for (const c of x || []) c.acts = (c.acts || []).slice().sort((a, b) => a.at - b.at); };
function ready(q) { if (q._ok) return; const all = {}; for (const c of [...(q.cast || []), ...(q.props || [])]) { c.acts = []; all[c.id] = c; } for (const c of Object.values(all)) if (c.on && all[c.on] && all[c.on] !== c && (!all[c.on].who || SHOTS[c.what])) { c.base = all[c.on]; (c.base.load ||= []).push(c); } for (const a of q.acts || []) all[a.who]?.acts.push(a); byTime(q.cast); byTime(q.props); Object.defineProperty(q, "_ok", { value: 1 }); }
function view(q, t, cam) {                                                            // the same words as for a photo: middle x, y and the part w that one sees
  let v = { x: .5, y: .5, w: 1, ...((cam || q.camera)?.[0] || {}) }; for (const c of (cam || q.camera || []).slice(1)) if (t >= c.at) { const k = io((t - c.at) / (c.for || 1.2)); v = { x: mix(v.x, c.x ?? v.x, k), y: mix(v.y, c.y ?? v.y, k), w: mix(v.w, c.w ?? v.w, k) }; }
  if (cam) return v; const w = clamp(v.w, .25, 1); return { x: clamp(v.x, w / 2, 1 - w / 2), y: clamp(v.y, w / 2, 1 - w / 2), w };
}
export function stage(t, d, q, b, sh) {
  if (q.look) return strong(t, d, q, b, sh); begin(); ready(q); const own = q.type === "stage", v = view(q, t, own && framed(q, d, sh, b)), at_ = own && spots(q, d, sh, b), where = {}, talk = q.talk === false ? "" : q.talk || (q.cast || []).find(c => c.who === "hero")?.id;
  const jolt = Math.max(0, ...(q.acts || []).filter(a => a.do === "honk" && t >= a.at || a.do === "drop" && t >= a.at + .45).map(a => Math.exp(-(t - a.at - (a.do === "drop" ? .45 : 0)) * 8))) * 9 * S * Math.sin(t * 88);
  g.save(); g.translate(W / 2 + jolt, H / 2); g.scale(1 / v.w, 1 / v.w); g.translate(-v.x * W, -v.y * H); place(q, t, v.x); const G = GY(), u = U();
  const row = (q.cast || []).map(c => [c, state(c, t)]).sort((a, z) => (a[0].back ? 0 : 1) - (z[0].back ? 0 : 1) || (a[0].who === "hero") - (z[0].who === "hero"));
  const one = ([c, s]) => {
    for (const [h, x, dir, a, ran] of s.drops) left(h, t, x * W, dir, t - a, ran, d - a, u, G);
    const n = c.n || 1; for (let i = n - 1; i >= 0; i--) {
      const p = b["p" + c.id + i] ||= looks(c, i), { k, X, y0, o } = spot(c, s, i, t), si = { ...s, o: own && waits(c, s, X, k) ? 0 : s.o * o, ph: s.ph + (n > 1 ? i * 1.9 : 0) };      // who waits outside is not drawn: the camera may show a little more than the stage
      if (si.o <= 0) continue; if (!c.y && !c.base && s.y < (s.flat ? 200 : 90)) { g.fillStyle = "rgba(20,16,10,.2)"; g.beginPath(); g.ellipse(X + (s.flat ? 400 * k * s.dir : 0), y0 + 2 * S, (c.who === "goose" ? 120 : s.flat ? 520 : 150) * k, 15 * k, 0, 0, 7); g.fill(); }
      const w = c.who === "goose" ? goose(c, t, si, X, y0, k * .92) : c.who === "sheep" ? sheep(c, t, si, X, y0, k) : c.who === "emu" ? emu(c, t, si, X, y0, k, p.seed + i * .37) : person(c, t, sh, c.id === talk && i === 0, p, si, X, y0, k); if (i === mid(c)) where[c.id] = { ...w, o: si.o };
    }
    if (s.go === "run") for (let i = 0; i < 6; i++) { const k = ((t * 2.4 + i / 6) % 1), x = s.x * W - s.dir * (40 + 150 * k) * S; g.globalAlpha = 1 - k; shape(oval(x, G - (8 + 40 * k + i % 3 * 12) * S, (8 + 20 * k) * S), "#ebe8e0", 3 * S, "#8a867c"); g.globalAlpha = 1; }
  };
  const inside_ = c => c.base && DECK[c.base.what]?.[4]; for (const p of (q.props || []).filter(p => !front(p))) { for (const r of row) if (r[0].base === p && inside_(r[0])) one(r); where[p.id] = prop(p, t); }
  for (const r of row) if (!inside_(r[0]) || front(r[0].base)) one(r);
  for (const a of (q.acts || []).filter(a => a.do === "flee" && t >= a.at + SPOT && t < a.at + SPOT + .94)) { const c = q.cast.find(c => c.id === a.who), s = state(c, a.at), k = (t - a.at - SPOT) / .94; for (let i = 0; i < 7; i++) { g.globalAlpha = 1 - k * k; shape(oval((s.x - s.dir * i * .035 * (tall ? 1.6 : 1)) * W, G - (14 + i % 3 * 24 + 60 * k) * S, (22 + 7 * i) * (.4 + k) * S), "#ebe8e0", 4 * S, "#8a867c"); } g.globalAlpha = 1; }
  for (const p of (q.props || []).filter(front)) where[p.id] = prop(p, t); g.restore();
  if (!PLACE[q.place]?.inside) weather(q, t); const X = p => ({ x: (p.x - v.x * W) / v.w + W / 2, y: (p.y - v.y * H) / v.w + H / 2, u: (p.u || u) / v.w, dir: p.dir || 1 });
  for (const a of (q.acts || []).filter(a => a.do === "honk" && t >= a.at && t < a.at + .8)) { const w = where[a.who]; if (!w) continue; const p = X(w), k = pop(t - a.at), size = (a.small ? 54 : tall ? 120 : 124); g.save(); g.globalAlpha = 1 - clamp((t - a.at - .6) / .2); g.translate(clamp(p.x - p.dir * 60 * p.u, W * (tall ? .24 : .12), W * (tall ? .76 : .88)), Math.max(H * (tall ? .2 : .13), a.small ? p.y - 96 * S : Math.min(p.y - 96 * S, p.y - (tall ? 610 : 340) * p.u))); g.rotate(-.12 * p.dir); g.scale(k, k); K.loud(a.small ? "honk." : "HONK!", size); g.restore(); }
  for (const x of q.bubbles || []) if (where[x.who]?.o > 0) bubble(x, X(where[x.who]), t, at_ && at_.get(x));
  for (const l of q.labels || []) { const p = typeof l.on === "string" ? where[l.on]?.o > .05 && X(where[l.on]) : X(under(l.on[0] * W, l.on[1] * H, where)); if (p && p.x > -30 * S && p.x < W + 30 * S && p.y > -30 * S && p.y < H) mark(p.x, p.y, ...((at_ && at_.get(l)) || [l.dx ?? 130, l.dy ?? -60]), l.text, K.tone(l.tone), t, l.at, l.until); }
}

// --- the strong looks: "bright", "painted" and "paper" (world.js). Everything stands in one row from far to near, also every single walnut, and the size of the picture is the writer's ---
const into = (c, f) => { const was = g; g = c; try { return K.into(c, f); } finally { g = was; } };
function strong(t, d, q, b, sh) {
  begin(); ready(q); const cam = framed(q, d, sh, b), v = view(q, t, cam), at_ = spots(q, d, sh, b), where = {}, talk = q.talk === false ? "" : q.talk || (q.cast || []).find(c => c.who === "hero")?.id, G = GY(), items = [], hops = (q.acts || []).filter(a => a.do === "dive").map(a => a.at + DIVE);      // when he lands, all the small things jump
  for (const c of q.cast || []) { const s = state(c, t), n = c.n || 1, come = c.acts.filter(a => a.do === "enter" && t >= a.at).at(-1), up = come ? 1 - pop((t - come.at) * 1.3) : 0; if (come && s.o > 0) s.o = 1; for (let i = 0; i < n; i++) {      // who comes jumps up from behind his thing, he is never a ghost
    const p = b["p" + c.id + i] ||= looks(c, i), { k, X, y0: y1, o } = spot(c, s, i, t), y0 = y1 + (c.base ? up * 420 * k : 0), si = { ...s, o: 1, ph: s.ph + (n > 1 ? i * 1.9 : 0) }, z = c.who === "goose" ? k * .92 : k; if (s.o * o <= 0) continue; const f = s.flat;
    items.push({ id: i === mid(c) ? c.id : "", what: c.who, who: c, s, X, Yg: y0, ground: c.base ? lay(c.base, t).Y - (DECK[c.base.what]?.[4] ? 1 : -1) : y0, u: z, o: s.o * o, flat: f, mid: f ? 420 * s.dir : 0, foot: f ? 430 : 150, box: f ? [s.dir > 0 ? -260 : -1160, -900, 1420, 1080] : [-560, -1120, 1120, 1180], air: s.y * z,
      draw: c2 => { const go = () => { const w = c.who === "goose" ? goose(c, t, si, X, y0, z) : c.who === "sheep" ? sheep(c, t, si, X, y0, k) : c.who === "emu" ? emu(c, t, si, X, y0, k, p.seed + i * .37) : person(c, t, sh, c.id === talk && i === 0, p, si, X, y0, k); if (i === mid(c)) where[c.id] = { ...w, o: si.o }; }; c2 ? into(c2, go) : 0; } }); } }
  for (const p0 of q.props || []) for (const p of p0.n > 1 && p0.what !== "wall" ? Array.from({ length: p0.n }, (_, i) => poured(p0, i)) : [p0]) {
    const L = lay(p, t), [half, high] = [L.wide, L.high + 10]; if (p !== p0) { where[p0.id] ||= { ...lay(p0, t) }; if (t < Math.min(...p.acts.map(a => a.at)) && p.acts.length) continue; } else where[p.id] = L; if (L.o <= 0) continue; const z = L.u0 * L.z;
    const base = G - (p.y || 0) * H; items.push({ id: p.id, what: p.what, prop: p, L, X: L.X, Yg: L.Y, ground: (p.y || 0) > .12 && !p.base ? G : p.acts.some(a => a.do === "drop") ? base : L.Y, u: z, o: L.o, small: half < 60, mid: 0, foot: half * .9, turn: L.turn, box: [-half * 1.25 - 60, -high - 60, half * 2.5 + 200, high + 110], hop: half < 60 ? hops.reduce((a, h) => a + (t > h ? 95 * Math.exp(-(t - h) * 5) * Math.abs(Math.sin((t - h) * 11 + L.X)) * z : 0), 0) : 0, draw(c2) { if (c2) into(c2, () => { g.save(); if (q.look !== "paper") g.translate(0, -this.hop); prop(p, t); g.restore(); }); } });
  }
  items.sort((a, z) => a.ground - z.ground);
  if (q.look !== "bright") { const X = { g, W, H, S, K, q, t, d, b, sh, items, GY: G, unit: U() * 1.15, flat: () => { g.save(); g.translate(W / 2, H / 2); g.scale(1 / v.w, 1 / v.w); g.translate(-v.x * W, -v.y * H); place(q, t, v.x); g.restore(); } }, own = (q.look === "paper" ? WORLD.paper : WORLD.painted)(X); for (const it of items) if (where[it.id]) { const w = where[it.id], P = own.place(it), k = P.m; where[it.id] = { ...w, x: P.x + (w.x - it.X) * k, y: P.y + (w.y - it.Yg) * k, u: (w.u || U()) * k, seen: 1 }; } signs(q, t, where, at_, p => p.seen ? { ...p, dir: p.dir || 1 } : p); return; }
  const jolt = Math.max(0, ...(q.acts || []).filter(a => a.do === "dive" && t >= a.at + DIVE).map(a => Math.exp(-(t - a.at - DIVE) * 7))) * 16 * S * Math.sin(t * 70);
  g.save(); g.translate(W / 2, H / 2 + jolt); g.scale(1 / v.w, 1 / v.w); g.translate(-v.x * W, -v.y * H); sunny(q, t, v.x, Math.min(G - 26 * S, ...items.filter(i => i.what === "gate").map(i => i.ground - 4 * S))); for (const it of items) { if (it.what !== "gate") { g.fillStyle = "rgba(60,30,20,.3)"; g.beginPath(); g.ellipse(it.X + it.mid * it.u + (it.small ? 6 : 26) * it.u, it.ground + 4 * S, it.foot * 1.12 * it.u, (it.small ? 10 : 24) * it.u, 0, 0, 7); g.fill(); } const dv = it.s?.flat && (q.acts || []).find(a => a.who === it.id && a.do === "dive"); if (dv && t < dv.at + DIVE) thump(it, t - dv.at); g.save(); g.globalAlpha *= it.o; if (it.id && it.who?.who === "hero") halo(it); it.draw(g); g.restore(); if (it.what === "gate") haze(v); }
  g.restore(); weather(q, t); signs(q, t, where, at_, p => ({ x: (p.x - v.x * W) / v.w + W / 2, y: (p.y - v.y * H) / v.w + H / 2, u: (p.u || U()) / v.w, dir: p.dir || 1 }));
}
function signs(q, t, where, at_, X) {
  for (const x of q.bubbles || []) if (where[x.who]?.o > 0) bubble(x, X(where[x.who]), t, at_ && at_.get(x));
  for (const l of q.labels || []) { const p = typeof l.on === "string" ? where[l.on]?.o > .05 && X(where[l.on]) : X(under(l.on[0] * W, l.on[1] * H, where)); if (p && p.x > -30 * S && p.x < W + 30 * S && p.y > -30 * S && p.y < H) mark(p.x, p.y, ...((at_ && at_.get(l)) || [l.dx ?? 130, l.dy ?? -60]), l.text, K.tone(l.tone), t, l.at, l.until); }
}
function sunny(q, t, cx, top) {                                                       // a clear bright day: a strong sky with rays of the sun, large clouds, a warm ground
  if ((q.sky || "day") !== "day" || PLACE[q.place]?.inside) return place(q, t, cx); const G = GY(), P = k => (.5 - cx) * W * k, z = S;
  if (q.place && !["city", "wall", "blank"].includes(q.place)) { place(q, t, cx); return; } const v = g.createLinearGradient(0, 0, 0, G); v.addColorStop(0, "#1f9be6"); v.addColorStop(1, "#c9f0ff"); g.fillStyle = v; g.fillRect(-W * .3, -H * .3, W * 1.6, H * 1.6);
  g.save(); g.translate(W * .5 + P(.1), H * .46); g.rotate(t * .06); g.fillStyle = "rgba(255,255,255,.2)"; for (let i = 0; i < 14; i++) { g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, H, i * PI / 7, i * PI / 7 + PI / 14); g.fill(); } g.restore();
  for (const [x, y, k] of [[.14, .2, 1.9], [.86, .3, 2.2], [.6, .06, 1.4]]) for (const [dy, c] of [[14, "#a9dcf5"], [0, "#ffffff"]]) cloud(x * W + t * 8 * S + P(.08), y * H + dy * z, k * z, c);
  shape(box(-W * .4, top, W * 1.8, H * 1.2, 0), "#bd8c55", 8 * S, INK); const r = K.noise(12), row = i => top + 5 * S + ((i / 12) ** 1.55) * (H * .5), wide = i => .62 + 1.75 * (row(i) - top) / (H * .5); for (let j = 0; j < 14; j++) for (let i = -9; i < 10; i++) { const y1 = row(j), y2 = row(j + 1), f1 = wide(j), f2 = wide(j + 1), o = j % 2 ? .5 : 0, c = W / 2 + P(1.2), m = 7 * S * f1, X = (i, f) => c + (i + o) * 168 * z * f, col = ["#ecc48c", "#e6b97c", "#f1cd9a", "#dfb074"][Math.floor(r() * 4)]; if (X(i + 1, f2) < -W * .3 || X(i, f1) > W * 1.3) continue; shape(poly([[X(i, f1) + m, y1 + m * .6], [X(i + 1, f1) - m, y1 + m * .6], [X(i + 1, f2) - m, y2 - m * .6], [X(i, f2) + m, y2 - m * .6]]), col, 9 * S * f1, col); }
}
const haze = v => { g.fillStyle = "rgba(255,240,196,.16)"; g.fillRect((v.x - v.w) * W, -H * .5, W * v.w * 2, GY() - 22 * S + H * .5); };      // what stands in front comes out of the picture
function halo(it) {                                                              // a white edge around him, so that he stands out from everything
  const r = 13 * S, [m, c] = HALO(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = "source-over"; c.clearRect(0, 0, m.width, m.height); c.setTransform(g.getTransform()); it.draw(c); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = "source-in"; c.fillStyle = "#fffdf4"; c.fillRect(0, 0, m.width, m.height); g.save(); g.setTransform(1, 0, 0, 1, 0, 0); for (let i = 0; i < 20; i++) g.drawImage(m, Math.cos(i * PI / 10) * r, Math.sin(i * PI / 10) * r); g.restore();
}
const HALO = () => { if (HALO.w !== W || HALO.h !== H) { const c = new OffscreenCanvas(W, H); HALO.w = W; HALO.h = H; HALO.c = [c, c.getContext("2d")]; } return HALO.c; };
function thump(it, u) {                                                          // lines of speed while he flies
  const X = it.X, Y = it.ground, k = it.u, dir = it.s.dir; for (let i = 0; i < 5; i++) { const y = Y - (300 + i * 120) * k, x = X - dir * (330 + 60 * (i % 2)) * k; g.globalAlpha = 1 - u / DIVE; ink([[x, y + 60 * k], [x - dir * (240 + 50 * (i % 3)) * k, y + 170 * k]], 15 * k, "#ffffff", false); g.globalAlpha = 1; }
}

// --- faults of the stage that a program can measure. Only what is surely wrong: a measured fault always goes back to the Animator ---
const WATER = { sea: 170, shore: 210, venice: 90 }, EDGE = { hills: 300, camp: 300, farm: 300, mountains: 420, ice: 420, dunes: 170, desert: 170, field: 200, forest: 200, wall: 270 };      // how high over the ground the water ends, and how high land can lie behind the people. Above it is only sky
const SINKS = new Set("house tent table throne grave tree wheat bush post fence gun truck train cart wagon gate wall sign fire barrel crate chest".split(" ")), FIRM = new Set([...SINKS, "ship", "block"]), LOW = new Set("barrel crate sack opensack chest table cart bucket suitcase cat".split(" "));
export function wrong(q, d, sh, b) {
  begin(); ready(q); const found = new Set(), hit = new Map(), n = Math.max(6, Math.ceil(d / .25)), cam = framed(q, d, sh, b), z = S * (tall ? .95 : 1), G = GY(), water = WATER[q.place], open = q.place === "sea", props = q.props || [];
  const busy = (c, t) => c.acts.some(a => t >= a.at - .02 && t < a.at + (a.for ?? { drop: .45, move: 1.4, pop: .5, fall: .6, build: 3, rise: 1, ride: 1.4 }[a.do] ?? .4) + .1 && a.do && a.do !== "shake"), count = (k, say) => { const x = hit.get(k) || { n: 0, say }; x.n++; hit.set(k, x); };
  for (let i = 1; i < n; i++) {
    const t = d * i / n, v = view(q, t, cam), sees = (l, o, r, u) => { const X = x => (x - v.x * W) / v.w + W / 2, Y = y => (y - v.y * H) / v.w + H / 2; return X(r) > 0 && X(l) < W && Y(u) > 0 && Y(o) < H * (tall ? .74 : 1); };
    const lays = new Map(props.map(p => [p, lay(p, t)])), box_ = L => [L.X - L.half, L.y, L.X + L.half, L.Y];
    const held = (X, Y, half, me) => props.some(p => { const L = lays.get(p); return p !== me && !SHOTS[p.what] && L.o > .3 && Math.abs(L.X - X) < L.half + half * .5 && Y > L.y - .06 * H && Y < L.Y + .06 * H; });      // something is there under him, or he is in it
    const ends = Math.max(EDGE[q.place] || 26, water || 0) * z + 26 * S, sky = Y => PLACE[q.place]?.ground && Y < G - ends;
    for (const f of folk(q, t, b)) {
      const { c, s, u, i: k } = f; if (c.base || c.who === "goose" || !f.still || s.y > 5 || s.o < .5 || busy(c, t) || !sees(...f.body)) continue; const X = (f.body[0] + f.body[2]) / 2, Y = spot(c, s, k, t).y0;
      if (held(X, Y, 120 * u, null)) continue; if (open && !c.y) count(`w${c.id}`, `${c.id} stands on open water. Put him on a thing that floats ("on": the id of the ship), or use the place "shore"`); else if (k === mid(c) && c.y && sky(Y)) count(`a${c.id}`, `${c.id} stands in the sky, on nothing. Take "y" away, or put him on a thing with "on"`);
    }
    for (const p of props) {
      const L = lays.get(p); if (p.base || L.o < .5 || L.z < .5 || busy(p, t) || !sees(...box_(L))) continue; const up = p.acts.some(a => a.do === "rise" && t >= a.at), Y = L.Y - (p.front ? 40 * S : 0);
      if (p.what === "ship" && !up && PLACE[q.place]?.ground && Y < G - (water || 26) * z - .03 * H && !held(L.X, Y, L.half, p)) count(`s${p.id}`, `the ship ${p.id} hangs in the sky${water ? `, over the water. Its "y" is at most ${(water * z / H).toFixed(2)}${tall ? ' in the upright picture: give it "tall": {"y": ...}' : ""}` : `. Take its "y" away`}`);
      else if (open && SINKS.has(p.what) && Y > G - 40 * S && !p.acts.some(a => ["drop", "move", "fall"].includes(a.do)) && !held(L.X, Y, L.half, p)) count(`w${p.id}`, `the ${p.what} ${p.id} stands on open water. Put it on the ship with "on", or use the place "shore"`);
      else if (FIRM.has(p.what) && p.what !== "ship" && !up && !(PLACE[q.place]?.inside && p.what === "sign") && sky(Y) && !held(L.X, Y, L.half, p)) count(`a${p.id}`, `the ${p.what} ${p.id} hangs in the air, on nothing. Take its "y" away, or put it on a thing with "on"`);
    }
    const homes = props.filter(p => p.what === "house" && !p.base && !p.y && !p.acts.length).map(p => [p, lays.get(p)]).filter(([, L]) => L.o > .5 && sees(...box_(L)));
    for (const [h, L] of homes) { const top = L.Y - L.y, say = (id, what) => count(`h${id}`, `the ${what} ${id} is higher than the house ${h.id}. Make the house larger (a man is as high as a house of "size" 2) or the ${what} smaller`);
      for (const p of props) { const M = lays.get(p); if (LOW.has(p.what) && !p.base && !p.y && !p.front && M.o > .5 && !busy(p, t) && sees(...box_(M)) && M.Y - M.y > top * 1.03) say(p.id, p.what); }
      for (const f of folk(q, t, b)) if (["sheep", "goose"].includes(f.c.who) && !f.c.base && !f.c.y && f.still && f.i === 0 && sees(...f.body) && f.body[3] - f.tip.y > top * 1.03) say(f.c.id, f.c.who); }
  }
  for (const x of hit.values()) if (x.n >= 2) found.add(x.say); return [...found];
}

// --- the map: real coasts, drawn as on old paper ---
function globe(q, t) {                                                           // which part of the world one sees at this moment, and where a place lies in the picture
  const v = { ...q.view }; for (const m of q.moves || []) if (t >= m.at) { const k = io((t - m.at) / (m.for || 1.6)); for (const n of ["lon", "lat", "span"]) v[n] = mix(v[n], m[n] ?? v[n], k); }
  const z = W / v.span / (tall ? 1 : 1.6), c = Math.cos(v.lat * PI / 180), ky = z / c; return { v, ky, P: ([lo, la]) => [(lo - v.lon) * z + W / 2, (v.lat - la) * ky + H * (tall ? .46 : .5)] };
}
const near = (lo, by) => Math.abs(lo - by) <= 180 ? lo : lo - 360 * Math.round((lo - by) / 360), way = (pts, v) => { let by = v.lon; return pts.map(([lo, la]) => [by = near(lo, by), la]); };      // over the 180th meridian the short way
const seenAt = ([x, y]) => x > 8 * S && x < W - 8 * S && y > 8 * S && y < H - 8 * S;     // a place outside the picture gets no name
function walks(w, t, v, P) {                                                      // where the man on the map stands
  const p = way(w.pts, v).map(P), k = clamp((t - w.at) / (w.for || 2)), n = p.length - 1, i = Math.min(n - 1, Math.floor(k * n)), a = p[i], e = p[i + 1] || a, u = k * n - i, z = (w.size || .3) * S;
  return { k, z, dir: e[0] >= a[0] ? 1 : -1, x: clamp(mix(a[0], e[0], u), 190 * z, W - 190 * z), y: clamp(mix(a[1], e[1], u), Math.min(1060 * z, H - 20 * S), H - 20 * S) };
}
function names(q, d, sh, b) {                                                    // every name finds a place around its point where it covers no other name, no title, no point and not the man. What the writer wished stays, if it is free
  if (b.names) return b.names; const out = b.names = new Map(), top = roofs(sh), n = Math.max(4, Math.ceil(d / .2)), all = (q.spots || []).filter(s => s.text), T = [];
  for (let i = 0; i <= n; i++) { const t = d * i / n, { v, P } = globe(q, t), w = q.walker && t >= (q.walker.show ?? 0) && walks(q.walker, t, v, P);
    T.push({ t, at: new Map((q.spots || []).filter(s => t >= s.at - .1 && t <= (s.until ?? d) + .1).map(s => [s, P([near(s.lon, v.lon), s.lat])]).filter(x => seenAt(x[1]))), man: w && [w.x - 170 * w.z, w.y - 985 * w.z, w.x + 170 * w.z, w.y], used: [], heads: top.filter(h => t >= h.a - .1 && t < h.b + .1).map(h => [0, 0, h.r, h.y]) }); }
  for (const s of all.sort((a, z) => String(z.text).length - String(a.text).length || a.at - z.at)) {
    const x = { w: K.wide(s.text, LETTER(), 700) + 44 * S, h: 66 * S }, mine = T.filter(m => m.at.has(s)).map(m => ({ m, x: m.at.get(s)[0], y: m.at.get(s)[1] })), wish = [s.dx ?? 90, s.dy ?? -50]; if (!mine.length) continue;
    const cost = c => { let sum = 0; for (const p of mine) { const [X, Y] = stands(p, x, c), B = [X - x.w / 2, Y - x.h / 2, X + x.w / 2, Y + x.h / 2]; for (const e of p.m.heads) if (hits(B, e)) sum += 60; if (p.m.man && hits(B, p.m.man)) sum += 30; for (const e of p.m.used) if (hits(B, e, 8 * S)) sum += 100; for (const [o, [a, e]] of p.m.at) if (hits(B, [a, e, a, e], 13 * S)) sum += o === s ? 25 : 40; } return sum / mine.length; };
    let best = wish, least = cost(wish); if (least >= 1) { const a = x.w / 2 / S + 34, e = 67; for (const r of [1, 1.7, 2.6, 3.8]) for (const [i, k] of [[1, -1], [-1, -1], [1, 1], [-1, 1], [0, -1], [0, 1], [1, 0], [-1, 0]]) { const c = [i * (a + (r - 1) * 90), k * e * r], v = cost(c) + r * .3; if (v < least - .01) { least = v; best = c; } } }
    out.set(s, best); for (const p of mine) { const [X, Y] = stands(p, x, best); p.m.used.push([X - x.w / 2, Y - x.h / 2, X + x.w / 2, Y + x.h / 2]); }
  }
  return out;
}
export function map(t, d, q, b, sh) {
  begin(); const { v, P, ky } = globe(q, t), names_ = names(q, d, sh, b), half = v.span * (tall ? .6 : .95), hl = H / ky * .6;
  g.fillStyle = "#8fb4bd"; g.fillRect(0, 0, W, H); for (let r = 0; r < 14; r++) for (let i = 0; i < 9; i++) { const x = i * 240 * S + (r % 2 ? 120 * S : 0) + 10 * S * Math.sin(t + r), y = r * (tall ? 150 : 90) * S; ink([[x, y], [x + 18 * S, y - 7 * S], [x + 36 * S, y]], 4 * S, "#a9c8cf"); }
  const land = new Path2D(); for (const { p, a, o, e, f } of LAND) for (const u of [0, -36000, 36000]) { if (o + u < (v.lon - half) * 100 || a + u > (v.lon + half) * 100 || f < (v.lat - hl * 1.3) * 100 || e > (v.lat + hl * 1.3) * 100) continue; p.forEach((c, i) => { const [x, y] = P([(c[0] + u) / 100, c[1] / 100]); land[i ? "lineTo" : "moveTo"](x, y); }); land.closePath(); }
  g.save(); g.translate(7 * S, 9 * S); shape(land, "rgba(30,60,70,.35)", 0); g.restore(); shape(land, "#ead9ae", 9 * S, "#3b2f20");
  for (const a of q.areas || []) { const k = K.tw(t, a.at, a.for || .7); if (k <= 0) continue; g.save(); g.clip(land); g.globalAlpha = .62 * k * (1 - clamp((t - (a.until ?? 1e9)) / .6)); shape(poly(way(a.pts, v).map(P)), K.tone(a.tone, "wrong"), 0); g.restore(); shape(land, null, 6 * S, "#3b2f20"); }
  for (const l of q.lines || []) { if (t < l.at) continue; const p = way(l.pts, v).map(P), L = p.slice(1).map((a, i) => Math.hypot(a[0] - p[i][0], a[1] - p[i][1])), all = L.reduce((a, x) => a + x, 0); let left = all * io((t - l.at) / (l.for || 1.4)); const got = [p[0]]; L.forEach((x, i) => { if (left <= 0) return; const k = Math.min(1, left / x); got.push([mix(p[i][0], p[i + 1][0], k), mix(p[i][1], p[i + 1][1], k)]); left -= x; }); g.globalAlpha = 1 - clamp((t - (l.until ?? 1e9)) / .5); const col = K.tone(l.tone, "wrong");
    if (l.kind === "wall") { ink(got, 24 * S, INK, false); ink(got, 13 * S, l.turf ? "#8fb062" : "#d9d5c8", false); g.setLineDash([3 * S, 19 * S]); g.lineCap = "butt"; g.strokeStyle = INK; g.lineWidth = 24 * S; g.stroke(poly(got, false)); g.setLineDash([]); } else { ink(got, 15 * S, INK, false); ink(got, 8 * S, col, false); if (l.arrow !== false && got.length > 1) { const [a, z2] = got.slice(-2), an = Math.atan2(z2[1] - a[1], z2[0] - a[0]); at(z2[0], z2[1], an * 180 / PI, () => shape(poly([[26 * S, 0], [-20 * S, -24 * S], [-20 * S, 24 * S]]), col, 7 * S)); } } g.globalAlpha = 1; }
  if (q.walker) { const w = q.walker, { k, z, x, y, dir } = walks(w, t, v, P), s = state({ acts: [], face: w.face || "calm" }, t); if (k > 0 && k < 1) { s.go = "walk"; s.ph = t * 9; } s.dir = dir; const P0 = looks({ id: "w", who: "hero", wear: w.wear }); if (t >= (w.show ?? 0)) person({ acts: [] }, t, sh, q.talk !== false && !w.silent, P0, s, x, y, z); }
  for (const s of q.spots || []) { const [x, y] = P([near(s.lon, v.lon), s.lat]), k = pop(t - s.at) * (1 - clamp((t - (s.until ?? 1e9)) / .3)); if (k <= 0 || !seenAt([x, y])) continue; at(x, y, 0, () => { shape(oval(0, 0, 13), K.tone(s.tone, "wrong"), 6); }, k * S); if (s.text) mark(x, y, ...(names_.get(s) || [s.dx ?? 90, s.dy ?? -50]), String(s.text), K.tone(s.tone, "ink"), t, s.at, s.until); }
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

function driver(p, t, dir) {                                                      // his head in the window of the truck
  const L = looks({ id: p.id + "d", who: "man", wear: p.driver }); g.save(); g.scale(dir * 1.3, 1.3); g.clip(poly([[20, -274], [90, -274], [112, -210], [20, -210]])); at(62, -196, 0, () => { g.translate(-369, -480); figure(L, { t, bust: 1, far: [58, 74, "relax", 0, 0], near: [122, 106, "relax", 0], f: FACES.calm, o: 0, wide: 1, bl: 0 }); }, .19); g.restore(); g.save(); g.scale(dir * 1.3, 1.3); shape(poly([[16, -278], [92, -278], [116, -206], [16, -206]]), null, 8); g.restore();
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
