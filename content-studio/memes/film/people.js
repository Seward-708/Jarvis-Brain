// People for the 3D kit: a simple figure whose hands really reach the thing they hold, and one big hand for a close look.
// Inside, a person is 1 high, stands at the origin and looks to +z. Its own right side is -x.
import * as T from "./three.js";

const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), UP = V(0, 1, 0), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
const SKIN = { light: 0xe3b48f, tan: 0xcf9870, brown: 0x9a6442, dark: 0x633f2b }, HAIR = { dark: 0x241a16, brown: 0x54382a, grey: 0x9b9a97, blond: 0xc39a5b, red: 0x8f4526 };
/** what people wear. top, arms, legs and shoes are colours; the rest adds a thing */
const WEAR = {
  shirt: { top: 0xe9e8e2, legs: 0x2c3548, shoes: 0x17191f, tie: 0x27324a, hair: "dark" },
  suit: { top: 0x5a4739, legs: 0x5a4739, shoes: 0x1e1713, tie: 0x7c312b, chest: 0xe9e3d5, coat: .075, hat: 0x43342a, hair: "brown" },
  coat: { top: 0xeceeef, legs: 0x3a4458, shoes: 0x22252c, tie: 0x35506f, chest: 0xb9cadb, coat: .23, hair: "grey" },
  worker: { top: 0xd87a30, arms: 0x3a4d68, legs: 0x3a4d68, shoes: 0x4a3323, stripe: 0xe9e2c4, helmet: 0xf0c344, hair: "dark" },
  crew: { top: 0xdfe4e8, legs: 0xdfe4e8, shoes: 0xc3cbd3, badge: 0x2f5fa8, hair: "brown" },
  astronaut: { top: 0xe9ebec, legs: 0xe9ebec, shoes: 0xb9bfc6, fat: 1.36, visor: 0xd9a03a, pack: 0xd5d9dd, gloves: 0x9aa3ad, badge: 0x2f5fa8 },
};
const HIP = .47, THIGH = .212, CALF = .207, ANKLE = .04, SHOULDER = [.101, .742], UPPER = .152, FORE = .142, PALM = .036, REACH = UPPER + FORE + PALM;

function limb(a, b, l, n = 20) {                                               // a rounded rod from 0 to l along y, a thick below, b thick above
  const p = []; for (let i = 0; i <= 8; i++) { const u = (i / 8 - 1) * Math.PI / 2; p.push(new T.Vector2(a * Math.cos(u), a * Math.sin(u))); } for (let i = 0; i <= 8; i++) { const u = i / 8 * Math.PI / 2; p.push(new T.Vector2(b * Math.cos(u), l + b * Math.sin(u))); }
  return new T.LatheGeometry(p, n);
}
const turned = (pts, n = 36) => new T.LatheGeometry(pts.map(p => new T.Vector2(...p)), n);
const ball = (r, x = 1, y = 1, z = 1) => new T.SphereGeometry(r, 28, 20).scale(x, y, z);

function kit(env) {                                                            // meshes in colours, all can fade together
  const mats = {}, all = [];
  const paint = (c, rough = .72, metal = 0) => mats[c + "/" + rough] ||= Object.assign(new T.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal, envMap: env, envMapIntensity: rough > .5 ? .45 : 1, side: 2 }), {});
  const add = (to, geo, c, rough, metal) => { const m = new T.Mesh(geo, paint(c, rough, metal)); m.castShadow = m.receiveShadow = true; to.add(m); all.push(m); return m; };
  const fade = o => { for (const m of Object.values(mats)) { const was = m.transparent; m.opacity = o; m.transparent = o < .999; if (was !== m.transparent) m.needsUpdate = true; } };
  return { add, fade };
}
const span = (mesh, a, b) => { mesh.position.copy(a); mesh.quaternion.setFromUnitVectors(UP, b.clone().sub(a).normalize()); };
/** the elbow or the knee between a and c, bent to the side of pole. What is too far stays out of reach */
function bend(a, c, l1, l2, pole) {
  const d = c.clone().sub(a), l = clamp(d.length(), Math.abs(l1 - l2) + .02, (l1 + l2) * .9985); if (d.lengthSq() < 1e-9) d.set(0, -1, 0); d.normalize();
  const x = (l1 * l1 - l2 * l2 + l * l) / (2 * l), y = Math.sqrt(Math.max(0, l1 * l1 - x * x)), p = pole.clone().addScaledVector(d, -pole.dot(d)); if (p.lengthSq() < 1e-9) p.set(0, 0, 1); p.normalize();
  return [a.clone().addScaledVector(d, x).addScaledVector(p, y), a.clone().addScaledVector(d, l)];
}

