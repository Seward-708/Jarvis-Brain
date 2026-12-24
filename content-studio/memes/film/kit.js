// The drawing kit of the films. Every picture is a pure function of time, so any frame can be drawn alone.
// film.py opens this page, the page draws its frames and posts them back. Nothing here goes to the internet.
import * as T from "./three.js";
import * as TOON from "./cartoon.js";

const HOME = { back: ["#17345a", "#0c1d36", "#060d1b"], right: "#8fd6ff", wrong: "#ff8468", gold: "#f0c27a" };
let BACK = HOME.back;                                                      // another channel brings its own colours
const INK = "#f4efe6", TONE = { ink: INK, right: "#8fd6ff", wrong: "#ff8468", soft: "#a9bdd6", gold: "#f0c27a" }, FONT = "'Instrument Sans'";
let W = 1920, H = 1080, S = 1, tall = false, g, cv, job;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
const out = x => 1 - (1 - clamp(x)) ** 3, io = x => (x = clamp(x), x < .5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2);
const tw = (t, a, d = .45, e = out) => e((t - a) / d);
const vis = (t, a, b = 1e9) => Math.min(tw(t, a, .4), 1 - tw(t, b - .3, .3));
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const tone = (x, d = "ink") => TONE[x] || (/^#[0-9a-f]{6}$/i.test(x || "") ? x : TONE[d]);
function noise(n) { let s = n * 2654435761 >>> 0; return () => (s = Math.imul(s ^ s >>> 15, 1 | s) + 0x6D2B79F5 >>> 0, ((s ^ s >>> 14) >>> 0) / 4294967296); }

// --- words and lines ---
function face(size, w = 600) { g.font = `${w} ${size * S}px ${FONT}`; }
function text(s, x, y, { size = 40, w = 600, color = INK, o = 1, at = "left", max = 0, back = false, line = 1.18, clean = false } = {}) {
  if (o <= 0 || !s) return 0;
  g.save(); g.globalAlpha *= o; face(size, w); g.textBaseline = "middle"; g.textAlign = at;
  const rows = []; let r = "";
  for (const p of String(s).split(/\s+/)) { const n = r ? r + " " + p : p; if (max && r && g.measureText(n).width > max) { rows.push(r); r = p; } else r = n; }
  rows.push(r);
  const h = size * S * line, y0 = y - (rows.length - 1) * h / 2;
  if (back) { const wd = Math.max(...rows.map(q => g.measureText(q).width)), p = 14 * S; g.fillStyle = "rgba(5,10,22,.72)"; g.beginPath(); g.roundRect((at === "center" ? x - wd / 2 : at === "right" ? x - wd : x) - p, y0 - h / 2 - p * .4, wd + 2 * p, rows.length * h + p * .8, 6 * S); g.fill(); }
  if (o * g.globalAlpha > .3) { const wd = Math.max(...rows.map(q => g.measureText(q).width)), m = g.getTransform(), bx = at === "center" ? x - wd / 2 : at === "right" ? x - wd : x; boxed.push([String(s), bx * m.a + m.e, (y0 - h * .36) * m.d + m.f, wd * m.a, ((rows.length - 1) * h + h * .72) * m.d]); }
  if (!clean) { g.shadowColor = "rgba(4,9,20,.85)"; g.shadowBlur = 16 * S; } if (!clean) g.shadowOffsetY = 2 * S; g.fillStyle = color;
  rows.forEach((q, n) => g.fillText(q, x, y0 + n * h));
  g.restore();
  return rows.length * h;
}
const wide = (s, size, w = 600) => { face(size, w); return g.measureText(s).width; };
function line(x1, y1, x2, y2, c, w = 3, o = 1, dash) { if (o <= 0) return; g.save(); g.globalAlpha *= o; g.strokeStyle = c; g.lineWidth = w * S; g.lineCap = "round"; if (dash) g.setLineDash(dash.map(d => d * S)); g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); g.restore(); }
function dot(x, y, r, c, o = 1) { g.save(); g.globalAlpha *= clamp(o); g.fillStyle = c; g.beginPath(); g.arc(x, y, r * S, 0, 7); g.fill(); g.restore(); }
function backdrop(t) {
  const r = g.createRadialGradient(W * .5, H * .42, 0, W * .5, H * .42, Math.max(W, H) * .74);
  r.addColorStop(0, BACK[0]); r.addColorStop(.55, BACK[1]); r.addColorStop(1, BACK[2]); g.fillStyle = r; g.fillRect(0, 0, W, H);
}
const STARS = (() => { const r = noise(7); return Array.from({ length: 260 }, () => [r(), r(), .4 + 1.5 * r() ** 3, .25 + .75 * r()]); })();
function starry(t, o = 1) { g.fillStyle = "#050a16"; g.fillRect(0, 0, W, H); for (const [x, y, r, a] of STARS) dot(((x * W * 1.1 + t * 5 * r * S) % (W * 1.1)) - W * .05, y * H, r, "#dfeaff", a * o); }
function mark(x, y, dx, dy, words, c, t, a, b) {                     // a line grows from the thing, then the words
  const o = vis(t, a, b), k = tw(t, a, .35), size = 38;
  if (o <= 0) return;
  if (x < 0 || x > W || y < 0 || y > H) { if (o > .5) warn.add(`the label "${words}" points at something outside the picture`); return; }
  const w = wide(words, size), m = 24 * S; dx *= S; dy *= S;
  if (x + dx + 16 * S + w > W - m && dx > 0) dx = x - Math.abs(dx) - w - 16 * S > m ? -Math.abs(dx) : W - m - w - 16 * S - x;
  if (x + dx - 16 * S - w < m && dx < 0) dx = x + Math.abs(dx) + w + 16 * S < W - m ? Math.abs(dx) : m + w + 16 * S - x;
  const Y = clamp(y + dy, 50 * S, H - (tall ? 460 : 110) * S), right = dx >= 0;
  line(x, y, mix(x, x + dx, k), mix(y, Y, k), c, 3, o); dot(x, y, 7, c, o);
  text(words, x + dx + (right ? 16 : -16) * S, Y, { size, color: c, o: o * tw(t, a + .15, .3), at: right ? "left" : "right", back: true });
}

// --- 3D: parts, moves, camera, labels ---
const MAT = { steel: [0x9ea8b8, 1, .27], brass: [0xc78a3c, 1, .27], silver: [0xc4d4ea, .85, .26], mirror: [0xe6eef8, 1, .07], gold: [0xe3a93c, 1, .22], copper: [0xb8693c, 1, .28], black: [0x0c0d10, .1, .8], dark: [0x1a2436, .4, .5],
  white: [0xe6e6e2, 0, .5], grey: [0x7d8797, .1, .6], glass: [0xa8dcff, 0, .04], orange: [0xc4602a, 0, .7], concrete: [0xa39c90, 0, .92], rock: [0x5c4c42, 0, .95], wood: [0x7a4e2c, 0, .7], water: [0x1c5a8a, .1, .15], earth: [0x2a5f9e, .05, .45], moon: [0x9a9791, 0, .95], skin: [0xd9a27e, 0, .6], cloth: [0x3d5a80, 0, .85], paper: [0xefe6d2, 0, .8] };
