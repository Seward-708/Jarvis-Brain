// The drawing kit of the films. Every picture is a pure function of time, so any frame can be drawn alone.
// film.py opens this page, the page draws its frames and posts them back. Nothing here goes to the internet.
import * as T from "./three.js";
import * as TOON from "./cartoon.js";
import * as MAN from "./people.js";
import * as LIGHT from "./light.js";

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
let late = null;                                                               // words across the middle, while the picture is broken there: written after it, so they stay in one piece
function text(s, x, y, how = {}) {
  const { size = 40, w = 600, color = INK, o = 1, at = "left", max = 0, back = false, line = 1.18, clean = false, type = 1 } = how; if (o <= 0 || !s) return 0;
  if (type < 1 && !(max && wide(s, size, w) > max)) { const all = String(s), got = all.slice(0, Math.max(1, Math.ceil(all.length * type))), full = wide(all, size, w); return text(got, at === "center" ? x - full / 2 : at === "right" ? x - full : x, y, { ...how, at: "left", type: 1 }); }      // it is typed, letter by letter
  g.save(); g.globalAlpha *= o; face(size, w); g.textBaseline = "middle"; g.textAlign = at;
  const rows = []; let r = "";
  for (const p of String(s).split(/\s+/)) { const n = r ? r + " " + p : p; if (max && r && g.measureText(n).width > max) { rows.push(r); r = p; } else r = n; }
  rows.push(r);
  const h = size * S * line, y0 = y - (rows.length - 1) * h / 2, wd = Math.max(...rows.map(q => g.measureText(q).width)), p = 14 * S, m = g.getTransform(), bx = at === "center" ? x - wd / 2 : at === "right" ? x - wd : x;
  if (late && (bx - p) * m.a + m.e < W / 2 && (bx + wd + p) * m.a + m.e > W / 2) { g.restore(); const a = g.globalAlpha; late.push(() => { g.save(); g.setTransform(m); g.globalAlpha = a; text(s, x, y, how); g.restore(); }); return rows.length * h; }
  if (back) { g.fillStyle = "rgba(5,10,22,.9)"; g.beginPath(); g.roundRect(bx - p, y0 - h / 2 - p * .4, wd + 2 * p, rows.length * h + p * .8, 6 * S); g.fill(); }
  if (o * g.globalAlpha > .3) { const z = size * S * Math.hypot(m.a, m.b) / H; if (z > (letters.get(String(s)) || 0)) letters.set(String(s), z); }
  if (o * g.globalAlpha > .3) boxed.push([String(s), bx * m.a + m.e, (y0 - h * .36) * m.d + m.f, wd * m.a, ((rows.length - 1) * h + h * .72) * m.d]);
  if (!clean) { g.shadowColor = "rgba(4,9,20,.85)"; g.shadowBlur = 16 * S; } if (!clean) g.shadowOffsetY = 2 * S; g.fillStyle = color;
  rows.forEach((q, n) => g.fillText(q, x, y0 + n * h));
  g.restore();
  return rows.length * h;
}
/** like text, but y is the middle of the first line, and more lines grow down */
const below = (s, x, y, how) => { face(how.size, how.w); let n = 1, r = ""; for (const p of String(s).split(/\s+/)) { const q = r ? r + " " + p : p; if (r && g.measureText(q).width > how.max) { n++; r = p; } else r = q; } text(s, x, y + (n - 1) / 2 * how.size * S * 1.18, how); };
const wide = (s, size, w = 600) => { face(size, w); return g.measureText(s).width; };
function line(x1, y1, x2, y2, c, w = 3, o = 1, dash) { if (o <= 0) return; if (pale && c !== "#10233c") line(x1, y1, x2, y2, "#10233c", w + 5, o, dash); g.save(); g.globalAlpha *= o; g.strokeStyle = c; g.lineWidth = w * S; g.lineCap = "round"; if (dash) g.setLineDash(dash.map(d => d * S)); g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); g.restore(); }
function dot(x, y, r, c, o = 1) { g.save(); g.globalAlpha *= clamp(o); g.fillStyle = c; g.beginPath(); g.arc(x, y, r * S, 0, 7); g.fill(); g.restore(); }
function backdrop(t) {
  const r = g.createRadialGradient(W * .5, H * .42, 0, W * .5, H * .42, Math.max(W, H) * .74);
  r.addColorStop(0, BACK[0]); r.addColorStop(.55, BACK[1]); r.addColorStop(1, BACK[2]); g.fillStyle = r; g.fillRect(0, 0, W, H);
}
const STARS = (() => { const r = noise(7); return Array.from({ length: 260 }, () => [r(), r(), .4 + 1.5 * r() ** 3, .25 + .75 * r()]); })();
function starry(t, o = 1) { g.fillStyle = "#050a16"; g.fillRect(0, 0, W, H); for (const [x, y, r, a] of STARS) dot(((x * W * 1.1 + t * 5 * r * S) % (W * 1.1)) - W * .05, y * H, r, "#dfeaff", a * o); }
const LEAST = .022, high = n => tall ? Math.max(n, 43) : n;                    // smaller letters nobody can read on a phone: 2.2 percent of the height
const LABEL = () => tall ? 48 : 38;                                            // a phone shows the upright picture small, so its labels are bigger
function sideOf(x, dx, words) {                                              // left or right of the thing, where the words have room
  const need = Math.abs(dx) * S + 40 * S + wide(words, LABEL()), L = x > need, R = W - x > need; return dx >= 0 ? (R || !L ? 1 : -1) : (L || !R ? -1 : 1);
}
let kept = [];                                                                // on a phone: the places of the subtitle and of the titles, [from, to, top, bottom, 1 to go under it or -1 to go over it]. No label stands there
function mark(x, y, dx, dy, words, c, t, a, b, side) {                     // a line grows from the thing, then the words
  const o = vis(t, a, b), k = tw(t, a, .35), size = LABEL();
  if (o <= 0) return;
  if (x < 0 || x > W || y < 0 || y > H) { if (o > .5) warn.add(`the label "${words}" points at something outside the picture`); return; }
  const w = wide(words, size), m = (tall ? 56 : 24) * S; dx *= S; dy *= S;
  side ??= sideOf(x, dx / S, words); const right = side > 0; dx = side * Math.abs(dx);
  if (right) dx = Math.min(dx, W - m - w - 16 * S - x); else dx = Math.max(dx, m + w + 16 * S - x);
  let Y = clamp(y + dy, 50 * S, H - (tall ? 460 : 110) * S); const q = (size * .59 + 24) * S;
  for (const [u, v, top, low, way] of kept) if (a < v && (b ?? 1e9) > u && Y + q > top && Y - q < low) Y = way > 0 ? low + q : top - q;
  line(x, y, mix(x, x + dx, k), mix(y, Y, k), c, tall ? 4 : 3, o); if (pale) dot(x, y, tall ? 13 : 10, "#10233c", o); dot(x, y, tall ? 9 : 7, c, o);
  text(words, x + dx + (right ? 16 : -16) * S, Y, { size, color: c, o: o * clamp((t - a - .15) / .08), type: (t - a - .15) / .35, at: right ? "left" : "right", back: true });
}

// --- 3D: parts, moves, camera, labels ---
const MAT = { steel: [0x9ea8b8, 1, .27], brass: [0xc78a3c, 1, .27], silver: [0xc4d4ea, .85, .26], mirror: [0xe6eef8, 1, .07], gold: [0xe3a93c, 1, .22], copper: [0xb8693c, 1, .28], black: [0x0c0d10, .1, .8], dark: [0x1a2436, .4, .5],
  white: [0xe6e6e2, 0, .5], grey: [0x7d8797, .1, .6], glass: [0xa8dcff, 0, .04], orange: [0xc4602a, 0, .7], concrete: [0xa39c90, 0, .92], rock: [0x5c4c42, 0, .95], wood: [0x7a4e2c, 0, .7], water: [0x1c5a8a, .1, .5], earth: [0x2a5f9e, .05, .45], moon: [0x9a9791, 0, .95], skin: [0xd9a27e, 0, .6], cloth: [0x3d5a80, 0, .85], linen: [0xe8dfcc, 0, .95], paper: [0xefe6d2, 0, .8], plastic: [0xdcebfa, 0, .2],
  grass: [0x4f7a38, 0, .95], sand: [0xc8ab78, 0, .95], snow: [0xe8eef4, 0, .8], foil: [0xd89a34, .9, .32], solar: [0x142c66, .5, .28] };
const GLOW = { right: 0x8fd6ff, wrong: 0xff7a5c, light: 0xfff3d6, goldray: 0xf5c469 };
let gl, boxed = [], warn = new Set(), letters = new Map();                   // letters: how high the letters of every text were at most, as a part of the picture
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
const WAVES = `{ vec3 up = (viewMatrix * vec4(0., 1., 0., 0.)).xyz; float f = smoothstep(.6, .95, dot(normal, up)) * .042; vec2 q = vW.xz * uK, g = vec2(0.); q += .35 * sin(q.yx * 1.3 + uT * .5);
  for (int i = 0; i < 6; i++) { float a = float(i) * 2.4, k = 1. + float(i) * .83; vec2 d = vec2(cos(a), sin(a)); float p = dot(q, d) * k; g += d * cos(p + uT * (.9 + .25 * float(i)) + a) * (1. - smoothstep(.4, 1.8, fwidth(p))); }
  normal = normalize(normal + (viewMatrix * vec4(-g.x * f, 0., -g.y * f, 0.)).xyz); }`;
