// The raven and the ice as parts of a scene. The bird itself is raven.js, the ice is ice.js: a newer one is simply copied over the old one.
// Here the words of a film plan become poses, and a strike of a beak or of a pick makes its mark and its chips where the tip is, in the same picture.
// Everything is counted from the plan and the time, so any frame can be drawn alone. kit.js loads this file only for a scene that needs it.
import * as T from "./three.js";
import * as BIRD from "./raven.js";
import * as ICE from "./ice.js";

const { sin, cos, min, max, abs, sqrt, PI, hypot, atan2, round, floor } = Math, RAD = PI / 180, V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), clamp = (x, a = 0, b = 1) => min(b, max(a, x)), mix = (a, b, k) => a + (b - a) * k, soft = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const chance = (...n) => { let s = 7; for (const x of n) s = Math.imul(s ^ (x * 1013 | 0) + 0x9E37, 0x85EBCA6B) ^ s >>> 13; return ((s = Math.imul(s ^ s >>> 15, 0xC2B2AE35)) ^ s >>> 16) >>> 0; }, rnd = (...n) => chance(...n) / 4294967296, name = s => [...String(s)].reduce((a, c) => a * 31 + c.charCodeAt(0) | 0, 7);
const inPicture = t => round(t * 30) / 30;                                    // a strike falls on a picture, so that one sees beak, mark and chips together

// --- what the bird can do. Its moments are read from its own movements: a newer bird may have others ---
const scan = (f, a = 0, b = 4) => { for (let i = round(a * 200); i <= b * 200; i++) if (f(i / 200)) return i / 200; return b; }, act = (n, t, us) => BIRD.acts(n, t, us);
const HITS = (() => { const o = [], at = i => act("peck", i / 200).peck; for (let i = 1; i < 800; i++) if (at(i) > .9995 && at(i) >= at(i - 1) && at(i) > at(i + 1)) o.push(i / 200); return o; })();
const LIGHT = HITS.at(-2), HARD = HITS.at(-1), HIGH = (() => { let b = LIGHT, m = 0; for (let i = round(LIGHT * 200); i < HARD * 200; i++) { const k = act("peck", i / 200).back; if (k > m) { m = k; b = i / 200; } } return b; })(), PULL = (() => { let i = round(HIGH * 200); while (i > LIGHT * 200 && act("peck", i / 200).back > .001) i--; return i / 200; })();
const TOUCH = scan(t => !(act("land", t).up > 1e-6)), GULP = scan(t => act("swallow", t).gulp > 0);
const AHEAD = .322;                                                           // so far in front of its feet a raven pecks, in lengths of the bird
const START = { head: [0, 0, 0], beak: 0, eye: 1, wings: [0, 0], back: 0, ruff: 0, crouch: 0, tail: 0, fan: 0, flap: 0, spot: 0, grow: 1, cone: 0, bite: 0 };
const both = (k, v) => k === "wings" && !Array.isArray(v) ? [v, v] : v, lerp = (a, b, k) => Array.isArray(a) ? a.map((x, i) => mix(x, b[i], k)) : mix(a, b, k);
/** a value of a part now: what the part says, then what its moves make of it */
function value(x, k, t, io) { let v = both(k, x.p[k] ?? START[k]); for (const m of x.moves) if (m[k] !== undefined && !m.do) v = lerp(v, both(k, m[k]), m.at <= .001 && m.for <= .12 ? 1 : io((t - m.at) / m.for)); return v; }
/** two poses in one: k = 0 is the first, 1 the second */
function blend(a, b, k) { if (k <= 0) return a; const o = {}; for (const q of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[q], y = b[q]; o[q] = Array.isArray(x ?? y) ? (x && y ? lerp(x, y, k) : y || x) : mix(x ?? 0, y ?? 0, k); } return o; }
/** a bird that does nothing is still alive: it breathes, blinks and turns its head in small quick jerks */
function idle(t, id) {
  const L = 1.15, n = floor(t / L), when = n => (n + .1 + .75 * rnd(id, n, 1)) * L, look = n => { const q = i => rnd(id, n, i) * 2 - 1; return n < 0 ? [0, 0, 0] : [.3 * q(2) * abs(q(2)), .1 * q(3), .3 * q(4) * abs(q(4))]; }, k = soft(0, .1, t - when(n)), a = look(n - 1), b = look(n), [yaw, pitch, roll] = a.map((x, i) => mix(x, b[i], k));
  return { yaw, pitch, roll, blink: act("none", t + 3.7 * rnd(id, 5)).blink, tail: .05 * sin(t * 1.3 + id % 7) };
}

