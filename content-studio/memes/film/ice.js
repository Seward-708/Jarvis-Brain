// Ice for the 3D kit: a steel pipe under a crust of frost, with icicles, peck marks, chips that jump off, a snow cone, and one piece for a beak.
// The pipe lies along x through the origin. Angles around it: 0 is the top, above 0 is the side of the viewer (+z). 1 = 63 cm.
// Every picture depends only on the values given to set(). Nothing is remembered from the picture before, nothing comes from the internet.
import * as T from "./three.js";

const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, soft = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const TAU = 2 * Math.PI, MARKS = 14, FLAKES = 7, G = 9.5;                         // G: how fast things fall. The true value would be 15.6; a little slower, and one sees the chips
function noise(n) { let s = n * 2654435761 >>> 0; return () => (s = Math.imul(s ^ s >>> 15, 1 | s) + 0x6D2B79F5 >>> 0, ((s ^ s >>> 14) >>> 0) / 4294967296); }
const ball = q => { const a = q() * TAU, z = q() * 2 - 1, k = Math.sqrt(1 - z * z); return V(k * Math.cos(a), z, k * Math.sin(a)); };      // any direction
const texture = (d, w, l, f, t, mip) => Object.assign(new T.DataTexture(d, w, l, f, t), { wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping, magFilter: T.LinearFilter, minFilter: mip ? T.LinearMipmapLinearFilter : T.LinearFilter, generateMipmaps: !!mip, anisotropy: mip ? 4 : 1, needsUpdate: true });

// --- what the ice is made of: a small cube that repeats. rgb: how its grains lean, a: clouds, bubbles and cracks inside
let cube = null;
function grains() {
  if (cube) return cube; const n = 96, c = 12, r = noise(11), C = c ** 3, px = new Float32Array(C * 3), lean = new Float32Array(C * 3), out = new Uint8Array(n ** 3 * 4), f = new Float32Array(n ** 3);
  for (let i = 0; i < C; i++) { const a = r() * TAU, z = r() * 2 - 1, k = Math.sqrt(1 - z * z); px.set([r(), r(), r()], i * 3); lean.set([k * Math.cos(a), k * Math.sin(a), z], i * 3); }
  const wave = (m, amp) => { const g = Float32Array.from({ length: m ** 3 }, () => r()), q = Array.from({ length: n }, (_, i) => { const x = i * m / n, k = Math.floor(x), t = x - k; return [k, (k + 1) % m, t * t * (3 - 2 * t)]; }); let o = 0; for (const [z0, z1, tz] of q) for (const [y0, y1, ty] of q) { const a = (z0 * m + y0) * m, b = (z0 * m + y1) * m, d = (z1 * m + y0) * m, e = (z1 * m + y1) * m; for (const [x0, x1, tx] of q) f[o++] += amp * mix(mix(mix(g[a + x0], g[a + x1], tx), mix(g[b + x0], g[b + x1], tx), ty), mix(mix(g[d + x0], g[d + x1], tx), mix(g[e + x0], g[e + x1], tx), ty), tz); } };
  wave(6, .5); wave(12, .3); wave(24, .2); wave(48, .1); const s = n / c, at = (x, y, z) => f[((z + n) % n * n + (y + n) % n) * n + (x + n) % n];
  for (let z = 0, o = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, o++) {
    const X = x / s, Y = y / s, Z = z / s, i = X | 0, j = Y | 0, k = Z | 0; let a = 9, b = 9, id = 0, id2 = 0;
    for (let w = -1; w < 2; w++) for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) { const e = (((k + w + c) % c * c + (j + v + c) % c) * c + (i + u + c) % c) * 3, d = (i + u + px[e] - X) ** 2 + (j + v + px[e + 1] - Y) ** 2 + (k + w + px[e + 2] - Z) ** 2; if (d < a) { b = a; id2 = id; a = d; id = e; } else if (d < b) { b = d; id2 = e; } }
    const wall = (1 - soft(0, .14, Math.sqrt(b) - Math.sqrt(a))) * soft(1.05, 1.35, px[id] + px[id2]), g = [at(x + 1, y, z) - at(x - 1, y, z), at(x, y + 1, z) - at(x, y - 1, z), at(x, y, z + 1) - at(x, y, z - 1)];
    for (let q = 0; q < 3; q++) out[o * 4 + q] = 255 * clamp(.5 + .3 * lean[id + q] - 1.6 * g[q]); out[o * 4 + 3] = 255 * clamp(.72 * f[o] + .3 * wall);
  }
  cube = new T.Data3DTexture(out, n, n, n); return Object.assign(cube, { format: T.RGBAFormat, wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping, wrapR: T.RepeatWrapping, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, generateMipmaps: true, needsUpdate: true });
}