function sea(x, long) {                                                       // small waves. A smooth flat plane is a mirror and shows the lamps of the studio as white spots
  const u = x.userData.u = { uT: { value: 0 }, uK: { value: 150 / long } }; x.envMapIntensity = .3;
  x.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vW;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.)).xyz;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vW; uniform float uT, uK;").replace("#include <normal_fragment_maps>", "#include <normal_fragment_maps>\n" + WAVES); };
}
let ENV = null;                                                               // what metal and water of this scene shine back
function material(name, q, size = 1) {
  if (GLOW[name]) return new T.MeshBasicMaterial({ color: LIGHT.air(q) ? new T.Color(GLOW[name]).multiplyScalar(1.7) : GLOW[name], toneMapped: false, transparent: true });
  const [c, m, r] = MAT[name] || MAT.steel;
  const x = new T.MeshStandardMaterial({ color: c, metalness: m, roughness: r, envMap: ENV || gl.env, envMapIntensity: 1, side: 2 });
  if (name === "glass") Object.assign(x, { transparent: true, opacity: .34, depthWrite: false, envMapIntensity: 1.8 });
  if (name === "plastic") {                                                   // a clear bag: one sees through it, and only its folds, edges and highlights show
    Object.assign(x, { transparent: true, depthWrite: false, envMapIntensity: 1.7 });
    x.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace("#include <opaque_fragment>", "float rim = pow(1. - abs(dot(normalize(vViewPosition), normal)), 1.8); float shine = dot(reflectedLight.directSpecular + reflectedLight.indirectSpecular, vec3(.33)); diffuseColor.a *= clamp(.09 + .62 * rim + .9 * smoothstep(.04, .55, shine), 0., .9); outgoingLight += vec3(.75, .87, 1.) * .5 * rim;\n#include <opaque_fragment>"); };
  }
  if (r > .7) x.envMapIntensity = .35;
  if (name === "water") sea(x, Math.min(90, size));
  return LIGHT.dress(x, name, q, size, {});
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
  const whole = I.length; if (closed && !full) for (const [a, d] of [[a0, 1], [a1, -1]]) {           // the cut faces
    const sh = T.ShapeUtils.triangulateShape(prof.map(p => new T.Vector2(...p)), []), base = P.length / 3, c = Math.cos(a), s = Math.sin(a);
    for (const p of prof) { P.push(p[0] * c, p[1], p[0] * s); N.push(d * s, 0, -d * c); }
    for (const q of sh) { const [u, v, w] = q.map(i => prof[i]), ccw = (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0]) > 0; I.push(...(ccw === d < 0 ? q : [...q].reverse()).map(i => i + base)); }   // both cut faces look outwards
  }
  const b = new T.BufferGeometry(); b.setAttribute("position", new T.Float32BufferAttribute(P, 3)); b.setAttribute("normal", new T.Float32BufferAttribute(N, 3)); b.setIndex(I); b.faces = [whole, I.length - whole]; return b;
}
function bar(pts, r, arrow, open) {                                                 // a rod through the points, round at the joints, with a head at its end when it shows a direction
  const g0 = [], U = new T.Vector3(0, 1, 0), rod = (a, b, r1, r2) => { const d = b.clone().sub(a), l = d.length(); if (l < 1e-5) return; const c = new T.CylinderGeometry(r2, r1, l, 14, 1); c.applyQuaternion(new T.Quaternion().setFromUnitVectors(U, d.normalize())); c.translate(...a.clone().add(b).multiplyScalar(.5).toArray()); g0.push(c); };
  const P = pts.map(p => new T.Vector3(...p)); let tip = null;
  if (arrow && P.length > 1) { const n = P.length - 1; let k = n - 1, len = P[n].distanceTo(P[k]); while (k > 0 && len < r * 7) len += P[k].distanceTo(P[--k]); const h = Math.min(r * 7, len); let left = h, i = n; while (i > 1 && P[i].distanceTo(P[i - 1]) <= left) left -= P[i].distanceTo(P[--i]); const s = P[i].clone().lerp(P[i - 1], Math.min(1, left / (P[i].distanceTo(P[i - 1]) || 1))); tip = [s, P[n].clone()]; P.length = i; P.push(s.clone()); }
  for (let i = 0; i + 1 < P.length; i++) { rod(P[i], P[i + 1], r, r); if (i && !(open && Math.min(P[i].distanceTo(P[0]), P[i].distanceTo(P.at(-1))) < r)) { const s = new T.SphereGeometry(open ? r * .97 : r, 12, 8); s.translate(...P[i].toArray()); g0.push(s); } }
  if (tip) rod(tip[0], tip[1], r * 2.7, 0);
  return merge(g0);
}
const soft = p => p.length > 4 && p.slice(1, -1).every((b, i) => { const u = b.map((x, k) => x - p[i][k]), v = p[i + 2].map((x, k) => x - b[k]); return u.reduce((s, x, k) => s + x * v[k], 0) > .9 * Math.hypot(...u) * Math.hypot(...v); });      // many points and only soft bends: a hanging cable, drawn without corners
function round(pts, n = 14) {                                                  // a smooth line through the points
  if (pts.length < 3) return pts; const o = [], at = i => pts[Math.max(0, Math.min(pts.length - 1, i))];
  for (let i = 0; i + 1 < pts.length; i++) for (let k = 0; k < n; k++) { const u = k / n, [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)]; o.push(b.map((x, j) => .5 * (2 * x + (c[j] - a[j]) * u + (2 * a[j] - 5 * x + 4 * c[j] - d[j]) * u * u + (3 * x - a[j] - 3 * c[j] + d[j]) * u ** 3))); }
  return [...o, pts[pts.length - 1]];
}
/** where a place of a strip is now. It is held at both ends; between them it twists and ripples in waves, and stays in one piece */
function onStrip(p, x, y = 0, z = 0) {
  const u = Math.PI * clamp(x / (p.long || p.size[0]) + .5), w = Math.sin((p.waves || 1) * u), a = (p.twist || 0) * w * Math.PI / 180; y += p.off?.[0] || 0; z += p.off?.[1] || 0;
  return [x, (p.rise || 0) * Math.sin((p.ripples || p.waves || 1) * u) + y * Math.cos(a) - z * Math.sin(a), y * Math.sin(a) + z * Math.cos(a)];
}
/** the end of a rod that holds a strip: on the outermost surface there, so it never ends inside the road or a side wall, or in the air beside it */
function foot(w, p, r, up) {
  const s = w.by[p.on].now, z0 = (p.z || 0) + (s.off?.[1] || 0); let y = (p.y || 0) + (s.off?.[0] || 0), z = z0;
  for (const { p: q, now } of w.all) if (now && (q.id === p.on || q.with === p.on || s.with && (q.id === s.with || q.with === s.with))) {
    const c = now.off || [0, 0], top = c[0] + up * now.size[1] / 2; if (Math.abs(z0 - c[1]) <= now.size[2] / 2 + r * 4 && up * (top - y) > 0) { y = top; z = Math.max(c[1] - now.size[2] / 2, Math.min(c[1] + now.size[2] / 2, z0)); if (now.size[2] < r * 8) z = c[1]; }
  }
  return onStrip({ ...s, off: null }, p.x || 0, y, z);
}
function strip(p) {
  const [L, H_, B] = p.size, [s0, s1] = p.span || [0, 1], n = Math.max(8, Math.round(100 * (s1 - s0) * Math.max(1, (p.waves || 1) / 2, (p.ripples || 1) / 2))), C = [[H_ / 2, -B / 2], [H_ / 2, B / 2], [-H_ / 2, B / 2], [-H_ / 2, -B / 2]], P = [], I = [], x = u => (u - .5) * L;
  for (let f = 0; f < 4; f++) {                                                // a twisted face is cut finely across too: big flat triangles give jagged shadows
    const base = P.length / 3, a = C[f], b = C[(f + 1) % 4], m = p.twist ? Math.max(1, Math.min(12, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) * n / (L * (s1 - s0))))) : 1;
    for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) P.push(...onStrip(p, x(mix(s0, s1, i / n)), mix(a[0], b[0], j / m), mix(a[1], b[1], j / m)));
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const k = base + i * (m + 1) + j; I.push(k, k + 1, k + m + 1, k + 1, k + m + 2, k + m + 1); }
  }
  for (const [u, q] of [[s0, [0, 2, 1, 0, 3, 2]], [s1, [0, 1, 2, 0, 2, 3]]]) { const base = P.length / 3; for (const c of C) P.push(...onStrip(p, x(u), ...c)); I.push(...q.map(k => k + base)); }
  const b = new T.BufferGeometry(); b.setAttribute("position", new T.Float32BufferAttribute(P, 3)); b.setIndex(I); b.computeVertexNormals(); return b;
}
/** a box with a hole from one side to the other, through its thinnest side: round (a number) or with corners ([w, h]) */
function plate(p) {
  const s = p.size, ax = p.through ? "xyz".indexOf(p.through) : s.indexOf(Math.min(...s)), [U, V] = ax === 0 ? [2, 1] : ax === 1 ? [0, 2] : [0, 1], b = Math.min(...s) * Math.min(p.round ?? .06, .3), H_ = Array.isArray(p.hole) ? (ax === 0 ? [p.hole[1], p.hole[0]] : p.hole) : null;
  const rect = (q, w, h) => { q.moveTo(-w, -h); q.lineTo(w, -h); q.lineTo(w, h); q.lineTo(-w, h); q.closePath(); return q; }, sh = rect(new T.Shape(), s[U] / 2 - b, s[V] / 2 - b), R = H_ ? 0 : Math.min(p.hole, s[U] / 2 - 2 * b, s[V] / 2 - 2 * b);
  sh.holes.push(H_ ? rect(new T.Path(), Math.min(H_[0], s[U] - 4 * b) / 2 + b, Math.min(H_[1], s[V] - 4 * b) / 2 + b) : new T.Path().absarc(0, 0, R + b, 0, 6.2832, true));
  const d = Math.max(1e-4, s[ax] - 2 * b), g = new T.ExtrudeGeometry(sh, { depth: d, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: 2, curveSegments: 64 }).translate(0, 0, -d / 2);
  if (R) { const P = g.attributes.position, N = g.attributes.normal; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), l = Math.hypot(x, y); if (Math.abs(N.getZ(i)) < .2 && l < R + 1.5 * b) N.setXYZ(i, -x / l, -y / l, 0); } }      // the wall of a round hole has no corners
  return ax === 0 ? g.rotateY(Math.PI / 2) : ax === 1 ? g.rotateX(Math.PI / 2) : g;
}
/** a box without some of its sides, so that one looks inside: its walls have a thickness */
const SIDES = ["left", "right", "bottom", "top", "back", "front"];
function shell(p) {
  const [X, Y, Z] = p.size, o = [p.open].flat(), t = p.wall || Math.min(X, Y, Z) * .07, off = s => o.includes(s) ? 0 : t, g = [], slab = (a, b) => { const s = b.map((v, i) => v - a[i]), q = new T.RoundedBoxGeometry(...s, 2, Math.min(...s) * .12).translate(...a.map((v, i) => (v + b[i]) / 2)); if (!q.index) q.setIndex([...Array(q.attributes.position.count).keys()]); g.push(q); };
  const x0 = -X / 2, x1 = X / 2, y0 = -Y / 2, y1 = Y / 2, z0 = -Z / 2, z1 = Z / 2, a = y0 + off("bottom"), b = y1 - off("top");
  if (off("bottom")) slab([x0, y0, z0], [x1, y0 + t, z1]); if (off("top")) slab([x0, y1 - t, z0], [x1, y1, z1]);
  if (off("left")) slab([x0, a, z0], [x0 + t, b, z1]); if (off("right")) slab([x1 - t, a, z0], [x1, b, z1]);
  if (off("back")) slab([x0 + off("left"), a, z0], [x1 - off("right"), b, z0 + t]); if (off("front")) slab([x0 + off("left"), a, z1 - t], [x1 - off("right"), b, z1]);
  return merge(g);
}
/** a clear soft bag, open at the bottom. suck: so far the middle of its top is drawn in, and the walls under it a little. band: only a strip of it, a little further out: tape that sticks on the bag */
function bag(p) {
  const [X, Y, Z] = p.size, k = p.suck || 0, M = Math.min(X, Z), rc = M * clamp(p.round ?? .2, .02, .45), rt = Math.min(M * .16, Y * .3), a = X / 2 - rc, b = Z / 2 - rc, n = 240, P = [], I = [], ring = [];
  const tri = s => Math.abs(((s / Math.PI) % 2 + 2) % 2 - 1) * 2 - 1, crumple = (x, y, z) => .42 * tri(8 * (.9 * x + .7 * z) + 2.4 * y + .5) + .34 * tri(12 * (.6 * x - .85 * z) + 4.1 * y + 1.9) + .22 * tri(19 * (.3 * x + .95 * z) - 6.3 * y + .7) + .2 * tri(13 * y + 7 * x - 5 * z + 2.2);      // flat facets with sharp creases, as thin plastic has them
  const L = [2 * b, rc * Math.PI / 2, 2 * a, rc * Math.PI / 2, 2 * b, rc * Math.PI / 2, 2 * a, rc * Math.PI / 2], all = L.reduce((s, l) => s + l, 0), C = [[a, b], [-a, b], [-a, -b], [a, -b]];
  for (let i = 0; i <= n; i++) {                                               // once around, in equal steps
    let s = i / n * all % all, e = 0; while (e < 7 && s > L[e]) s -= L[e++];
    const q = e >> 1, u = s / (L[e] || 1), g = (q + (e % 2 ? u : 0)) * Math.PI / 2, c = Math.cos(g), d = Math.sin(g), [x0, z0] = C[(q + 3) % 4], [x1, z1] = C[q]; ring.push([e % 2 ? x1 : mix(x0, x1, u), e % 2 ? z1 : mix(z0, z1, u), c, d]);
  }
  const out = M * .009, tape = p.band && ((lo, hi) => [[0, lo], ...arc(10, v => [-out, mix(lo, hi, v)]), [0, hi]].map(([o, y]) => [o, y, 0, clamp((y + Y / 2) / (Y - rt), 0, .999)]))(...p.band), gone = ([, , c, d]) => [p.open].flat().some(s => s === "front" ? d > .6 : s === "back" ? d < -.6 : s === "right" ? c > .6 : s === "left" && c < -.6);
  const rows = tape || [...arc(64, v => [0, v * (Y - rt) - Y / 2, 0, v]), ...arc(14, v => [rt * (1 - Math.cos(v * Math.PI / 2)), Y / 2 - rt + rt * Math.sin(v * Math.PI / 2), 0, 1 + v]).slice(1), ...arc(44, v => [rt, Y / 2, v, 2]).slice(1)];
  for (const [inn, y0, mid, part] of rows) for (const [x0, z0, c, d] of ring) {
    const r = Math.max(0, rc - inn), in_ = Math.max(0, inn - rc); let x = (x0 * (1 - in_ / a) + c * r) * (1 - mid), z = (z0 * (1 - in_ / b) + d * r) * (1 - mid), y = y0; const up = Math.min(1, Math.max(0, part - 1)), h = (y0 + Y / 2) / Y, face = Math.max(0, 1 - 1.25 * Math.max(Math.abs(c * d) * 2, Math.abs(Math.abs(c) > Math.abs(d) ? z / (Z / 2) : x / (X / 2)) ** 2));
    const w = M * .03 * crumple(x / M, y / M, z / M) * (.55 + .6 * io((h - .45) / .4)) + (part < 1 ? M * .012 * tri(Math.atan2(z / Z, x / X) * 34) * Math.exp(-h * 9) : 0), pull = k * .3 * face * io((h - .45) / .3) * (1 - up);
    x += c * (w * (1 - up) - pull); z += d * (w * (1 - up) - pull); y += up * w - k * (1 - (1 - mid) ** 2.4) * (mid > 0 ? 1 : 0); P.push(x, y, z);
  }
  for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < n; i++) { if (tape && gone(ring[i])) continue; const q = j * (n + 1) + i; I.push(q, q + n + 1, q + 1, q + 1, q + n + 1, q + n + 2); }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const N = g.attributes.normal;
  for (let j = 0; j < rows.length; j++) { const s = j * (n + 1), e = s + n, q = [0, 1, 2].map(o => N.array[s * 3 + o] + N.array[e * 3 + o]), l = Math.hypot(...q) || 1; for (const o of [s, e]) N.setXYZ(o, ...q.map(r => r / l)); }      // no seam where the round begins
  return g;
}
/** a ball of crumpled cloth or paper: a few lumps, and folds with sharp edges that run across them */
function wad(p) {
  const g = new T.SphereGeometry(1, 150, 100), A = g.attributes.position, N = g.attributes.normal, k = p.crumple, tri = s => Math.abs((s % 2 + 2) % 2 - 1) * 2 - 1;
  for (let i = 0; i < A.count; i++) {
    const x = A.getX(i), y = A.getY(i), z = A.getZ(i), u = x + .28 * Math.sin(2.3 * y + 1.1) + .16 * Math.sin(4.1 * z), v = y + .3 * Math.sin(2.1 * z + .4) + .15 * Math.sin(3.7 * x + 2), w = z + .26 * Math.sin(2.6 * x + 1.9) + .16 * Math.sin(4.4 * y + .8);
    const lump = .55 * Math.sin(2.7 * u + 1.3 * v) + .45 * Math.sin(2.4 * w - 1.9 * u + 1.2), fold = .5 * tri(1.7 * u + 1.1 * w + .3) + .34 * tri(2.5 * v - 1.6 * u + 1.1) + .24 * tri(3.3 * w + 2.1 * v + .7) + .13 * tri(6.1 * u - 3.9 * w + 2.7 * v);
    const s = p.r * (1 + k * (.32 * lump + .42 * fold)); A.setXYZ(i, x * s, y * s * (1 - .18 * k), z * s);
  }
  g.computeVertexNormals(); const row = 151;
  for (let j = 0; j <= 100; j++) { const pole = j === 0 || j === 100, L = pole ? Array.from({ length: row }, (_, i) => j * row + i) : [j * row, j * row + 150], q = [0, 1, 2].map(o => L.reduce((s, i) => s + N.array[i * 3 + o], 0)), l = Math.hypot(...q) || 1; for (const i of L) N.setXYZ(i, ...q.map(c => c / l)); }      // no seam where the round begins, and none at the poles
  return g;
}
function trim(q, l) {                                                          // the line, so much shorter at both ends
  const end = q => { let P = q.map(p => [...p]), left = l; while (P.length > 2) { const d = Math.hypot(...P[1].map((x, k) => x - P[0][k])); if (d > left) break; left -= d; P.shift(); } const d = Math.hypot(...P[1].map((x, k) => x - P[0][k])) || 1; P[0] = P[0].map((x, k) => mix(x, P[1][k], Math.min(.98, left / d))); return P.reverse(); };
  return end(end(q));
}
function mouths(q, r) {                                                        // a hose is open: a cuff at each end, and the inside is dark, since nothing lights a face that looks down
  const g = [], R = r * 1.19, i = r * .84, l = r * 1.3, n = 28, down = b => { b.attributes.normal.array.fill(0).forEach((_, k, a) => { if (k % 3 === 1) a[k] = -1; }); return b; }, back = b => { b.index.array.reverse(); return b; };
  for (const [E, B] of [[q[0], q.find(p => Math.hypot(...p.map((x, k) => x - q[0][k])) > r * .5)], [q.at(-1), q.findLast(p => Math.hypot(...p.map((x, k) => x - q.at(-1)[k])) > r * .5)]]) {
    if (!B) continue; const d = new T.Vector3(...E).sub(new T.Vector3(...B)).normalize(), turn = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), d), at = (b, u) => b.translate(0, u, 0).applyQuaternion(turn).translate(...E);
    g.push(at(new T.CylinderGeometry(R, R, l, n, 1, true), -l / 2), at(new T.RingGeometry(i, R, n).rotateX(-Math.PI / 2), 0), at(new T.RingGeometry(r * .7, R, n).rotateX(Math.PI / 2), -l), down(at(back(new T.CylinderGeometry(i, i, l, n, 1, true)), -l / 2)), down(at(new T.CircleGeometry(i, n).rotateX(-Math.PI / 2), -l * .9)));
  }
  return g;
}
function ribs(q, r, k = 1) {                                                   // the rings of a hose. k: how much longer it is than before it moved, so that its rings go apart and no new ones appear
  const g = [], U = new T.Vector3(0, 1, 0), P = q.map(p => new T.Vector3(...p)); let left = r * k;
  for (let i = 0; i + 1 < P.length; i++) { const d = P[i + 1].clone().sub(P[i]), l = d.length(); if (l < 1e-6) continue; d.divideScalar(l); for (; left < l; left += r * .85 * k) g.push(new T.CylinderGeometry(r * 1.17, r * 1.17, r * .42, 18, 1).applyQuaternion(new T.Quaternion().setFromUnitVectors(U, d)).translate(...P[i].clone().addScaledVector(d, left).toArray())); left -= l; }
  return g;
}
function merge(gs) { const P = [], N = [], I = []; for (const q of gs) { const b = P.length / 3; P.push(...q.attributes.position.array); N.push(...q.attributes.normal.array); I.push(...[...q.index.array].map(i => i + b)); q.dispose(); } const b = new T.BufferGeometry(); b.setAttribute("position", new T.Float32BufferAttribute(P, 3)); b.setAttribute("normal", new T.Float32BufferAttribute(N, 3)); b.setIndex(I); return b; }
/** a screw with a real thread: its axis is y, its head on top, pos is the middle of the shaft. Turned clockwise (turn y minus 360) it goes down by one pitch */
function screw(p) {
  const { r, h } = p, w = p.pitch || r * .5, n = 72, m = Math.max(8, Math.round(h / w * 12)), P = [], I = [], cut = u => { u = ((u % 1) + 1) % 1; return clamp(Math.min(u, 1 - u) * 2.5 - .12); };
  for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const a = i / n * 6.2832, y = -h / 2 + h * j / m, end = Math.min(1, .72 + (y + h / 2) / (r * 1.1)), d = cut(y / w + i / n) * .2 * r * clamp((y + h / 2) / w + .4) * clamp((h / 2 - y) / w * 2), q = Math.min(r - d, r * end); P.push(q * Math.cos(a), y, q * Math.sin(a)); }
  for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const k = j * (n + 1) + i; I.push(k, k + n + 1, k + 1, k + 1, k + n + 1, k + n + 2); }
  const b = new T.BufferGeometry(); b.setAttribute("position", new T.Float32BufferAttribute(P, 3)); b.setIndex(I); b.computeVertexNormals(); const N = b.attributes.normal; for (let j = 0; j <= m; j++) { const a = j * (n + 1), c = a + n, v = [0, 1, 2].map(k => N.array[a * 3 + k] + N.array[c * 3 + k]), l = Math.hypot(...v) || 1; for (const k of [a, c]) N.setXYZ(k, ...v.map(x => x / l)); }      // no seam where the round closes
  const g = [b, lathe([[0, -h / 2], [r * .72, -h / 2], [r * .72, -h / 2 + r * .02], [0, -h / 2 + r * .02]], true)]; if (p.head === "none") return merge(g);
  const R = r * 1.95, H_ = r * 1.25, y = h / 2, deep = r * .5; g.push(lathe([[0, y], [R * .94, y], [R, y + R * .05], [R, y + H_ - deep], [0, y + H_ - deep]], true));      // the head is a disc, and on it a round piece with the cross cut out
  const top = new T.Shape().absarc(0, 0, R - r * .16, 0, Math.PI * 2), a = r * .2, c = r * 1.02, x = new T.Path(), Q = [[a, a], [a, c], [-a, c], [-a, a], [-c, a], [-c, -a], [-a, -a], [-a, -c], [a, -c], [a, -a], [c, -a], [c, a]].reverse(); x.moveTo(...Q[0]); for (const q of Q.slice(1)) x.lineTo(...q); x.closePath(); top.holes.push(x);
  const e = new T.ExtrudeGeometry(top, { depth: deep - r * .16, bevelEnabled: true, bevelThickness: r * .16, bevelSize: r * .16, bevelOffset: 0, bevelSegments: 5, curveSegments: 72 }).rotateX(-Math.PI / 2).translate(0, y + H_ - deep, 0); e.setIndex([...Array(e.attributes.position.count).keys()]); g.push(e);
  return merge(g);
}
const arc = (n, f) => Array.from({ length: n + 1 }, (_, i) => f(i / n));
const SHAPE = {
  box: p => p.open?.length ? shell(p) : p.hole ? plate(p) : new T.RoundedBoxGeometry(...p.size, 3, Math.min(...p.size) * (p.round ?? .06)),
  bag,
  ball: p => p.crumple > 0 ? wad(p) : new T.SphereGeometry(p.r, 64, 40),
  cyl: p => { const r2 = p.r2 ?? p.r, h = p.h / 2, i = p.hole || 0, b = Math.min(.02 * p.r, h / 3); return lathe([[i, -h], [p.r - b, -h], [p.r, -h + b], [r2, h - b], [Math.max(i, r2 - b), h], [i, h]], true, p.sweep); },
  ring: p => lathe(arc(16, k => [p.r + p.w * Math.cos(k * 6.2832), p.w * Math.sin(k * 6.2832)]).slice(0, -1), true, p.sweep, 200),
  lathe: p => lathe(p.profile, true, p.sweep),
  // a mirror or bowl. sag lowers only the outer part, like a wrongly polished edge
  dish: p => { const i = p.hole || 0, q = arc(48, k => { const r = mix(i, p.r, k); return [r, p.depth * (r / p.r) ** 2 - (p.sag || 0) * Math.max(0, (r / p.r - .35) / .65) ** 2]; }); return lathe([...q, [p.r, -p.thick], [i, -p.thick]], true, p.sweep, 200); },
  lens: p => { const e = p.thick * .16, m = p.thick / 2; return lathe([...arc(20, k => [p.r * k, m - (m - e) * k * k]), ...arc(20, k => [p.r * (1 - k), -(m - (m - e) * (1 - k) ** 2)])], true); },
  tube: p => { const q = p.pts.map(x => Array.isArray(x) ? x : [x.x || 0, x.y || 0, x.z || 0]); const way = q => p.smooth ?? (soft(q) || p.ribs) ? round(q) : q, long = l => l.slice(1).reduce((s, x, i) => s + Math.hypot(...x.map((v, k) => v - l[i][k])), 0), line = way(q), open = p.ribs && !p.arrow && long(line) > p.r * 6, body = l => open ? trim(l, p.r * 1.25) : l, b = bar(body(line), p.r, p.arrow, open); return p.knots?.length ? merge([b, ...p.knots.map(k => new T.SphereGeometry(p.r * 2.3, 14, 10).translate(...q[k]))]) : p.ribs ? merge([b, ...ribs(body(line), p.r, p.rest ? long(body(line)) / long(body(way(p.rest))) : 1), ...(open ? mouths(line, p.r) : [])]) : b; },
  strip, screw,
  spring: p => bar(arc(p.turns * (p.fine || 16), k => [p.r * Math.cos(k * p.turns * 6.2832), mix(-p.h / 2, p.h / 2, k), p.r * Math.sin(k * p.turns * 6.2832)]), p.w),
};
const KEYS = ["pos", "turn", "scale", "fade", "size", "r", "r2", "h", "w", "hole", "depth", "thick", "sag", "round", "twist", "rise", "suck", "crumple"];
const lerp = (a, b, k) => Array.isArray(a) ? a.map((x, i) => mix(x, b[i], k)) : mix(a, b, k);
const DEF = { pos: [0, 0, 0], turn: [0, 0, 0], scale: 1, fade: 1, sag: 0, hole: 0, twist: 0, rise: 0, suck: 0, crumple: 0 };
function state(p, moves, t) {
  const s = {}; for (const k of KEYS) s[k] = p[k] ?? DEF[k];
  for (const m of moves) { const k = m.at <= .001 && m.for <= .12 ? 1 : (m.even ? clamp : io)((t - m.at) / m.for); if (k <= 0) continue; for (const q of KEYS) if (m[q] !== undefined) s[q] = lerp(s[q] ?? (q === "r2" ? s.r : 0), m[q], k); if (m.by) s.pos = s.pos.map((x, i) => x + m.by[i] * k);
    if (m.circle) { const u = clamp((t - m.at) / m.for), c = m.circle, a = u * c.turns * 6.2832, r = c.r * Math.min(1, u * 8, (1 - u) * 8) * (.72 + .28 * Math.sin(a * .37)); s.pos = [s.pos[0] + r * Math.cos(a), s.pos[1] + (c.lift || 0) * (r / c.r) ** 2, s.pos[2] + r * Math.sin(a)]; }
    if (m.spin) s.turn = s.turn.map((x, i) => x + m.spin[i] * Math.min(t - m.at, m.for));
    if (m.swing) { const q = m.swing, e = q.every || 2, u = t - m.at, v = Math.sin(u / e * 6.2832) * Math.min(1, .35 + u / e * .65) * clamp((m.for - u) / Math.min(e / 2, m.for)); for (const k of ["twist", "rise"]) if (q[k]) s[k] += q[k] * v; for (const [k, a] of [["turn", q.turn], ["pos", q.by]]) if (a) s[k] = s[k].map((x, i) => x + a[i] * v); } }      // back and forth, a little stronger with the first swing
  return s;
}
/** the shape of a part. "paint": the two faces of a round thing that is cut open ("sweep") get a colour of their own */
const shaped = p => { const g = SHAPE[p.shape](p); if (p.paint && g.faces) { g.addGroup(0, g.faces[0], 0); g.addGroup(g.faces[0], g.faces[1], 1); } return g; };
const big = p => Math.max(...(p.size || []), (p.r || 0) * 2, (p.r2 || 0) * 2) || 1;
function build(show) {
  renderer(); const lit = LIGHT.air(show); ENV = lit ? LIGHT.mirrored(gl, show) : gl.env;
  const sc = new T.Scene(), by = {}, all = [];
  // the ground or the sea: it goes to the horizon, and one never sees its corner. Not when the camera dives, since then one looks at a cut
  const low = Math.min(...[show.camera || []].flat().filter(c => Array.isArray(c.eye)).map(c => c.eye[1])), flat = p => p.shape === "box" && !p.hole && !p.open && !p.in && !p.copies && p.size[1] <= 2 && !p.turn?.[0] && !p.turn?.[2] && (p.pos?.[1] || 0) + p.size[1] / 2 < low && !(show.moves || []).some(m => m.part === p.id && m.size);
  const wide = show.parts.filter(p => flat(p) && Math.min(p.size[0], p.size[2]) >= (p.mat === "water" ? 14 : 40)).map(p => p.size[0] + "x" + p.size[2]);
  for (const p of show.parts) if (flat(p) && wide.includes(p.size[0] + "x" + p.size[2])) p.size = [6000, p.size[1], 6000];
  for (const p of show.parts) {
    const grp = new T.Group(), n = p.copies?.n || 1;
    let mesh = null;
    if (WILD?.[p.shape]) { if (p.on) p.in = p.on; grp.body = WILD[p.shape](p, ENV, show, () => new T.Vector3().setFromMatrixPosition(first({ by }, { p }))); grp.add(grp.body.grp); } else if (MAN[p.shape]) { grp.body = MAN[p.shape](p, ENV); grp.add(grp.body.grp); if (p.hold) WILD.tool(p, ENV, grp.body); } else if (p.shape !== "group") {
      const mat = material(p.mat, show, big(p)); mesh = new T.Group();
      for (let i = 0; i < n; i++) { const m = new T.Mesh(shaped(p), p.paint ? [mat, mat.cut ||= Object.assign(material(p.paint, show, big(p)), { metalness: 0, roughness: .6, envMapIntensity: .5 })] : mat), c = p.copies; if (c?.step) m.position.set(...c.step.map(x => x * i)); if (c?.around) { const a = (i / n + (c.start || 0) / 360) * 6.2832; m.position.set(c.around * Math.cos(a), 0, c.around * Math.sin(a)); m.rotation.y = -a; } m.castShadow = m.receiveShadow = !GLOW[p.mat] && p.mat !== "glass" && p.mat !== "plastic"; if (p.mat === "earth" || p.mat === "moon") m.receiveShadow = false; mesh.add(m); if (lit && GLOW[p.mat] && p.shape === "ball" && !p.hole) { const o = LIGHT.halo(mat.color); o.scale.setScalar(p.r * 7); o.position.copy(m.position); mesh.add(o); (mat.halos ||= []).push(o); } }
      grp.add(mesh); grp.mat = mat; grp.solid = mat.opacity;
    }
    const home = p.in || p.with && by[p.with].p.in; (home ? by[home].grp : sc).add(grp);
    all.push(by[p.id] = { p, grp, mesh, moves: (show.moves || []).filter(m => m.part === p.id), sig: "" });
  }
  const rays = (show.rays || []).map(r => { const m = new T.Mesh(new T.BufferGeometry(), material(r.tone === "wrong" ? "wrong" : r.tone === "gold" ? "goldray" : "right")); (r.in ? by[r.in].grp : sc).add(m); return { r, m }; });
  const fly = (show.sparks || []).map(() => { const m = new T.Mesh(new T.BufferGeometry(), new T.MeshBasicMaterial({ color: new T.Color(0xffd890).multiplyScalar(lit ? 3 : 1), side: 2, toneMapped: false })), l = new T.PointLight(0xffc478, 0, 0, 2); m.frustumCulled = false; m.visible = false; sc.add(m, l); return { m, l, hot: 0 }; });
  if (lit) { const air = LIGHT.room(show, sc, (name, size) => material(name, show, size)), { key, warm, rim } = air; for (const l of [key, warm, rim]) sc.add(l, l.target); key.castShadow = true; if (key.shadow.mapSize.x < 1000) key.shadow.mapSize.set(4096, 4096); key.shadow.bias = -.0004; key.shadow.normalBias = .02; return { sc, by, all, rays, cam: new T.PerspectiveCamera(30, W / H, .01, 2000), key, warm, rim, air, sparks: fly }; }
  const key = new T.DirectionalLight(0xdfeaff, 2.6), warm = new T.DirectionalLight(0xffcf9a, 1.1), rim = new T.DirectionalLight(0x6fa4ff, 1.6);
  for (const l of [key, warm, rim]) sc.add(l, l.target); sc.add(new T.HemisphereLight(0x9fc0ff, 0x0a1326, .55));
  key.castShadow = true; key.shadow.mapSize.set(4096, 4096); key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 9;
  if (show.floor !== undefined) { const f = new T.Mesh(new T.CircleGeometry(400, 64), new T.ShadowMaterial({ opacity: .45 })); f.rotation.x = -Math.PI / 2; f.position.y = show.floor; f.receiveShadow = true; sc.add(f);
    const c = [show.camera || []].flat()[0]; if (c?.eye) {                  // a pool of light on the ground, so that one sees where people and things stand
      const q = new OffscreenCanvas(256, 256), x = q.getContext("2d"), r = x.createRadialGradient(128, 128, 0, 128, 128, 128); for (const [u, a] of [[0, .27], [.45, .19], [.8, .06], [1, 0]]) r.addColorStop(u, `rgba(72,128,220,${a})`); x.fillStyle = r; x.fillRect(0, 0, 256, 256);
      const R = 1.25 * Math.hypot(...c.eye.map((v, i) => v - c.look[i])), p = new T.Mesh(new T.PlaneGeometry(2 * R, 2 * R), new T.MeshBasicMaterial({ map: new T.CanvasTexture(q), transparent: true, depthWrite: false, toneMapped: false })); p.rotation.x = -Math.PI / 2; p.position.set(c.look[0], show.floor - .004, c.look[2]); p.renderOrder = -1; sc.add(p); } }
  const cam = new T.PerspectiveCamera(30, W / H, .01, 2000);
  return { sc, by, all, rays, cam, key, warm, rim, sparks: fly };
}
/** sparks fly from a place and fall, and light what is near: a short circuit, a grinder, a strike */
function sparks(w, q, t, dist) {
  for (const [n, s] of (q.sparks || []).entries()) {
    const x = w.sparks[n], u = t - s.at, long = s.for || .9, on = u >= 0 && u < long + .5; x.m.visible = x.l.visible = on; if (!on) continue;
    const at = w.spot(s.on), R = s.r || dist * .2, rnd = noise(41 + n * 7), P = [], I = [], eye = w.cam.position, V = () => new T.Vector3();
    for (let i = 0; i < 90; i++) { const born = i < 46 ? rnd() * .05 : rnd() * long * .8, a = rnd() * 6.2832, up = (rnd() - .35) * 1.6, v = R * (1.2 + 3.2 * rnd()), life = .18 + .4 * rnd(), k = (u - born) / life, fine = R * (.004 + .007 * rnd()), Z = (rnd() - .3) * .8; if (k <= 0 || k >= 1) continue;
      const go = e => { const f = e * life, d = (1 - Math.exp(-3 * f)) / 3; return V().set(at.x + Math.cos(a) * v * d, at.y + up * v * d - 2.6 * R * f * f, at.z + Z * v * d); }, p = go(k), o = go(Math.max(0, k - .22)), side = V().subVectors(p, o).cross(V().subVectors(eye, p)).normalize().multiplyScalar(fine * (1 - k * .7)), b = P.length / 3; P.push(...p.clone().add(side).toArray(), ...p.clone().sub(side).toArray(), ...o.toArray()); I.push(b, b + 1, b + 2); }
    x.m.geometry.dispose(); const g_ = new T.BufferGeometry(); g_.setAttribute("position", new T.Float32BufferAttribute(P, 3)); g_.setIndex(I); x.m.geometry = g_;
    const hot = u < long ? (Math.exp(-u * 5) + .5 * (1 - u / long) * (Math.sin(u * 91) * Math.sin(u * 57 + 1) > -.1)) : 0; x.hot = hot; x.at = at; x.R = R; x.l.position.copy(at).add(V().subVectors(eye, at).setLength(R * .25)); x.l.intensity = 9 * R * R * hot; x.l.visible = hot > 0;
  }
}
function glare(w) { for (const x of w.sparks) if (x.m.visible && x.hot > .01) { const p = x.at.clone().project(w.cam), e = x.at.clone().add(new T.Vector3().setFromMatrixColumn(w.cam.matrixWorld, 1).multiplyScalar(x.R)).project(w.cam), X = (p.x + 1) / 2 * W, Y = (1 - p.y) / 2 * H, L = Math.hypot((e.x - p.x) * W / 2, (e.y - p.y) * H / 2), k = Math.min(1, x.hot);
  g.save(); g.globalCompositeOperation = "lighter"; for (const [len, c, o] of [[1.5, "255,150,60", .5], [.62, "255,214,140", .8], [.2, "255,255,255", 1]]) { const G = g.createRadialGradient(X, Y, 0, X, Y, L * len); G.addColorStop(0, `rgba(${c},${o * k})`); G.addColorStop(.35, `rgba(${c},${o * k * .35})`); G.addColorStop(1, `rgba(${c},0)`); g.fillStyle = G; g.fillRect(X - L * len, Y - L * len, 2 * L * len, 2 * L * len); }
  for (let i = 0; i < 8; i++) { const a = i * .7854 + .2, l = L * (i % 2 ? .5 : .95) * k, dx = Math.cos(a) * l, dy = Math.sin(a) * l, n = L * .022 * k; g.fillStyle = `rgba(255,244,220,${.85 * k})`; g.beginPath(); g.moveTo(X - dy / l * n, Y + dx / l * n); g.lineTo(X + dx, Y + dy); g.lineTo(X + dy / l * n, Y - dx / l * n); g.fill(); } g.restore(); } }