const GLOW = { right: 0x8fd6ff, wrong: 0xff7a5c, light: 0xfff3d6, goldray: 0xf5c469 };
let gl, boxed = [], warn = new Set();
function renderer() {
  if (gl) return gl;
  gl = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  gl.setSize(W, H, false); gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFShadowMap; gl.toneMapping = T.ACESFilmicToneMapping; gl.toneMappingExposure = 1.05;
  const s = new T.Scene(), p = (x, y, z, w, h, c, k) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  s.add(new T.Mesh(new T.SphereGeometry(30, 24, 16), new T.MeshBasicMaterial({ color: 0x0b1830, side: 1 })));
  p(-9, 5, 7, 2.6, 12, 0xcfe2ff, 9); p(9, 4, 6, 1.6, 11, 0xffd9a8, 7); p(0, 12, -2, 11, 4, 0xc3d9ff, 4); p(-3, -1.5, 12, 9, 5, 0x6f8fc0, 1.5); p(7, -1, 9, 3, 6, 0xffe2bd, 2.2); p(2, 3, -12, 14, 3, 0x6d92d0, 2.2); p(0, -9, 3, 12, 6, 0x16305c, 1.2);
  gl.env = new T.PMREMGenerator(gl).fromScene(s, .03).texture;
  return gl;
}
function material(name, shot) {
  if (GLOW[name]) return new T.MeshBasicMaterial({ color: GLOW[name], toneMapped: false, transparent: true });
  const [c, m, r] = MAT[name] || MAT.steel;
  const x = new T.MeshStandardMaterial({ color: c, metalness: m, roughness: r, envMap: gl.env, envMapIntensity: 1, side: 2 });
  if (name === "glass") Object.assign(x, { transparent: true, opacity: .34, depthWrite: false, envMapIntensity: 1.8 });
  if (r > .7) x.envMapIntensity = .35;
  return x;
}
/** a profile [[r, y], ...] turned around the y axis, with exact normals: no ripples in reflections */
function lathe(prof, closed, sweep = [0, 360], seg = 144) {
  const P = [], N = [], I = [], n = prof.length, edges = closed ? n : n - 1, a0 = sweep[0] * Math.PI / 180, a1 = sweep[1] * Math.PI / 180, full = sweep[1] - sweep[0] >= 360;
  const nor = e => { const [a, b] = [prof[(e + n) % n], prof[(e + 1 + n) % n]], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [dy / l, -dx / l, l]; };
  const area = prof.reduce((s, p, i) => { const q = prof[(i + 1) % n]; return s + p[0] * q[1] - q[0] * p[1]; }, 0), f = closed && area < 0 ? -1 : 1;
  for (let e = 0; e < edges; e++) {
    const me = nor(e); if (me[2] < 1e-9) continue;
    const soft = o => { if (!closed && (o < 0 || o >= edges)) return me; const q = nor(o); return q[2] > 1e-9 && q[0] * me[0] + q[1] * me[1] > .85 ? [(q[0] + me[0]) / 2, (q[1] + me[1]) / 2] : me; };
    const A = prof[e], B = prof[(e + 1) % n], na = soft(e - 1), nb = soft(e + 1), base = P.length / 3;
    for (let i = 0; i <= seg; i++) { const a = mix(a0, a1, i / seg), c = Math.cos(a), s = Math.sin(a); for (const [p, q] of [[A, na], [B, nb]]) { P.push(p[0] * c, p[1], p[0] * s); const l = Math.hypot(q[0], q[1]) || 1; N.push(f * q[0] / l * c, f * q[1] / l, f * q[0] / l * s); } }
    for (let i = 0; i < seg; i++) { const k = base + i * 2; I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  }
  if (closed && !full) for (const [a, d] of [[a0, 1], [a1, -1]]) {           // the cut faces
    const sh = T.ShapeUtils.triangulateShape(prof.map(p => new T.Vector2(...p)), []), base = P.length / 3, c = Math.cos(a), s = Math.sin(a);
    for (const p of prof) { P.push(p[0] * c, p[1], p[0] * s); N.push(d * s, 0, -d * c); }
    for (const q of sh) I.push(...q.map(i => i + base));
  }
  const b = new T.BufferGeometry(); b.setAttribute("position", new T.Float32BufferAttribute(P, 3)); b.setAttribute("normal", new T.Float32BufferAttribute(N, 3)); b.setIndex(I); return b;
}
function bar(pts, r) {                                                        // a rod through the points, round at the joints
  const g0 = [], U = new T.Vector3(0, 1, 0);
  for (let i = 0; i + 1 < pts.length; i++) { const a = new T.Vector3(...pts[i]), b = new T.Vector3(...pts[i + 1]), d = b.clone().sub(a), l = d.length(); if (l < 1e-5) continue; const c = new T.CylinderGeometry(r, r, l, 14, 1); c.applyQuaternion(new T.Quaternion().setFromUnitVectors(U, d.normalize())); c.translate(...a.add(b).multiplyScalar(.5).toArray()); g0.push(c); if (i) { const s = new T.SphereGeometry(r, 12, 8); s.translate(...pts[i]); g0.push(s); } }
  return merge(g0);
}
function merge(gs) { const P = [], N = [], I = []; for (const q of gs) { const b = P.length / 3; P.push(...q.attributes.position.array); N.push(...q.attributes.normal.array); I.push(...[...q.index.array].map(i => i + b)); q.dispose(); } const b = new T.BufferGeometry(); b.setAttribute("position", new T.Float32BufferAttribute(P, 3)); b.setAttribute("normal", new T.Float32BufferAttribute(N, 3)); b.setIndex(I); return b; }
const arc = (n, f) => Array.from({ length: n + 1 }, (_, i) => f(i / n));
const SHAPE = {
  box: p => new T.RoundedBoxGeometry(...p.size, 3, Math.min(...p.size) * (p.round ?? .06)),
  ball: p => new T.SphereGeometry(p.r, 64, 40),
  cyl: p => { const r2 = p.r2 ?? p.r, h = p.h / 2, i = p.hole || 0, b = Math.min(.02 * p.r, h / 3); return lathe([[i, -h], [p.r - b, -h], [p.r, -h + b], [r2, h - b], [Math.max(i, r2 - b), h], [i, h]], true, p.sweep); },
  ring: p => lathe(arc(16, k => [p.r + p.w * Math.cos(k * 6.2832), p.w * Math.sin(k * 6.2832)]).slice(0, -1), true, p.sweep, 200),
  lathe: p => lathe(p.profile, true, p.sweep),
  // a mirror or bowl. sag lowers only the outer part, like a wrongly polished edge
  dish: p => { const i = p.hole || 0, q = arc(48, k => { const r = mix(i, p.r, k); return [r, p.depth * (r / p.r) ** 2 - (p.sag || 0) * Math.max(0, (r / p.r - .35) / .65) ** 2]; }); return lathe([...q, [p.r, -p.thick], [i, -p.thick]], true, p.sweep, 200); },
  lens: p => { const e = p.thick * .16, m = p.thick / 2; return lathe([...arc(20, k => [p.r * k, m - (m - e) * k * k]), ...arc(20, k => [p.r * (1 - k), -(m - (m - e) * (1 - k) ** 2)])], true); },
  tube: p => bar(p.pts, p.r),
  spring: p => bar(arc(p.turns * (p.fine || 16), k => [p.r * Math.cos(k * p.turns * 6.2832), mix(-p.h / 2, p.h / 2, k), p.r * Math.sin(k * p.turns * 6.2832)]), p.w),
};
const KEYS = ["pos", "turn", "scale", "fade", "size", "r", "r2", "h", "w", "hole", "depth", "thick", "sag", "round"];
const lerp = (a, b, k) => Array.isArray(a) ? a.map((x, i) => mix(x, b[i], k)) : mix(a, b, k);
const DEF = { pos: [0, 0, 0], turn: [0, 0, 0], scale: 1, fade: 1, sag: 0, hole: 0 };
function state(p, moves, t) {
  const s = {}; for (const k of KEYS) s[k] = p[k] ?? DEF[k];
  for (const m of moves) { const k = (m.even ? clamp : io)((t - m.at) / m.for); if (k <= 0) continue; for (const q of KEYS) if (m[q] !== undefined) s[q] = lerp(s[q] ?? (q === "r2" ? s.r : 0), m[q], k); if (m.by) s.pos = s.pos.map((x, i) => x + m.by[i] * k);
    if (m.circle) { const u = clamp((t - m.at) / m.for), c = m.circle, a = u * c.turns * 6.2832, r = c.r * Math.min(1, u * 8, (1 - u) * 8) * (.72 + .28 * Math.sin(a * .37)); s.pos = [s.pos[0] + r * Math.cos(a), s.pos[1] + (c.lift || 0) * (r / c.r) ** 2, s.pos[2] + r * Math.sin(a)]; }
    if (m.spin) s.turn = s.turn.map((x, i) => x + m.spin[i] * Math.min(t - m.at, m.for)); }
  return s;
}
function build(show) {
  renderer();
  const sc = new T.Scene(), by = {}, all = [];
  for (const p of show.parts) {
    const grp = new T.Group(), n = p.copies?.n || 1;
    let mesh = null;
    if (p.shape !== "group") {
      const mat = material(p.mat); mesh = new T.Group();
      for (let i = 0; i < n; i++) { const m = new T.Mesh(SHAPE[p.shape](p), mat), c = p.copies; if (c?.step) m.position.set(...c.step.map(x => x * i)); if (c?.around) { const a = (i / n + (c.start || 0) / 360) * 6.2832; m.position.set(c.around * Math.cos(a), 0, c.around * Math.sin(a)); m.rotation.y = -a; } m.castShadow = m.receiveShadow = !GLOW[p.mat] && p.mat !== "glass"; mesh.add(m); }
      grp.add(mesh); grp.mat = mat; grp.solid = mat.opacity;
    }
    (p.in ? by[p.in].grp : sc).add(grp);
    all.push(by[p.id] = { p, grp, mesh, moves: (show.moves || []).filter(m => m.part === p.id), sig: "" });
  }
  const rays = (show.rays || []).map(r => { const m = new T.Mesh(new T.BufferGeometry(), material(r.tone === "wrong" ? "wrong" : r.tone === "gold" ? "goldray" : "right")); (r.in ? by[r.in].grp : sc).add(m); return { r, m }; });
  const key = new T.DirectionalLight(0xdfeaff, 2.6), warm = new T.DirectionalLight(0xffcf9a, 1.1), rim = new T.DirectionalLight(0x6fa4ff, 1.6);
  for (const l of [key, warm, rim]) sc.add(l, l.target); sc.add(new T.HemisphereLight(0x9fc0ff, 0x0a1326, .55));
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 5;
  if (show.floor !== undefined) { const f = new T.Mesh(new T.CircleGeometry(400, 64), new T.ShadowMaterial({ opacity: .45 })); f.rotation.x = -Math.PI / 2; f.position.y = show.floor; f.receiveShadow = true; sc.add(f); }
  const cam = new T.PerspectiveCamera(30, W / H, .01, 2000);
  return { sc, by, all, rays, cam, key, warm, rim };
}
function cut(pts, u) {                                                        // the first part of a path, by length
  const L = pts.slice(1).map((p, i) => Math.hypot(...p.map((x, k) => x - pts[i][k]))); let left = u * L.reduce((a, b) => a + b, 0); const o = [pts[0]];
  for (let i = 0; i < L.length; i++) { if (left >= L[i]) { o.push(pts[i + 1]); left -= L[i]; } else { if (left > 1e-4) o.push(pts[i].map((x, k) => mix(x, pts[i + 1][k], left / L[i]))); break; } }
  return o;
}
function camera(show, t, d) {
  const c = show.camera; let e = c[0].eye, l = c[0].look, f = c[0].lens || 40;
  for (let i = 1; i < c.length; i++) { const k = io((t - c[i].at) / c[i].for); e = lerp(e, c[i].eye, k); l = lerp(l, c[i].look, k); f = mix(f, c[i].lens || f, k); }
  const a = (t / Math.max(d, 1) - .5) * .11 * (show.drift ?? 1), x = e[0] - l[0], z = e[2] - l[2];   // it never stands completely still
  return { eye: [l[0] + x * Math.cos(a) - z * Math.sin(a), e[1], l[2] + x * Math.sin(a) + z * Math.cos(a)], look: l, lens: f };
}
const DRAW = {}, READY = {};
DRAW.scene = (t, d, q, box) => {
  const w = box.w ||= build(q); q.stars ? starry(t) : backdrop(t);
  for (const x of w.all) {
    const s = state(x.p, x.moves, t), sig = JSON.stringify(KEYS.slice(4).map(k => s[k]));
    x.grp.position.set(...s.pos); x.grp.rotation.set(...s.turn.map(a => a * Math.PI / 180)); x.grp.scale.setScalar(Math.max(1e-4, s.scale)); x.grp.visible = s.fade > .004;
    if (x.mesh && sig !== x.sig) { x.sig = sig; const p = { ...x.p }; for (const k of KEYS.slice(4)) if (s[k] !== undefined) p[k] = s[k]; const n = SHAPE[p.shape](p); x.mesh.children[0].geometry.dispose(); x.mesh.children.forEach(m => m.geometry = n); }
    if (x.grp.mat) { const o = s.fade * x.grp.solid, m = x.grp.mat, was = m.transparent; m.opacity = o; m.transparent = o < .999 || !!GLOW[x.p.mat]; if (was !== m.transparent) m.needsUpdate = true; }
  }
  for (const { r, m } of w.rays) { const u = (r.even ? clamp : io)((t - r.at) / r.for), o = r.until ? 1 - tw(t, r.until, .4) : 1; m.visible = u > 0 && o > 0; if (m.visible) { m.geometry.dispose(); m.geometry = bar(cut(r.pts, u), r.r || .02); m.material.opacity = o; } }
  const c = camera(q, t, d), dist = Math.hypot(...c.eye.map((x, i) => x - c.look[i])), v = w.cam;
  v.aspect = W / H; v.fov = 2 * Math.atan(12 / c.lens * (tall ? 1.55 : 1)) * 180 / Math.PI; v.near = dist / 60; v.far = dist * 40; v.position.set(...c.eye); v.lookAt(...c.look); v.updateProjectionMatrix(); v.updateMatrixWorld();
  const side = (l, a, b, k) => { l.target.position.set(...c.look); l.position.set(c.look[0] + a * dist, c.look[1] + b * dist, c.look[2] + k * dist); };
  const lt = q.light || [-.7, 1.1, .8]; side(w.key, ...lt); side(w.warm, 1, .35, .7); side(w.rim, .2, .5, -1.2);
  const h = dist * .75, k = w.key.shadow.camera; if (k.right !== h) { k.left = k.bottom = -h; k.right = k.top = h; k.near = .01; k.far = dist * 4; k.updateProjectionMatrix(); }
  w.sc.updateMatrixWorld(true); gl.setClearAlpha(0); gl.render(w.sc, v); g.drawImage(gl.domElement, 0, 0);
  const at = on => { const p = Array.isArray(on) ? new T.Vector3(...on) : new T.Vector3(...(on.off || [0, 0, 0])).applyMatrix4(w.by[on.part].grp.matrixWorld); p.project(v); return [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H]; };
  for (const m of q.dims || []) { const o = vis(t, m.at, m.until); if (o <= 0) continue; const a = at(m.a), b = at(m.b), k = tw(t, m.at, .6, io), c1 = tone(m.tone); const e = [mix(a[0], b[0], k), mix(a[1], b[1], k)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l * 14 * S, ny = (b[0] - a[0]) / l * 14 * S;
    line(...a, ...e, c1, 4, o); line(a[0] - nx, a[1] - ny, a[0] + nx, a[1] + ny, c1, 4, o); line(e[0] - nx, e[1] - ny, e[0] + nx, e[1] + ny, c1, 4, o);
    const left = m.side === "left", wd = wide(m.text, 60, 700), lx = (a[0] + b[0]) / 2 + (left ? -34 : 34) * S; text(m.text, left ? Math.max(lx, wd + 40 * S) : Math.min(lx, W - wd - 40 * S), (a[1] + b[1]) / 2 + (m.dy || 0) * S, { size: 60, w: 700, color: c1, at: left ? "right" : "left", o: o * tw(t, m.at + .3, .4) }); }
  for (const m of q.labels || []) mark(...at(m.on), m.dx ?? 130, m.dy ?? -60, m.text, tone(m.tone), t, m.at, m.until);
};

// --- real pictures ---
READY.photo = async (q, box) => { for (const k of ["img", "then"]) if (q[k]) { const i = new Image(); i.src = "pic/" + q[k]; await i.decode(); box[k] = i; } };
DRAW.photo = (t, d, q, box) => {
  let v = { x: .5, y: .5, w: 1, ...q.view }; for (const m of q.moves || []) { const k = io((t - m.at) / m.for); v = { x: mix(v.x, m.x, k), y: mix(v.y, m.y, k), w: mix(v.w, m.w, k) }; }
  const put = (im, blur) => { const s = Math.max(W / im.width, H / im.height) / v.w * (1 + .02 * t / Math.max(d, 1)), iw = im.width * s, ih = im.height * s; const x = clamp(W / 2 - v.x * iw, W - iw, 0), y = clamp(H / 2 - v.y * ih, H - ih, 0); if (blur) g.filter = `blur(${blur * S}px)`; g.drawImage(im, x, y, iw, ih); g.filter = "none"; return [x, y, iw, ih]; };
  g.fillStyle = "#02040c"; g.fillRect(0, 0, W, H);
  const b = q.blur, r = put(box.img, b ? b.px * io((t - b.at) / b.for) : 0);
  if (box.then) { const x = W * (1 - io((t - q.wipe.at) / q.wipe.for)); if (x < W) { g.save(); g.beginPath(); g.rect(x, 0, W, H); g.clip(); put(box.then); g.restore(); if (x > 0) { g.save(); g.shadowColor = TONE.right; g.shadowBlur = 40 * S; g.fillStyle = INK; g.fillRect(x - 3 * S, 0, 6 * S, H); g.restore(); } } }
  for (const m of q.marks || []) { const x = r[0] + m.x * r[2], y = r[1] + m.y * r[3], o = vis(t, m.at, m.until), R = (m.r || .04) * r[2], c = tone(m.tone); if (o <= 0) continue; g.save(); g.globalAlpha = o; g.strokeStyle = c; g.lineWidth = 5 * S; g.beginPath(); g.arc(x, y, R, -1.2, -1.2 + 6.2832 * tw(t, m.at, .7, io)); g.stroke(); g.restore(); if (m.text) mark(x + R * .71, y - R * .71, m.dx ?? 90, m.dy ?? -60, m.text, c, t, m.at + .4, m.until); }
};
// --- a thing cut into many equal parts, one is lit: 1/50 of a hair ---
DRAW.share = (t, d, q) => {
  backdrop(t); const w = Math.min(W * .52, 1000 * S), x = tall ? (W - w) / 2 : W * .24, y0 = tall ? H * .22 : 0, y1 = tall ? H * .62 : H, n = q.n, s = w / n, k = clamp((t - q.cut) / (q.cutFor || 1.4)) * (n - 1), lit = tw(t, q.lit, .5, io), pick = Math.min(n - 1, Math.floor(n * .62));
  g.save(); g.globalAlpha = tw(t, 0, .4) * (1 - .7 * lit); g.beginPath(); g.rect(x, y0, w, y1 - y0); g.clip();
  const G = g.createLinearGradient(x, 0, x + w, 0); (q.skin === "hair" ? ["#24140c", "#7a4b2c", "#b98254", "#5f3820", "#1b0f09"] : ["#22324a", "#5b7698", "#a9c0da", "#4a627f", "#1b2a40"]).forEach((c, i) => G.addColorStop([0, .22, .4, .7, 1][i], c)); g.fillStyle = G; g.fillRect(x, y0, w, y1 - y0);
  if (q.skin === "hair") { g.strokeStyle = "rgba(28,15,8,.55)"; g.lineWidth = 4 * S; for (let i = 0; i < 12; i++) { const y = ((i * 150 * S + t * 26 * S) % (H + 300 * S)) - 150 * S; g.beginPath(); for (let p = 0; p <= 1.001; p += .04) g.lineTo(x + p * w, y + (34 * Math.sin(p * Math.PI) + 9 * Math.sin(p * 21 + i * 2.1)) * S); g.stroke(); } }
  g.restore();
  for (let i = 0; i < n - 1 && i < k; i++) line(x + (i + 1) * s, y0, x + (i + 1) * s, mix(y0, y1, clamp(k - i)), "#071021", 2.5);
  if (lit > 0) { g.save(); g.globalAlpha = lit; g.shadowColor = "#4fc0ff"; g.shadowBlur = 26 * S; g.fillStyle = TONE.right; g.fillRect(x + pick * s, y0, Math.max(s, 3 * S), y1 - y0); g.restore(); }
  if (tall) { text(q.whole, W / 2, H * .17, { at: "center", size: 46, o: tw(t, .3) }); text(q.big, W / 2, H * .67, { at: "center", size: 96, w: 700, color: TONE.right, o: lit }); text(q.small, W / 2, H * .72, { at: "center", o: lit }); }
  else { text(q.whole, x - 50 * S, H / 2, { at: "right", o: tw(t, .3), max: x - 90 * S }); text(q.big, x + w + 50 * S, H * .46, { size: 84, w: 700, color: TONE.right, o: lit }); text(q.small, x + w + 50 * S, H * .54, { o: lit, max: W - x - w - 80 * S }); }
};
// --- test stripes: straight = right shape, bent = wrong shape ---
DRAW.stripes = (t, d, q, box) => {
  backdrop(t); const n = q.disks.length, N = 420, big = tall ? 190 * S : Math.min(250 * S, W / n / 2.7);
  q.disks.forEach((k, i) => {
    const aside = k.aside ? tw(t, k.aside, .8, io) : 0, o = vis(t, k.at) * (1 - .72 * aside), x = tall ? W * .3 : W * (i + .5) / n, y = (tall ? H * (.2 + .2 * i) : H * .44) + 40 * S * aside; if (o <= 0) return;
    const c = (box.c ||= {})[i] ||= new OffscreenCanvas(N, N), cx = c.getContext("2d"), im = cx.createImageData(N, N), col = rgb(tone(k.tone, "right")), bend = k.bend * (k.bendAt === undefined ? 1 : tw(t, k.bendAt, 1.4, io));
    for (let j = 0; j < N; j++) for (let m = 0; m < N; m++) { const u = (m + .5) / N * 2 - 1, v = (j + .5) / N * 2 - 1, z = u * u + v * v, r = Math.sqrt(z), p = (j * N + m) * 4; if (r > 1 || r < .16) continue; const I = .5 + .5 * Math.cos(6.2832 * (4.5 * v + bend * (6 * z * z - 6 * z + 1) + t * .22 + i * .31)), L = .05 + .95 * I ** 1.3; for (let a = 0; a < 3; a++) im.data[p + a] = col[a] * L; im.data[p + 3] = 255 * Math.min(1, (1 - r) * N / 3, (r - .16) * N / 3); }
    cx.putImageData(im, 0, 0); g.save(); g.globalAlpha = o; g.drawImage(c, x - big, y - big, big * 2, big * 2); g.restore();
    const lo = vis(t, k.at + .3) * (1 - .5 * aside);
    if (tall) { text(k.name, x + big + 40 * S, y - 26 * S, { size: 40, color: tone(k.tone, "right"), o: lo, max: W - x - big - 70 * S }); text(k.says, x + big + 40 * S, y + 40 * S, { size: 32, w: 500, o: lo, max: W - x - big - 70 * S }); }
    else { text(k.name, x, y + big + 60 * S, { at: "center", size: 42, color: tone(k.tone, "right"), o: lo }); text(k.says, x, y + big + 114 * S, { at: "center", size: 33, w: 500, o: lo, max: W / n - 30 * S }); }
  });
};
// --- true sizes next to each other ---
DRAW.sizes = (t, d, q) => {
  backdrop(t); const m = Math.max(...q.items.map(i => i.value)), n = q.items.length, x = W * (tall ? .08 : .1), full = W * (tall ? .84 : .74), top = H * (tall ? .24 : .3), step = H * (tall ? .4 : .5) / Math.max(1, n - 1 || 1);
  text(q.title, x, H * (tall ? .15 : .16), { size: 46, o: vis(t, 0), max: W * .84 });
  q.items.forEach((i, k) => { const y = top + k * step, o = vis(t, i.at), w = full * i.value / m * tw(t, i.at + .1, i.for || 1.6, io), c = tone(i.tone, k ? "wrong" : "right"); if (o <= 0) return;
    text(i.name, x, y - 44 * S, { size: 36, w: 500, o }); g.save(); g.globalAlpha = o; g.fillStyle = c; g.beginPath(); g.roundRect(x, y - 8 * S, Math.max(w, 3 * S), 46 * S, Math.min(4 * S, w / 2)); g.fill(); g.restore();
    const lw = wide(i.label, 44, 700), inside = x + w + 24 * S + lw > W - 30 * S; text(i.label, inside ? x + w - 24 * S : x + w + 24 * S, y + 15 * S, { size: 44, w: 700, color: inside ? "#0a1526" : c, at: inside ? "right" : "left", o: tw(t, i.at + .5) }); });
};
// --- a curve that is drawn while the voice explains it ---
DRAW.graph = (t, d, q) => {
  backdrop(t); const x0 = W * (tall ? .12 : .14), x1 = W * (tall ? .92 : .8), y0 = H * (tall ? .62 : .8), y1 = H * (tall ? .26 : .2), a = q.x.range, b = q.y.range, X = v => mix(x0, x1, (v - a[0]) / (a[1] - a[0])), Y = v => mix(y0, y1, (v - b[0]) / (b[1] - b[0])), k = tw(t, 0, .8, io);
  text(q.title, x0, y1 - 86 * S, { size: 46, o: vis(t, 0), max: x1 - x0 }); line(x0, y0, mix(x0, x1, k), y0, TONE.soft, 3); line(x0, y0, x0, mix(y0, y1, k), TONE.soft, 3); text(q.x.name, x1, y0 + 46 * S, { size: 30, w: 500, color: TONE.soft, at: "right", o: k }); text(q.y.name, x0 + 18 * S, y1 - 22 * S, { size: 30, w: 500, color: TONE.soft, o: k });
  for (const v of q.x.ticks || []) text(String(v), X(v), y0 + 46 * S, { size: 28, w: 500, color: TONE.soft, at: "center", o: X(v) < x1 - wide(q.x.name, 30) - 60 * S ? k : 0 });
  for (const l of q.lines) { const c = tone(l.tone, "right"), P = l.pts.map(p => [X(p[0]), Y(p[1]), 0]), u = (l.even ? clamp : io)((t - l.at) / (l.for || 2)); if (u <= 0) continue; const p = cut(P, u); g.save(); g.strokeStyle = c; g.lineWidth = 7 * S; g.lineJoin = g.lineCap = "round"; if (l.dash) g.setLineDash([22 * S, 16 * S]); g.beginPath(); p.forEach(z => g.lineTo(z[0], z[1])); g.stroke(); g.restore(); const e = p.at(-1); dot(e[0], e[1], 10, c); text(l.name, e[0] + 26 * S, e[1] + (l.dy || 0) * S, { size: 36, color: c, o: tw(t, l.at + (l.for || 2) * .7), max: W - e[0] - 40 * S }); }
};
// --- dates on one line, at their true distance ---
DRAW.time = (t, d, q) => {
  backdrop(t); const n = q.events.length, a = q.from, b = q.to, p = v => (v - a) / (b - a); let now = 0; for (const e of q.events) now = mix(now, p(e.when), tw(t, e.at - .3, .9, io));
  text(q.title, W * .08, H * .14, { size: 46, o: vis(t, 0), max: W * .84 });
  if (tall) { const x = W * .16, y0 = H * .22, y1 = H * .7; line(x, y0, x, y1, "#33507a", 5); line(x, y0, x, mix(y0, y1, now), TONE.right, 7); for (const e of q.events) { const y = mix(y0, y1, p(e.when)), o = vis(t, e.at); dot(x, y, 13 * tw(t, e.at, .4), tone(e.tone, "right"), o); text(e.label, x + 46 * S, y - 22 * S, { size: 42, w: 700, color: tone(e.tone, "right"), o }); text(e.text, x + 46 * S, y + 26 * S, { size: 32, w: 500, o, max: W * .72 }); } }
  else { const x0 = W * .08, x1 = W * .92, y = H * .54; line(x0, y, x1, y, "#33507a", 5); line(x0, y, mix(x0, x1, now), y, TONE.right, 7); q.events.forEach((e, i) => { const x = mix(x0, x1, p(e.when)), o = vis(t, e.at), up = i % 2 ? 1 : -1, len = 90 * S * tw(t, e.at, .4), w = 380 * S, side = x > W * .75 ? "right" : x < W * .25 ? "left" : "center"; line(x, y, x, y + up * len, tone(e.tone, "right"), 3, o); dot(x, y, 13 * tw(t, e.at, .4), tone(e.tone, "right"), o); text(e.label, x, y + up * 122 * S, { size: 44, w: 700, at: side, color: tone(e.tone, "right"), o }); text(e.text, x, y + up * (up > 0 ? 184 : 196) * S, { size: 32, w: 500, at: side, o, max: w }); }); }
};
// --- things that are checked one after another ---
DRAW.list = (t, d, q) => {
  backdrop(t); const n = q.items.length, x = W * (tall ? .08 : .2), y0 = H * (tall ? .28 : .34), s = Math.min(130 * S, H * (tall ? .4 : .5) / n); text(q.title, x, H * (tall ? .18 : .2), { size: 50, w: 700, o: vis(t, 0), max: W * .84 });
  q.items.forEach((i, k) => { const y = y0 + k * s, o = vis(t, i.at), c = tone(i.tone || (i.ok ? "right" : "wrong")), u = tw(t, i.mark ?? i.at + .6, .45, io), r = 26 * S, X = x + r; if (o <= 0) return; g.save(); g.globalAlpha = o; g.strokeStyle = u > 0 ? c : TONE.soft; g.lineWidth = 4 * S; g.beginPath(); g.arc(X, y, r, 0, 7); g.stroke(); g.restore();
    const P = i.ok ? [[X - 11 * S, y + 1 * S, 0], [X - 3 * S, y + 10 * S, 0], [X + 13 * S, y - 10 * S, 0]] : null; if (u > 0) { if (P) { const p = cut(P, u); for (let z = 1; z < p.length; z++) line(p[z - 1][0], p[z - 1][1], p[z][0], p[z][1], c, 6); } else { line(X - 10 * S, y - 10 * S, mix(X - 10 * S, X + 10 * S, u), mix(y - 10 * S, y + 10 * S, u), c, 6); if (u > .5) line(X + 10 * S, y - 10 * S, mix(X + 10 * S, X - 10 * S, u * 2 - 1), mix(y - 10 * S, y + 10 * S, u * 2 - 1), c, 6); } }
    text(i.text, x + 84 * S + 24 * S * (1 - tw(t, i.at)), y, { size: 42, o, max: W * (tall ? .78 : .66), color: u > 0 && !i.ok ? c : INK }); });
};
// --- one number that counts up ---
DRAW.number = (t, d, q) => {
  backdrop(t); const u = tw(t, q.at, q.for || 1.5, io), dec = q.decimals || 0, v = mix(q.from || 0, q.value, u).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }), y = H * (tall ? .4 : .46), z = 1 + .03 * t / Math.max(d, 1);
  g.save(); g.translate(W / 2, y); g.scale(z, z); g.translate(-W / 2, -y); text((q.before || "") + v + (q.unit ? " " + q.unit : ""), W / 2, y, { size: tall ? 130 : 210, w: 700, at: "center", color: tone(q.tone, "right"), o: vis(t, q.at - .2) }); const f = (q.from || 0) === q.value ? 1 : u; line(W / 2 - 320 * S * f, y + 135 * S, W / 2 + 320 * S * f, y + 135 * S, tone(q.tone, "right"), 5, .7); text(q.text, W / 2, y + 205 * S, { size: 44, w: 500, at: "center", o: vis(t, q.textAt ?? q.at + .8), max: W * .8 }); g.restore();
};
// --- somebody's exact words, lit as they are spoken ---
DRAW.quote = (t, d, q, box, sh) => {
  backdrop(t); const size = tall ? 58 : 64, max = W * (tall ? .84 : .68), x = W * (tall ? .08 : .16), words = q.text.split(/\s+/); face(size, 600); let cx = x, cy = 0; const L = 1.35 * size * S, P = words.map(w => { const n = g.measureText(w + " ").width; if (cx + n > x + max) { cx = x; cy += L; } const p = [cx, cy]; cx += n; return p; }), y = H * (tall ? .4 : .46) - cy / 2;
  line(x - 40 * S, y - 40 * S, x - 40 * S, mix(y - 40 * S, y + cy + 40 * S, tw(t, .1, .8, io)), TONE.gold, 6); const at = q.words || []; words.forEach((w, i) => text(w, x + P[i][0] - x, y + P[i][1], { size, o: .28 * tw(t, .2) + .72 * tw(t, at[i] ?? .2 + i * .22, .25) }));
  text(q.who, x, y + cy + 100 * S, { size: 36, w: 500, color: TONE.gold, o: tw(t, .8), max });
};