export const POSES = ["stand", "sit", "kneel", "float"], CLOTHES = Object.keys(WEAR), GRIPS = ["flat", "grip", "point", "push"];

/** a cartoon face on the big head of a figure with "toon": round white eyes, brows and a mouth, one for every mood. Only one mood is seen at a time */
export const FACES = ["calm", "happy", "proud", "worried", "scared", "shocked", "angry"];
function toon(head, add, ink = 0x1b1512) {
  const all = {}, rod = (g, a, b, r, c) => { const l = V(...a).distanceTo(V(...b)), m = add(g, limb(r, r, l, 12), c, .7); span(m, V(...a), V(...b)); m.castShadow = false; return m; }, on = (x, y, out = .002) => { const X = x / (.083 * .92), Y = (y - .06) / (.083 * 1.08); return [x, y, .083 * .98 * Math.sqrt(Math.max(0, 1 - X * X - Y * Y)) + out]; };
  const line = (g, pts, r, c) => pts.slice(1).forEach((q, i) => rod(g, on(...pts[i]), on(...q), r, c));
  //        eye: size, how open, pupil | brows: inner and outer height | mouth: an open one [width, height], or a line of points
  const M = { calm: [.02, 1, .5, .101, .102, null, [[-.02, .024], [0, .021], [.02, .024]]], happy: [.021, 1, .52, .106, .102, [.024, .013], null, 1], proud: [.02, .55, .5, .1, .108, null, [[-.014, .021], [.006, .02], [.026, .031]]], worried: [.022, 1.05, .42, .115, .1, null, [[-.022, .018], [-.011, .025], [0, .018], [.011, .025], [.022, .018]]],
    scared: [.026, 1.15, .3, .124, .106, [.027, .02], null], shocked: [.029, 1.25, .26, .127, .122, [.017, .027], null], angry: [.021, .8, .5, .088, .11, null, [[-.022, .017], [0, .025], [.022, .017]]] };
  for (const [mood, [r, open, pupil, inner, outer, hole, mouth, smile]] of Object.entries(M)) {
    const g = all[mood] = new T.Group(); head.add(g); g.visible = false;
    for (const s of [-1, 1]) {
      const e = on(s * .031, .07, -.004), flat = .42; add(g, ball(r * 1.13, 1, open, flat * .8), ink, .7).position.set(...e); add(g, ball(r, 1, open, flat), 0xffffff, .35).position.set(e[0], e[1], e[2] + .0022); add(g, ball(r * pupil, 1, Math.min(1.1, 1 / 1), .35), ink, .25).position.set(e[0] - s * r * .12, e[1], e[2] + r * flat * .93 + .0008);
      rod(g, on(s * .014, inner, .004), on(s * .05, outer, .003), .0042, ink);
    }
    if (hole) { const y = .022 - hole[1] * .35, at = on(0, y, -.004); add(g, smile ? new T.SphereGeometry(1, 28, 16, 0, 6.2832, Math.PI / 2, Math.PI / 2).scale(hole[0], hole[1] * 1.7, .012) : ball(1, hole[0], hole[1], .012), 0x5a1620, .7).position.set(at[0], at[1] + (smile ? .008 : 0), at[2]); if (!smile) { add(g, ball(1, hole[0] * .62, hole[1] * .42, .007), 0xd8606a, .6).position.set(0, at[1] - hole[1] * .5, at[2] + .0072); } }
    if (mouth) line(g, mouth, .0032, ink);
  }
  return all;
}