function cut(pts, u) {                                                        // the first part of a path, by length
  const L = pts.slice(1).map((p, i) => Math.hypot(...p.map((x, k) => x - pts[i][k]))); let left = u * L.reduce((a, b) => a + b, 0); const o = [pts[0]];
  for (let i = 0; i < L.length; i++) { if (left >= L[i]) { o.push(pts[i + 1]); left -= L[i]; } else { if (left > 1e-4) o.push(pts[i].map((x, k) => mix(x, pts[i + 1][k], left / L[i]))); break; } }
  return o;
}
function camera(show, t, d) {
  const c = show.camera; let e = c[0].eye, l = c[0].look, f = c[0].lens || 40;
  for (let i = 1; i < c.length; i++) { const k = io((t - c[i].at) / c[i].for); e = lerp(e, c[i].eye, k); l = lerp(l, c[i].look, k); f = mix(f, c[i].lens || f, k); }
  const u = t / Math.max(d, 1) - .5, a = u * .17 * (show.drift ?? 1), n = 1 - u * .07 * (show.drift ?? 1), x = (e[0] - l[0]) * n, z = (e[2] - l[2]) * n;   // it never stands completely still
  return { eye: [l[0] + x * Math.cos(a) - z * Math.sin(a), l[1] + (e[1] - l[1]) * n, l[2] + x * Math.sin(a) + z * Math.cos(a)], look: l, lens: f };
}
/** where a hand or the eyes go at this moment, and how far they have come (k) */
function goal(x, side, t, here) { let p = x.p[side] ? here(x.p[side]) : null, k = p ? 1 : 0; for (const m of x.moves) if (m[side] !== undefined) { const u = io((t - m.at) / m.for); if (u <= 0) continue; if (m[side] === "down") { k *= 1 - u; continue; } const n = here(m[side]); p = p && k > .02 ? p.lerp(n, u) : n; k = mix(k, 1, u); } return p && k > 0 ? { at: p, k } : null; }
/** a person at this moment: where the hands and the eyes go, and the steps of the way so far */
function live(w, x, t) {
  const at = u => state(x.p, x.moves, u).pos, walks = (x.p.pose || "stand") === "stand" && x.p.walk !== false && x.moves.some(m => m.pos || m.by), body = x.grp.body, how = { hands: [], t, face: x.moves.reduce((f, m) => m.face && t >= m.at ? m.face : f, x.p.face) }; let facing = 0;
  if (walks) { let way = 0, was = at(0); for (let u = .1; u < t + .1; u += .1) { const is = at(Math.min(u, t)); way += Math.hypot(is[0] - was[0], is[2] - was[2]); was = is; }
    const a = at(t - .05), b = at(t + .05), dx = b[0] - a[0], dz = b[2] - a[2], h = x.p.h || 1.75, k = io(Math.hypot(dx, dz) / .1 / h / .3); how.walk = [way / h, k]; if (k > 0) { const e = Math.atan2(dx, dz) - x.s.turn[1] * Math.PI / 180; facing = Math.atan2(Math.sin(e), Math.cos(e)) * k; } }      // who walks looks where the way goes
  body.grp.rotation.y = how.facing = facing; x.grp.updateMatrixWorld(true); const back = body.grp.matrixWorld.clone().invert(), here = on => w.spot(on).applyMatrix4(back);
  how.hands = [goal(x, "right", t, here), goal(x, "left", t, here)]; const eyes = goal(x, "look", t, here) || how.hands.filter(Boolean).sort((a, b) => b.k - a.k)[0]; if (eyes && eyes.k > .3) how.look = eyes.at;
  if (x.p.hold) { const no = WILD.chip(w, x, t, how, here); if (no) warn.add(no); }
  for (const side of body.pose(how)) warn.add(`the ${side} hand of ${x.p.id} does not reach its place: put the person closer, or the place`);
  if (x.p.hold) WILD.holds(x, how, t, io);
}
const DRAW = {}, READY = {}, own = p => [p.x || 0, p.y || 0, p.z || 0];
const first = (w, x) => { const s = state(x.p, [], 0), m = new T.Matrix4().compose(new T.Vector3(...s.pos), new T.Quaternion().setFromEuler(new T.Euler(...s.turn.map(a => a * Math.PI / 180))), new T.Vector3().setScalar(Math.max(1e-4, s.scale))), h = x.p.in || x.p.with && w.by[x.p.with].p.in; return h ? first(w, w.by[h]).multiply(m) : m; };      // where a thing stands before anything moves
/** a hose, cable or rope whose ends are held by things that move: the points between them go along, the nearer ones more */
function along(w, x, pts) {
  const P = x.p.pts, R = x.rest ||= (M => P.map(p => { const o = p.on && w.by[p.on]; return o ? new T.Vector3(...(o.now ? onStrip({ ...o.p, twist: o.p.twist || 0, rise: o.p.rise || 0 }, ...own(p)) : own(p))).applyMatrix4(first(w, o)).applyMatrix4(M).toArray() : p; }))(first(w, x).invert());
  const L = [0]; R.slice(1).forEach((p, k) => L.push(L[k] + Math.hypot(...p.map((v, i) => v - R[k][i])))); const fast = k => P[k].on || !k || k === P.length - 1;
  return pts.map((p, k) => { if (fast(k)) return p; let a = k, b = k; while (!fast(a)) a--; while (!fast(b)) b++; const u = (L[k] - L[a]) / (L[b] - L[a] || 1); return p.map((v, i) => v + mix(pts[a][i] - R[a][i], pts[b][i] - R[b][i], u)); });
}
function pose(w, q, t, d) {
  for (const x of w.all) {
    const s = state(x.p, x.moves, t), o = x.p.with && w.by[x.p.with];
    if (o) { s.twist += o.now.twist; s.rise += o.now.rise; for (const k of ["pos", "turn"]) s[k] = s[k].map((v, i) => v + o.s[k][i] - (x.p[k] ? o.p[k]?.[i] || 0 : 0)); }      // fixed to another strip: it moves with it
    x.s = s; if (x.p.shape === "strip") x.now = { ...x.p, size: s.size, twist: s.twist, rise: s.rise, waves: o ? o.now.waves : x.p.waves, ripples: o ? o.now.ripples : x.p.ripples, long: o ? o.now.long : s.size[0] };
    const sig = JSON.stringify(KEYS.slice(4).map(k => s[k]));
    x.grp.position.set(...s.pos); x.grp.rotation.set(...s.turn.map(a => a * Math.PI / 180)); x.grp.scale.setScalar(Math.max(1e-4, s.scale)); x.grp.visible = s.fade > .004;
    if (x.mesh && sig !== x.sig) { x.sig = sig; const p = { ...x.p, ...x.now }; for (const k of KEYS.slice(4)) if (s[k] !== undefined) p[k] = s[k]; const n = shaped(p); x.mesh.children[0].geometry.dispose(); x.mesh.children.forEach(m => { if (m.isMesh) m.geometry = n; }); }
    if (x.grp.mat?.userData.u) x.grp.mat.userData.u.uT.value = t;
    x.grp.body?.fade(s.fade);
    if (x.grp.mat) { const o = s.fade * x.grp.solid, m = x.grp.mat, was = m.transparent; m.opacity = o; m.transparent = o < .999 || !!GLOW[x.p.mat] || x.p.mat === "plastic"; if (GLOW[x.p.mat]) m.depthWrite = o > .9; if (was !== m.transparent) m.needsUpdate = true; for (const h of m.halos || []) h.material.opacity = o; if (m.cut) { m.cut.opacity = o; if (m.cut.transparent !== o < .999) { m.cut.transparent = o < .999; m.cut.needsUpdate = true; } } }
  }
  const hung = w.hung ||= w.all.filter(x => x.p.pts?.some(p => p.on));       // rods that hold a strip follow it, and a hose goes along with the things at its ends
  if (hung.length) { w.sc.updateMatrixWorld(true); for (const x of hung) { const back = x.grp.matrixWorld.clone().invert(), put = (p, q) => new T.Vector3(...q).applyMatrix4(w.by[p.on].grp.matrixWorld).applyMatrix4(back).toArray(), P = x.p.pts, last = P.length - 1, knots = [0, last].filter(k => P[k].on && w.by[P[k].on].now && !P[k ? k - 1 : 1].on && !(k && x.p.arrow)),
    to = P.map((p, k) => { if (!p.on) return p; const o = w.by[p.on].now, q = put(p, o ? onStrip(o, ...own(p)) : own(p)); return knots.includes(k) ? put(p, foot(w, p, x.s.r, P[k ? k - 1 : 1][1] < q[1] ? -1 : 1)) : q; }), free = P.some(p => p.on && !w.by[p.on].now), pts = free ? along(w, x, to) : to, n = SHAPE.tube({ ...x.p, r: x.s.r, pts, knots, ...(free ? { rest: x.rest, smooth: x.p.smooth ?? !!(x.p.ribs || soft(x.rest)) } : {}) }); x.mesh.children[0].geometry.dispose(); x.mesh.children.forEach(m => m.geometry = n); } }
  w.sc.updateMatrixWorld(true); w.spot = on => { if (Array.isArray(on)) return new T.Vector3(...on); const x = w.by[on.part], o = on.off || [0, 0, 0], at = on.where && x.grp.body?.where?.[on.where]; if (at) return at().add(new T.Vector3(...o)); return new T.Vector3(...(x.now ? onStrip(x.now, ...o) : o)).applyMatrix4(x.grp.matrixWorld); };
  if (WILD && w.all.some(x => x.grp.body?.wild || x.p.hold)) WILD.live(w, q, t, { state, io, goal, camera: () => camera(q, t, d), warn: s => warn.add(s), person: x => live(w, x, t) });
  for (const x of w.all) if (x.grp.body?.pose) live(w, x, t);
  const c = camera(q, t, d), dist = Math.hypot(...c.eye.map((x, i) => x - c.look[i])), v = w.cam;
  v.aspect = W / H; v.fov = 2 * Math.atan(12 / c.lens * (tall ? 1.55 : 1)) * 180 / Math.PI; v.near = dist / 60; v.far = dist * (w.wild ? 600 : 40);      // so near a bird the ground would end before the horizon, as a line in the colour of the sand
  v.position.set(...c.eye); v.lookAt(...c.look); v.updateProjectionMatrix(); v.updateMatrixWorld();
  w.sc.updateMatrixWorld(true);
  w.at = on => { const p = w.spot(on).project(v); return [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H]; };
  return [c, dist];
}
/** where the words of a measure stand. 0: as always, beside the line, over or under one from left to right. 1 right, 2 left, 3 over, 4 under: far enough from every part of the line */
function beside(m, a, b, how) {
  const wd = wide(m.text, 60, 700), mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, run = Math.abs(b[0] - a[0]), rise = Math.abs(b[1] - a[1]), left = how ? how === 2 : m.side === "left";
  if (how > 2) { const x = clamp(mx, wd / 2 + 40 * S, W - wd / 2 - 40 * S), at = u => mix(a[1], b[1], run ? clamp((u - a[0]) / (b[0] - a[0])) : 0), Y = run < 1 ? [a[1], b[1]] : [at(x - wd / 2 - 24 * S), at(x + wd / 2 + 24 * S)]; return [x, how === 3 ? Math.min(...Y) - 58 * S : Math.max(...Y) + 58 * S, "center"]; }
  if (!how && run > rise) { const far = Math.max(58 * S + Math.min(wd, run) / 2 * rise / run, Math.abs(m.dy || 0) * S); return [clamp(mx, wd / 2 + 40 * S, W - wd / 2 - 40 * S), my + (m.dy > 0 ? far : -far), "center"]; }      // a line from left to right: the words stand over its middle, or under it
  const lx = mx + (left ? -1 : 1) * (34 * S + (how ? 44 * S * Math.min(1, run / (rise || 1)) : 0)); return [left ? Math.max(lx, wd + 40 * S) : Math.min(lx, W - wd - 40 * S), my + (how ? 0 : m.dy || 0) * S, left ? "right" : "left"];
}
/** does a line go through a box? */
function through(a, b, [l, o, r, u]) { let lo = 0, hi = 1; for (const [p, d, x, y] of [[a[0], b[0] - a[0], l, r], [a[1], b[1] - a[1], o, u]]) { if (Math.abs(d) < 1e-6) { if (p < x || p > y) return false; continue; } const k = [(x - p) / d, (y - p) / d].sort((x, y) => x - y); lo = Math.max(lo, k[0]); hi = Math.min(hi, k[1]); } return lo <= hi; }
/** one place for the whole time of a measure: the usual one, or the first at which the line never runs through its own words and the picture does not cut them */
function besides(q, d, w) {
  return (q.dims || []).map(m => {
    const from = Math.max(m.at, 0), to = Math.min(m.until ?? d, d), wd = wide(m.text, 60, 700), T = [0, .25, .5, .75, 1].map(k => { pose(w, q, mix(from, Math.max(from, to), k), d); return [w.at(m.a), w.at(m.b)]; });
    const cost = how => T.reduce((sum, [a, b]) => { const [x, y, side] = beside(m, a, b, how), l = side === "center" ? x - wd / 2 : side === "right" ? x - wd : x, B = [l - 8 * S, y - 36 * S, l + wd + 8 * S, y + 36 * S]; return sum + (through(a, b, B) ? 100 : 0) + (B[0] < 10 * S || B[2] > W - 10 * S || B[1] < 20 * S || B[3] > H * (tall ? .74 : .97) ? 60 : 0); }, 0);
    const all = [0, 1, 2, 3, 4].map(cost); return through(...T[2], [-1, -1, -1, -1]) || !all[0] || !all.some((c, i) => i && c < all[0] && c < 100) ? 0 : all.indexOf(Math.min(...all));
  });
}
DRAW.scene = (t, d, q, box) => {
  if (!box.w) {                                                              // a label stays on one side, chosen for the middle of its time
    box.w = build(q); box.w.beside = besides(q, d, box.w); box.w.sides = (q.labels || []).map(m => { const a = Math.max(m.at, 0), b = Math.min(m.until ?? d, d); pose(box.w, q, (a + Math.max(a, b)) / 2, d); return sideOf(box.w.at(m.on)[0], m.dx ?? 130, m.text); });
  }
  const w = box.w; if (!w.air) q.stars ? starry(t) : backdrop(t);
  const [c, dist] = pose(w, q, t, d), v = w.cam, at = w.at;
  for (const { r, m } of w.rays) { const u = (r.even ? clamp : io)((t - r.at) / r.for), o = r.until ? 1 - tw(t, r.until, .4) : 1; m.visible = u > 0 && o > 0; m.renderOrder = 2; if (m.visible) { m.geometry.dispose(); m.geometry = bar(cut(r.smooth ? round(r.pts) : r.pts, u), r.r || .02, r.arrow); m.material.opacity = o; } }
  sparks(w, q, t, dist);
  const side = (l, a, b, k) => { l.target.position.set(...c.look); l.position.set(c.look[0] + a * dist, c.look[1] + b * dist, c.look[2] + k * dist); };
  const lt = q.light || w.air?.A.sun || [-.7, 1.1, .8]; side(w.key, ...lt); side(w.warm, 1, .35, .7); side(w.rim, .2, .5, -1.2);
  const h = dist * .75, k = w.key.shadow.camera; if (k.right !== h) { k.left = k.bottom = -h; k.right = k.top = h; k.near = .01; k.far = dist * 4; k.updateProjectionMatrix(); }
  w.sc.updateMatrixWorld(true); if (w.air) LIGHT.shine(gl, w, q, t, dist, W, H); else { gl.setClearAlpha(0); gl.render(w.sc, v); } g.drawImage(gl.domElement, 0, 0); if (w.air) LIGHT.dust(g, w, q, t, dist, W, H); glare(w);
  for (const m of q.dims || []) { const o = vis(t, m.at, m.until); if (o <= 0) continue; const a = at(m.a), b = at(m.b), k = tw(t, m.at, .6, io), c1 = tone(m.tone); const e = [mix(a[0], b[0], k), mix(a[1], b[1], k)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l * 14 * S, ny = (b[0] - a[0]) / l * 14 * S;
    line(...a, ...e, c1, 4, o); line(a[0] - nx, a[1] - ny, a[0] + nx, a[1] + ny, c1, 4, o); line(e[0] - nx, e[1] - ny, e[0] + nx, e[1] + ny, c1, 4, o);
    const [x, y, side] = beside(m, a, b, w.beside[q.dims.indexOf(m)]); text(m.text, x, y, { size: 60, w: 700, color: c1, back: true, o: o * tw(t, m.at + .3, .4), at: side }); }
  (q.labels || []).forEach((m, i) => mark(...at(m.on), m.dx ?? 130, m.dy ?? -60, m.text, tone(m.tone), t, m.at, m.until, w.sides[i]));
};

// --- real pictures ---
READY.photo = async (q, box) => { for (const k of ["img", "then"]) if (q[k]) { const i = new Image(); i.src = "pic/" + q[k]; await i.decode(); box[k] = i; } };
DRAW.photo = (t, d, q, box) => {
  let v = { x: .5, y: .5, w: 1, ...q.view }; for (const m of q.moves || []) { const k = io((t - m.at) / m.for); v = { x: mix(v.x, m.x, k), y: mix(v.y, m.y, k), w: mix(v.w, m.w, k) }; }
  const a = box.img.width / box.img.height, card = tall && !q.fill && a > .8, h = card ? Math.min(W / a, H * .5) : H, y0 = card ? H * .45 - h / 2 : 0;      // an upright video shows a wide photo from edge to edge, not a narrow piece of it. Behind it stands a soft copy
  const put = (im, blur) => {
    const s = Math.max(W / im.width, h / im.height) / v.w * (1 + .02 * t / Math.max(d, 1)), iw = im.width * s, ih = im.height * s, x = clamp(W / 2 - v.x * iw, W - iw, 0), y = y0 + clamp(h / 2 - v.y * ih, h - ih, 0);
    if (card) { const k = H / im.height * 1.1; g.filter = `blur(${46 * S}px) brightness(.42)`; g.drawImage(im, (W - im.width * k) / 2, (H - im.height * k) / 2, im.width * k, im.height * k); g.filter = "none"; g.save(); g.shadowColor = "rgba(0,0,0,.6)"; g.shadowBlur = 50 * S; g.fillStyle = "#02040c"; g.fillRect(0, y0, W, h); g.restore(); g.save(); g.beginPath(); g.rect(0, y0, W, h); g.clip(); }
    if (blur) g.filter = `blur(${blur * S}px)`; g.drawImage(im, x, y, iw, ih); g.filter = "none"; if (card) g.restore(); return [x, y, iw, ih];
  };
  g.fillStyle = "#02040c"; g.fillRect(0, 0, W, H);
  const b = q.blur, r = put(box.img, b ? b.px * io((t - b.at) / b.for) : 0);
  if (box.then) { const x = W * (1 - io((t - q.wipe.at) / q.wipe.for)); if (x < W) { g.save(); g.beginPath(); g.rect(x, 0, W, H); g.clip(); put(box.then); g.restore(); if (x > 0) { g.save(); g.shadowColor = TONE.right; g.shadowBlur = 40 * S; g.fillStyle = INK; g.fillRect(x - 3 * S, 0, 6 * S, H); g.restore(); } } }
  for (const m of q.marks || []) { const x = r[0] + m.x * r[2], y = r[1] + m.y * r[3], o = vis(t, m.at, m.until), R = (m.r || .04) * r[2], c = tone(m.tone); if (o <= 0) continue; g.save(); g.globalAlpha = o; g.strokeStyle = c; g.lineWidth = 5 * S; g.beginPath(); g.arc(x, y, R, -1.2, -1.2 + 6.2832 * tw(t, m.at, .7, io)); g.stroke(); g.restore(); if (m.text) mark(x + R * .71, y - R * .71, m.dx ?? 90, m.dy ?? -60, m.text, c, t, m.at + .4, m.until); }
};
let WILD = null;                                                              // animals.js: the raven, the ice and the pick. Only a scene with one of them loads it
READY.scene = async (q, box) => { if (q.photo) await READY.photo(q.photo, box.photo = {}); if (q.parts.some(p => p.shape === "raven" || p.shape === "icepipe" || p.hold)) WILD ||= await import("./animals.js"); };
/** the real thing after the drawing: a photo goes over the picture from right to left, and away again the same way */
const wiped = (t, p) => p ? [W * (1 - io((t - p.at) / .7)), p.until === undefined ? W : W * (1 - io((t - p.until) / .7))] : [W, W];
function cover(t, d, p, box) {
  const [a, b] = wiped(t, p); if (a >= W || b <= 0) return; boxed = [];
  g.save(); g.beginPath(); g.rect(a, 0, b - a, H); g.clip(); DRAW.photo(t, d, p, box); g.restore();
  for (const x of [a, b]) if (x > 0 && x < W) { g.save(); g.shadowColor = TONE.right; g.shadowBlur = 40 * S; g.fillStyle = INK; g.fillRect(x - 3 * S, 0, 6 * S, H); g.restore(); }
}
// --- a thing cut into many equal parts, one is lit: 1/50 of a hair ---
DRAW.share = (t, d, q) => {
  backdrop(t); const w = Math.min(W * .52, 1000 * S), x = tall ? (W - w) / 2 : W * .24, y0 = tall ? H * .22 : 0, y1 = tall ? H * .62 : H, n = q.n, s = w / n, k = clamp((t - q.cut) / (q.cutFor || 1.4)) * (n - 1), lit = tw(t, q.lit, .5, io), pick = Math.min(n - 1, Math.floor(n * .62));
  g.save(); g.globalAlpha = tw(t, -.5, .4) * (1 - .7 * lit); g.beginPath(); g.rect(x, y0, w, y1 - y0); g.clip();
  const G = g.createLinearGradient(x, 0, x + w, 0); (q.skin === "hair" ? ["#24140c", "#7a4b2c", "#b98254", "#5f3820", "#1b0f09"] : ["#22324a", "#5b7698", "#a9c0da", "#4a627f", "#1b2a40"]).forEach((c, i) => G.addColorStop([0, .22, .4, .7, 1][i], c)); g.fillStyle = G; g.fillRect(x, y0, w, y1 - y0);
  if (q.skin === "hair") { g.strokeStyle = "rgba(28,15,8,.55)"; g.lineWidth = 4 * S; for (let i = 0; i < 12; i++) { const y = ((i * 150 * S + t * 26 * S) % (H + 300 * S)) - 150 * S; g.beginPath(); for (let p = 0; p <= 1.001; p += .04) g.lineTo(x + p * w, y + (34 * Math.sin(p * Math.PI) + 9 * Math.sin(p * 21 + i * 2.1)) * S); g.stroke(); } }
  g.restore();
  for (let i = 0; i < n - 1 && i < k; i++) line(x + (i + 1) * s, y0, x + (i + 1) * s, mix(y0, y1, clamp(k - i)), "#071021", 2.5);
  if (lit > 0) { g.save(); g.globalAlpha = lit; g.shadowColor = "#4fc0ff"; g.shadowBlur = 26 * S; g.fillStyle = TONE.right; g.fillRect(x + pick * s, y0, Math.max(s, 3 * S), y1 - y0); g.restore(); }
  if (tall) { text(q.whole, W / 2, H * .17, { at: "center", size: 46, o: tw(t, .3) }); text(q.big, W / 2, H * .67, { at: "center", size: 96, w: 700, color: TONE.right, o: lit }); text(q.small, W / 2, H * .72, { size: high(40), at: "center", o: lit }); }
  else { text(q.whole, x - 50 * S, H / 2, { at: "right", o: tw(t, .3), max: x - 90 * S }); text(q.big, x + w + 50 * S, H * .46, { size: 84, w: 700, color: TONE.right, o: lit }); text(q.small, x + w + 50 * S, H * .54, { o: lit, max: W - x - w - 80 * S }); }
};
// --- test stripes: straight = right shape, bent = wrong shape ---
const closer = (t, d) => { const z = 1 + .05 * t / Math.max(d, 1); g.save(); g.translate(W / 2, H * .46); g.scale(z, z); g.translate(-W / 2, -H * .46); };   // a slow push, so that a flat picture never stands still
DRAW.stripes = (t, d, q, box) => {
  backdrop(t); closer(t, d); const n = q.disks.length, N = 420, big = tall ? 172 * S : Math.min(250 * S, W / n / 2.7);
  q.disks.forEach((k, i) => {
    const aside = k.aside ? tw(t, k.aside, .8, io) : 0, o = vis(t, k.at) * (1 - .72 * aside), x = tall ? W * .22 : W * (i + .5) / n, y = (tall ? H * (.2 + .2 * i) : H * .44) + 40 * S * aside; if (o <= 0) return;
    const c = (box.c ||= {})[i] ||= new OffscreenCanvas(N, N), cx = c.getContext("2d"), im = cx.createImageData(N, N), col = rgb(tone(k.tone, "right")), bend = k.bend * (k.bendAt === undefined ? 1 : tw(t, k.bendAt, 1.4, io));
    for (let j = 0; j < N; j++) for (let m = 0; m < N; m++) { const u = (m + .5) / N * 2 - 1, v = (j + .5) / N * 2 - 1, z = u * u + v * v, r = Math.sqrt(z), p = (j * N + m) * 4; if (r > 1 || r < .16) continue; const I = .5 + .5 * Math.cos(6.2832 * (4.5 * v + bend * (6 * z * z - 6 * z + 1) + t * .22 + i * .31)), L = .05 + .95 * I ** 1.3; for (let a = 0; a < 3; a++) im.data[p + a] = col[a] * L; im.data[p + 3] = 255 * Math.min(1, (1 - r) * N / 3, (r - .16) * N / 3); }
    cx.putImageData(im, 0, 0); g.save(); g.globalAlpha = o; g.drawImage(c, x - big, y - big, big * 2, big * 2); g.restore();
    const lo = vis(t, k.at + .3) * (1 - .5 * aside);
    if (tall) { text(k.name, x + big + 40 * S, y - 26 * S, { size: high(40), color: tone(k.tone, "right"), o: lo, max: W - x - big - 130 * S }); below(k.says, x + big + 40 * S, y + 40 * S, { size: high(32), w: 500, o: lo, max: W - x - big - 130 * S }); }
    else { text(k.name, x, y + big + 60 * S, { at: "center", size: 42, color: tone(k.tone, "right"), o: lo }); text(k.says, x, y + big + 114 * S, { at: "center", size: 33, w: 500, o: lo, max: W / n - 30 * S }); }
  }); g.restore();
};
// --- true sizes next to each other ---
DRAW.sizes = (t, d, q) => {
  backdrop(t); const m = Math.max(...q.items.map(i => i.value)), n = q.items.length, x = W * (tall ? .08 : .1), full = Math.min(W * (tall ? .84 : .74), ...q.items.map(i => (W * .93 - x - 40 * S - wide(i.label, 44, 700)) * m / i.value)), top = H * (tall ? .24 : .3), step = H * (tall ? .4 : .46) / Math.max(1, n - 1 || 1);
  closer(t, d); text(q.title, x, H * (tall ? .15 : .16), { size: 46, o: vis(t, -.5), max: W * .84 });
  q.items.forEach((i, k) => { const y = top + k * step, o = vis(t, i.at), w = full * i.value / m * tw(t, i.at + .1, i.for || 1.6, io), c = tone(i.tone, k ? "wrong" : "right"); if (o <= 0) return;
    text(i.name, x, y - 44 * S, { size: high(36), w: 500, o }); g.save(); g.globalAlpha = o; g.fillStyle = c; g.beginPath(); g.roundRect(x, y - 8 * S, Math.max(w, 3 * S), 46 * S, Math.min(4 * S, w / 2)); g.fill(); g.restore();
    text(i.label, x + w + 24 * S, y + 15 * S, { size: 44, w: 700, color: c, o: tw(t, i.at + .5) }); }); g.restore();   // there is always room for the number after the bar
};
// --- a curve that is drawn while the voice explains it ---
DRAW.graph = (t, d, q) => {
  backdrop(t); const x0 = W * (tall ? .12 : .14), x1 = W * (tall ? .92 : .8), y0 = H * (tall ? .62 : .77), y1 = H * (tall ? .26 : .2), a = q.x.range, b = q.y.range, X = v => mix(x0, x1, (v - a[0]) / (a[1] - a[0])), Y = v => mix(y0, y1, (v - b[0]) / (b[1] - b[0])), k = tw(t, 0, .8, io);
  text(q.title, x0, y1 - (tall ? 110 : 86) * S, { size: 46, o: vis(t, -.5), max: x1 - x0 }); line(x0, y0, mix(x0, x1, k), y0, TONE.soft, 3); line(x0, y0, x0, mix(y0, y1, k), TONE.soft, 3); text(q.x.name, x1, y0 + (tall ? 112 : 46) * S, { size: high(30), w: 500, color: TONE.soft, at: "right", o: k }); text(q.y.name, x0 + 18 * S, y1 - (tall ? 32 : 22) * S, { size: high(30), w: 500, color: TONE.soft, o: k });
  for (const v of q.x.ticks || []) text(String(v), X(v), y0 + 46 * S, { size: high(28), w: 500, color: TONE.soft, at: "center", o: tall || X(v) < x1 - wide(q.x.name, 30) - 60 * S ? k : 0 });
  for (const l of q.lines) { const c = tone(l.tone, "right"), P = l.pts.map(p => [X(p[0]), Y(p[1]), 0]), u = (l.even ? clamp : io)((t - l.at) / (l.for || 2)); if (u <= 0) continue; const p = cut(P, u); g.save(); g.strokeStyle = c; g.lineWidth = 7 * S; g.lineJoin = g.lineCap = "round"; if (l.dash) g.setLineDash([22 * S, 16 * S]); g.beginPath(); p.forEach(z => g.lineTo(z[0], z[1])); g.stroke(); g.restore(); const e = p.at(-1); dot(e[0], e[1], 10, c); text(l.name, e[0] + 26 * S, e[1] + (l.dy || 0) * S, { size: high(36), color: c, o: tw(t, l.at + (l.for || 2) * .7), max: W - e[0] - 40 * S }); }
};
// --- dates on one line, at their true distance ---
DRAW.time = (t, d, q) => {
  backdrop(t); const n = q.events.length, a = q.from, b = q.to, p = v => (v - a) / (b - a); let now = 0; for (const e of q.events) now = mix(now, p(e.when), tw(t, e.at - .3, .9, io));
  text(q.title, W * .08, H * .14, { size: 46, o: vis(t, -.5), max: W * .84 });
  if (tall) { const x = W * .16, y0 = H * .22, y1 = H * .7; line(x, y0, x, y1, "#33507a", 5); line(x, y0, x, mix(y0, y1, now), TONE.right, 7); for (const e of q.events) { const y = mix(y0, y1, p(e.when)), o = vis(t, e.at); dot(x, y, 13 * tw(t, e.at, .4), tone(e.tone, "right"), o); text(e.label, x + 46 * S, y - 22 * S, { size: high(42), w: 700, color: tone(e.tone, "right"), o }); below(e.text, x + 46 * S, y + 28 * S, { size: high(32), w: 500, o, max: W * .72 }); } }
  else { const x0 = W * .08, x1 = W * .92, y = H * .54; line(x0, y, x1, y, "#33507a", 5); line(x0, y, mix(x0, x1, now), y, TONE.right, 7); q.events.forEach((e, i) => { const x = mix(x0, x1, p(e.when)), o = vis(t, e.at), up = i % 2 ? 1 : -1, len = 90 * S * tw(t, e.at, .4), w = 380 * S, side = x > W * .75 ? "right" : x < W * .25 ? "left" : "center"; line(x, y, x, y + up * len, tone(e.tone, "right"), 3, o); dot(x, y, 13 * tw(t, e.at, .4), tone(e.tone, "right"), o); text(e.label, x, y + up * 122 * S, { size: 44, w: 700, at: side, color: tone(e.tone, "right"), o }); text(e.text, x, y + up * (up > 0 ? 184 : 196) * S, { size: 32, w: 500, at: side, o, max: w }); }); }
};
// --- things that are checked one after another ---
DRAW.list = (t, d, q) => {
  backdrop(t); const n = q.items.length, x = W * (tall ? .08 : .2), y0 = H * (tall ? .28 : .34), s = Math.min(130 * S, H * (tall ? .4 : .5) / n); text(q.title, x, H * (tall ? .18 : .2), { size: 50, w: 700, o: vis(t, -.5), max: W * .84 });
  q.items.forEach((i, k) => { const y = y0 + k * s, o = vis(t, i.at), c = tone(i.tone || (i.ok ? "right" : "wrong")), u = tw(t, i.mark ?? i.at + .6, .45, io), r = 26 * S, X = x + r; if (o <= 0) return; g.save(); g.globalAlpha = o; g.strokeStyle = u > 0 ? c : TONE.soft; g.lineWidth = 4 * S; g.beginPath(); g.arc(X, y, r, 0, 7); g.stroke(); g.restore();
    const P = i.ok ? [[X - 11 * S, y + 1 * S, 0], [X - 3 * S, y + 10 * S, 0], [X + 13 * S, y - 10 * S, 0]] : null; if (u > 0) { if (P) { const p = cut(P, u); for (let z = 1; z < p.length; z++) line(p[z - 1][0], p[z - 1][1], p[z][0], p[z][1], c, 6); } else { line(X - 10 * S, y - 10 * S, mix(X - 10 * S, X + 10 * S, u), mix(y - 10 * S, y + 10 * S, u), c, 6); if (u > .5) line(X + 10 * S, y - 10 * S, mix(X + 10 * S, X - 10 * S, u * 2 - 1), mix(y - 10 * S, y + 10 * S, u * 2 - 1), c, 6); } }
    text(i.text, x + 84 * S + 24 * S * (1 - tw(t, i.at)), y, { size: high(42), o, max: W * (tall ? .78 : .66), color: u > 0 && !i.ok ? c : INK }); });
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
  text(q.who, x, y + cy + 100 * S, { size: high(36), w: 500, color: TONE.gold, o: tw(t, .8), max });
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
// --- the same ring in the bright look: on millimeter paper in daylight, words in dark ink ---
const DARK = "#10233c", RED = "#e2391b", bounce = u => u <= 0 ? 0 : 1 - Math.exp(-u * 11) * Math.cos(u * 21);
function inkName(name, y, size, t, a, fall) {                                // letter by letter. The last word stands a moment, then it slips
  const w = name.split(" "), last = w.pop(), head = w.join(" ") + " ", L = wide(head, size, 700), R = wide(last, size, 700), x = W / 2 - (L + R) / 2, k = spring(t - fall), n0 = head.replace(/\s/g, "").length, jump = m => { const u = t - a - m * .03; return { k: bounce(u), dy: -.5 * size * S * Math.exp(-Math.max(0, u) * 11), turn: .4 * Math.exp(-Math.max(0, u) * 9) * (m % 2 ? 1 : -1) }; };
  pieces(head.trim(), x, y, { size, at: "left", one: true, color: DARK }, jump); g.save(); g.translate(x + L + R / 2, y + 24 * S * k); g.rotate(.075 * k); pieces(last, 0, 0, { size, one: true, color: k > .25 ? RED : DARK }, n => jump(n0 + n)); g.restore();
}
function inkOpening(t, d, q, box) {
  const drop = q.at ?? NAME, back = CLACK + .95; box.q ||= { type: "scene", look: "bright", drift: .4, parts: halves(), moves: [{ part: "L", at: -1, for: .01, pos: [-.62, 0, 0] }, { part: "R", at: -1, for: .01, pos: [.62, 0, 0] }, { part: "Lglow", at: CLACK, for: .3, fade: 1 }, { part: "Rglow", at: CLACK, for: .3, fade: 1 }],
    camera: [{ eye: [.95, 2.15, 1.75], look: [0, 1.22, .1], lens: 46 }, { at: back, for: .75, eye: [0, .5, 10.4], look: [0, -.82, 0], lens: 44 }] };
  const m = box.q.moves, u = clamp(t / CLACK) ** 3, gap = .62 * (1 - u), hit = t >= CLACK ? Math.exp(-(t - CLACK) * 9) * Math.cos((t - CLACK) * 70) * .02 : 0; m[0].pos = [-gap - hit, 0, 0]; m[1].pos = [gap + hit, -OFF, 0]; DRAW.scene(t, d, box.q, box);
  const at = (x, y, z) => { const p = new T.Vector3(x, y, z).project(box.w.cam); return [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H]; }, o = Math.min(clamp((t - CLACK - .12) / .1), 1 - tw(t, back - .05, .2));      // the step between the halves is measured
  if (o > 0) { const [x, y] = at(0, 1.48, .3), [, y2] = at(0, 1.48 - OFF, .3), x1 = x + 150 * S * tw(t, CLACK + .12, .25); g.save(); g.globalAlpha = o; for (const v of [y, y2]) line(x - 30 * S, v, x1, v, RED, 5); line(x1 - 24 * S, y, x1 - 24 * S, y2, RED, 5); const u = tw(t, CLACK + .2, .22), tx = W * .74, ty = H * .2; line(x1 - 24 * S, (y + y2) / 2, x1 + (tx - 30 * S - x1) * u, (y + y2) / 2 + (ty + 70 * S - (y + y2) / 2) * u, RED, 5); g.restore(); pieces("1 mm", tx, ty, { size: 170, at: "left", color: RED }, i => { const v = t - CLACK - .36 - i * .1; return { k: bounce(v), turn: .3 * Math.exp(-Math.max(0, v) * 9), o }; }); }
  const y = H * .77, size = 138; inkName(q.name, y, size, t, back + .5, drop); text(q.line, W / 2, y + size * S * 1.06, { size: 42, w: 600, at: "center", color: "#3d5a80", clean: true, o: clamp((t - drop - .25) / .1), type: (t - drop - .25) / .7 });
}
function inkEnding(t, d, q, box) {                                             // left: the ring closes, slips again and is put right once more. right: a sheet with room for the next film
  const FALL = 8.2, k = spring(t - FIT) - spring(t - FALL) + spring(t - FALL - 1.5), ok = k > .5; box.q ||= { type: "scene", look: "bright", drift: .6, wall: .13, parts: halves(), camera: [{ eye: [1.95, .45, 8.9], look: [1.95, .02, 0], lens: 40 }, { at: 0, for: d, eye: [1.95, .45, 8.3], look: [1.95, .02, 0] }], moves: [{ part: "R", at: -1, for: .01, pos: [0, 0, 0] }, { part: "Lglow", at: -1, for: .1, fade: 1 }, { part: "Rglow", at: -1, for: .1, fade: 1 }] };
  box.q.moves[0].pos = [.012 * (1 - Math.min(k, 1)), -OFF * (1 - k), 0]; DRAW.scene(t, d, box.q, box); box.w.by.Rglow.grp.mat.color.set(ok ? GLOW.right : GLOW.wrong); text(q.name, 60 * S, H * .1, { size: 46, w: 700, color: DARK, clean: true });
  if (t > FALL && t < FALL + 1.75) { const p = new T.Vector3(0, 1.5, .2).project(box.w.cam), x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H, v = t - FALL - .12, o = clamp((FALL + 1.72 - t) / .15); const u = clamp(v / .15); line(x + 8 * S, y - 12 * S, x + (8 + 70 * u) * S, y - (12 + 52 * u) * S, RED, 5, o); pieces("1 mm", x + 96 * S, y - 84 * S, { size: 84, at: "left", color: RED }, i => ({ k: bounce(v - i * .1), o })); }      // the old mistake, once more
  const a = FIT + .55, z = bounce(t - a), w = W * .43, h = w * 9 / 16; if (z <= 0) return; g.save(); g.translate(W * .74, H * .36); g.scale(z, z); g.rotate(.012); g.fillStyle = "rgba(20,40,70,.28)"; g.fillRect(-w / 2 - 6 * S, -h / 2 + 2 * S, w + 34 * S, h + 34 * S); g.fillStyle = "#fffefa"; g.fillRect(-w / 2 - 14 * S, -h / 2 - 14 * S, w + 28 * S, h + 28 * S); g.strokeStyle = DARK; g.lineWidth = 5 * S; g.strokeRect(-w / 2, -h / 2, w, h);
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.fillStyle = "#d9b25c"; g.beginPath(); g.arc(x * (w / 2 + 2 * S), y * (h / 2 + 2 * S), 11 * S, 0, 7); g.fill(); g.lineWidth = 3 * S; g.stroke(); }
  if (q.next) { text("NEXT", 0, -h * .33, { size: 40, w: 700, color: RED, at: "center", clean: true, o: clamp((t - a - .35) / .1), type: (t - a - .35) / .3 }); let size = 92; const fits = z => { face(z, 700); let n = 1, r = ""; for (const p of q.next.split(/\s+/)) { const c = r ? r + " " + p : p; if (r && g.measureText(c).width > w * .86) { n++; r = p; } else r = c; } return n * z * 1.12 * S < h * .56 && q.next.split(/\s+/).every(p => g.measureText(p).width < w * .86); }; while (size > 24 && !fits(size)) size -= 2; pieces(q.next, 0, h * .07, { size, max: w * .86, color: DARK }, i => ({ k: bounce(t - a - .6 - i * .13) })); }
  g.restore();
}
DRAW.opening = (t, d, q, box, sh) => {
  if (q.look === "bright" && q.sign === "ring") return inkOpening(t, d, q, box);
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
  if (q.look === "bright" && q.sign === "ring") return inkEnding(t, d, q, box);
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
/** words that come one by one. each(i) gives what one word (or one letter, "one") does now: { k: its size, o, dy, turn, color }. edge: thick black around it, back: a dark plate behind all, free: nobody has to read them any more */
function pieces(s, x, y, how, each) {
  const { size, max = 0, at = "center", line = 1.12, color = "#fff8ea", edge = false, back = false, one = false, shadow = false } = how; g.save(); face(size, 700); g.textBaseline = "middle"; g.textAlign = "center"; g.lineJoin = "round";
  const rows = [[]], h = size * S * line, all = []; for (const p of String(s).split(/\s+/)) { const r = rows.at(-1); if (max && r.length && g.measureText([...r, p].join(" ")).width > max) rows.push([p]); else r.push(p); } let L = 1e9, R = -1e9; const y0 = y - (rows.length - 1) * h / 2, wd = q => g.measureText(q).width;
  rows.forEach((r, j) => { const w = wd(r.join(" ")), x0 = at === "center" ? x - w / 2 : at === "right" ? x - w : x; L = Math.min(L, x0); R = Math.max(R, x0 + w); let done = ""; for (const q of r) { for (const c of one ? q : [q]) { all.push([c, x0 + (wd(done) + wd(done + c)) / 2, y0 + j * h, wd(c)]); done += c; } done += " "; } });
  const m = g.getTransform(), a = g.globalAlpha, now = all.map(([, , , cw], i) => each(i, cw)); if (a > .3 && !how.free && now.some(e => (e.k ?? 1) > .5 && (e.o ?? 1) > .3)) { boxed.push([String(s), L * m.a + m.e, (y0 - h * .36) * m.d + m.f, (R - L) * m.a, ((rows.length - 1) * h + h * .72) * m.d]); const z = size * S * Math.hypot(m.a, m.b) / H; if (z > (letters.get(String(s)) || 0)) letters.set(String(s), z); }
  if (back) { const p = 14 * S; g.fillStyle = "rgba(5,10,22,.9)"; g.beginPath(); g.roundRect(L - p, y0 - h / 2 - p * .4, R - L + 2 * p, rows.length * h + p * .8, 6 * S); g.fill(); }
  for (const pass of [shadow && 0, edge && 1, 2]) if (pass !== false) all.forEach(([c, px, py], i) => { const e = now[i], k = e.k ?? 1; if (k <= .01 || (e.o ?? 1) <= 0) return; g.save(); g.globalAlpha = a * clamp(e.o ?? 1) * (pass ? 1 : .9); g.translate(px + (pass ? 0 : 5 * S), py + (e.dy || 0) + (pass ? 0 : 9 * S)); g.rotate(e.turn || 0); g.scale(k, k);
    if (pass < 2) { g.strokeStyle = "#0a0a0a"; g.lineWidth = Math.max(9, size * .2) * S; g.strokeText(c, 0, size * .035 * S); } else { g.fillStyle = e.color || color; g.fillText(c, 0, 0); } g.restore(); });
  g.restore();
}
/** the subtitle: the word he says now jumps up and gets a colour */
function spoken(c, t, x, y, how, hot) {
  const W_ = (c.w || []).map(q => q[0]), i = W_.findLastIndex(a => t >= a - .04), on = i >= 0 && t < c.w[i][1] + .14 ? i : -1, u = t - c.a, z = c.w ? 1 - .16 * Math.exp(-u * 16) * Math.cos(u * 26) : 1; g.save(); g.translate(x, y); g.scale(z, z);
  pieces(c.text, 0, 0, how, (n, wd) => { if (n !== on) return {}; const v = t - W_[n] + .04, room = Math.min(.1, .15 * how.size * S / wd); return { k: 1 + room * (.55 + .75 * Math.exp(-v * 8) * Math.cos(v * 15)), dy: -.13 * how.size * S * Math.exp(-v * 9), color: hot }; }); g.restore();
}
/** a place and a year on a torn strip of paper, stamped on the picture */
function stampOn(s, x, y, size, t, a, b, mid) {
  const u = t - a, o = Math.min(clamp(u / .06), 1 - tw(t, (b ?? 1e9) - .2, .2)); if (o <= 0) return; face(size, 700); const w = g.measureText(s).width / 2 + 30 * S, h = size * .86 * S, P = new Path2D(), n = 7;
  for (let i = 0; i <= n; i++) P[i ? "lineTo" : "moveTo"](-w - (i % 2 ? 0 : 9 * S), -h + 2 * h * i / n); for (let i = n; i >= 0; i--) P.lineTo(w + (i % 2 ? 9 * S : 0), -h + 2 * h * i / n); P.closePath();
  g.save(); g.translate(mid ? x : x + w, y); g.rotate(-.03 + .05 * Math.exp(-u * 9) * Math.cos(u * 38)); const k = 1 + .8 * Math.exp(-u * 17); g.scale(k, k); g.globalAlpha *= o; g.lineJoin = "round"; g.save(); g.translate(6 * S, 10 * S); g.fillStyle = "rgba(40,20,10,.35)"; g.fill(P); g.restore(); g.fillStyle = "#fffaf0"; g.fill(P); g.strokeStyle = "#14100c"; g.lineWidth = 6 * S; g.stroke(P); text(s, 0, 3 * S, { size, w: 700, at: "center", color: "#2a1c10", clean: true }); g.restore();
}
function loud(s, size, color = "#fff8ea", at = "center", o = 1, max = 0) {       // thick letters with a black edge, at the origin
  if (o <= 0) return; g.save(); g.globalAlpha *= o; face(size, 700); g.textAlign = at; g.textBaseline = "middle"; g.lineJoin = "round"; g.strokeStyle = "#0a0a0a";
  const rows = [""]; for (const w of String(s).split(/\s+/)) { const n = (rows.at(-1) + " " + w).trim(); if (max && rows.at(-1) && g.measureText(n).width > max) rows.push(w); else rows[rows.length - 1] = n; }
  const h = size * S * 1.12, y = -(rows.length - 1) * h / 2; g.lineWidth = Math.max(9, size * .2) * S; rows.forEach((r, i) => g.strokeText(r, 0, y + i * h + size * .035 * S)); g.restore();
  g.save(); g.globalAlpha *= o; rows.forEach((r, i) => text(r, 0, y + i * h, { size, w: 700, color, at, clean: true })); g.restore();
}
const into = (c, f) => { const was = g, b = boxed; g = c; boxed = []; try { return f(); } finally { g = was; boxed = b; } };      // draws on another canvas
const KIT = { now: () => ({ g, W, H, S, tall }), into, renderer, noise, text, pieces, wide, vis, tw, tone, loud, plain: (s, x, y, size, color, max) => text(s, x, y, { size, w: 700, color, at: "center", max, clean: true }) };
const isToon = sh => ["stage", "map", "card"].includes(sh.show.type) || sh.show.sign === "goose";
READY.stage = async () => TOON.load(KIT); READY.map = async () => TOON.loadMap(KIT); READY.opening = READY.ending = async q => { if (q.sign === "goose") await TOON.load(KIT); };
READY.card = READY.stage; DRAW.card = TOON.card; DRAW.stage = TOON.stage; DRAW.map = TOON.map;

/** very big words for the first seconds: they fill the width, stand there at once when they come first, and jump up otherwise */
function shoutAt(h) {                                                          // its letters, its lines, the middle of the first line and where it ends
  const s = String(h.text).toUpperCase(), all = s.split(/\s+/), room = W * (h.room || (tall ? .93 : .6)); let best = null;
  for (let n = 1; n <= Math.min(h.rows || (tall ? 3 : 2), all.length); n++) for (const c of splits(all, n)) { const rows = c.map(r => r.join(" ")), z = Math.min(h.room ? 230 : tall ? 200 : 150, ...rows.map(r => 100 * room / (wide(r, 100, 700) + 20 * S)), (tall ? .215 : .3) * H / S / n / .98); if (!best || z > best.z + .5) best = { z, rows }; }
  const { z, rows } = best, y = h.y !== undefined ? H * h.y - (rows.length - 1) * .49 * z * S : H * (tall ? .068 : .08) + z * .5 * S; return { z, rows, y, end: y + ((rows.length - 1) * .98 + .5) * z * S };
}
function shout(h, t) {
  const a = h.at <= .3 ? -9 : h.at, b = (h.until ?? 1e9) - .42; if (t < a || t > b + .5) return;      // the letters come one after another, never stand quite still, and fall out of the picture one after another
  const { z, rows, y } = shoutAt(h); let from = 0; g.save(); g.translate(W * (h.x ?? .5), y); g.rotate(-.022);
  rows.forEach((r, i) => { const n0 = from; from += r.replace(/\s/g, "").length; pieces(r, 0, i * z * .98 * S, { size: z, one: true, edge: true, shadow: true, free: t > b, color: h.tone ? tone(h.tone) : i === rows.length - 1 ? "#ffd21f" : "#ffffff" }, n => { const m = n0 + n, u = t - a - m * .032, v = clamp((t - b - (m * 7 % 5) * .022) / .33); return u <= 0 ? { k: 0 } : { k: 1 - Math.exp(-u * 12) * Math.cos(u * 20), dy: z * S * (4.2 * v * v - .9 * v - .55 * Math.exp(-u * 11) - .014 * Math.sin(t * 3.4 - m * .6)), turn: (.5 * Math.exp(-u * 9) + 1.3 * v) * (m % 2 ? 1 : -1) + .012 * Math.sin(t * 2.6 + m), o: 1 - v ** 4 }; }); }); g.restore();
}
/** a rubber stamp that comes down on the picture: one hard word about what one sees */
function rubber(h, t) {
  const u = t - h.at, b = h.until ?? 1e9; if (u < 0 || t >= b) return; const s = String(h.text).toUpperCase(), c = h.tone ? tone(h.tone) : "#cf2a1e", full = tall ? 122 : 104, size = Math.min(full, full * (W * (tall ? .84 : .5) - 130 * S) / wide(s, full, 700)), w = wide(s, size, 700) / 2 + 34 * S, l = size * .64 * S, k = 1 + 1.5 * Math.exp(-u * 22), r = noise(11);
  const edge = m => { const P = new Path2D(); P.roundRect(-w - m * S, -l - m * S, 2 * (w + m * S), 2 * (l + m * S), Math.max(5, 9 + m * .5) * S); return P; };
  g.save(); g.translate(W * (h.x ?? .5), H * (h.y ?? (tall ? .3 : .22))); g.rotate((h.turn ?? -6) * Math.PI / 180 + .035 * Math.exp(-u * 11) * Math.sin(u * 60)); g.scale(k, k); g.globalAlpha *= Math.min(clamp(u / .05), clamp((b - t) / .12));
  g.save(); g.translate(5 * S, 10 * S); g.fillStyle = "rgba(40,20,10,.35)"; g.fill(edge(27)); g.restore(); g.fillStyle = "#fffaf0"; g.fill(edge(27)); g.strokeStyle = c; g.lineWidth = 9 * S; g.stroke(edge(9)); g.lineWidth = 3 * S; g.stroke(edge(-3)); text(s, 0, size * .035 * S, { size, w: 700, color: c, at: "center", clean: true });
  g.fillStyle = "#fffaf0"; for (let i = 0; i < 60; i++) { const x = (r() * 2 - 1) * (w + 12 * S), y = (r() * 2 - 1) * (l + 12 * S), q = (1 + 5 * r() ** 4) * S; g.beginPath(); g.ellipse(x, y, q * (1 + 2 * r()), q, r() * 3, 0, 7); g.fill(); } g.restore();      // worn: the paper looks through the ink
}
const splits = (l, n) => n === 1 ? [[l]] : Array.from({ length: l.length - n + 1 }, (_, i) => splits(l.slice(i + 1), n - 1).map(r => [l.slice(0, i + 1), ...r])).flat();

// --- one frame ---
const boxes = new Map();
const subsAt = toon => H * (tall ? toon ? .795 : .765 : toon ? .945 : .892);           // the middle of the subtitle: on a phone over its buttons, in a wide film at the lower edge, over the note
function judge(sh) {                                                           // words that leave the picture or lie on each other
  if (sh.show?.type === "stage") boxed = boxed.filter(([, x, y, w, h]) => x + w > 0 && x < W && y + h > 0 && y < H);      // a sign that the camera has left is not a fault
  boxed.forEach(([s, x, y, w, h], i) => {
    if (x < 4 || y < 4 || x + w > W - 4 || y + h > H - 4) warn.add(`the words "${s}" leave the picture`);
    for (const [q, a, b, c, d] of boxed.slice(i + 1)) if (q !== s && x < a + c && a < x + w && y < b + d && b < y + h) warn.add(`"${s}" lies on "${q}"`);
  });
}
/** a title that lies on a bright or busy part of a wide picture gets the dark plate by itself. Decided once for its whole time, from the picture without words */
function plates(sh, box, d) {
  const [w0, l0, b0] = [new Set(warn), late, boxed], small = new OffscreenCanvas(120, 12), c = small.getContext("2d", { willReadFrequently: true }), light = p => p.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0); late = null;
  const got = sh.heads.map(h => {
    const from = Math.max(h.at, 0) + .2, to = Math.max(from, Math.min(h.until ?? d, d) - .2), own = light(rgb(tone(h.tone))), wd = Math.min(W * .8, wide(h.text, 46)); let worst = 0;
    for (const k of [0, .5, 1]) { const t = Math.min(mix(from, to, k), d - .05), P = sh.show.type === "scene" && sh.show.photo; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = "none"; DRAW[sh.show.type](t, d, { ...sh.show, labels: [], dims: [] }, box, sh); if (P) cover(t, d, P, box.photo);
      c.drawImage(cv, 60 * S, 66 * S, wd, 48 * S, 0, 0, 120, 12); const D = c.getImageData(0, 0, 120, 12).data; let bad = 0; for (let i = 0; i < D.length; i += 4) { const b = light([D[i], D[i + 1], D[i + 2]]); if ((Math.max(own, b) + .05) / (Math.min(own, b) + .05) < 2.6) bad++; } worst = Math.max(worst, bad / 1440); }
    return worst > .12;
  });
  warn = w0; late = l0; boxed = b0; return got;
}
/** a title in big letters: the first two seconds say what the film is about, large enough for a small phone in the sun. "loud" are the words of it that get the colour of the mistake */
let pale = false;                                                             // the picture is light: big words are dark on it, and thin lines get a dark edge
function bigHead(h) {
  const words = h.text.toUpperCase().split(/\s+/), max = W * (tall ? .9 : .52), rows = z => { face(z, 700); const o = [[]]; for (const w of words) { if (o.at(-1).length && g.measureText([...o.at(-1), w].join(" ")).width > max) o.push([]); o.at(-1).push(w); } return o; };
  let z = tall ? 168 : 150, R = rows(z); while (z > 60 && (R.length > (tall ? 3 : 4) || (face(z, 700), R.some(r => g.measureText(r.join(" ")).width > max)))) R = rows(z -= 4); return { z, R, top: H * (tall ? .055 : .07), line: z * .98 * S };
}
function bigWords(h, t) {
  const { z, R, top, line } = bigHead(h), o = vis(t, h.at, h.until); if (o <= 0) return; const plain = w => w.toLowerCase().replace(/[^a-z0-9]/g, ""), hot = new Set(String(h.loud || "").split(/\s+/).map(plain)), k = 1 + .1 * (1 - tw(t, h.at, .3)); g.save(); g.translate(tall ? W / 2 : 60 * S, top + line / 2); g.scale(k, k); g.globalAlpha = o;
  R.forEach((r, i) => { face(z, 700); g.textAlign = "left"; g.textBaseline = "middle"; const s = r.join(" "), wd = g.measureText(s).width; let x = tall ? -wd / 2 : 0; const y = i * line, m = g.getTransform(); if (o > .3) { boxed.push([s, x * m.a + m.e, (y - z * S * .36) * m.d + m.f, wd * m.a, z * S * .72 * m.d]); letters.set(s, z * S / H); }
    for (const pass of [0, 1]) { let X = x, n = R.slice(0, i).reduce((a, q) => a + q.length, 0); for (const w of r) { const up = h.at > .3 ? tw(t, h.at + .07 * n++, .3) : 1; g.save(); g.globalAlpha *= up; g.translate(0, 46 * S * (1 - up)); const c = hot.has(plain(w)) ? (pale ? "#e2391b" : "#ff6440") : pale ? "#10233c" : "#fffaf0"; g.fillStyle = c; g.lineJoin = "round"; if (!pass) { g.shadowColor = pale ? "rgba(255,255,255,.95)" : "rgba(2,8,22,.9)"; g.shadowBlur = z * .22 * S; g.strokeStyle = pale ? "rgba(255,253,246,.9)" : "rgba(3,10,26,.75)"; g.lineWidth = z * (pale ? .1 : .07) * S; g.strokeText(w, X, y); g.shadowBlur = 0; g.shadowColor = "transparent"; } else g.fillText(w, X, y); X += g.measureText(w + " ").width; g.restore(); } } });
  g.restore();
}
/** where the name under a real picture stands upright: under the title */
function noteAt(sh) { let y = H * .16; for (const h of sh.heads || []) { face(54); const n = Math.max(1, Math.ceil(g.measureText(h.text).width * 1.05 / (W * .88))); y = Math.max(y, H * .1 + n * 32 * S + 48 * S); } return y; }
async function frame(sh, t) {
  boxed = []; pale = !!LIGHT.air(sh.show)?.pale;
  const look = sh.colors || HOME; BACK = look.back; for (const k of ["right", "wrong", "gold"]) { TONE[k] = look[k]; if (k !== "gold") GLOW[k] = parseInt(look[k].slice(1), 16); } if (!sh.colors) GLOW.wrong = 0xff7a5c;
  if (!boxes.has(sh)) { const b = {}; boxes.set(sh, b); await READY[sh.show.type]?.(sh.show, b); }
  const box = boxes.get(sh), d = sh.dur, title = tall && !isToon(sh) ? (sh.heads || []).filter(h => !h.stamp).map(h => h.big ? [h.at, h.until ?? 1e9, 0, bigHead(h).top + bigHead(h).R.length * bigHead(h).line + 14 * S, 1] : [h.at, h.until ?? 1e9, H * .1 - 38 * S, H * .1 + 38 * S, 1]) : []; kept = !isToon(sh) && sh.subs?.length ? [...title, [-1e9, 1e9, subsAt() - (tall ? 41 : 34) * S, subsAt() + (tall ? 41 : 34) * S, -1]] : title;
  if (!tall && !box.plates && !isToon(sh) && sh.heads?.length && ["scene", "photo"].includes(sh.show.type)) { if (sh.show.type === "scene" && !box.w) DRAW.scene(0, d, sh.show, box, sh); box.plates = plates(sh, box, d); boxed = []; }
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = "none"; const off = sh.mend !== undefined ? spring(t - .12) - spring(t - sh.mend) : spring(t - sh.slip), broken = t >= sh.slip || sh.mend !== undefined && t > .12 && t < sh.mend + 1.5; late = broken ? [] : null; const P = sh.show.type === "scene" && sh.show.photo, [from, to] = wiped(t, P), real = to - from > W / 2; if (from > 0 || to < W || !P) DRAW[sh.show.type](t, d, sh.show, box, sh); if (P) cover(t, d, P, box.photo); const words = late || []; late = null;
  if (broken) {                                                               // the moment of the mistake: the picture itself breaks. "mend": it is broken once more, and at that word it clicks back
    const c = box.copy ||= new OffscreenCanvas(W, H), well = t >= sh.mend, u = t - (well ? sh.mend : sh.slip ?? .12), x = Math.round(W / 2), dy = 17 * S * off, tint = well ? TONE.right : TONE.wrong; c.getContext("2d").drawImage(cv, 0, 0);
    g.drawImage(c, x, 0, W - x, H, x, dy, W - x, H); flash(x, H / 2, tint, 1.2 * Math.exp(-u * 4), H * .9); line(x, 0, x, H, tint, 3, well ? Math.exp(-u * 3) * clamp((1.5 - u) * 4) : .35 + .65 * Math.exp(-u * 3)); for (const f of words) f();
  }
  const k = sh.show.calm ? 0 : Math.max(sh.first ? 0 : 1 - tw(t, 0, .27), sh.last ? 0 : clamp((t - d + .2) / .2) ** 2);      // the cut hides inside a short push
  if (k > .01) { const c = box.copy ||= new OffscreenCanvas(W, H); c.getContext("2d").drawImage(cv, 0, 0); const z = 1 + (t > d / 2 ? .16 : .1) * k; g.filter = `blur(${14 * k * S}px) brightness(${1 + .25 * k})`; g.drawImage(c, W / 2 - W * z / 2, H / 2 - H * z / 2, W * z, H * z); g.filter = "none"; }
  const toon = isToon(sh), say = (s, x, y, size, color, at, o, max) => { g.save(); g.translate(x, y); loud(s, size, color, at, o, max); g.restore(); };
  const over = h => toon && (sh.heads || []).find(b => b.big && b !== h && b.at <= h.at && (b.until ?? 1e9) > h.at);      // a small line that comes while big words stand there belongs under them
  for (const h of sh.heads || []) if (h.stamp) rubber(h, t); else if (h.big && toon) shout(h, t); else if (h.big) bigWords(h, t); else if (over(h)) pieces(h.text, W / 2, shoutAt(over(h)).end + 52 * S, { size: Math.min(tall ? 70 : 64, 96 * W * .88 / wide(h.text, 100, 700)), max: W * .88, one: true, edge: true, color: h.tone ? tone(h.tone) : "#fff8ea" }, i => { const u = t - h.at - i * .016, o = vis(t, h.at - .3, h.until); return { k: u <= 0 ? 0 : 1 + .5 * Math.exp(-u * 16), o }; }); else if (toon && sh.show.look === "paper" && !h.tone) stampOn(h.text, tall ? W / 2 : 52 * S, tall ? H * .13 : 92 * S, tall ? 74 : 54, t, h.at, h.until, tall); else if (toon) say(h.text, tall ? W / 2 : 60 * S, tall ? H * .13 : 96 * S, tall ? 84 : 60, h.tone ? tone(h.tone) : "#fff8ea", tall ? "center" : "left", vis(t, h.at, h.until), W * (tall ? .88 : .8)); else text(h.text, tall ? W / 2 : 60 * S, tall ? H * .1 : 90 * S, { size: tall ? 54 : 46, color: tone(h.tone), o: vis(t, h.at, h.until), type: (t - h.at) / .4, at: tall ? "center" : "left", back: tall || !!box.plates?.[sh.heads.indexOf(h)], max: W * (tall ? .88 : .8) });
  if (sh.chapter) { const o = vis(t, .15, 3); text(sh.chapter, W - 60 * S, 90 * S, { size: 30, w: 500, color: TONE.gold, at: "right", back: true, o: tall ? 0 : o }); if (!tall && o > 0) { const L = 150 * S * tw(t, .3, .6), x = W - 60 * S, y = 122 * S; line(x - L, y + 5 * S, x, y + 5 * S, TONE.wrong, 3, o); line(x - 156 * S - L, y, x - 156 * S, y, TONE.right, 3, o); } }
  const note = real ? P.credit : sh.note; if (note && !tall) text(note, 60 * S, H - 48 * S, { size: 28, w: 500, color: "#c6d4e6", back: true, o: tw(t, sh.first ? .3 : 0, .3) });
  if (note && tall && (real || sh.show.type === "photo")) text(note, W / 2, noteAt(sh), { size: 43, w: 500, color: "#c6d4e6", back: true, at: "center", max: W * .9 });   // a real picture always names its maker. What a drawing notes has no room here: it stands in the text under the video (film.noted)
  for (const c of sh.subs || []) if (t >= c.a && t < c.b) spoken(c, t, W / 2, subsAt(toon), toon ? { size: tall ? 76 : 58, max: W * .84, edge: true } : { size: tall ? 60 : 46, max: W * .86, color: INK, back: true, line: 1.18 }, "#ffd84d");
  if (t > .35 && t < d - .35) judge(sh);
  const v = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .5, W / 2, H / 2, Math.max(W, H) * .72); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, toon ? "rgba(20,10,0,.16)" : `rgba(0,3,12,${LIGHT.air(sh.show)?.vig ?? .45})`); g.fillStyle = v; g.fillRect(0, 0, W, H);
  if (sh.thumb && toon) return TOON.thumb(sh);
  if (sh.thumb) {                                                       // the thumbnail: the same picture, few big words
    const G = g.createLinearGradient(0, 0, W * .75, 0); G.addColorStop(0, "rgba(4,9,20,.88)"); G.addColorStop(1, "rgba(4,9,20,0)"); g.fillStyle = G; g.fillRect(0, 0, W, H);
    let z = 230; while (z > 90 && sh.thumb.split(" ").some(w => wide(w, z, 700) > W * .52)) z -= 10; text(sh.thumb, 80 * S, H * .5, { size: z, w: 700, color: tone(sh.thumbTone, "ink"), max: W * .56, line: 1.02 }); return;
  }
  const dark = sh.last && !sh.stay ? io((t - d + .6) / .55) : 0; if (dark > 0) { g.fillStyle = `rgba(5,10,20,${dark})`; g.fillRect(0, 0, W, H); }  // only the end. The very first picture is what YouTube shows when a video opens: it is complete at once
}
function free(sh) { const b = boxes.get(sh); if (b?.w) b.w.sc.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); boxes.delete(sh); }