/** a raven. size: its length from the tip of the beak to the end of the tail, in the units of the scene */
export function raven(p, env) {
  const grp = new T.Group(), bird = BIRD.raven(env), bit = ICE.iceBit(env), red = spot(), id = name(p.id); grp.add(bird.group, red); grp.scale.setScalar(p.size || 1); bit.visible = false; bird.mouth.add(bit);
  return { grp, bird, bit, red, id, wild: "raven", o: 1, fade(o) { this.o = o; }, where: { beak: () => bird.group.localToWorld(bird.beak()), head: () => bird.mouth.localToWorld(V(0, .045, -.13)), eye: () => bird.mouth.localToWorld(V(0, .045, -.1)), feet: () => bird.group.localToWorld(V()) },
    points() { const o = [this.where.beak(), this.where.head(), this.where.eye()]; for (let i = 0; i < 40; i++) { const u = i / 39, a = i * 2.4; o.push(bird.group.localToWorld(V(.07 * cos(a) * sin(PI * u), mix(.17, .4, u) + .05 * sin(a), mix(-.42, .1, u)))); } return o; } };      // for what the page measures by itself: the feathers bend on the graphics card
}
/** a steel pipe under ice. It lies along x, thick is its whole thickness. Grains, holes and icicles have the size that fits the bird or the pick that strikes it */
export function icepipe(p, env, q, stands) {
  const on = q.parts.find(o => o.shape === "raven" && o.on === p.id) || q.parts.find(o => o.shape === "raven"), man = q.parts.find(o => o.hold), unit = on ? (on.size || 1) * (on.scale ?? 1) : man ? (man.h || 1.75) * .36 : (p.thick || .35) / .35, grp = new T.Group(), thick = (p.thick || .35 * unit) / unit, long = (p.length || 3 * unit) / unit;
  const bird = q.parts.find(o => o.on === p.id), way = bird ? sin((bird.turn?.[1] || 0) * RAD) : 0, at = p.coneAt !== undefined ? p.coneAt / unit : bird ? (bird.pos?.[0] || 0) / unit + (way < -.3 ? -1 : 1) * .47 : .34;
  const ice = ICE.icePipe(env, { length: long, r: clamp((thick - .05) / 2, .04, .6), seed: p.seed || 7, coneAt: [at, .12], ...(q.floor !== undefined ? { floor: (q.floor - stands().y) / unit } : {}) }); grp.add(ice.group); grp.scale.setScalar(unit);
  return { grp, ice, unit, long, wild: "icepipe", o: 1, fade(o) { this.o = o; }, points: () => Array.from({ length: 60 }, (_, i) => grp.localToWorld(V((i / 59 - .5) * long, (ice.r + .03) * cos(i * 2.4), (ice.r + .03) * sin(i * 2.4)))) };
}
/** the only red in the picture: a small spot at the tip of a beak or a pick */
function spot() {
  const g = new T.Group(), c = new OffscreenCanvas(64, 64), x = c.getContext("2d"), r = x.createRadialGradient(32, 32, 2, 32, 32, 32); for (const [u, a] of [[0, 1], [.2, .95], [.34, .5], [.65, .14], [1, 0]]) r.addColorStop(u, `rgba(255,30,12,${a})`); x.fillStyle = r; x.fillRect(0, 0, 64, 64);
  const m = new T.CanvasTexture(c); m.colorSpace = T.SRGBColorSpace; const s = new T.Sprite(new T.SpriteMaterial({ map: m, transparent: true, depthTest: false, depthWrite: false, toneMapped: false })); s.renderOrder = 6; s.scale.setScalar(.085); g.add(s); g.visible = false; g.set = (k, at) => { g.visible = k > .01; g.position.copy(at); s.scale.setScalar(.085 * mix(.4, 1, k)); s.material.opacity = k; }; return g;
}