export function person(p, env) {
  const w = WEAR[p.wear] || WEAR.shirt, { add, fade } = kit(env), grp = new T.Group(), body = new T.Group(), head = new T.Group(), fat = w.fat || 1, skin = SKIN[p.skin] || SKIN.light, hair = HAIR[p.tone] || HAIR[w.hair] || HAIR.dark, hand = w.gloves || skin, sleeve = w.arms || w.top;
  let faces = null; grp.add(body); body.add(head); grp.scale.setScalar(p.h || 1.75);
  // the upper body turns around the hip, which is the origin of `body`
  const f = Math.sqrt(fat), trunk = turned([[0, -.045], [.05, -.045], [.078 * f, -.03], [.088 * f, .01], [.083 * f, .075], [.09 * f, .14], [.104 * f, .2], [.112 * f, .245], [.109 * f, .275], [.092 * f, .302], [.062, .322], [.036, .333], [0, .334]]).scale(1, 1, .68 * f);
  add(body, trunk, w.top);
  const skirt = w.coat && !["sit", "kneel"].includes(p.pose) && add(body, turned([[.056, .075], [.09, .045], [.107, 0], [.114, -.05], [.114 + (w.coat - .05) * .16, -w.coat], [.106 + (w.coat - .05) * .16, -w.coat], [.104, -.04]]).scale(1, 1, .7), w.top);
  if (w.chest) add(body, new T.SphereGeometry(.05, 20, 14).scale(.5, 1.75, .3), w.chest).position.set(0, .235, .0635);
  if (w.tie) { add(body, turned([[0, -.075], [.0135, -.058], [.0085, .055], [.011, .066], [0, .071]], 12).scale(1, 1, .4), w.tie).position.set(0, .24, w.chest ? .08 : .0735); }
  if (w.stripe) for (const y of [.09, .185]) add(body, new T.TorusGeometry(.0905, .0085, 10, 40).rotateX(Math.PI / 2).scale(y > .1 ? 1.1 : .955, 1.5, y > .1 ? .75 : .655), w.stripe, .4).position.set(0, y, 0);
  if (w.badge) add(body, ball(.0135, 1, 1, .5), w.badge, .5).position.set(.045 * f, .225, .0665 * fat);
  if (w.pack) { add(body, new T.RoundedBoxGeometry(.19, .29, .085, 4, .025), w.pack).position.set(0, .2, -.125); add(body, new T.RoundedBoxGeometry(.1, .055, .03, 3, .01), 0x8d97a1).position.set(0, .165, .098); }
  // the head turns around the top of the neck
  add(body, limb(.034 * f, .032, .05), fat > 1 ? w.top : skin, .6).position.set(0, .325, 0); head.position.set(0, .375, 0);
  if (w.visor) {
    add(head, ball(.112, 1, 1.04, 1.02), w.top, .35).position.set(0, .055, 0); add(head, new T.SphereGeometry(.106, 32, 24, 0, Math.PI, Math.PI * .23, Math.PI * .5).scale(.96, 1, 1), w.visor, .12, .9).position.set(0, .052, .0135);
  } else {
    add(head, ball(.083, .92, 1.08, .98), skin, .6).position.set(0, .06, 0); for (const s of [-1, 1]) { if (!p.toon) add(head, ball(.0082, 1, 1.25, .6), 0x1b1512, .3).position.set(s * .0285, .068, .0765); add(head, ball(.018, .5, 1, .8), skin, .6).position.set(s * .077, .056, -.002); }
    add(head, ball(p.toon ? .0095 : .0125, .85, 1.1, 1), skin, .6).position.set(0, .047, .083); if (p.toon) { faces = toon(head, add); head.scale.setScalar(1.72); }
    if (p.hair !== "bald") { const long = p.hair === "bob"; add(head, new T.SphereGeometry(.0885, 32, 24, 0, 6.2832, 0, Math.PI * (long ? .55 : .56)).scale(long ? 1 : .945, 1.06, 1.01).rotateX(-.86), hair, .85).position.set(0, .064, -.003);
      if (long) add(head, new T.LatheGeometry([[.072, -.036], [.086, -.04], [.096, -.03], [.097, .0], [.092, .035], [.086, .066], [.078, .066]].map(q => new T.Vector2(...q)), 40, 1.02, 6.2832 - 2.04).scale(.99, 1, 1), hair, .85).position.set(0, .012, -.005); }
    if (w.helmet) { add(head, new T.SphereGeometry(.098, 32, 18, 0, 6.2832, 0, Math.PI / 2).scale(.95, .92, 1.03), w.helmet, .4).position.set(0, .086, 0); add(head, new T.CylinderGeometry(.106, .11, .009, 40).scale(.95, 1, 1.12), w.helmet, .4).position.set(0, .088, .009); }
    if (w.hat && p.hat !== "none") { add(head, turned([[0, .058], [.03, .06], [.052, .068], [.067, .06], [.079, 0], [.082, -.006], [.126, -.012], [.136, -.006], [.134, -.002], [.084, .002]]).scale(.95, 1, 1.05), w.hat, .9).position.set(0, .112, 0); add(head, new T.CylinderGeometry(.0785, .082, .016, 36, 1, true).scale(.955, 1, 1.055), 0x1d1512, .9).position.set(0, .12, 0); }
  }
  const arms = [-1, 1].map(s => ({ s, up: add(body, limb(.034 * fat, .03 * fat, UPPER), sleeve), fore: add(body, limb(.0295 * fat, .0245 * fat, FORE), sleeve), hand: add(body, ball(.03, .72, 1.18, .92).translate(0, .024, 0), hand, .6), thumb: add(body, limb(.0095, .0085, .024, 10), hand, .6) }));
  const legs = [-1, 1].map(s => ({ s, up: add(grp, limb(.05 * f, .041 * f, THIGH), w.legs), fore: add(grp, limb(.04 * f, .031 * fat, CALF), w.legs), foot: add(grp, ball(.05, .72 * f, .62, 1.35).translate(0, -.012, .026), w.shoes, .5) }));
  let low = 0;
  /** hands: [right, left], each {at: place in the figure's own space, k: how far the hand has gone there}. walk: [way so far, how much it walks] */
  function pose({ hands = [], look, walk = [0, 0], t = 0, facing = 0, bow = 0, face }) {
    if (faces) for (const [n, g] of Object.entries(faces)) g.visible = n === (faces[face] ? face : "calm");
    const kind = p.pose || "stand", A = kind === "stand" ? walk[1] : 0, long = w.coat > .1, step = long ? .27 : .36, seat = kind === "sit" ? (p.seat || .27) : 0, base = kind === "float" ? -.55 : 0, rest = kind === "sit" ? s => V(s * .065, seat + .075, .2) : kind === "float" ? s => V(s * .24, .6 + .012 * Math.sin(t * .9 + s), .15) : kind === "kneel" ? s => V(s * .1, .3, .15) : s => V(s * .152, .41, .035);
    grp.rotation.y = facing;
    // low things: bend the knees a little, then lean forward until the hand is there
    const low_ = kind === "stand" ? Math.max(0, ...hands.map(h => h ? h.k * clamp((.5 - (h.at.y - base)) * .5, 0, .16) : 0)) : 0, hip = seat ? seat : kind === "kneel" ? .262 : HIP - low_ - .006 * A * (1 - Math.cos(walk[0] / step * 6.2832));
    const breathe = .0015 * Math.sin(t * 1.9), root = V(0, base + hip + breathe, 0), at = (v, a) => V(v.x, v.y * Math.cos(a) - v.z * Math.sin(a), v.y * Math.sin(a) + v.z * Math.cos(a)).add(root), tip = (s, a) => at(V(s * SHOULDER[0] * f, SHOULDER[1] - HIP, 0), a);
    let lean = .035 * A; for (const [i, s] of [[0, -1], [1, 1]]) { const h = hands[i]; if (!h || h.k <= 0) continue; const far = a => tip(s, a).distanceTo(h.at) - REACH * .97; if (far(0) > 0) { let a = 0, b = 1.05; if (far(b) < 0) for (let n = 0; n < 22; n++) { const m = (a + b) / 2; if (far(m) > 0) a = m; else b = m; } else { let best = 0; for (let n = 1; n <= 20; n++) if (far(n / 20 * 1.05) < far(best)) best = n / 20 * 1.05; b = best; } lean = Math.max(lean, b * h.k); } }
    if (seat && !hands.some(h => h?.k)) lean = -.05; if (bow > lean) lean = bow;      // bow: so far somebody bends over the work, also when the hand would reach it without
    body.position.copy(root); body.rotation.set(lean, 0, 0); const into = v => { const q = v.clone().sub(root); return V(q.x, q.y * Math.cos(-lean) - q.z * Math.sin(-lean), q.y * Math.sin(-lean) + q.z * Math.cos(-lean)); };
    if (skirt) skirt.scale.z = 1 + A * (w.coat > .1 ? .6 : .25); const missed = [];
    for (const [i, a] of arms.entries()) {
      const s = a.s, h = hands[i], swing = A * .1 * Math.sin(walk[0] / step * Math.PI) * s, r = rest(s).add(V(0, kind === "stand" ? -low_ + Math.abs(swing) * .22 : 0, kind === "float" || seat ? 0 : swing)); r.y += base; const goal = h ? r.clone().lerp(h.at, h.k) : r, shoulder = V(s * SHOULDER[0] * f, SHOULDER[1] - HIP, 0), to = into(goal);
      const dir = to.clone().sub(shoulder), wrist = shoulder.clone().add(dir.clone().multiplyScalar(Math.max(0, 1 - PALM / Math.max(dir.length(), 1e-4)))), [elbow, end] = bend(shoulder, wrist, UPPER, FORE, V(s * .55, -.75, -.6));
      span(a.up, shoulder, elbow); span(a.fore, elbow, end); const along = to.clone().sub(end); if (along.length() < .004 || !h || h.k < .5) along.copy(end).sub(elbow); span(a.hand, end, end.clone().add(along)); const n = along.normalize(), side = V(-s, 0, .55).addScaledVector(n, -n.dot(V(-s, 0, .55))).normalize(), base_ = end.clone().addScaledVector(n, .012).addScaledVector(side, .014); span(a.thumb, base_, base_.clone().addScaledVector(n, .02).addScaledVector(side, .012));
      if (h && h.k > .98 && end.clone().addScaledVector(n, PALM).distanceTo(to) > .05) missed.push(i ? "left" : "right");
    }
    for (const g of legs) {
      const s = g.s, u = (((walk[0] / step + (s > 0 ? 1 : 0)) % 2) + 2) % 2, k = u - 1; let foot = V(s * .052, ANKLE, 0), pole = V(s * .08, .1, 1);
      if (A) { const z = u < 1 ? step * (.5 - u) : step * (-.5 + (k < .5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2)); foot.z = z * A; foot.y += u < 1 ? 0 : (long ? .04 : .075) * Math.sin(Math.PI * k) * A; }
      if (kind === "sit") foot = V(s * .06, ANKLE, .215); if (kind === "kneel") { foot = s > 0 ? V(.06, ANKLE, .2) : V(-.06, .045, -.2); pole = V(0, s > 0 ? .4 : -.5, 1); } if (kind === "float") { foot = V(s * .07, .115 + .012 * Math.sin(t * .8 + s), -.13); pole = V(s * .2, -.1, 1); }
      foot.y += base; const top = V(s * .05, root.y - .012, 0), [knee, end] = bend(top, foot, THIGH, CALF, pole); span(g.up, top, knee); span(g.fore, knee, end); g.foot.position.copy(end).add(V(0, -.005, 0)); g.foot.rotation.set(kind === "kneel" && s < 0 ? 1.25 : kind === "float" ? .75 : A && u >= 1 ? .5 * Math.sin(Math.PI * k) * (k < .5 ? 1 : -.5) * A : 0, 0, 0);
    }
    const eye = look && into(look).sub(head.position), yaw = eye ? clamp(Math.atan2(eye.x, eye.z), -1.15, 1.15) : .05 * Math.sin(t * .7), pitch = eye ? clamp(-Math.atan2(eye.y - .06, Math.hypot(eye.x, eye.z)) * .85, -.55, Math.max(.12, .6 - lean)) : -lean * .7;      /* the eyes do the rest: a head that hangs down shows only hair */ head.rotation.set(pitch, yaw, 0, "YXZ");
    return missed;
  }
  return { grp, fade, pose, add, hands: arms.map(a => a.hand) };
}