// --- the crust, unrolled: x along the pipe, y around it. high: height and how late it grows. skin: slopes, how far a place lies in a hollow, how white it is
function crust(seed, r, LX, drops) {
  const W = 1536, H = 768, R = r + .03, rnd = noise(seed), h = new Float32Array(W * H), white = new Float32Array(W * H), late = new Float32Array(W * H), ang = j => ((j + .5) / H - .5) * TAU, dx = LX / W, dy = TAU * R / H;
  const waves = (cx, cy, to) => {                                              // smooth noise with cells of cx by cy, without a seam
    const m = Math.max(2, Math.round(LX / cx)), n = Math.max(2, Math.round(TAU * R / cy)), G = new Float32Array(m * n * 2), ax = new Float32Array(W), ix = new Int32Array(W); for (let i = 0; i < m * n; i++) { const a = rnd() * TAU; G[i * 2] = Math.cos(a); G[i * 2 + 1] = Math.sin(a); } for (let i = 0; i < W; i++) { const x = (i + .5) * m / W; ix[i] = x | 0; ax[i] = x - ix[i]; }
    for (let j = 0, o = 0; j < H; j++) { const y = (j + .5) * n / H, k = y | 0, v = y - k, A = k * m, B = (k + 1) % n * m, sv = v * v * v * (v * (v * 6 - 15) + 10); for (let i = 0; i < W; i++, o++) { const p = ix[i], q = (p + 1) % m, u = ax[i], su = u * u * u * (u * (u * 6 - 15) + 10), a = (A + p) * 2, b = (A + q) * 2, c = (B + p) * 2, d = (B + q) * 2, e = G[a] * u + G[a + 1] * v, f = G[b] * (u - 1) + G[b + 1] * v, g = G[c] * u + G[c + 1] * (v - 1), l = G[d] * (u - 1) + G[d + 1] * (v - 1), s = e + (f - e) * su; to(o, 1.5 * (s + (g + (l - g) * su - s) * sv), j); } }
  };
  const lumps = (cell, to) => {                                                // cells around scattered points: to(place, way to the nearest point, lean of its cell)
    const m = Math.max(3, Math.round(LX / cell)), n = Math.max(3, Math.round(TAU * R / cell)), P = Float32Array.from({ length: m * n * 4 }, () => rnd()), kx = m / W, ky = n / H;
    for (let j = 0, o = 0; j < H; j++) { const y = (j + .5) * ky, l = y | 0; for (let i = 0; i < W; i++, o++) { const x = (i + .5) * kx, k = x | 0; let a = 9, id = 0, ex = 0, ey = 0; for (let v = -1; v < 2; v++) for (let u = -1; u < 2; u++) { const e = ((l + v + n) % n * m + (k + u + m) % m) * 4, X = k + u + P[e] - x, Y = l + v + P[e + 1] - y, d = X * X + Y * Y; if (d < a) { a = d; id = e; ex = X; ey = Y; } } to(o, Math.sqrt(a), (P[id + 2] - .5) * ex + (P[id + 3] - .5) * ey); } }
  };
  const big = new Float32Array(W * H).fill(1), edge = new Float32Array(W * H), side = Float32Array.from({ length: H }, (_, j) => soft(.7, 1.5, Math.abs(ang(j))));      // side: 0 on top, 1 on the flanks, where water ran down and froze again
  waves(.5, .5, (o, v) => { big[o] += .5 * v; white[o] = .3 * v; }); waves(.2, .2, (o, v) => { big[o] += .5 * v; late[o] = .5 + .4 * v; }); waves(.3, 9, (o, v) => edge[o] = .4 * v); waves(.07, 9, (o, v) => edge[o] += .25 * v); waves(.09, .09, (o, v) => { big[o] += .3 * v; white[o] += .6 * v; });
  lumps(.075, (o, a) => h[o] += .013 * (1 - a * a * 1.3)); lumps(.034, (o, a, l) => h[o] += .0052 * (1 - a * a * 1.3) + .007 * l); lumps(.015, (o, a, l) => h[o] += .0022 * (1 - a * a) + .0055 * l);
  for (let j = 0, o = 0; j < H; j++) for (let i = 0; i < W; i++, o++) h[o] *= 1 - .72 * side[j];
  { const run = new Float32Array(W * H), bow = new Float32Array(W * H); waves(.06, .34, (o, v) => run[o] = .012 * (1 - 2 * Math.abs(v))); waves(.024, .22, (o, v) => run[o] += .0045 * (1 - 2 * Math.abs(v))); waves(.16, .22, (o, v) => bow[o] = .03 / dx * v);
    waves(.06, .06, (o, v, j) => { const l = Math.floor(o / W) * W, i = (o - l + Math.round(bow[o]) + W) % W; h[o] += side[j] * (run[l + i] * (.75 + .9 * v) + .006 * v); }); }
  waves(.011, .011, (o, v, j) => h[o] += (1 - .8 * side[j]) * .0015 * v); waves(.0055, .0055, (o, v, j) => h[o] += (1 - .8 * side[j]) * .0008 * v);
  for (let j = 0, o = 0; j < H; j++) { const a = Math.abs(ang(j)), t = .031 * (.55 + .45 * Math.cos(a * .95)); for (let i = 0; i < W; i++, o++) { const e = 1.86 + edge[o] - a, k = Math.sqrt(clamp(e / .22)) * soft(-.02, .08, e); h[o] = Math.max(0, (t * big[o] + h[o] * .95) * k); } }
  for (const d of drops) { const w = d.thick * 1.5 + .004, f = Math.sign(d.a), end = Math.abs(d.a) + .035, i0 = Math.round((d.x + LX / 2) / dx), n = Math.ceil(w * 2.2 / dx); for (let j = 0; j < H; j++) { const a = ang(j) * f; if (a < 1.3 || a > end) continue; const low = Math.sqrt(clamp((end - a) / .1)), wide = w * (1 + 1.1 * soft(2.1, 1.5, a)) * (.45 + .55 * soft(end, end - .5, a)), sway = .004 * Math.sin(a * 7 + d.x * 90); for (let i = -n; i <= n; i++) { const u = (i * dx + sway) / wide; if (Math.abs(u) >= 1) continue; const o = j * W + ((i0 + i) % W + W) % W, t = (d.thick * 1.15 + .003) * Math.sqrt(1 - u * u) * low * soft(1.3, 1.75, a), m = h[o]; h[o] = m > t ? m + .25 * t * t / (m + 1e-6) : t + .25 * m; } } }
  const blur = (f, w) => { let a = f; for (let n = 0; n < 2; n++) { const b = new Float32Array(W * H), d = new Float32Array(W * H), k = 1 / (2 * w + 1); for (let j = 0; j < H; j++) { const q = j * W; let s = 0; for (let i = -w; i <= w; i++) s += a[q + (i + W) % W]; for (let i = 0; i < W; i++) { b[q + i] = s * k; s += a[q + (i + w + 1) % W] - a[q + (i - w + W) % W]; } } for (let i = 0; i < W; i++) { let s = 0; for (let j = -w; j <= w; j++) s += b[(j + H) % H * W + i]; for (let j = 0; j < H; j++) { d[j * W + i] = s * k; s += b[(j + w + 1) % H * W + i] - b[(j - w + H) % H * W + i]; } } a = d; } return a; };
  const b1 = blur(h, 5), b2 = blur(h, 22), skin = new Uint8Array(W * H * 4), w2 = W / 2, h2 = H / 2, high = new Uint16Array(w2 * h2 * 2), half = T.DataUtils.toHalfFloat;
  for (let j = 0, o = 0; j < H; j++) for (let i = 0; i < W; i++, o++) { const l = j * W, cav = clamp(.5 + 60 * (h[o] - b1[o]) + 27 * (h[o] - b2[o])); skin[o * 4] = 255 * clamp(.5 + (h[l + (i + 1) % W] - h[l + (i + W - 1) % W]) / (2 * dx) / 5); skin[o * 4 + 1] = 255 * clamp(.5 + (h[(j + 1) % H * W + i] - h[(j + H - 1) % H * W + i]) / (2 * dy) / 5); skin[o * 4 + 2] = 255 * cav; skin[o * 4 + 3] = 255 * clamp(.72 + white[o] + .4 * (cav - .5) - .17 * side[j]); }
  for (let j = 0, o = 0; j < h2; j++) for (let i = 0; i < w2; i++, o++) { const p = j * 2 * W + i * 2, q = p + W; high[o * 2] = half((h[p] + h[p + 1] + h[q] + h[q + 1]) / 4); high[o * 2 + 1] = half(clamp(late[p])); }
  return { skin: texture(skin, W, H, T.RGBAFormat, T.UnsignedByteType, 1), high: texture(high, w2, h2, T.RGFormat, T.HalfFloatType), late: (x, a) => late[spot(x, a)], at: (x, a) => h[spot(x, a)] };
  function spot(x, a) { const u = Math.floor(((x / LX + .5) % 1 + 1) % 1 * W), v = Math.floor(((a / TAU + .5) % 1 + 1) % 1 * H); return v * W + u; }
}

// --- frost on bare steel: feathers that run ahead of the crust. r: when a place freezes, gb: how the crystal leans, a: how thick it is
function ferns(seed, R) {
  const N = 1024, L = 1.1, C = TAU * R, rnd = noise(seed + 5), when = new Float32Array(N * N).fill(1), thick = new Float32Array(N * N), sx = N / L, sy = N / C;
  const branch = (x, y, a, long, w, t, deep) => {                              // one needle, from which smaller ones grow at 60 degrees, as ice does
    const n = Math.max(2, Math.ceil(long * sx * 1.1)), bent = (rnd() - .5) * (deep ? .5 : 1.4); let gap = 0, X = x, Y = y;
    for (let i = 0; i < n; i++) { const u = i / n, A = a + bent * u, s = long / n; X += Math.cos(A) * s; Y += Math.sin(A) * s; const now = t + u * long * .8 - (X - x), wide = w * (1 - .75 * u), k = Math.ceil(wide * sx + .5), cx = X * sx, cy = Y * sy;
      for (let q = -k; q <= k; q++) for (let p = -k; p <= k; p++) { const px = Math.floor(cx) + p, py = Math.floor(cy) + q, d = Math.hypot((px + .5 - cx) / sx, (py + .5 - cy) / sy) / wide; if (d >= 1) continue; const o = ((py % N + N) % N) * N + (px % N + N) % N, z = (1 - d * d) * (deep === 2 ? .55 : deep ? .8 : 1); if (z > thick[o]) thick[o] = z; if (now < when[o]) when[o] = now; }
      gap += s; if (deep < 2 && gap > (deep ? .0052 : .0085) && u > .04) { gap = 0; const l = deep ? long * .3 * (1 - u) + .003 : long * (.36 * (1 - u) ** .8) * (.7 + .5 * rnd()); for (const f of [-1, 1]) if (l > .003) branch(X, Y, A + f * (1.0 + .12 * (rnd() - .5)), l, wide * .7, now + (X - x), deep + 1); } }
  };
  for (let i = 0; i < 120; i++) branch(rnd() * L, rnd() * C, (rnd() - .5) * 1.5, .1 + .2 * rnd() ** 1.5, .0017 + .0009 * rnd(), .02 + .07 * rnd(), 0);
  for (let n = 0; n < 2; n++) { const was = when.slice(); for (let j = 0, o = 0; j < N; j++) for (let i = 0; i < N; i++, o++) if (was[o] === 1) { let m = 1; for (let q = -1; q < 2; q++) for (let p = -1; p < 2; p++) m = Math.min(m, was[((j + q + N) % N) * N + (i + p + N) % N]); when[o] = m; } }      // the time reaches a little beyond every needle, so that only the soft thickness draws its edge
  const out = new Uint8Array(N * N * 4); for (let j = 0, o = 0; j < N; j++) for (let i = 0; i < N; i++, o++) { const e = thick[j * N + (i + 1) % N] - thick[j * N + (i + N - 1) % N], f = thick[(j + 1) % N * N + i] - thick[(j + N - 1) % N * N + i]; out[o * 4] = 255 * clamp((when[o] + .2) / .6); out[o * 4 + 1] = 255 * clamp(.5 + .4 * e); out[o * 4 + 2] = 255 * clamp(.5 + .4 * f); out[o * 4 + 3] = 255 * thick[o]; }
  return Object.assign(texture(out, N, N, T.RGBAFormat, T.UnsignedByteType, 1), { long: L });
}