// --- the plan of a scene: who does what and when, and every strike with its place on the ice. Counted once ---
/** where a raven stands at a moment: its place and the way it looks, in the space of what carries it */
function stand(w, x, t, K) {
  const s = K.state(x.p, x.moves, t), size = (x.p.size || 1) * s.scale, at = u => K.state(x.p, x.moves, u).pos, o = { turn: s.turn.map(a => a * RAD), size, step: 0, stride: 0, pos: V(...s.pos) };
  if (x.p.walk !== false && x.moves.some(m => !m.do && (m.pos || m.by))) {     // it moves to another place: with real steps, and it looks where it goes. For a small way it steps aside without turning
    let way = 0, was = at(0); for (let u = .1; u < t + .1; u += .1) { const p = at(min(u, t)); way += hypot(p[0] - was[0], p[2] - was[2]); was = p; } const m = x.moves.filter(m => !m.do && (m.pos || m.by) && t > m.at && t < m.at + m.for).at(-1), a = at(t - .05), b = at(t + .05), dx = b[0] - a[0], dz = b[2] - a[2], k = soft(0, .25, hypot(dx, dz) / .1 / size);
    o.step = way / size / BIRD.PACE; o.stride = k; if (m && k > 0) { const e = at(m.at), f = at(m.at + m.for); if (hypot(f[0] - e[0], f[2] - e[2]) > .3 * size) { const g = atan2(dx, dz) - o.turn[1]; o.turn[1] += atan2(sin(g), cos(g)) * k; } } }
  for (const a of x.acts || []) if (a.go) { const g = a.go(t); o.pos.add(V(sin(o.turn[1]), 0, cos(o.turn[1])).multiplyScalar(g.go * size)); o.pos.y += (g.up || 0) * size; o.step += g.step || 0; o.stride = max(o.stride, g.stride || 0); }
  const y = x.p.on && w.by[x.p.on]; if (y) o.pos.y += height(y, o, K.grow(y, t));
  o.m = new T.Matrix4().compose(o.pos, new T.Quaternion().setFromEuler(new T.Euler(...o.turn)), V(size, size, size)); return o;
}
/** where a thing is at another moment than the one that is drawn: a strike must not depend on the picture that is drawn first */
const world = (w, x, t, K) => { const s = K.state(x.p, x.moves, t), m = new T.Matrix4().compose(V(...s.pos), new T.Quaternion().setFromEuler(new T.Euler(...s.turn.map(a => a * RAD))), V(1, 1, 1).multiplyScalar(max(1e-4, s.scale))), up = x.p.in && w.by[x.p.in]; return up ? world(w, up, t, K).multiply(m) : m; };
/** a place on the ice in the space of the pipe: x along it, z beside its middle */
const over = (y, x, z, grow) => { const b = y.grp.body, u = b.unit; let R = b.ice.high(x / u, 0, grow), a = 0; for (let i = 0; i < 3; i++) { a = Math.asin(clamp(z / u / R, -.97, .97)); R = b.ice.high(x / u, a, grow); } return { a, y: R * cos(a) * u, R }; };
/** so high a raven stands on the ice: its two feet with their toes, a little sunk in */
function height(y, o, grow) { const s = o.size, c = cos(o.turn[1]), d = sin(o.turn[1]); let h = 0; for (const f of [-1, 1]) for (const [u, k] of [[-.02, .25], [.02, .3], [.06, .25], [.09, .2]]) h += .5 * k * over(y, o.pos.x + (d * u + c * f * .048) * s, o.pos.z + (c * u - d * f * .048) * s, grow).y; return h - .004 * s; }