// --- our own opening and closing: a steel ring in two halves that do not meet exactly ---
const OFF = .085, CLACK = 1.3, NAME = 3;                                  // film.py puts the sounds at the same moments
function halves() {                                                          // axis toward the camera, cut from top to bottom
  const P = [];
  for (const [id, sweep, glow] of [["L", [90, 270], "right"], ["R", [-90, 90], "wrong"]]) {
    P.push({ id, shape: "group" }, { id: id + "f", shape: "group", turn: [90, 0, 0], in: id });
    const add = (n, q) => P.push({ id: id + n, in: id + "f", sweep, ...q });
    add("body", { shape: "cyl", mat: "steel", r: 1.5, hole: 1.17, h: .36 }); add("lip", { shape: "ring", mat: "silver", r: 1.5, w: .035, pos: [0, .15, 0] }); add("in", { shape: "cyl", mat: "brass", r: 1.18, hole: 1.09, h: .44 });
    add("glow", { shape: "ring", mat: glow, r: 1.055, w: .022, pos: [0, .2, 0], fade: 0 });
    for (let i = 0; i < 40; i++) { const d = sweep[0] + 2.25 + i * 4.5, a = d * Math.PI / 180, big = i % 5 === 2, l = big ? .17 : .095, r = 1.44 - l / 2; add("t" + i, { shape: "box", mat: "black", size: [l, .02, big ? .017 : .011], round: .01, pos: [r * Math.cos(a), .183, r * Math.sin(a)], turn: [0, -d, 0] }); }
  }
  return P;
}
function bloom(box, k) {                                                     // bright things shine a little
  const w = W >> 2, h = H >> 2, c = box.bloom ||= new OffscreenCanvas(w, h), x = c.getContext("2d"); x.filter = "brightness(.62) contrast(3.2)"; x.drawImage(cv, 0, 0, w, h);
  g.save(); g.globalCompositeOperation = "lighter"; g.globalAlpha = k; g.filter = `blur(${26 * S}px)`; g.drawImage(c, 0, 0, W, H); g.restore();
}
function flash(x, y, c, k, len) {                                            // light through the gap
  if (k <= 0) return; g.save(); g.globalCompositeOperation = "lighter"; g.globalAlpha = clamp(k); const [r, a, b] = rgb(c);
  const q = g.createRadialGradient(x, y, 0, x, y, len * .5); q.addColorStop(0, `rgba(${r},${a},${b},.75)`); q.addColorStop(1, `rgba(${r},${a},${b},0)`); g.fillStyle = q; g.fillRect(0, 0, W, H);
  const v = g.createLinearGradient(0, y - len, 0, y + len); v.addColorStop(0, `rgba(${r},${a},${b},0)`); v.addColorStop(.5, `rgba(255,240,225,.95)`); v.addColorStop(1, `rgba(${r},${a},${b},0)`); g.fillStyle = v; g.fillRect(x - 3 * S, y - len, 6 * S, 2 * len); g.restore();
}
function brandLine(y, k, off, joined) {                                      // blue and red never meet, until the closing
  const c = joined > .5 ? TONE.right : TONE.wrong; line(mix(W / 2 - 7 * S, 0, k), y, W / 2 - 7 * S * (1 - joined), y, TONE.right, 4, k > 0 ? 1 : 0); line(W / 2 + 7 * S * (1 - joined), y + off, mix(W / 2 + 7 * S, W, k), y + off, c, 4, k > 0 ? 1 : 0);
}
function brandName(name, y, size, t, at, slip) {                             // the last word drops
  const w = name.split(" "), last = w.pop(), head = w.join(" ") + " ", a = wide(head, size, 700), b = wide(last, size, 700), x = W / 2 - (a + b) / 2, o = tw(t, at, .3), rise = 26 * S * (1 - tw(t, at, .5));
  text(head.trim(), x, y + rise, { size, w: 700, o }); const k = slip === undefined ? 0 : spring(t - slip); text(last, x + a, y + rise + 15 * S * k, { size, w: 700, o, color: k > .3 ? TONE.wrong : INK });
}
const spring = u => u <= 0 ? 0 : 1 - Math.exp(-u * 26) * Math.cos(u * 60);   // falls hard, shakes once, stands
DRAW.opening = (t, d, q, box, sh) => {
  if (q.sign === "goose") return TOON.opening(t, d, q, box, sh);
  if (SIGN[q.sign]) return signed(t, d, q, box, false);
  box.q ||= { type: "scene", stars: false, drift: .55, light: [-.6, .9, 1.1], parts: halves(), moves: [
    { part: "L", at: 0, for: .01, pos: [-.62, 0, 0] }, { part: "R", at: 0, for: .01, pos: [.62, 0, 0] },
    { part: "Lglow", at: CLACK + .15, for: .5, fade: 1 }, { part: "Rglow", at: CLACK + .15, for: .5, fade: 1 }],
    camera: [{ eye: [.95, 2.15, 1.75], look: [0, 1.22, .1], lens: 46 }, { at: CLACK + .3, for: 1.1, eye: [0, .1, 10.4], look: [0, -.74, 0], lens: 44 }] };
  const m = box.q.moves, u = clamp(t / CLACK) ** 3, gap = .62 * (1 - u), hit = t >= CLACK ? Math.exp(-(t - CLACK) * 9) * Math.cos((t - CLACK) * 70) * .02 : 0;
  Object.assign(m[0], { at: -1, pos: [-gap - hit, 0, 0] }); Object.assign(m[1], { at: -1, pos: [gap + hit, -OFF, 0] });
  DRAW.scene(t, d, box.q, box);
  const dark = .72 * (1 - tw(t, .1, .9, io)); if (dark > 0) { g.fillStyle = `rgba(3,7,15,${dark})`; g.fillRect(0, 0, W, H); }
  const p = new T.Vector3(0, 1.3, .2).project(box.w.cam); flash((p.x + 1) / 2 * W, (1 - p.y) / 2 * H, TONE.wrong, t < CLACK ? .25 * u : 1.1 * Math.exp(-(t - CLACK) * 3.2), H * .62);
  bloom(box, .5);
  const y = H * (tall ? .6 : .75), size = tall ? 104 : 128; brandName(q.name, y, size, t, NAME - .42, NAME);
  brandLine(y + size * S * .78, tw(t, NAME, .55, out), 11 * S, 0); text(q.line, W / 2, y + size * S * 1.22, { size: tall ? 40 : 38, w: 500, at: "center", o: tw(t, NAME + .35, .4), color: TONE.soft });
};
const FIT = 1.5;
DRAW.ending = (t, d, q, box, sh) => {
  if (q.sign === "goose") return TOON.ending(t, d, q, box, sh);
  if (SIGN[q.sign]) return signed(t, d, q, box, true);
                                             // left: the ring and the words. right: room for the next film and the subscribe button of YouTube
  box.q ||= { type: "scene", drift: .9, light: [-.6, .9, 1.1], parts: halves(), camera: [{ eye: [1.9, .3, 10.5], look: [1.9, -.25, 0], lens: 40 }, { at: 0, for: d, eye: [1.9, .3, 9.7], look: [1.9, -.25, 0] }],
    moves: [{ part: "R", at: 0, for: .01, pos: [0, 0, 0] }, { part: "Lglow", at: -1, for: .1, fade: 1 }, { part: "Rglow", at: -1, for: .1, fade: 1 }, { part: "Lf", at: FIT + .5, for: 60, spin: [0, 0, 0] }] };
  const k = t < FIT ? 0 : clamp(spring(t - FIT), 0, 1.15); Object.assign(box.q.moves[0], { at: -1, pos: [.012 * (1 - Math.min(k, 1)), -OFF * (1 - k), 0] });
  DRAW.scene(t, d, box.q, box); const m = box.w.by.Rglow.grp.mat; m.color.set(k > .5 ? GLOW.right : GLOW.wrong);
  const p = new T.Vector3(0, 1.3, .2).project(box.w.cam); flash((p.x + 1) / 2 * W, (1 - p.y) / 2 * H, TONE.right, t < FIT ? 0 : .8 * Math.exp(-(t - FIT) * 3), H * .4); bloom(box, .45);
  const y = H * .82; brandLine(y, 1, 11 * S * (1 - Math.min(k, 1)), Math.min(k, 1)); text(q.name, 60 * S, y + 62 * S, { size: 46, w: 700 });
  if (q.next) { text("Next film", W * .56, H * .13, { size: 30, w: 500, color: TONE.gold, o: tw(t, FIT + .5) }); text(q.next, W * .56, H * .2, { size: 46, w: 700, o: tw(t, FIT + .65), max: W * .4 }); }
};