// --- what the program measures before anybody looks at the test pictures. Only what is surely wrong: a measured fault always goes back ---
const shownIn = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
function pointsOf(x, cam) {                                                      // some points of a thing: where they are in the picture of this camera (from -1 to 1), and in the world
  if (x.grp.body?.points) return x.grp.body.points().map(v => { const p = v.clone().project(cam); return [p.x, p.y, p.z < 1, v, x.grp]; });
  const P = []; x.grp.traverse(o => { if (!o.isMesh || !shownIn(o) || o.material.opacity < .3) return; const a = o.geometry.attributes.position, step = Math.max(1, Math.floor(a.count / 160)); for (let i = 0; i < a.count; i += step) { const v = new T.Vector3().fromBufferAttribute(a, i).applyMatrix4(o.matrixWorld), p = v.clone().project(cam); P.push([p.x, p.y, p.z < 1, v, o]); } }); return P;
}
const inPicture = p => p[2] && Math.abs(p[0]) < 1 && Math.abs(p[1]) < 1, solid = o => o.isMesh && shownIn(o) && o.material.opacity > .5;
/** in an upright picture a thing that waits for its word must not be seen before. The wide picture shows less above and below, so there it is outside */
function waiting(sh, w, d) {
  const q = sh.show, wq = sh.wide?.type === "scene" ? sh.wide : null; if (!(q.moves || []).some(m => m.at > .5 && (m.pos || m.by))) return; const same = wq && JSON.stringify(wq) === JSON.stringify(q), w2 = !wq || same ? w : build(structuredClone(wq)), ray = new T.Raycaster();
  const see = (v, qq, t) => { const [c] = pose(v, qq, t, d), cam = v.cam.clone(); if (wq) { cam.aspect = 16 / 9; cam.fov = 2 * Math.atan(12 / c.lens) * 180 / Math.PI; cam.updateProjectionMatrix(); } cam.updateMatrixWorld(); return cam; };
  for (const x of w.all) {
    const go = x.moves.filter(m => (m.pos || m.by) && m.at > .3).sort((a, b) => a.at - b.at)[0]; if (!go || go.at <= .5 || go.at > d - .3 || x.moves.some(m => m.swing || m.circle) || x.p.in && w.by[x.p.in].moves.some(m => m.at < go.at + go.for)) continue;
    const t0 = go.at - .08, t1 = Math.min(d - .05, go.at + go.for), part = P => P.length ? P.filter(inPicture).length / P.length : 0;
    if (wq) { const y = w2.by[x.p.id]; if (!y || part(pointsOf(y, see(w2, wq, t0))) > 0 || part(pointsOf(y, see(w2, wq, t1))) < .5) continue; }
    else { pose(w, q, t1, d); if (part(pointsOf(x, w.cam)) < .98) continue; }
    pose(w, q, t0, d); const P = pointsOf(x, w.cam), seen = P.filter(inPicture), k = part(P); if (k < .03 || !wq && k > .6) continue;
    const long = n => { const v = P.filter(p => p[2]).map(p => clamp(p[n], -1, 1)); return Math.max(...v) - Math.min(...v); }; if (long(1) < .015 || long(0) < .02) continue;      // only a hair of it
    const eye = w.cam.position, others = w.sc.children.flatMap(c => { const L = []; if (!w.all.some(y => y.grp === c && y.grp.body?.wild)) c.traverse(o => solid(o) && L.push(o)); return L; }); let free = 0, asked = 0;      // not hidden behind another thing
    for (let i = 0; i < seen.length; i += Math.max(1, Math.floor(seen.length / 14))) { const v = seen[i][3], far = v.distanceTo(eye); ray.set(eye, v.clone().sub(eye).normalize()); ray.far = far * .995; asked++; const hit = ray.intersectObjects(others, false)[0]; let o = hit?.object; for (; o && o !== x.grp; o = o.parent); if (!hit || o) free++; }
    if (free < asked * .25) continue;
    warn.add(`"${x.p.id}" waits for its word ${wq ? "outside the wide picture, but the upright picture shows more above and below and one sees it there from the beginning" : "at the edge of the picture, and one sees a piece of it there from the beginning"}. Give it "fade": 0 and let it appear with its move, or let it wait farther away${wq ? ', in "tall"' : ""}`);
  }
  if (w2 !== w) w2.sc.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); });
}
/** nobody stands on open water or in the air */
function feet(sh, w, d) {
  const q = sh.show, seaOf = o => { for (; o; o = o.parent) { const x = w.all.find(x => x.grp === o); if (x) return x.p.mat === "water" && x.p.shape === "box" && Math.min(x.p.size[0], x.p.size[2]) >= 14 ? x : null; } }, down = new T.Raycaster();
  for (const x of w.all) {
    if (x.p.shape !== "person" || !["stand", "kneel"].includes(x.p.pose || "stand") || x.moves.some(m => m.swing || m.circle)) continue; let wet = 0, air = 0, n = 0;
    for (const t of [.25, .5, .75, .95].map(k => k * d)) {
      if (x.moves.some(m => (m.pos || m.by) && t > m.at - .05 && t < m.at + m.for + .05)) continue; pose(w, q, t, d); if (x.s.fade < .5 || !pointsOf(x, w.cam).some(inPicture)) continue; n++;
      const h = (x.p.h || 1.75) * x.s.scale, foot = new T.Vector3().applyMatrix4(x.grp.matrixWorld), list = []; w.sc.traverse(o => { if (!solid(o)) return; for (let p = o; p; p = p.parent) if (w.all.some(y => y.grp === p && (MAN[y.p.shape] || y.grp.body?.wild))) return; list.push(o); });
      down.set(foot.clone().add(new T.Vector3(0, .3 * h, 0)), new T.Vector3(0, -1, 0)); down.far = 1e4; const [a, b] = down.intersectObjects(list.filter(o => o.material.type !== "ShadowMaterial" && o.material.type !== "MeshBasicMaterial" || seaOf(o)), false), ground = q.floor ?? -1e9;
      if (a && seaOf(a.object) && Math.abs(foot.y - a.point.y) < .06 * h && !(b && a.point.y - b.point.y < .35 * h && !seaOf(b.object)) && a.point.y - ground > .35 * h) wet++;
      if (!a && q.floor !== undefined && foot.y - q.floor > .3 * h) air++;
    }
    if (n && wet === n) warn.add(`"${x.p.id}" stands on open water. Put a boat, a pier or the shore under the feet`);
    if (n && air === n) warn.add(`"${x.p.id}" stands on nothing, high over the floor. Put the feet on the floor or on a thing`);
  }
}
async function more(sh) {
  const box = boxes.get(sh), d = sh.dur, q = sh.show;
  if (isToon(sh)) { const was = new Set(warn); for (let t = d - .08; t > .4 && [...letters.values()].some(z => z < LEAST); t -= .35) await frame(sh, t); warn = was; }      // a word that is small while it pops up, or far away at first, may be large at another moment
  if (q.type === "stage") for (const x of TOON.wrong(q, d, sh, box)) warn.add(x);
  if (q.type === "scene" && box.w) { feet(sh, box.w, d); if (tall) waiting(sh, box.w, d); }
  for (const [s, z] of letters) if (z < LEAST) warn.add(`the words "${s}" are too small to read, ${(z * 100).toFixed(1)} percent of the height. Make the thing larger, go closer, or write them as a label`);
}