const LONG = { look: 3.6, swallow: 3, sweep: 1.95, shake: 1.7, land: 1.55 };    // seconds. "land" is counted from the touch
function plans(w, q, K) {
  const via = (x, y, o, t) => x.p.on === y.p.id ? o.m.clone() : world(w, y, t, K).invert().multiply(x.p.in ? world(w, w.by[x.p.in], t, K) : new T.Matrix4()).multiply(o.m);      // from the space of the bird to the space of the pipe
  const hits = w.wild.hits, pipes = w.all.filter(x => x.grp.body?.wild === "icepipe"), P = { hits, pipes };
  for (const x of w.all) if (x.p.hold) for (const m of x.moves) if (m.do) for (let i = 0; i < (m.n || 1); i++) {      // a person with a pick
    const y = w.by[m.on] || pipes[0], t = inPicture(m.at + i * (m.every || .5)); if (!y) continue; const u = y.grp.body.unit, grow = K.grow(y, t), k = i, X = (m.hit?.[0] || 0) / u + .034 * sqrt(k) * cos(k * 2.4), a = (m.hit?.[1] || 0) * RAD + .15 * sqrt(k) * sin(k * 2.4), R = y.grp.body.ice.high(X, a, grow), hard = !!m.hard, r = (R - (hard ? .016 : .011)) * u;
    hits.push({ who: x, t, hard, y, X, a, place: [X * u, r * cos(a), r * sin(a)] }); if (R - y.grp.body.ice.r < .012) K.warn(`"${x.p.id}" strikes a place where the pipe has no ice yet: let the frost grow first`);
  }
  const fits = x => +x.moves.some(m => m.do === "fit"); for (const x of w.all.filter(x => x.grp.body?.wild === "raven").sort((a, b) => fits(a) - fits(b))) {      // who looks for a hole comes last: then all of them are known
    const A = x.acts = []; let n = 0; const on = m => w.by[m.on || x.p.on], ms = x.moves.filter(m => m.do).flatMap(m => m.do === "peck" ? Array.from({ length: m.n || 1 }, (_, i) => ({ ...m, t: inPicture(m.at + i * (m.every || .5)) })) : [{ ...m, t: m.do === "land" || m.do === "bite" ? inPicture(m.at) : m.at }]).sort((a, b) => a.t - b.t);
    const target = (T_, m, i, deep) => {                                       // the place that a beak strikes, in the space of the bird. On an icepipe it is a place of the ice, and there comes the mark
      const o = stand(w, x, T_, K), y = on(m), f = .034 * sqrt(i) * cos(i * 2.4), g = .026 * sqrt(i) * sin(i * 2.4), z = AHEAD + f; if (!y) return { at: m.hit ? [m.hit[0], 0, m.hit[1]] : [g, 0, z] };
      const M = via(x, y, o, T_), u = y.grp.body.unit, grow = K.grow(y, T_), e = V(g, 0, z).applyMatrix4(M); let X = e.x / u, a = over(y, e.x, e.z, grow).a; if (m.hit) { X = m.hit[0] / u; a = m.hit[1] * RAD; }
      const R = y.grp.body.ice.high(X, a, grow), r = R - deep, at = V(X * u, r * cos(a) * u, r * sin(a) * u).applyMatrix4(M.clone().invert()); return { at: at.toArray(), y, X, a, ice: R - y.grp.body.ice.r };
    };
    ms.forEach((m, i) => {
      const t0 = m.t, prev = A.at(-1); if (ms.some(o => o.do === "land" && o.t > t0)) K.warn(`"${x.p.id}" is to do something (${m.do}) before it has landed`);
      if (m.do === "peck") {
        const hard = !!m.hard, k = n++, h = target(t0, m, k, hard ? .016 : .011), held = prev?.name === "back", gap = t0 - (prev ? prev.hit ?? prev.from : -9), wind = hard ? clamp(gap - .16, .3, HARD - PULL) : min(.21, max(.1, gap * .5)), from = t0 - (hard && held ? HARD - HIGH + .12 : wind), at = h.at;
        A.push({ name: "peck", from, soft: hard ? min(.2, wind * .4) : wind * .45, till: t0 + (hard ? 1.9 : .75), out: 1.1, hit: t0, hard, pose: t => { const u = t - t0; return { ...act("peck", hard ? (u >= HIGH - HARD ? min(HARD + u, 3.88) : held ? HIGH : mix(PULL, HIGH, clamp((u + wind) / (wind - HARD + HIGH)))) : LIGHT + min(u, .43)), at }; } });
        hits.push({ who: x, t: t0, hard, ...h }); if (h.y && h.ice < .012) K.warn(`"${x.p.id}" pecks at a place where the pipe has no ice yet: let the frost grow first`); const [a, b, c] = h.at; if (abs(a) > .24 || c < .17 || c > .46 || abs(b) > .2) K.warn(`the beak of "${x.p.id}" does not reach the place it pecks at: put the raven closer, or the place`);
      } else if (m.do === "back") A.push({ name: "back", from: t0, soft: .15, till: 1e9, out: 1, pose: t => ({ ...act("peck", min(HIGH, PULL + (t - t0))), at: [0, 0, AHEAD] }) });
      else if (m.do === "look") A.push({ name: "look", from: t0, soft: .2, till: t0 + (m.for || LONG.look), out: .35, pose: (t, us) => act("look", min(t - t0, LONG.look), us) });
      else if (m.do === "swallow") { const full = prev?.bit, s0 = full ? .5 : 0, h = full ? {} : target(t0, m, n, .004); A.push({ name: "swallow", from: t0, soft: .22, till: t0 + LONG.swallow - s0, out: .3, bit: 0, piece: t => t - t0 + s0 < GULP && t > t0 + (full ? -1 : .08), pose: t => ({ ...act("swallow", t - t0 + s0), ...(h.at ? { at: h.at } : {}) }) }); }
      else if (m.do === "land") A.push({ name: "land", from: -1e9, soft: 0, till: t0 + LONG.land, out: .3, go: t => { const u = t - t0 + TOUCH; if (u >= TOUCH) return { go: 0 }; const a = act("land", max(0, u)), b = act("land", .02), v = min(0, u); return { up: a.up + v * (a.up - b.up) / -.02 * .85, go: a.go - v * (a.go - b.go) / .02 }; }, pose: t => { const a = act("land", t - t0 + TOUCH); if (t - t0 + TOUCH < 0) a.flap = act("land", ((t - t0 + TOUCH) % (1 / 3.1) + 1 / 3.1) % (1 / 3.1) + 1 / 3.1).flap; delete a.up; delete a.go; return a; } });
      else if (m.do === "walk" || m.do === "step" || m.do === "hop") {
        const N = m.n || (m.do === "walk" ? 4 : 1), long = m.do === "hop" ? .55 * N : m.for || (.35 + N / 2.3), one = m.do === "hop" ? act("hop", .5499).go : BIRD.PACE;
        A.push(m.do === "hop" ? { name: "hop", from: t0, soft: .08, till: t0 + long, out: .15, go: t => { const u = clamp(t - t0, 0, long); if (u <= 0) return { go: 0 }; if (u >= long) return { go: N * one }; const a = act("hop", u); return { go: a.go, up: a.up }; }, pose: t => { const a = act("hop", clamp(t - t0, 0, long - 1e-4)); delete a.up; delete a.go; return a; } }
          : { name: "walk", from: t0, soft: .15, till: t0 + long, out: .3, go: t => { const u = clamp((t - t0) / long), s = N * mix(u, soft(0, 1, u), .6); return { go: s * one, step: s, stride: soft(0, .5, min(s, N - s)) }; }, pose: t => { const a = act("walk", clamp(t - t0, 0, 3)); return N > 2 ? { yaw: a.yaw, blink: a.blink, tail: a.tail } : { tail: a.tail }; } }); }
      else if (m.do === "fit") {                                               // slowly from above, straight down along the beak, into a hole that is there
        const y = on(m), old = y && !m.hit ? K.marks(y, t0) : [], o = y && stand(w, x, t0, K), g = o && V(0, 0, AHEAD).applyMatrix4(via(x, y, o, t0)), near = old.map(h => ({ h, d: hypot(h.x * y.grp.body.unit - g.x, h.a * y.grp.body.unit * .17 - g.z) })).sort((a, b) => a.d - b.d)[0], h = target(t0, near ? { ...m, hit: [near.h.x * y.grp.body.unit, near.h.a / RAD] } : m, 0, .03), long = m.for || 1.6, d = [0, .82, -.46];
        A.push({ name: "fit", from: t0 - .6, soft: .5, till: 1e9, out: .5, pose: t => { const u = 1 - soft(0, 1, (t - t0) / long); return { peck: 1, crouch: .1, at: h.at.map((v, i) => v + d[i] * .5 * u) }; } });
        if (!old.length && !m.hit) K.warn(`"${x.p.id}" has no hole for its beak: give the icepipe marks, or let the raven peck first`);
      } else if (m.do === "bite") {                                            // it takes the very top off the snow cone
        const y = on(m); if (!y) return; const top = () => { y.grp.body.ice.set({ grow: K.grow(y, t0), cone: value(y, "cone", t0, K.io), bite: 0 }); return V().copy(y.grp.body.ice.tip()).multiplyScalar(y.grp.body.unit); }, at = top().applyMatrix4(via(x, y, stand(w, x, t0, K), t0).invert()).toArray(); at[1] -= .012; (y.bites ||= []).push(t0);
        A.push({ name: "bite", from: t0 - .75, soft: .4, till: 1e9, out: .5, bit: 1, piece: t => t >= t0, pose: t => { const u = t - t0, a = u < 0 ? soft(-.55, 0, u) : 1 - .8 * soft(.12, .75, u); return { peck: a, at, open: .34 * soft(-.5, -.15, u) - .17 * soft(-.04, .03, u), crouch: .14 * a, tail: -.1 * a }; } });
        if (abs(at[0]) > .24 || at[2] < .2 || at[2] > .56 || at[1] > .3) K.warn(`the beak of "${x.p.id}" does not reach the top of the snow cone: put the raven closer, or give the icepipe another coneAt`);
      } else if (act(m.do, .1)) { const s = m.side === "right" ? -1 : 1, us = ["yaw", "roll", "bank", "twist"]; A.push({ name: m.do, from: t0, soft: .1, till: t0 + (LONG[m.do] || 2), out: .2, pose: t => { const a = act(m.do, t - t0); if (s < 0) { [a.wingL, a.wingR] = [a.wingR, a.wingL]; for (const k of us) if (a[k]) a[k] *= -1; } return a; } }); }
      const a = A.at(-1); if (prev && a && a !== prev && a.name !== "land") prev.till = min(prev.till, a.from + a.soft), prev.till === a.from + a.soft && (prev.out = .05);      // one movement at a time: the next one takes over
    });
  }
  hits.sort((a, b) => a.t - b.t); return P;
}