// --- the signs of the other channels: a screwed down spring, a stone on a rope, a line into the deep, coins that fall ---
// each: parts, moves, camera; hit = the big moment, name = when the words come. film.py reads the same moments from OPEN.
const range = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const SIGN = {
  spring: { hit: 1.75, name: 2.35, look: [0, .1, 0], far: 9.6, make: hit => { const free = 1.25, tight = .62;
    const screw = (id, x) => [{ id, shape: "group", pos: [x, 1.95, 0] }, { id: id + "h", in: id, shape: "cyl", mat: "brass", r: .3, h: .17 }, { id: id + "s", in: id, shape: "box", mat: "black", size: [.42, .05, .07], pos: [0, .075, 0] }, { id: id + "b", in: id, shape: "cyl", mat: "brass", r: .115, h: 1.9, pos: [0, -1, 0] }, { id: id + "t", in: id, shape: "spring", mat: "brass", r: .125, h: 1.8, w: .035, turns: 15, pos: [0, -1, 0] }];
    return { parts: [{ id: "base", shape: "box", mat: "cream", size: [3.5, .26, 1.5], pos: [0, -1.38, 0] }, { id: "top", shape: "group", pos: [0, free, 0] }, { id: "plate", in: "top", shape: "box", mat: "cream", size: [3.5, .22, 1.5] }, { id: "coil", shape: "spring", mat: "yellow", r: .62, h: 2.4, w: .1, turns: 6, fine: 40, pos: [0, 0, 0] }, ...screw("a", -1.35), ...screw("b", 1.35)],
      frame: (t, m) => { const k = io(t / (hit - .25)), u = t - hit, y = u < 0 ? mix(free, -tight + .55, k) : mix(-tight + .55, free, 1 - Math.exp(-u * 5) * Math.cos(u * 19)), fly = Math.max(0, u);
        m.top.pos = [0, y, 0]; m.top.turn = [0, 0, u > 0 ? 5 * Math.exp(-u * 4) * Math.sin(u * 15) : 0]; m.coil.h = y - .11 + 1.25; m.coil.pos = [0, (y - .11 - 1.25) / 2, 0];
        for (const [n, s] of [["a", -1], ["b", 1]]) { m[n].pos = [s * (1.35 + fly * 1.6), (u < 0 ? y + .2 : -.07 + 2.2) + (u < 0 ? 0 : fly * 9 - fly * fly * 3 - 2), 0]; m[n].turn = [fly * 200, -900 * k, s * fly * 260]; m[n + "h"].fade = m[n + "s"].fade = m[n + "b"].fade = m[n + "t"].fade = fly > .8 ? 0 : 1; } } }; } },
  stone: { hit: 1.6, name: 2.3, look: [0, .1, 0], far: 11.6, make: hit => { const L = 1.42, H1 = .84, wall = []; for (let r = 0; r < 3; r++) for (let c = -3; c <= 3; c++) { const x = c * L + (r % 2 ? L / 2 : 0); if (r === 2 && (c === 0 || Math.abs(c) > 2)) continue; if (Math.abs(x) > 4.4) continue; wall.push({ id: `w${r}_${c + 3}`, shape: "box", mat: ["sand", "sand3", "sand2", "sand", "sand3"][(r * 3 + c * 7 + 35) % 5], size: [L - .03, H1 - .02, 1.15 + .1 * ((r + c + 9) % 3)], round: .05, pos: [x, -1.25 + r * H1, 0] }); }
    const X = (L - .03) / 2 + .03, Y = H1 / 2 + .02, Z = .64;
    return { parts: [{ id: "soil", shape: "cyl", mat: "soil", r: 26, h: .5, pos: [0, -1.92, 0] }, ...wall, { id: "s", shape: "group", pos: [0, 4, 0] }, { id: "sb", in: "s", shape: "box", mat: "sand", size: [L - .04, H1 - .02, 1.2], round: .05 }, ...[-.4, .4].map((x, i) => ({ id: "r" + i, in: "s", shape: "tube", mat: "rope", r: .045, pts: [[x, -Y, -Z], [x, -Y, Z], [x, Y, Z], [0, 1.5, 0], [x, Y, -Z], [x, -Y, -Z]] })), { id: "up", in: "s", shape: "tube", mat: "rope", r: .055, pts: [[0, 1.5, 0], [0, 12, 0]] }],
      frame: (t, m) => { const k = clamp(t / hit), u = t - hit, y = .43; m.s.pos = [.12 * Math.sin(t * 2.6) * (1 - k), u < 0 ? mix(3.1, y, k < .82 ? k * .86 : mix(.705, 1, ((k - .82) / .18) ** 2)) : y + .02 * Math.exp(-u * 12) * Math.cos(u * 60), 0]; m.s.turn = [0, 14 * (1 - k) * Math.sin(t * 1.4 + 1), 3 * Math.sin(t * 2.6 + .8) * (1 - k)]; } }; } },
  depth: { hit: 2.0, name: 2.55, look: [0, .1, 0], far: 9.4, make: hit => ({ parts: [{ id: "line", shape: "cyl", mat: "rope", r: .035, h: 60, pos: [0, 30, 0] }, ...range(11, i => ({ id: "k" + i, shape: "ring", mat: i === 0 ? "right" : "brass", r: .1, w: .055, pos: [0, 1.5 + i * 2.2, 0] })), { id: "lead", shape: "group", pos: [0, 0, 0] },
        { id: "leadb", in: "lead", shape: "cyl", mat: "brass", r: .42, r2: .16, h: 1.25 }, { id: "eye", in: "lead", shape: "ring", mat: "brass", r: .14, w: .045, pos: [0, .75, 0], turn: [90, 0, 0] }, { id: "lamp", in: "lead", shape: "ball", mat: "light", r: .12, pos: [0, .22, .36] },
        ...range(150, i => ({ id: "p" + i, shape: "ball", mat: "white", r: .012 + .012 * (i % 3), pos: [((i * 37 % 71) / 71 - .5) * 7, .3 + i * .19, 1.6 - (i * 23 % 41) / 41 * 4], fade: .75 })), { id: "bed", shape: "ball", mat: "seabed", r: 40, pos: [0, -40.62, 0] }, ...range(9, i => ({ id: "rock" + i, shape: "ball", mat: "rock", r: .16 + .1 * (i * 7 % 4), pos: [(i % 2 ? 1 : -1) * (.9 + i * .42), -.66, -1.4 + (i * 5 % 7) * .4] }))],
      frame: (t, m) => { const k = clamp(t / hit), drop = 24 * (1 - k) ** 1.5; for (const n in m) if (n === "lead" || n === "line" || /^k\d/.test(n)) m[n].pos = [m[n].home[0], m[n].home[1] + drop, m[n].home[2]]; }, follow: t => 24 * (1 - clamp(t / hit)) ** 1.5 }) },
  coins: { hit: 2.0, name: 2.5, look: [.1, .1, 0], far: 10.4, make: hit => { const n = [4, 7, 11, 16, 23], P = []; n.forEach((c, i) => { for (let j = 0; j < c; j++) P.push({ id: `c${i}_${j}`, shape: "cyl", mat: j % 6 === 5 ? "brass" : "gold", r: .44, h: .105, pos: [-2.3 + i * 1.12, -1.3 + j * .112, 0] }); });
    return { parts: [{ id: "table", shape: "box", mat: "dark", size: [7.2, .14, 2.2], pos: [-.05, -1.43, 0] }, ...P],
      frame: (t, m) => { const u = Math.max(0, t - hit + .12); n.forEach((c, i) => { for (let j = 0; j < c; j++) { const o = m[`c${i}_${j}`], a = .1 + i * .26 + j * .022, k = clamp((t - a) / .22), [x, y, z] = o.home; o.fade = k > 0 ? 1 : 0; o.pos = [x + .03 * Math.sin(j * 9 + i), y + .9 * (1 - k) ** 2, z + .03 * Math.cos(j * 7)]; o.turn = [0, 0, 0];
          if (i === 4 && j > 2 && u > 0) { const h = (j - 2) / 21, r = Math.sin(j * 12.9) , w = Math.max(0, u - .1 * (1 - h)), lean = 1.5 * w * w * (1 + h * 2.4), fall = 6.2 * w * w * (.25 + h * .6); const Y = y - fall, floor = -1.3 + .06 * (j % 4), down = Y < floor; const st = down ? Math.sqrt((y - floor) / (6.2 * (.25 + h * .6))) : w; o.pos = [x + (down ? 1.5 * st * st * (1 + h * 2.4) + .16 * r * Math.min(1, (w - st) * 3) : lean) * .62, Math.max(Y, floor), z + r * .9 * Math.min(1, st * 1.4)]; o.turn = [down ? 8 * r : 260 * w * r, 0, down ? -10 * h : -200 * w * h]; } } }); } }; } },
};
Object.assign(MAT, { cream: [0xb9ae98, .75, .34], yellow: [0xf0ac00, .45, .3], sand: [0xa87c4e, 0, .92], sand2: [0x8a5c36, 0, .94], sand3: [0xbb9468, 0, .9], soil: [0x4a2415, 0, .97], rope: [0xd8b27c, 0, .85], seabed: [0x35524a, 0, .97] });
function signed(t, d, q, box, end) {
  const G = SIGN[q.sign], hit = G.hit, at = end ? 1.5 : hit, T0 = end ? hit + 3 + t * .001 : t;
  if (!box.q) { const s = box.s = G.make(hit), [lx, ly, lz] = G.look; box.q = { type: "scene", drift: end ? .9 : .7, light: [-.6, .9, 1.1], parts: s.parts, moves: [], camera: end ? [{ eye: [lx + 2.6, ly + .9, G.far * 1.28], look: [lx + 2.6, ly - .5, 0], lens: 40 }, { at: 0, for: d, eye: [lx + 2.6, ly + .8, G.far * 1.18], look: [lx + 2.6, ly - .5, 0] }]
      : [{ eye: [lx + 2.2, ly + .7, 5.4], look: [lx, ly + .15, 0], lens: 44 }, { at: hit - .1, for: 1, eye: [lx, ly + .75, G.far], look: [lx, ly - 1.0, 0], lens: 44 }] };
    box.m = {}; for (const p of s.parts) { p.home = p.pos || [0, 0, 0]; box.m[p.id] = p; } }
  box.s.frame(T0, box.m); const c = box.q.camera, f = !end && box.s.follow ? box.s.follow(t) : 0; if (f || box.f) { box.f = 1; c[0].eye[1] = G.look[1] + .7 + f; c[0].look[1] = G.look[1] + .15 + f; }
  DRAW.scene(t, d, box.q, box);
  if (!end) { const dark = Math.max(.75 * (1 - tw(t, .05, .7, io)), 0); if (dark > 0) { g.fillStyle = `rgba(4,6,8,${dark})`; g.fillRect(0, 0, W, H); } }
  const o = new T.Vector3(...(q.sign === "depth" ? [0, .2, .4] : q.sign === "coins" ? [2.6, -.6, 0] : q.sign === "stone" ? [0, 0, .5] : [0, .5, 0])).project(box.w.cam), X = (o.x + 1) / 2 * W, Y = (1 - o.y) / 2 * H;
  if (q.sign === "depth") { flash2(X, Y, "#ffe9bd", end ? .55 : t < hit ? .5 : .55 + .7 * Math.exp(-(t - hit) * 3), H * (end ? .5 : mix(.8, .55, tw(t, hit, 1)))); if (!end && t < hit + .5) text(`${Math.max(1, Math.min(11, Math.ceil(11 * (1 - (1 - clamp(t / hit)) ** 1.5) + .01)))}`, W * .2, H * .5, { size: 260, w: 700, color: TONE.right, at: "center", o: vis(t, .2, hit + .5) }); }
  else if (t > at) flash2(X, Y, q.sign === "coins" && !end ? TONE.wrong : q.sign === "stone" ? TONE.gold : TONE.right, (end ? .4 : q.sign === "stone" ? .5 : .85) * Math.exp(-(t - at) * 3.4), H * .7);
  bloom(box, .4);
  if (end) { const y = H * .82; ornament(q.sign, y, tw(t, .1, 1, io), t); text(q.name, 60 * S, y + 62 * S, { size: 46, w: 700 }); if (q.next) { text("Next film", W * .56, H * .13, { size: 30, w: 500, color: TONE.gold, o: tw(t, 2) }); text(q.next, W * .56, H * .2, { size: 46, w: 700, o: tw(t, 2.15), max: W * .4 }); } return; }
  let size = 128; while (wide(q.name, size, 700) > W * .9) size -= 4; const y = H * .75, w = q.name.split(" "); let x = W / 2 - wide(q.name, size, 700) / 2;
  w.forEach((s, i) => { const a = G.name + i * .13, u = t - a, k = u <= 0 ? 0 : 1 - Math.exp(-u * 9) * Math.cos(u * 22), from = q.sign === "stone" ? -90 : q.sign === "depth" ? 0 : 70, last = i === w.length - 1; if (u > 0) text(s, x, y + from * S * (1 - k), { size, w: 700, o: tw(t, a, q.sign === "depth" ? .6 : .15), color: last && q.sign === "coins" ? TONE.wrong : last || q.sign !== "coins" && i === 0 && w.length < 3 ? TONE.right : INK }); x += wide(s + " ", size, 700); });
  ornament(q.sign, y + 100 * S, tw(t, G.name + .3, .7, io), t); text(q.line, W / 2, y + 156 * S, { size: 38, w: 500, at: "center", o: tw(t, G.name + .6, .4), color: "#e9dfcf" });
}
function flash2(x, y, c, k, len) { if (k <= 0) return; const [r, a, b] = rgb(c), q = g.createRadialGradient(x, y, 0, x, y, len); g.save(); g.globalCompositeOperation = "lighter"; q.addColorStop(0, `rgba(${r},${a},${b},${clamp(k * .75)})`); q.addColorStop(.25, `rgba(${r},${a},${b},${clamp(k * .26)})`); q.addColorStop(1, `rgba(${r},${a},${b},0)`); g.fillStyle = q; g.fillRect(0, 0, W, H); g.restore(); }
function ornament(sign, y, k, t) {                                           // the line under the name: a wire, blocks, knots, falling steps
  if (k <= 0) return; g.save(); g.beginPath(); g.rect(W / 2 - W / 2 * k, 0, W * k, H); g.clip(); const c = TONE.right;
  if (sign === "spring") { g.strokeStyle = c; g.lineWidth = 4 * S; g.beginPath(); for (let x = 0; x <= W; x += 3 * S) { const a = 11 * S * Math.exp(-(((x - W / 2) / (W * .22)) ** 2)); g.lineTo(x, y + a * Math.sin((x - W / 2) / (9 * S))); } g.stroke(); }
  if (sign === "stone") for (let x = -40 * S, i = 0; x < W; i++) { const w = (92 + 34 * (i * 7 % 3)) * S; g.fillStyle = i % 5 === 3 ? TONE.right : TONE.gold; g.globalAlpha = i % 5 === 3 ? 1 : .75; g.fillRect(x, y - 6 * S, w - 7 * S, 12 * S); x += w; }
  if (sign === "depth") { line(0, y, W, y, c, 3, .8); for (let i = 0; i < 11; i++) dot(W / 2 + (i - 5) * 130 * S, y, 9, i === 10 ? TONE.gold : c); }
  if (sign === "coins") { let x = 0, Y = y - 8 * S; g.strokeStyle = c; g.lineWidth = 4 * S; g.beginPath(); g.moveTo(0, Y); for (; x < W * .62; x += 60 * S) { g.lineTo(x, Y); Y -= 1.1 * S; g.lineTo(x, Y); } g.lineTo(W * .62, Y); g.stroke(); line(W * .62, Y, W * .635, y + 16 * S, TONE.wrong, 4); line(W * .635, y + 16 * S, W, y + 16 * S, TONE.wrong, 4); }
  g.restore();
}