/** one hand for a close look. The fingers point up, the palm looks to +z; h is the way from the wrist to the finger tips */
export function hand(p, env) {
  const { add, fade } = kit(env), grp = new T.Group(), inner = new T.Group(), w = WEAR[p.wear] || WEAR.shirt, c = w.gloves || SKIN[p.skin] || SKIN.light, kind = p.pose || "flat", s = p.side === "left" ? 1 : -1, arm = new T.Group(); grp.add(inner); inner.scale.setScalar(p.h || 1); inner.add(arm); arm.position.set(0, .05, 0); arm.rotation.x = kind === "push" ? 1.3 : 0;      // a hand that pushes is bent at the wrist, and its arm comes from behind
  add(inner, new T.RoundedBoxGeometry(.4, .46, .15, 6, .072), c, .6).position.set(0, .3, 0); add(inner, ball(.1, 1.05, 1.45, .55), c, .6).position.set(s * -.095, .23, .036); add(arm, limb(.11, .105, .2).scale(1.05, 1, .66), c, .6).position.set(0, kind === "push" ? -.25 : -.11, 0); add(arm, turned([[0, -2.65], [.19, -2.65], [.16, -.17], [.152, -.135], [.13, -.13], [.125, -.17]]).scale(1, 1, .86), w.arms || w.top);
  const curl = { flat: [.08, .08, .06], grip: [.95, 1.05, .7], point: [1.45, 1.5, 1], push: [-.12, .1, .08] }[kind];
  [[-1.5, .185, .046], [-.5, .21, .049], [.5, .195, .047], [1.5, .15, .041]].forEach(([k, l, r], i) => {
    const straight = kind === "point" && i === 0, a = curl.map(q => straight ? .03 : q), apart = kind === "grip" ? 0 : k * s * .01; let at = V(k * s * .1, .5, 0), angle = 0;
    [l, l * .66, l * .5].forEach((m, j) => { angle += a[j]; const to = at.clone().add(V(apart, Math.cos(angle) * m, Math.sin(angle) * m)), f = add(inner, limb(r * (1 - j * .07), r * (1 - (j + 1) * .07), at.distanceTo(to)), c, .6); span(f, at, to); at = to; });
  });
  const T_ = { flat: [[-.19, .19, .03], [-.31, .33, .06], [-.36, .47, .07]], push: [[-.19, .19, .03], [-.32, .32, .03], [-.38, .46, .03]], grip: [[-.17, .18, .07], [-.21, .33, .2], [-.09, .42, .29]], point: [[-.17, .18, .07], [-.17, .34, .17], [-.04, .4, .2]] }[kind].map(q => V(q[0] * s, q[1], q[2]));
  span(add(inner, limb(.062, .053, T_[0].distanceTo(T_[1])), c, .6), T_[0], T_[1]); span(add(inner, limb(.053, .046, T_[1].distanceTo(T_[2])), c, .6), T_[1], T_[2]);
  return { grp, fade };
}