// --- the shader. All ice is one material: white frost where it is full of air, clear and blue where it is dense
const BOTH = `uniform sampler2D uH; uniform highp sampler3D uN; uniform float uR, uLX, uF; uniform vec4 uM[${MARKS}], uQ[${MARKS}], uC[${MARKS * FLAKES}];
const mat3 TURN = mat3(.36, .48, -.8, -.8, .6, 0., .48, .64, .6); vec4 grain(vec3 p, float size) { return texture(uN, TURN * p / size); }
vec2 flat_(vec2 s) { return vec2(s.x / uLX + .5, s.y / 6.2831853 + .5); }
float grown(float x, float late) { return smoothstep(0., 1., (uF - x - .3 - .24 * late) / .42); }
float cut(vec2 s) {                                                            // how high the ice still stands after the strikes: flat broken faces, and in their middle a hole as sharp as a beak
  float h = 1.; for (int i = 0; i < ${MARKS}; i++) { vec4 m = uM[i]; if (m.z <= 0.) continue; vec2 q = vec2(s.x - m.x, (s.y - m.y) * (uR + .04)); if (dot(q, q) > .0056 * m.w * m.w) continue; vec4 k = uQ[i]; vec2 p = q, z = q * 200. + k.x * vec2(3., 7.); float a = 0., b = 0.;
    q += .0021 * vec2(sin(z.y) + .7 * sin(1.7 * z.x + 2. * sin(.8 * z.y)), sin(.9 * z.x) + .7 * sin(1.8 * z.y + 2. * sin(.75 * z.x))) + .0004 * sin(z.yx * 4.3 + 3. * sin(z * 2.1));
    for (int j = 0; j < ${FLAKES}; j++) { vec4 c = uC[i * ${FLAKES} + j]; a = max(a, dot(q, c.xy) / c.z); b = max(b, dot(mix(p, q, .4), c.xy) / c.w); } a += 4. * max(0., length(q) / (.044 * m.w) - 1.);
    h = min(h, k.w * exp(-m.w * (.0135 * (1. - a) + .044 * max(0., 1. - b)) / max(k.w, .004))); }
  return h;
}
`;
const PULL = `vec2 pull(vec2 s) { for (int i = 0; i < ${MARKS}; i++) { vec4 m = uM[i]; if (m.z <= 0.) continue; vec2 d = vec2(s.x - m.x, (s.y - m.y) * uR); float t = dot(d, d) / .0081; if (t < 1.) s = m.xy + d * vec2(1., 1. / uR) * (1. - .72 * (1. - t) * (1. - t)); } return s; }      // more points of the net go where the holes are\n`;
const VERT = { CRUST: `varying vec3 vP; varying vec4 vS;\n${PULL}`, NEEDLE: `varying vec3 vP; varying vec4 vS; attribute vec4 iA, iB;\n`, DROP: `varying vec3 vP; varying vec4 vS; attribute vec4 root;\n`, LUMP: `varying vec3 vP, vR; varying vec4 vS, vE; attribute float face; attribute vec4 edge; attribute vec3 worn;\n`,
  CONE: `varying vec3 vP; varying vec4 vS; uniform vec4 uP, uB; float bitten(vec2 c) { float R = .45 * uB.z * uB.w, k = (c.x - .2 * uB.z + .25 * c.y) / max(R, 1e-5); return abs(k) < 1. ? uB.y * 1.02 - R * sqrt(1. - k * k) : 1.; }      // how high the cone still stands where the top was taken
  float pile(vec2 c) { float d = length(c) / uB.z, a = grain(vec3(c.x, .3, c.y), .085).a - .4, b = grain(vec3(c.x, .7, c.y), .03).a - .4, y = uB.y * (1.03 - sqrt(d * d + .0025)) + (a * .02 + b * .017) * min(1., uB.y * 14.) * (.3 + .7 * smoothstep(0., .3, d)); return min(y, bitten(c) + b * .006); }\n` };