/** all animals and all ice of a scene at this moment. kit.js has put everything in its place before. K: what kit.js lends */
export function live(w, q, t, k) {
  const K = { ...k, grow: (y, t) => value(y, "grow", t, k.io), marks: (y, t = 1e9) => [...(y.p.marks || []).map(m => ({ x: m.x / y.grp.body.unit, a: (m.a || 0) * RAD, t: m.at === undefined || m.at < 0 ? -99 : inPicture(m.at), hard: m.hard ? 1 : .35 })), ...(w.wild?.hits || []).filter(h => h.y === y).map(h => ({ x: h.X, a: h.a, t: h.t, hard: h.hard ? 1 : .35 }))].filter(m => m.t <= t) };
  w.wild ||= { hits: [] }; if (!w.wild.ready) { w.wild = plans(w, q, K); w.wild.ready = true; }
  if (w.all.some(x => x.grp.body?.wild === "raven")) for (const x of w.all) if (x.p.hold) K.person(x);      // a raven may look at a pick: the hand is there first
  for (const y of w.wild.pipes) { const b = y.grp.body; b.ice.set({ grow: K.grow(y, t), marks: K.marks(y), time: t, cone: value(y, "cone", t, K.io), bite: max(value(y, "bite", t, K.io), (y.bites || []).some(a => t >= a) ? 1 : 0), fade: b.o }); }
  for (const x of w.all) if (x.grp.body?.wild === "raven") {
    const b = x.grp.body, o = stand(w, x, t, K); x.grp.position.copy(o.pos); x.grp.rotation.set(...o.turn); x.grp.updateMatrixWorld(true);
    const back = x.grp.matrixWorld.clone().invert(), size = x.p.size || 1, near = v => v.clone().applyMatrix4(back).divideScalar(size), eye = near(V(...K.camera().eye)), us = clamp(atan2(eye.x, eye.z), -2.5, 2.5), val = k => value(x, k, t, K.io);
    let P = x.p.still ? {} : idle(t, b.id), piece = false; const head = val("head"), aim = K.goal(x, "look", t, on => w.spot(on)), calm = head.some(abs) || aim ? .25 : 1; for (const k of ["yaw", "pitch", "roll"]) if (P[k]) P[k] *= calm;
    for (const a of x.acts) { if (t < a.from) continue; const k = (a.soft ? soft(0, a.soft, t - a.from) : 1) * (1 - soft(0, a.out, t - a.till)); if (k > 0) P = blend(P, a.pose(t, us), k); if (a.piece) piece = a.piece(t); }
    if (aim) { const c = near(aim.at).sub(V(0, .47, .1)), y = clamp(atan2(c.x, c.z), -2.4, 2.4); P.yaw = mix(P.yaw || 0, y, aim.k); P.pitch = mix(P.pitch || 0, clamp(-atan2(c.y, hypot(c.x, c.z)), -.9, .9), aim.k); }
    const [l, r] = val("wings"), more = (k, v) => P[k] = (P[k] || 0) + v; more("yaw", head[0] * RAD); more("pitch", head[1] * RAD); more("roll", head[2] * RAD); for (const k of ["ruff", "crouch", "tail", "fan", "flap", "back"]) more(k, val(k)); P.wingL = clamp((P.wingL || 0) + l); P.wingR = clamp((P.wingR || 0) + r); P.open = max(P.open || 0, val("beak")); P.blink = clamp(max(P.blink || 0, 1 - val("eye")));
    P.step = o.step; P.stride = o.stride; P.breath = x.p.still ? 0 : t * 2.1 + b.id % 9; P.fade = b.o; b.bird.pose(P); b.bit.visible = piece; b.red.set(val("spot") * b.o, b.bird.beak());
  }
}