async function main() {
  const me = new URLSearchParams(location.search).get("me");
  await document.fonts.load(`600 40px ${FONT}`); await document.fonts.load(`700 40px ${FONT}`);
  for (;;) {
    const r = await fetch("next?me=" + me); if (r.status === 204) break;
    job = await r.json(); W = job.w; H = job.h; tall = H > W; S = tall ? W / 1080 : H / 1080;
    if (!cv || cv.width !== W || cv.height !== H) { cv = document.createElement("canvas"); cv.width = W; cv.height = H; document.body.replaceChildren(cv); g = cv.getContext("2d", { alpha: false }); gl?.setSize(W, H, false); }
    warn = new Set(); letters = new Map();
    try {
      for (const f of job.frames) { await frame(job.shot, f / job.fps); const b = await new Promise(ok => cv.toBlob(ok, "image/jpeg", .95)); const p = await fetch(`frame?job=${job.id}&f=${f}`, { method: "POST", body: b }); if (!p.ok) throw new Error("the frame was refused"); }
      if (job.check) await more(job.shot);
      await fetch("done?job=" + job.id, { method: "POST", body: JSON.stringify([...warn]) });
    } catch (e) { await fetch("bad?job=" + job.id, { method: "POST", body: String(e?.stack || e).slice(0, 1500) }); }
    free(job.shot);
  }
  document.title = "done";
}
main().catch(e => fetch("bad", { method: "POST", body: String(e?.stack || e) }));