// --- the cartoon: people, places, things and a map. All drawn in cartoon.js ---
function loud(s, size, color = "#fff8ea", at = "center", o = 1, max = 0) {       // thick letters with a black edge, at the origin
  if (o <= 0) return; g.save(); g.globalAlpha *= o; face(size, 700); g.textAlign = at; g.textBaseline = "middle"; g.lineJoin = "round"; g.strokeStyle = "#0a0a0a";
  const rows = [""]; for (const w of String(s).split(/\s+/)) { const n = (rows.at(-1) + " " + w).trim(); if (max && rows.at(-1) && g.measureText(n).width > max) rows.push(w); else rows[rows.length - 1] = n; }
  const h = size * S * 1.12, y = -(rows.length - 1) * h / 2; g.lineWidth = Math.max(9, size * .2) * S; rows.forEach((r, i) => g.strokeText(r, 0, y + i * h + size * .035 * S)); g.restore();
  g.save(); g.globalAlpha *= o; rows.forEach((r, i) => text(r, 0, y + i * h, { size, w: 700, color, at, clean: true })); g.restore();
}
const KIT = { now: () => ({ g, W, H, S, tall }), noise, text, wide, vis, tw, tone, loud, plain: (s, x, y, size, color, max) => text(s, x, y, { size, w: 700, color, at: "center", max, clean: true }) };
const isToon = sh => ["stage", "map", "card"].includes(sh.show.type) || sh.show.sign === "goose";
READY.stage = async () => TOON.load(KIT); READY.map = async () => TOON.loadMap(KIT); READY.opening = READY.ending = async q => { if (q.sign === "goose") await TOON.load(KIT); };
READY.card = READY.stage; DRAW.card = TOON.card; DRAW.stage = TOON.stage; DRAW.map = TOON.map;