// --- a person with a small pick: it hacks like a beak ---
const REACH = .135, SLOPE = 52 * RAD, LIFT = [.085, .17];                      // from the fist to the tip, how steep it is held, how far it goes up before a light and a hard strike. The person is 1 high
export function tool(p, env, body) {
  const g = new T.Group(), turned = l => new T.LatheGeometry(l.map(q => new T.Vector2(...q)), 20); body.add(g, turned([[0, -.066], [.007, -.064], [.0098, -.05], [.0085, 0], [.0098, .036], [0, .038]]), 0x8a5a33, .6); body.add(g, turned([[0, .034], [.0118, .035], [.0128, .042], [.0118, .05], [0, .052]]), 0x9aa3ad, .3, .9); body.add(g, turned([[0, .048], [.0112, .05], [.0104, .066], [.0078, .09], [.0045, .114], [.0016, .13], [0, REACH]]), 0x59626c, .3, .9);
  body.pick = g; body.o = 1; const pale = body.fade; body.fade = o => { body.o = o; pale(o); }; body.red = spot(); body.red.k = .36; body.grp.add(g, body.red); body.where = { pick: () => g.localToWorld(V(0, REACH, 0)) };
}
/** where the hand with the pick goes now: it strikes at the same moments and in the same way as a beak */
export function chip(w, x, t, how, here) {
  const H = (w.wild?.hits || []).filter(h => h.who === x), b = x.grp.body; b.now = null; if (!H.length) return; const k = soft(H[0].t - 1.4, H[0].t - .6, t) * (1 - soft(H.at(-1).t + .7, H.at(-1).t + 1.6, t)); if (k <= 0) return;
  const next = H.find(h => h.t >= t - 1e-6), last = H.findLast(h => h.t <= t + 1e-6), n = next && next.t - t, l = last && t - last.t, down = next ? next.hard ? .13 : .16 : 1, fall = !next ? 1 : n >= down ? 1 : 1 - ((down - n) / down) ** 2, rise = !last ? 1 : 1 - (1 - clamp(l / .24)) ** 2, up = min(fall, rise) * LIFT[next?.hard ? 1 : 0] * (next ? 1 : .7) * (next?.hard ? soft(.95, .2, n) * .5 + .5 : 1);
  const spot = h => here({ part: h.y.p.id, off: h.place }), P = !next ? spot(last) : !last ? spot(next) : spot(last).lerp(spot(next), soft(.05, 1, l / (l + n || 1))), flat = V(P.x * .6, 0, max(.05, P.z)).normalize(), d = flat.multiplyScalar(cos(SLOPE)).setY(-sin(SLOPE)), hand = P.clone().addScaledVector(d, -(REACH + up));
  // the hand works before the chest. The body bows only a little: a face that follows the hand looks as if the hand grew on the chin
  const bow = .14, hip = x.p.pose === "kneel" ? .262 : .47, face = V(0, hip + .435 * cos(bow), .435 * sin(bow));
  const was = how.hands[0]; how.hands[0] = { at: was ? was.at.clone().lerp(hand, k) : hand, k: max(k, was?.k || 0) }; if (k > .3 || !how.look) how.look = P; how.bow = bow * k; b.now = { d, k };
  if (k > .9 && hand.distanceTo(face) < .165) return `the hand of ${x.p.id} is at its face while it works with the pick: let ${x.p.id} stand higher, so that the place it strikes is as high as its belly, or farther back`;
}
/** the pick lies in the right hand. When nothing is to be done it points forward and down */
export function holds(x, how, t, io) {
  const b = x.grp.body, h = b.hands[0]; x.grp.updateMatrixWorld(true); const M = b.grp.matrixWorld.clone().invert(), at = h.localToWorld(V(0, .024, 0)).applyMatrix4(M), arm = h.localToWorld(V(0, .1, 0)).applyMatrix4(M).sub(at).normalize(), rest = arm.multiplyScalar(.45).add(V(0, -.15, .85).applyAxisAngle(V(0, 1, 0), how.facing || 0)).normalize(), d = b.now ? rest.lerp(b.now.d, b.now.k).normalize() : rest;
  b.pick.position.copy(at); b.pick.quaternion.setFromUnitVectors(V(0, 1, 0), d); b.pick.updateMatrixWorld(true); b.red.scale.setScalar(b.red.k); b.red.set(value(x, "spot", t, io) * b.o, at.addScaledVector(d, REACH));
}