const FORM = {                                                                 // where a point of each kind stands. It sets transformed and objectNormal
  CRUST: `vec2 s = pull(position.xy); vec4 e = textureLod(uH, flat_(s), 0.); float g = grown(s.x, e.g), z = min(e.r * g, cut(s)); transformed = vec3(s.x, (uR + z) * (1. - position.z) * vec2(cos(s.y), sin(s.y))); vS = vec4(s, z, g);`,
  NEEDLE: `vec4 e = textureLod(uH, flat_(iA.xy), 0.); float g = grown(iA.x, e.g), z = e.r * g, k = iB.w > .82 ? smoothstep(.04, .2, uF - iA.x - .1 * fract(iB.w * 57.)) * (.35 + .65 * g) : smoothstep(.25, 1., g); if (cut(iA.xy) < z + .001) k = 0.;
    vec3 er = vec3(0., cos(iA.y), sin(iA.y)), ea = vec3(0., -er.z, er.y), up = normalize(er + iB.x * vec3(1., 0., 0.) + iB.y * ea), a = normalize(cross(up, vec3(iB.z, .3, 1. - iB.z))), b = cross(a, up); transformed = er * (uR + z - .0015) + vec3(iA.x, 0., 0.) + k * (iA.z * position.y * up + iA.w * (position.x * a + position.z * b)); objectNormal = normalize(normal.x * a + normal.y * up * .3 + normal.z * b); vS = vec4(position.y, iB.w, 0., k);`,
  DROP: `vec4 e = textureLod(uH, flat_(root.xy), 0.); float g = grown(root.x, e.g), k = smoothstep(.45, 1., g); vec3 er = vec3(0., cos(root.y), sin(root.y)); transformed = vec3(root.x, 0., 0.) + er * (uR + .5 * e.r * g) + position * k; vS = vec4(root.zw, 0., k);`,
  CONE: `vec2 c = position.x * 1.25 * uB.z * vec2(cos(position.y), sin(position.y)); float y = pile(c), e1 = .0022, Z = uP.z + c.y, a = asin(clamp(Z / (uR + .045), -1., 1.)), h = uR + textureLod(uH, flat_(vec2(uP.x + c.x, a)), 0.).r - .005, low = sqrt(max(0., h * h - Z * Z)); objectNormal = normalize(vec3(y - pile(c + vec2(e1, 0.)), e1, y - pile(c + vec2(0., e1)))); transformed = vec3(uP.x + c.x, max(uP.y + y, low), Z); vS = vec4(position.x, y / max(uB.y, 1e-4), smoothstep(.004, .0, bitten(c) - y), 1.);`,
  LUMP: `vS = vec4(face, 0., 0., 1.); vE = edge; vR = worn;`,
};
const FRAG = `varying vec3 vP; varying vec4 vS;
#ifdef LUMP
varying vec4 vE; varying vec3 vR;
#endif
 uniform mat3 normalMatrix; uniform sampler2D uSkin, uFern; uniform float uLF;
float white = 1., milk = 1., thin = 0., hollow = 1., deep = 0., metal = 0., shade0 = -1., px; vec3 N0, eye0;
uniform float uL[${MARKS}];
uvec3 mixed(uvec3 v) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
vec3 h3(vec3 c) { return vec3(mixed(uvec3(ivec3(c) + 100000))) / 4294967295.; }
float glint(vec3 h) {                                                          // small crystals that flash when they stand right between the eye and the light. They stay as small as a point of the picture
  float l = log2(max(1. / (px * 2.4), 1.)), o = 0.; for (int i = 0; i < 2; i++) { vec3 p = vP * exp2(floor(l) + float(i)), c = floor(p), r = h3(c), m = normalize(N0 + (r - .5) * 1.8); o += pow(max(dot(m, h), 0.), 350.) * smoothstep(.55, .1, length(p - c - .3 - .4 * r.yzx)) * (i == 0 ? 1. - fract(l) : fract(l)); } return o; }
float cracks(vec2 s) {
  float o = 0.; for (int i = 0; i < ${MARKS}; i++) { vec4 m = uM[i]; if (m.z <= 0.) continue; vec2 q = vec2(s.x - m.x, (s.y - m.y) * (uR + .04)); float l = length(q), far = uL[i]; if (l > far) continue; float t = atan(q.y, q.x) + uQ[i].x;
    for (int j = 0; j < 7; j++) { float f = float(j), h = fract(uQ[i].x * 7.13 + f * .618), L = far * (.4 + .6 * h), z = l * 46. + h * 9.; if (l > L) continue; float w = (abs(fract(z) - .5) - .25) * .006 + (abs(fract(z * 2.7 + h) - .5) - .25) * .0034, d = abs((fract((t - .898 * (f + .55 * h)) / 6.2831853 + .5) - .5) * 6.2831853 * l + w), b = .0006 * (1. - l / L) + .00008; o = max(o, (1. - smoothstep(b * .3, b + px * .8, d)) * min(1., b * 2.4 / px)); } }
  return o;
}
`;
const LOOK = `#include <metalnessmap_fragment>
px = max(length(dFdx(vP)), length(dFdy(vP))); eye0 = normalize(normalize(vViewPosition) * normalMatrix);
{ vec3 tone = vec3(1.); float rough = .75;
#ifdef CRUST
  vec2 s = vS.xy; vec4 sk = texture2D(uSkin, flat_(s)); vec3 er = vec3(0., cos(s.y), sin(s.y)), ea = vec3(0., -er.z, er.y); float c0 = cut(s), hi = textureLod(uH, flat_(s), 0.).r * vS.w, ice = smoothstep(.0005, .0026, min(hi, c0)), open_ = 0., hole = 0., cr = cracks(s) * ice * smoothstep(.3, .9, vS.w); vec2 lean = (sk.xy - .5) * 5. * vS.w * mix(1., .78, sk.a);
  if (c0 < .5) { float e1 = max(px * .7, .0004), h = hi - c0; open_ = smoothstep(-px, px + .0003, h); hole = smoothstep(.017, .034, h); lean = mix(lean, vec2(min(cut(s + vec2(e1, 0.)), .1) - c0, min(cut(s + vec2(0., e1 / (uR + .04))), .1) - c0) / e1, open_); }
  vec4 a1 = grain(vP, .15), a2 = grain(vP, .042), a3 = grain(vP, .0125);
  white = smoothstep(.39, .61, sk.a + .55 * (a1.a - .5) + .3 * (a2.a - .5)); white = mix(white, .35 + .6 * smoothstep(.25, .6, a2.a), open_); white *= 1. - .8 * smoothstep(1.7, 2.15, abs(s.y) + .7 * (a1.a - .5)); deep = hole; tone = mix(tone, vec3(.86, .97, 1.08), open_); hollow = smoothstep(.08, .6, sk.b) * mix(1., .1, hole); 
  // frost feathers on the steel, before the crust comes
  vec4 fe = texture2D(uFern, vec2(s.x / uLF, s.y / 6.2831853)); float b = uF - s.x, under = smoothstep(1.7, 1.2, abs(s.y) + 1.1 * (a1.a - .5)), film = smoothstep(0., .02, b - (fe.r * .6 - .2)) * smoothstep(.02, .5, fe.a), fine = smoothstep(.1, .3, b - .3 * a1.a - .1 * a3.a) * (.35 + .5 * a3.a); film = max(film * .9, fine) * under; metal = (1. - ice) * (1. - film);
  N0 = normalize(er - lean.x * vec3(1., 0., 0.) - lean.y * ea + ((a1.xyz - .5) * .3 + (a2.xyz - .5) * mix(mix(.1, .46, white), .72, open_) + (a3.xyz - .5) * mix(.06, .6, white)) * ice);
  if (px < .0006) N0 = normalize(N0 + (grain(vP, .0043).xyz - .5) * (.12 + .6 * white) * ice * smoothstep(.0006, .0003, px));
  tone *= mix(vec3(1.), vec3(.84, .97, 1.12), film * (1. - ice)); if (ice < 1.) { vec4 st = .6 * texture(uN, vec3(s.x * .11, s.y * 1.7, .4)) + .4 * texture(uN, vec3(s.x * .5, s.y * 11., .7)); N0 = normalize(mix(normalize(er + (st.xyz - .5) * .055 + film * (vec3(fe.g, 0., 0.) - vec3(.5, 0., 0.)) * 1.6 + film * (fe.b - .5) * 1.6 * ea + film * (a3.xyz - .5) * .5), N0, ice)); }
  float R = length(vP.yz); if (R < uR + vS.z - .004) { N0 = normalize(vec3(sign(vP.x), (a3.yz - .5) * .06) + (a2.xyz + a3.xyz - 1.) * .5 * step(uR, R)); cr = 0.; ice = step(uR, R); metal = 1. - ice; white = smoothstep(.3, .7, a2.a + .2); hollow = 1.; }      // the end of the pipe
  tone *= mix(vec3(1.), vec3(.42, .56, .7), cr); white = max(white, .8 * cr); thin = ice * smoothstep(1.6, 2.2, abs(s.y)) * vS.w;
#endif
#ifdef NEEDLE
  N0 = normalize(normalize(vNormal * normalMatrix) + 1.1 * normalize(vec3(0., vP.yz))); white = .86 + .14 * vS.y; thin = 1.; hollow = .7 + .3 * vS.x; rough = .4; tone = vec3(1.25);
#endif
#ifdef DROP
  vec4 a1 = grain(vP, .15), a2 = grain(vP, .042), a3 = grain(vP * vec3(1., .22, 1.), .016); float low = smoothstep(.0, .4, vS.x); N0 = normalize(normalize(vNormal * normalMatrix) + (a2.xyz - .5) * mix(.45, .25, low) + vec3(0., .22 * low * sin(vP.y * 390. + 5. * a2.a + 9. * vS.y), 0.));
  white = mix(.2 * smoothstep(.39, .61, .55 + .55 * (a1.a - .5) + .3 * (a2.a - .5)), .4 * smoothstep(.52, .7, a3.a) + .22 * smoothstep(.88, 1., dot(N0, eye0)) * smoothstep(.4, .6, a2.a), low); thin = 1.; rough = .4;
#endif
#ifdef CONE
  vec4 a1 = grain(vP, .082), a2 = grain(vP, .036), a3 = grain(vP, .011); float clear_ = smoothstep(.63, .7, a1.r) * (1. - .5 * a2.a);                                     // grains as large as rice, some of them clear
  N0 = normalize(normalize(vNormal * normalMatrix) + (a1.xyz - .5) * 1.5 + (a2.xyz - .5) * .6 + (a3.xyz - .5) * .8 + (grain(vP, .0045).xyz - .5) * .7 * smoothstep(.0009, .0004, px)); white = .95 + .2 * (a3.a - .4) - .32 * clear_ - .3 * vS.z; milk = 1.7; hollow = .6 + .9 * mix(a1.a, a3.a, .4) - .2 * vS.z; thin = .25; rough = .55; tone = vec3(1.12);
#endif
#ifdef LUMP
  vec4 a1 = grain(vP, .07), a2 = grain(vP, .03), a3 = grain(vP, .009); float rub = 1. - smoothstep(.0, .09, min(min(vE.x, vE.y), min(vE.z, vE.w)) + .12 * (a2.a - .45)), heap = 0.;
#ifdef HEAP
  heap = 1.;
#endif
  N0 = normalize(mix(normalize(vNormal * normalMatrix), normalize(vR), mix(.25, .4, heap) + .4 * rub) + (a1.xyz - .5) * .45 + (a2.xyz - .5) * .3 + (a3.xyz - .5) * .3);
  white = smoothstep(.4, .9, vS.x + .8 * (a2.a - .4)); white = mix(mix(.35, .75, heap) + mix(.65, .25, heap) * white, .95, .5 * rub * smoothstep(.3, .6, a3.a)); thin = .8 - .5 * heap; milk = 1.3 + .4 * heap; rough = .42; tone = vec3(1.15 + .15 * heap);
#endif
  vec3 frost = vec3(.5, .528, .556) * (.84 + .22 * white) * mix(vec3(.3, .5, .68), vec3(1.), hollow), clear = vec3(.1);
  if (white < .99) {                                                           // one looks into clear ice: clouds and cracks lie deeper inside
    vec3 in_ = refract(-eye0, N0, .76); float m = .55 * smoothstep(.4, .72, grain(vP + in_ * .01, .075).a) + .45 * smoothstep(.42, .75, grain(vP + in_ * .028, .055).a); clear = mix(vec3(.11, .165, .215), vec3(.34, .405, .46), m) * mix(vec3(.45, .66, .85), vec3(1.), hollow); }
  diffuseColor.rgb = mix(mix(mix(clear, frost, white) * tone, vec3(.09, .2, .3), .75 * deep), vec3(.34, .36, .39), metal); roughnessFactor = mix(mix(.17, rough, white), .3, metal); metalnessFactor = metal; }
`;
const SHADE = `#include <shadowmap_pars_fragment>
#if defined(USE_SHADOWMAP) && defined(SHADOWMAP_TYPE_PCF)
float iceShadow(sampler2DShadow a, vec2 b, float c, float d, float e, vec4 f) { float s = getShadow(a, b, c, d, e, f); if (shade0 < 0.) shade0 = s; return s; }
#define getShadow iceShadow
#endif
`;
const SHINE = `#include <lights_fragment_end>
{ vec3 X = vec3(0.), Y = vec3(0.); float edge = pow(1. - max(dot(normal, geometryViewDir), 0.), 2.), solid = 1. - metalnessFactor, through = max(thin, .5 * edge * white);
#if NUM_DIR_LIGHTS > 0
  reflectedLight.directDiffuse *= mix(vec3(1.), vec3(.8, .975, 1.18), solid * smoothstep(.85, .05, dot(normal, directionalLights[0].direction)));      // where light falls in flat it goes a long way through the ice and gets blue
  for (int i = 0; i < NUM_DIR_LIGHTS; i++) { vec3 L = directionalLights[i].direction, c = directionalLights[i].color; float nl = dot(normal, L), w = max(0., (nl + .5) / 1.5), lit = i == 0 ? abs(shade0) : 1.;
    X += c * .3183 * milk * (max(0., w * w - max(nl, 0.)) * vec3(.5, .72, .9) + max(nl, 0.) * (1. - lit) * vec3(.2, .3, .4));          // light creeps through the ice around its edges and into the shadows
    Y += mix(c, vec3(dot(c, vec3(.3, .5, .2))), .45) * through * vec3(.6, .8, .92) * .4 * (1. - .4 * white) * pow(max(0., dot(geometryViewDir, -normalize(L + normal * .85))), 3.);          // and shines through where it is thin
    if (thin > .5) { vec3 far = normalize(geometryViewDir * .8 - normalize(L - geometryViewDir * dot(L, geometryViewDir) + 1e-4) * .6); Y += c * smoothstep(.5, 1., thin) * (1. - white) * vec3(.8, .92, 1.) * (.15 * pow(max(0., dot(normal, far)), 26.) + .06 * pow(max(0., dot(normal, far)), 5.)); }      // a round piece gathers the light on its far side
    if (max(c.r, c.b) > .01) Y += c * glint(normalize((L + geometryViewDir) * normalMatrix)) * lit * smoothstep(.0, .3, nl) * (.6 + 5. * white); }
#endif
  vec3 In = irradiance * .05; { vec3 c = reflectedLight.indirectDiffuse; float l = dot(c, vec3(.3, .5, .2)) + 1e-5; reflectedLight.indirectDiffuse = mix(c, l * vec3(.78, .99, 1.28), smoothstep(-.1, .3, (c.r - .72 * c.b) / l) * solid); }
#ifdef ENVMAP_TYPE_PMREM
  In += getIBLIrradiance(normalize((viewMatrix * vec4(0., 1., .3, 0.)).xyz)) * .12;                                     // ice is never dark inside: light comes down through it from above
  if (thin > 0.) { vec3 r = normalize(2. * refract(-geometryViewDir, normal, .8) + geometryViewDir), e = textureLod(envMap, envMapRotation * transformDirectionByInverseViewMatrix(r, viewMatrix), roughnessToMip(.1)).rgb * envMapIntensity; e /= 1. + .7 * dot(e, vec3(.3, .5, .2)); totalEmissiveRadiance += mix(vec3(dot(e, vec3(.3, .5, .2))), e, .6) * vec3(.72, .84, .9) * thin * (1. - white) * (1. - .6 * edge); }
#endif
  if (metalnessFactor > 0.) { float g = dot(reflectedLight.indirectSpecular, vec3(.3, .5, .2)); reflectedLight.indirectSpecular = mix(reflectedLight.indirectSpecular, vec3(.93, 1., 1.07) * (g + .16 * dot(ambientLightColor, vec3(.33)) + .05), .8 * metalnessFactor); }      // steel stays grey, also above brown sand
  reflectedLight.indirectSpecular /= 1. + 1.8 * metalnessFactor * dot(reflectedLight.indirectSpecular, vec3(.3, .5, .2)); reflectedLight.directSpecular /= 1. + 1.8 * metalnessFactor * dot(reflectedLight.directSpecular, vec3(.3, .5, .2));          // the steel never shines brighter than the frost
  for (int i = 0; i < NUM_DIR_LIGHTS; i++) In += directionalLights[i].color * .03;
  reflectedLight.directDiffuse += (X * diffuseColor.rgb + In * milk * mix(vec3(.1, .145, .18) * (.35 + .65 * hollow), vec3(.05, .2, .34) * 1.3, deep)) * solid; totalEmissiveRadiance += Y * solid; reflectedLight.indirectSpecular = mix(reflectedLight.indirectSpecular, vec3(dot(reflectedLight.indirectSpecular, vec3(.3, .5, .2))), .85 * solid);
}
`;
function stuff(env, u, kind, all, heap = 0) {
  const m = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0, envMap: env, envMapIntensity: .6 }); m.defines = { ...m.defines, [kind]: 1 }; if (heap) m.defines.HEAP = 1; m.customProgramCacheKey = () => "ice-" + kind + heap; all.push(m);
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\n" + BOTH + VERT[kind]).replace("#include <beginnormal_vertex>", `#include <beginnormal_vertex>\nvec3 transformed = vec3(position); { ${FORM[kind]} }\nvP = transformed;` + (kind === "LUMP" ? "\n#ifdef USE_INSTANCING\nvP = position * length(instanceMatrix[0].xyz) + vec3(gl_InstanceID % 17, gl_InstanceID % 13, gl_InstanceID) * .0137; vR = mat3(instanceMatrix) * worn;\n#endif" : "")).replace("#include <begin_vertex>", "").replace("#include <shadowmap_vertex>", T.ShaderChunk.shadowmap_vertex.replaceAll("directionalLightShadows[ i ].shadowNormalBias", "min(directionalLightShadows[ i ].shadowNormalBias, max(.003 * length(modelMatrix[0].xyz), -.0012 * mvPosition.z))"));      // small things throw their shadows right beside them, whatever the scene asks for
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\n" + BOTH + FRAG).replace("#include <shadowmap_pars_fragment>", SHADE).replace("#include <metalnessmap_fragment>", LOOK).replace("#include <normal_fragment_maps>", "normal = normalize(normalMatrix * N0);").replace("#include <lights_fragment_end>", SHINE); }; return m;
}
function dark(u, kind) { const m = new T.MeshDepthMaterial(); m.defines = { ...m.defines, [kind]: 1 }; m.customProgramCacheKey = () => "ice-dark-" + kind; m.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\n" + BOTH + VERT[kind]).replace("#include <begin_vertex>", `vec3 transformed = vec3(position), objectNormal = vec3(normal); { ${FORM[kind]} }`); }; return m; }

/** the dust of a strike: it shoots out, is stopped by the air and sinks. Everything is counted from the age of the strike */
function powder(u) {
  const uniforms = T.UniformsUtils.merge([T.UniformsLib.lights]); Object.assign(uniforms, u);
  return new T.ShaderMaterial({ uniforms, lights: true, transparent: true, depthWrite: false, vertexShader: "#include <common>\n" + BOTH + `attribute vec4 who; uniform float uAge[${MARKS}]; varying vec4 vD; varying vec3 vV; varying vec2 vP;
    void main() { int i = int(who.w); vec4 m = uM[i]; float t = uAge[i], smoke = step(.25, fract(who.w)), life = mix(.5 + 1.3 * who.y, .5 + .4 * who.y, smoke), k = t / life, hard = m.w; vec3 er = vec3(0., cos(m.y), sin(m.y)), ea = vec3(0., -er.z, er.y); gl_Position = vec4(2., 2., 2., 1.); vD = vec4(0.); vV = vec3(0.); if (t < 0. || k >= 1. || m.z <= 0.) return;
      float a = who.x * 6.2831853, o = mix(.15, 1., who.z), v = mix(.3 + 2.4 * fract(who.y * 7.7), .5 + .5 * who.z, smoke) * hard; vec3 dir = er * (1.15 - .6 * o) + o * (cos(a) * vec3(1., 0., 0.) + sin(a) * ea), from = er * (uR + textureLod(uH, flat_(m.xy), 0.).r + .004) + vec3(m.x, 0., 0.);
      vec4 q[2]; for (int j = 0; j < 2; j++) { float e = max(0., t - .004 * float(j)); q[j] = modelViewMatrix * vec4(from + dir * v * (1. - exp(-6. * e)) / 6. + vec3(.02 * sin(e * 3. + a), -.05 * e - .1 * e * e, .02 * cos(e * 2.3 + a)), 1.); }
      float size = mix((.0003 + .0006 * who.z * who.z) * sqrt(1. - k), (.018 + .05 * sqrt(k)) * hard, smoke); vec2 to = q[0].xy - q[1].xy; float far = length(to); vec2 al = far > 1e-6 ? to / far : vec2(1., 0.), mid = .5 * (q[0].xy + q[1].xy) * (1. - smoke) + q[0].xy * smoke; vV = -q[0].xyz; vP = position.xy * size + 7. * who.xy;
      vD = vec4(position.xy, smoke, mix((.35 + .65 * step(.35, fract(sin(t * 9. + a * 7.) * 3. + who.x))) * min(1., 2.6 * size / (size + .5 * far)), .075 * pow(1. - k, 1.6) * smoothstep(0., .1, k + .03), smoke)); q[0].xy = mid + mix(al * position.x * (size + .5 * far) + vec2(-al.y, al.x) * position.y * size, position.xy * size, smoke); gl_Position = projectionMatrix * q[0]; }`,
    fragmentShader: `#include <common>\n#include <lights_pars_begin>\nvarying vec4 vD; varying vec3 vV; varying vec2 vP; uniform float uFade; uniform highp sampler3D uN;
    void main() { float r = dot(vD.xy, vD.xy), smoke = step(.5, vD.z), a = uFade * mix(1., vD.w * (1. - r) * (1. - r) * (1. - r) * (.55 + .6 * sin(vP.x * 60. + 1.8 * sin(vP.y * 52.)) * sin(vP.y * 71. + 1.6 * sin(vP.x * 47.))), smoke); if (r >= 1.) discard; vec3 c = ambientLightColor * .3, v = normalize(vV);
      #if NUM_HEMI_LIGHTS > 0
      c += .2 * (hemisphereLights[0].skyColor + hemisphereLights[0].groundColor);
      #endif
      #if NUM_DIR_LIGHTS > 0
      for (int i = 0; i < NUM_DIR_LIGHTS; i++) { float k = -dot(v, directionalLights[i].direction); c += directionalLights[i].color * (.16 + .5 * pow(max(0., k), 4.)) * mix(1.5, .8, smoke); }
      #endif
      gl_FragColor = vec4(c * vec3(.82, .92, 1.) * mix(.6 + 2. * vD.w, 1., smoke), a);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
}
/** a piece of broken ice: a lump cut by n planes. face: how white each face is, edge: the way to the edges near by, worn: the mean normal of a corner */
function shard(rnd, n = 10, flat = [1, .5, .72]) {
  const cuts = Array.from({ length: n }, (_, i) => { const y = 1 - 2 * (i + .5) / n, a = i * 2.4 + rnd(), k = Math.sqrt(1 - y * y); return [V(k * Math.cos(a), y, k * Math.sin(a)).addScaledVector(ball(rnd), .28).normalize(), .8 + .45 * rnd()]; }), C = [], P = [], N = [], F = [], E = [], W = [];
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) for (let k = j + 1; k < n; k++) { const [a, d] = cuts[i], [b, e] = cuts[j], [c, f] = cuts[k], x = V().crossVectors(b, c), det = a.dot(x); if (Math.abs(det) < 1e-6) continue; const p = x.multiplyScalar(d).addScaledVector(V().crossVectors(c, a), e).addScaledVector(V().crossVectors(a, b), f).divideScalar(det); if (cuts.every(([m, g], o) => o === i || o === j || o === k || m.dot(p) < g)) C.push({ p, of: [i, j, k] }); }
  const far = C.reduce((m, c) => Math.max(m, c.p.length()), 0), S = V(...flat), normal = i => cuts[i][0].clone().divide(S).normalize(); for (const c of C) { c.p.multiply(S).multiplyScalar(.56 / far); c.worn = c.of.reduce((v, i) => v.add(normal(i)), V()).normalize(); }
  for (let i = 0; i < n; i++) { const m = normal(i), c = C.filter(c => c.of.includes(i)), l = c.length; if (l < 3) continue; const mid = c.reduce((v, c) => v.add(c.p), V()).divideScalar(l), x = c[0].p.clone().sub(mid).normalize(), y = V().crossVectors(m, x), w = .25 + .75 * rnd(), turn = c => { const d = c.p.clone().sub(mid); return Math.atan2(d.dot(y), d.dot(x)); }; c.sort((a, b) => turn(a) - turn(b));
    const from = (p, j) => { const a = c[j].p, b = c[(j + 1) % l].p; return V().crossVectors(m, V().subVectors(b, a)).normalize().dot(V().subVectors(p, a)); };
    for (let k = 1; k < l - 1; k++) { const near = [...new Set([k, k - 1, k + 1, 0, l - 1])]; for (const q of [c[0], c[k], c[k + 1]]) { P.push(...q.p.toArray()); N.push(...m.toArray()); F.push(w); W.push(...q.worn.toArray()); for (let o = 0; o < 4; o++) E.push(o < near.length ? from(q.p, near[o]) : 9); } } }
  const g = new T.BufferGeometry(); for (const [k, v, o] of [["position", P, 3], ["normal", N, 3], ["face", F, 1], ["edge", E, 4], ["worn", W, 3]]) g.setAttribute(k, new T.Float32BufferAttribute(v, o)); return g;
}

export function icePipe(env, { length = 3, r = .145, seed = 7, floor, coneAt = [.34, .12] } = {}) {
  let heap; const group = new T.Group(), rnd = noise(seed + 90), LX = Math.min(length, 3.2), all = [], drops = []; for (const f of [-1, 1]) for (let x = -LX / 2 + .03; x < LX / 2 - .02; x += .02 + .09 * rnd()) { const k = rnd() ** 2; drops.push({ x, a: f * (1.86 + .46 * rnd()), long: .018 + .13 * k, thick: .0042 + .0062 * k + .002 * rnd() }); }
  const map = crust(seed, r, LX, drops), fern = ferns(seed, r), four = n => Array.from({ length: n }, () => new T.Vector4());
  const u = { uH: { value: map.high }, uSkin: { value: map.skin }, uFern: { value: fern }, uLF: { value: fern.long }, uN: { value: grains() }, uR: { value: r }, uLX: { value: LX }, uF: { value: 9 }, uM: { value: four(MARKS) }, uQ: { value: four(MARKS) }, uC: { value: four(MARKS * FLAKES) }, uAge: { value: new Float32Array(MARKS).fill(-1) }, uL: { value: new Float32Array(MARKS) }, uFade: { value: 1 }, uP: { value: new T.Vector4() }, uB: { value: new T.Vector4(0, .1, .1, 0) } };
  const add = (g, kind, shadow = true) => { const m = new T.Mesh(g, stuff(env, u, kind, all)); if (shadow) { m.customDepthMaterial = dark(u, kind); m.castShadow = true; } m.receiveShadow = true; m.frustumCulled = false; group.add(m); return m; };
  const geo = (o, I, g = new T.BufferGeometry()) => { for (const [k, [v, n]] of Object.entries(o)) g.setAttribute(k, new T.Float32BufferAttribute(v, n)); if (I) g.setIndex(I); return g; };
  // the steel and the crust are one skin: where no ice is, it is steel
  const nx = Math.min(303, Math.round(length * 101)), na = 96, P = [], N = [], I = []; for (let j = 0; j <= na; j++) { const v = j / na * 2 - 1, a = Math.PI * (.7 * v + .3 * v ** 3); for (let i = -1; i <= nx + 1; i++) { P.push((clamp(i / nx) - .5) * length, a, i < 0 || i > nx ? 1 : 0); N.push(0, Math.cos(a), Math.sin(a)); } } for (let j = 0; j < na; j++) for (let i = 0; i < nx + 2; i++) { const n = nx + 3, k = j * n + i; I.push(k, k + n, k + 1, k + 1, k + n, k + n + 1); }
  add(geo({ position: [P, 3], normal: [N, 3] }, I), "CRUST");
  // hoar frost: small needles in tufts, more of them where it is white
  { const A = [], B = [], tuft = [[0, 1], [.95, -.3], [-.95, -.3]], P = [], N = []; for (let i = 0; i < 3; i++) { const a = i / 3 * TAU, b = (i + 1) / 3 * TAU, m = (a + b) / 2; P.push(Math.cos(a), 0, Math.sin(a), 0, 1, 0, Math.cos(b), 0, Math.sin(b)); for (let k = 0; k < 3; k++) N.push(Math.cos(m), .2, Math.sin(m)); }
    const count = Math.min(8200, Math.round(length * 2750)); while (A.length < count * 4) { const x = (rnd() - .5) * length, v = rnd() * 2 - 1, a = 2.3 * v, n = 4 + 5 * rnd() | 0, big = .5 + rnd(); if (rnd() < Math.abs(v) * .75) continue; for (let i = 0; i < n; i++) { const b = rnd() * TAU, o = rnd() ** .7; A.push(x + Math.cos(b) * o * .005, a + Math.sin(b) * o * .028, (.0028 + .0062 * rnd() ** 1.6) * big, .0005 + .0006 * rnd()); B.push(Math.cos(b) * o * 1.3, Math.sin(b) * o * 1.3, rnd(), rnd()); } }
    const g = geo({ position: [P, 3], normal: [N, 3] }, null, new T.InstancedBufferGeometry()); g.setAttribute("iA", new T.InstancedBufferAttribute(new Float32Array(A), 4)); g.setAttribute("iB", new T.InstancedBufferAttribute(new Float32Array(B), 4)); g.instanceCount = A.length / 4; add(g, "NEEDLE", false); }
  // icicles: water runs down the crust to its lower edge, and from there each one hangs straight down. One round piece, from its wide root inside the ice to the tip
  { const P = [], N = [], Q = [], I = [], S = 7; for (let f = Math.floor((-length / 2 + LX / 2) / LX); f * LX < length / 2 + LX / 2; f++) for (const d of drops) { const x0 = d.x + f * LX; if (Math.abs(x0) > length / 2) continue;
      const b = P.length / 3, R = 10 + Math.round(50 * d.long), to = V((rnd() - .5) * .03, -1, (rnd() - .5) * .03).normalize(), ph = rnd() * 9, c = V(-.004 * Math.sin(Math.abs(d.a) * 7 + d.x * 90));
      for (let i = 0; i <= R; i++) { const s = i < 5 ? -.034 * (1 - i / 4) : d.long * ((i - 4) / (R - 4)) ** 1.3, v = Math.max(0, s / d.long), w = d.thick * (s < 0 ? 1.35 + 22 * -s : (1 - v) ** .62 * (1 + .08 * Math.sin(v * d.long * 420 + ph)) * (1 - .3 * v) + .35 * Math.exp(-s / .02)) * (i === R ? .02 : 1), m = c.clone().addScaledVector(to, s);
        const X = V(1).addScaledVector(to, -to.x).normalize(), Y = V().crossVectors(to, X); for (let j = 0; j < S; j++) { const t = j / S * TAU, n = X.clone().multiplyScalar(Math.cos(t)).addScaledVector(Y, Math.sin(t)); P.push(...m.clone().addScaledVector(n, w).toArray()); N.push(...n.addScaledVector(to, v > .97 ? 1.4 : .12).toArray()); Q.push(x0, d.a, v, ph / 9); if (i < R) { const k = b + i * S + j, n = b + i * S + (j + 1) % S; I.push(k, n, k + S, n, n + S, k + S); } } } }
    add(geo({ position: [P, 3], normal: [N, 3], root: [Q, 4] }, I), "DROP"); }
  // broken pieces: some fly, some lie on the cone
  const shapes = [0, 1, 2, 3].map(i => shard(rnd, 9 + i, [1, .4 + .1 * i, .66 + .08 * i])), small = [[7, .5, .8], [8, .6, .7], [6, .7, .8], [7, .8, .7]].map(([n, y, z]) => shard(rnd, n, [1, y, z])), crumbs = [0, 1].map(k => stuff(env, u, "LUMP", all, k)), pool = (n, k, on = 0) => { const m = new T.InstancedMesh((on ? small : shapes)[k], crumbs[on], n); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; group.add(m); return m; }, CHIPS = shapes.map((_, k) => pool(MARKS * 9, k)), HEAP = shapes.map((_, k) => pool(k < 2 ? 70 : 360, k, 1));
  const top = (x, a, F) => r + map.at(x, a) * soft(0, 1, (F - x - .3 - .24 * map.late(x, a)) / .42), M = new T.Matrix4(), Q = new T.Quaternion(), S = V();
  const lying = (up, q) => new T.Quaternion().setFromUnitVectors(V(0, 1, 0), up.clone().addScaledVector(ball(q), .25).normalize()).multiply(new T.Quaternion().setFromAxisAngle(V(0, 1, 0), q() * TAU));
  /** the whole way of a chip: it flies, touches the ice or the ground, bounces once and lies still. On a steep place it slides off and falls on */
  function way(p, v, size, ground) {
    const legs = [], far = (r + .11) ** 2; let t = 0, once = false;
    for (let n = 0; n < 7; n++) {
      const at = u => V(p.x + v.x * u, p.y + v.y * u - G / 2 * u * u, p.z + v.z * u), touch = u => { const y = p.y + v.y * u - G / 2 * u * u, z = p.z + v.z * u; if (floor !== undefined && y < floor + size * .22) return 2; const R = y * y + z * z; return R < far && y * (v.y - G * u) + z * v.z < 0 && Math.sqrt(R) < ground(p.x + v.x * u, Math.atan2(z, y)) + size * .16 ? 1 : 0; }; legs.push({ t, p, v });
      let b = .012, on = 0; while (b < 2.5 && !(on = touch(b))) b += .012; if (!on) return { legs }; let a = b - .012; for (let i = 0; i < 9; i++) { const m = (a + b) / 2; if (touch(m)) b = m; else a = m; }
      const q = at(a), w = V(v.x, v.y - G * a, v.z), R = Math.hypot(q.y, q.z), steep = on === 1 && q.y < .64 * R, up = on === 2 ? V(0, 1, 0) : V(0, q.y + (steep ? 0 : .8 * R), q.z).normalize(), k = w.dot(up); t += a; if (once && !steep) return { legs, end: t, rest: q, up };
      w.addScaledVector(up, -k).multiplyScalar(steep ? .85 : .5).addScaledVector(up, Math.max(steep ? .3 : .2, -k * .36)); p = q; v = w; once ||= !steep;
    }
    return { legs };
  }
  /** the shape of a mark, and how high the ice still stands at a place after such marks: cut() of the shader, counted here */
  const shape = (m, F) => { const q = noise(seed * 31 + Math.round(m.x * 977) + Math.round(m.a * 613) + Math.round(m.t * 331)), w = .8 + .5 * (m.hard ?? .5), a = q() * TAU, p = q() * 6, turn = q() * 40, far = (.05 + .03 * q()) * w; return { m, w, turn, far, high: top(m.x, m.a, F) - r, C: Array.from({ length: FLAKES }, (_, j) => { const b = p + (j + .7 * q()) / FLAKES * TAU; return [Math.cos(b), Math.sin(b), (.019 + .017 * q()) * w, (.0095 + .0055 * q()) * (1 + .3 * Math.cos(2 * (b - a))) * w]; }) }; };
  const left = (all, x, a) => { let h = 1; for (const { m, w, turn, high, C } of all) { const X = x - m.x, Y = (a - m.a) * (r + .04); if (X * X + Y * Y > .0056 * w * w) continue; const u = X * 200 + turn * 3, v = Y * 200 + turn * 7, x1 = X + .0021 * (Math.sin(v) + .7 * Math.sin(1.7 * u + 2 * Math.sin(.8 * v))) + .0004 * Math.sin(v * 4.3 + 3 * Math.sin(u * 2.1)), y1 = Y + .0021 * (Math.sin(.9 * u) + .7 * Math.sin(1.8 * v + 2 * Math.sin(.75 * u))) + .0004 * Math.sin(u * 4.3 + 3 * Math.sin(v * 2.1)); let A = 0, B = 0; for (const [cx, cy, wide, pit] of C) { A = Math.max(A, (x1 * cx + y1 * cy) / wide); B = Math.max(B, (mix(X, x1, .4) * cx + mix(Y, y1, .4) * cy) / pit); } A += 4 * Math.max(0, Math.hypot(x1, y1) / (.044 * w) - 1); h = Math.min(h, high * Math.exp(-w * (.0135 * (1 - A) + .044 * Math.max(0, 1 - B)) / Math.max(high, .004))); } return h; };
  const known = new Map();                                                     // every strike is counted once. It depends only on its own values and on the strikes before it
  function strike(marks, i, key) {                                             // four of seven chips go up and fall back around the hole, the others fly far
    if (known.has(key)) return known.get(key); if (known.size > 500) known.clear(); const m = marks[i], F = Math.min(u.uF.value, m.x + 1.2), old = marks.slice(0, i + 1).map(m => shape(m, F)), ground = (x, a) => Math.min(top(x, a, F), r + left(old, x, a)), q = noise(seed * 57 + Math.round(m.x * 877) + Math.round(m.a * 773) + Math.round(m.t * 311)), hard = m.hard ?? .5, up = V(0, Math.cos(m.a), Math.sin(m.a)), side = V(0, -up.z, up.y), R = top(m.x, m.a, F), list = [];
    const b0 = q(), s0 = q(); for (let i = 0, n = Math.round((10 + 26 * hard) * (m.chips ?? 1)); i < n; i++) { const b = (b0 + i * .7549) % 1 * TAU, near = i % 7 < 4, o = .16 + .8 * q(), size = (.005 + .016 * ((s0 + i * .618) % 1) ** 2) * (.75 + .5 * hard), w = .14 + .26 * q(), v = near ? V(Math.cos(b) * w, (.5 + .8 * q()) * (.75 + .4 * hard), Math.sin(b) * w - .3 * up.z) : V(Math.cos(b) * o, 0, 0).addScaledVector(side, Math.sin(b) * o).addScaledVector(up, Math.sqrt(1.05 - o * o) + .15).multiplyScalar((.5 + 1.35 * q()) * (.7 + .75 * hard) * (1.15 - 14 * size)), p = up.clone().multiplyScalar(R + size * .3).add(V(m.x + Math.cos(b) * .008, 0, 0)).addScaledVector(side, Math.sin(b) * .008), c = way(p, v, size, ground);
      c.size = size; c.k = i % 4; c.axis = ball(q); c.rate = (9 + 22 * q()) * (q() < .5 ? -1 : 1); c.q = lying(c.up || up, q); if (c.rest) { const a = Math.atan2(c.rest.z, c.rest.y); if (top(c.rest.x, a, F) - ground(c.rest.x, a) > .02) continue; } let z = 0; for (let j = c.legs.length - 1; j >= 0; j--) { const l = c.legs[j], till = c.legs[j + 1]?.t ?? c.end ?? l.t + 9; l.rate = c.rate * (j ? .55 : 1); l.left = z; l.till = till; z += l.rate * (till - l.t); } list.push(c); }
    const o = { ...old[i], list }; known.set(key, o); return o;
  }
  // the cone: a heap of crushed ice with loose pieces on it
  { const P = [], N = [], I = [], A = 38, B = 76; for (let i = 0; i <= A; i++) for (let j = 0; j <= B; j++) { P.push(i / A, j / B * TAU, 0); N.push(0, 1, 0); if (i < A && j < B) { const k = i * (B + 1) + j; I.push(k, k + 1, k + B + 1, k + 1, k + B + 2, k + B + 1); } } heap = add(geo({ position: [P, 3], normal: [N, 3] }, I), "CONE"); }
  const loose = Array.from({ length: 830 }, (_, i) => { const big = i < 130, u = i % 4 ? Math.sqrt(rnd()) * .98 : .9 + .6 * rnd() ** 2; return { u, a: rnd() * TAU, size: big ? .006 + .008 * rnd() ** 3 : .0025 + .0045 * rnd() ** 2, k: big ? i % 2 : 2 + i % 2, born: rnd() * .7, q: new T.Quaternion().setFromAxisAngle(ball(rnd), rnd() * TAU), sink: rnd() }; });
  const bitten = (x, y, H, W, bite) => { const R = .45 * W * clamp(bite), k = (x - .2 * W + .25 * y) / Math.max(R, 1e-5); return Math.abs(k) < 1 ? H * 1.02 - R * Math.sqrt(1 - k * k) : 1; };
  const tap = (x, y, z, size) => { const D = cube.image.data, n = 96, k = n / size; let a = (.36 * x - .8 * y + .48 * z) * k - .5, b = (.48 * x + .6 * y + .64 * z) * k - .5, c = (.6 * z - .8 * x) * k - .5; const i = Math.floor(a), j = Math.floor(b), l = Math.floor(c), g = (u, v, w) => D[((((l + w) % n + n) % n * n + ((j + v) % n + n) % n) * n + ((i + u) % n + n) % n) * 4 + 3]; a -= i; b -= j; c -= l; return mix(mix(mix(g(0, 0, 0), g(1, 0, 0), a), mix(g(0, 1, 0), g(1, 1, 0), a), b), mix(mix(g(0, 0, 1), g(1, 0, 1), a), mix(g(0, 1, 1), g(1, 1, 1), a), b), c) / 255 - .4; };      // the cube of the shader, read here
  const pile = (x, y, H, W) => { const d = Math.hypot(x, y) / W; return H * (1.03 - Math.sqrt(d * d + .0025)) + (tap(x, .3, y, .085) * .02 + tap(x, .7, y, .03) * .017) * Math.min(1, H * 14) * (.3 + .7 * soft(0, .3, d)); };
  // dust: grains that glitter and a little white smoke
  all.dust = [[120, 0], [9, .5]].map(([n, smoke]) => {                         // the grains stand in the depth of the picture, so that the depth blur leaves them sharp. The smoke does not
    const P = [], A = [], I = []; for (let m = 0; m < MARKS; m++) for (let i = 0; i < n; i++) { const b = P.length / 3, w = [rnd(), rnd(), rnd(), m + smoke]; for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { P.push(x, y, 0); A.push(...w); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); }
    const m = new T.Mesh(geo({ position: [P, 3], who: [A, 4] }, I), powder(u)); m.material.depthWrite = !smoke; m.frustumCulled = false; m.renderOrder = 3; group.add(m); return m; });
  function set({ grow = 1, marks = [], time = 1e9, cone = 0, bite = 0, fade = 1 } = {}) {
    const F = u.uF.value = mix(-length / 2 - .3, length / 2 + 1, grow), n = [0, 0, 0, 0]; marks = marks.filter(m => time >= m.t).sort((a, b) => a.t - b.t).slice(-MARKS);
    let key = ""; for (let i = 0; i < MARKS; i++) { const m = marks[i]; if (!m) { u.uM.value[i].set(0, 0, 0, 1); u.uAge.value[i] = -1; continue; } key += [m.x, m.a, m.t, m.hard, m.chips, Math.min(F, m.x + 1.2)] + "|"; const s = strike(marks, i, key), e = time - m.t; u.uM.value[i].set(m.x, m.a, 1, s.w); u.uAge.value[i] = e; u.uQ.value[i].set(s.turn, 0, 0, s.high); u.uL.value[i] = s.far; s.C.forEach((c, j) => u.uC.value[i * FLAKES + j].set(...c));
      for (const c of s.list) { let p; if (c.end !== undefined && e >= c.end) { p = c.rest; Q.copy(c.q); let gone = false; for (let j = i + 1; j < marks.length; j++) { const o = marks[j]; if (Math.hypot(p.x - o.x, (Math.atan2(p.z, p.y) - o.a) * r) < .04) gone = true; } if (gone) continue; } else { let j = c.legs.length - 1; while (j && c.legs[j].t > e) j--; const l = c.legs[j], d = e - l.t; p = V(l.p.x + l.v.x * d, l.p.y + l.v.y * d - G / 2 * d * d, l.p.z + l.v.z * d); if (p.y < -4) continue; Q.setFromAxisAngle(c.axis, -(l.left + l.rate * (l.till - e))).premultiply(c.q); } CHIPS[c.k].setMatrixAt(n[c.k]++, M.compose(p, Q, S.setScalar(c.size))); } }
    CHIPS.forEach((m, k) => { m.count = n[k]; m.instanceMatrix.needsUpdate = true; });
    const z = Math.sin(coneAt[1]), size = clamp(cone) ** .42, H = .112 * size, W = .098 * size, y0 = top(coneAt[0], coneAt[1], F) * Math.cos(coneAt[1]) - .006, z0 = top(coneAt[0], coneAt[1], F) * z; heap.visible = cone > .002; const now = [cone, bite, F].join(); u.uP.value.set(coneAt[0], y0, z0, 0); u.uB.value.set(0, H, W, clamp(bite)); n.fill(0);
    if (now !== heap.now) { heap.now = now; if (heap.visible) for (const c of loose) { const s = clamp((cone - c.born) * 9), d = c.u * W, x = Math.cos(c.a) * d, y = Math.sin(c.a) * d; if (s <= 0) continue; let h = c.u < 1.1 ? pile(x, y, H, W) : -1; if (c.u > .9) { const a = Math.asin(clamp((z0 + y) / (r + .045), -1, 1)); h = Math.max(h, top(coneAt[0] + x, a, F) * Math.cos(a) - y0 + .1 * c.size); } if (h > bitten(x, y, H, W, bite) + .002) continue; HEAP[c.k].setMatrixAt(n[c.k]++, M.compose(V(coneAt[0] + x, y0 + h + (.25 - .5 * c.sink) * c.size, z0 + y), c.q, S.setScalar(c.size * s))); } HEAP.forEach((m, k) => { m.count = n[k]; m.instanceMatrix.needsUpdate = true; }); }
    for (const m of all.dust) m.visible = marks.some(m => time - m.t < 2.2); u.uFade.value = fade;
    for (const m of all) { const was = m.transparent; m.opacity = fade; m.transparent = fade < .999; if (was !== m.transparent) m.needsUpdate = true; } group.visible = fade > .004;
  }
  set({ marks: [{ x: 0, a: .3, t: 0 }, { x: .2, a: -.4, t: .1 }], time: .4, cone: .5 }); known.clear(); set({}); return { group, set, r, high: (x, a, grow = 1) => top(x, a, mix(-length / 2 - .3, length / 2 + 1, grow)), tip: () => V(u.uP.value.x, u.uP.value.y + u.uB.value.y, u.uP.value.z), tris: () => { let n = 0; group.traverse(o => { if (o.isMesh && o.visible) n += (o.geometry.index?.count || o.geometry.attributes.position.count) / 3 * (o.isInstancedMesh ? o.count : o.geometry.instanceCount !== undefined && o.geometry.isInstancedBufferGeometry ? o.geometry.instanceCount : 1); }); return n; } };
}
/** the piece that the raven holds in its beak, about 2 cm, its middle at the origin */
export function iceBit(env) {
  const u = { uN: { value: grains() }, uH: { value: null }, uSkin: { value: null }, uFern: { value: null } }, r = noise(23), g = new T.Group(), m = stuff(env, u, "LUMP", []), put = (n, s, p, flat) => { const o = new T.Mesh(shard(r, n, flat).scale(s, s, s), m); o.position.copy(p); o.rotation.set(r() * 6, r() * 6, r() * 6); o.castShadow = o.receiveShadow = true; g.add(o); }; g.fade = o => { m.opacity = o; m.transparent = o < .999; };
  // its body: a ball cut by flat planes, with worn edges and small steps where it broke
  const cuts = Array.from({ length: 15 }, () => [ball(r), .6 + .32 * r(), r()]), wave = (p, f) => Math.sin(p.x * f + 2 * Math.sin(p.y * f * .7 + 1)) * Math.sin(p.y * f * 1.1 + 2 * Math.sin(p.z * f * .8)) * Math.sin(p.z * f * .9 + 2 * Math.sin(p.x * f * .6 + 4));
  const on = p => { p.normalize(); let near = 9, next = 9, f = 0; for (const [n, d, w] of cuts) { const c = n.dot(p), l = c > .05 ? d / c : 9; if (l < near) { next = near; near = l; f = w; } else if (l < next) next = l; } const e = soft(.12, 0, next - near); on.white = .04 + .5 * f + .45 * e; return p.multiplyScalar(Math.min(near, 1.05) * (1 - .04 * e + (.012 + .03 * e) * wave(p, 9) + .01 * wave(p, 25))).multiply(on.size ||= V(.019, .0128, .0148)); };
  const b = new T.IcosahedronGeometry(1, 17), P = b.attributes.position, N = b.attributes.normal, F = new Float32Array(P.count), a = V(), c = V(), d = V(), x = V(), y = V(); for (let i = 0; i < P.count; i++) { d.fromBufferAttribute(P, i).normalize(); x.set(Math.abs(d.y) > .8 ? 1 : 0, Math.abs(d.y) > .8 ? 0 : 1, 0).cross(d).normalize(); y.crossVectors(d, x); a.copy(d).addScaledVector(x, .03); c.copy(d).addScaledVector(y, .03); on(a); on(c); on(d); F[i] = on.white; P.setXYZ(i, d.x, d.y, d.z); a.sub(d).cross(c.sub(d)).normalize(); N.setXYZ(i, a.x, a.y, a.z); }
  b.deleteAttribute("uv"); b.setAttribute("face", new T.BufferAttribute(F, 1)); b.setAttribute("edge", new T.BufferAttribute(new Float32Array(P.count * 4).fill(1), 4)); b.setAttribute("worn", N); const body = new T.Mesh(b, m); body.castShadow = body.receiveShadow = true; g.add(body); for (let i = 0; i < 22; i++) put(7 + i % 4, .002 + .0045 * r() ** 2, on(ball(r)).multiplyScalar(.97), [1, .6, .8]); return g;
}