// --- one frame ---
const boxes = new Map();
function judge() {                                                           // words that leave the picture or lie on each other
  boxed.forEach(([s, x, y, w, h], i) => {
    if (x < 4 || y < 4 || x + w > W - 4 || y + h > H - 4) warn.add(`the words "${s}" leave the picture`);
    for (const [q, a, b, c, d] of boxed.slice(i + 1)) if (q !== s && x < a + c && a < x + w && y < b + d && b < y + h) warn.add(`"${s}" lies on "${q}"`);
  });
}
async function frame(sh, t) {
  boxed = [];
  const look = sh.colors || HOME; BACK = look.back; for (const k of ["right", "wrong", "gold"]) { TONE[k] = look[k]; if (k !== "gold") GLOW[k] = parseInt(look[k].slice(1), 16); } if (!sh.colors) GLOW.wrong = 0xff7a5c;
  if (!boxes.has(sh)) { const b = {}; boxes.set(sh, b); await READY[sh.show.type]?.(sh.show, b); }
  const box = boxes.get(sh), d = sh.dur;
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = "none"; DRAW[sh.show.type](t, d, sh.show, box, sh);
  if (t >= sh.slip) {                                                         // the moment of the mistake: the picture itself breaks
    const c = box.copy ||= new OffscreenCanvas(W, H), u = t - sh.slip, x = Math.round(W / 2), dy = 17 * S * spring(u); c.getContext("2d").drawImage(cv, 0, 0);
    g.drawImage(c, x, 0, W - x, H, x, dy, W - x, H); flash(x, H / 2, TONE.wrong, 1.2 * Math.exp(-u * 4), H * .9); line(x, 0, x, H, TONE.wrong, 3, .35 + .65 * Math.exp(-u * 3));
  }
  const k = Math.max(sh.first ? 0 : 1 - tw(t, 0, .27), sh.last ? 0 : clamp((t - d + .2) / .2) ** 2);      // the cut hides inside a short push
  if (k > .01) { const c = box.copy ||= new OffscreenCanvas(W, H); c.getContext("2d").drawImage(cv, 0, 0); const z = 1 + (t > d / 2 ? .16 : .1) * k; g.filter = `blur(${14 * k * S}px) brightness(${1 + .25 * k})`; g.drawImage(c, W / 2 - W * z / 2, H / 2 - H * z / 2, W * z, H * z); g.filter = "none"; }
  const toon = isToon(sh), say = (s, x, y, size, color, at, o, max) => { g.save(); g.translate(x, y); loud(s, size, color, at, o, max); g.restore(); };
  for (const h of sh.heads || []) if (toon) say(h.text, tall ? W / 2 : 60 * S, tall ? H * .13 : 96 * S, tall ? 84 : 60, h.tone ? tone(h.tone) : "#fff8ea", tall ? "center" : "left", vis(t, h.at, h.until), W * (tall ? .88 : .8)); else text(h.text, tall ? W / 2 : 60 * S, tall ? H * .1 : 90 * S, { size: tall ? 54 : 46, color: tone(h.tone), o: vis(t, h.at, h.until), at: tall ? "center" : "left", max: W * (tall ? .88 : .8) });
  if (sh.chapter) { const o = vis(t, .15, 3); text(sh.chapter, W - 60 * S, 90 * S, { size: 30, w: 500, color: TONE.gold, at: "right", o: tall ? 0 : o }); if (!tall && o > 0) { const L = 150 * S * tw(t, .3, .6), x = W - 60 * S, y = 122 * S; line(x - L, y + 5 * S, x, y + 5 * S, TONE.wrong, 3, o); line(x - 156 * S - L, y, x - 156 * S, y, TONE.right, 3, o); } }
  if (sh.note && !tall) text(sh.note, 60 * S, H - 48 * S, { size: 24, w: 500, color: "#c6d4e6", back: true, o: tw(t, sh.first ? .3 : 0, .3) });
  if (tall) for (const c of sh.subs || []) if (t >= c.a && t < c.b) if (toon) say(c.text, W / 2, H * .795, 76, "#fff8ea", "center", 1, W * .84); else text(c.text, W / 2, H * .765, { size: 60, w: 700, at: "center", max: W * .86, back: true });
  if (t > .35 && t < d - .35) judge();
  const v = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .5, W / 2, H / 2, Math.max(W, H) * .72); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, toon ? "rgba(20,10,0,.16)" : "rgba(0,3,12,.45)"); g.fillStyle = v; g.fillRect(0, 0, W, H);
  if (sh.thumb && toon) return TOON.thumb(sh);
  if (sh.thumb) {                                                       // the thumbnail: the same picture, few big words
    const G = g.createLinearGradient(0, 0, W * .75, 0); G.addColorStop(0, "rgba(4,9,20,.88)"); G.addColorStop(1, "rgba(4,9,20,0)"); g.fillStyle = G; g.fillRect(0, 0, W, H);
    let z = 230; while (z > 90 && sh.thumb.split(" ").some(w => wide(w, z, 700) > W * .52)) z -= 10; text(sh.thumb, 80 * S, H * .5, { size: z, w: 700, color: tone(sh.thumbTone, "ink"), max: W * .56, line: 1.02 }); return;
  }
  const dark = Math.max(sh.first ? 1 - tw(t, 0, .3) : 0, sh.last ? io((t - d + .6) / .55) : 0); if (dark > 0) { g.fillStyle = `rgba(5,10,20,${dark})`; g.fillRect(0, 0, W, H); }
}
function free(sh) { const b = boxes.get(sh); if (b?.w) b.w.sc.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); boxes.delete(sh); }

async function main() {
  const me = new URLSearchParams(location.search).get("me");
  await document.fonts.load(`600 40px ${FONT}`); await document.fonts.load(`700 40px ${FONT}`);
  for (;;) {
    const r = await fetch("next?me=" + me); if (r.status === 204) break;
    job = await r.json(); W = job.w; H = job.h; tall = H > W; S = tall ? W / 1080 : H / 1080;
    if (!cv || cv.width !== W || cv.height !== H) { cv = document.createElement("canvas"); cv.width = W; cv.height = H; document.body.replaceChildren(cv); g = cv.getContext("2d", { alpha: false }); gl?.setSize(W, H, false); }
    warn = new Set();
    try {
      for (const f of job.frames) { await frame(job.shot, f / job.fps); const b = await new Promise(ok => cv.toBlob(ok, "image/jpeg", .95)); const p = await fetch(`frame?job=${job.id}&f=${f}`, { method: "POST", body: b }); if (!p.ok) throw new Error("the frame was refused"); }
      await fetch("done?job=" + job.id, { method: "POST", body: JSON.stringify([...warn]) });
    } catch (e) { await fetch("bad?job=" + job.id, { method: "POST", body: String(e?.stack || e).slice(0, 1500) }); }
    free(job.shot);
  }
  document.title = "done";
}
main().catch(e => fetch("bad", { method: "POST", body: String(e?.stack || e) }));
