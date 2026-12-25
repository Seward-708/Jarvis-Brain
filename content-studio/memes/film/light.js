// The light of the films: skies for outdoor scenes, and the looks. A scene without "sky" and "look" never comes here, so it is drawn as always.
// Everything is counted from place and time, so any frame can be drawn alone. Nothing here comes from the internet.
import * as T from "./three.js";

const NOISE = `float h3(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float n3(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fbm(vec3 p) { float s = 0., a = .5; for (int i = 0; i < 5; i++) { s += a * n3(p); p = p * 2.03 + 7.1; a *= .5; } return s; }\n`;

// top, mid, haze: the colours of the sky from above to the horizon. sun: where it stands, seen from the thing. fill: light from the sky and from the ground. vig: how dark the corners get. pale: the picture is light, so lines get a dark edge and big words are dark
const SKY = {
  day: { back: "sky", top: "#2f7fd4", mid: "#86c3f0", haze: "#dfeef5", sun: [-.62, .8, .62], disc: "#fff6dc", key: ["#fff1d8", 3.5], fill: ["#bcdcff", "#b9a88a", 1.25], cloud: ["#ffffff", "#b4cbe0", .62], hill: "#6d93a6", expo: 1, thick: .7, ao: .85, vig: .06, pale: true },
  dusk: { back: "sky", top: "#3c4f92", mid: "#e08a72", haze: "#ffc890", sun: [-.85, .34, .35], disc: "#ffd9a0", key: ["#ffb068", 3.9], fill: ["#a9a3dc", "#a8705a", 1.35], cloud: ["#ffc39a", "#9a6b8c", .6], hill: "#8d5a78", expo: 1.05, thick: 1.25, ao: .8, vig: .12 },
  night: { back: "sky", top: "#0c1a40", mid: "#24447c", haze: "#4a6c9c", sun: [.6, .8, .6], disc: "#e8f0ff", key: ["#c3d6ff", 2.5], fill: ["#6f94dc", "#2a3656", 1.15], cloud: ["#6f8ab8", "#2c4270", .45], hill: "#1f3560", stars: 1, expo: 1.1, thick: 1, ao: .8, vig: .2 },
  space: { back: "glow", top: "#040a1a", mid: "#0e2a58", haze: "#2f6cb8", sun: [-.75, 1.05, .8], key: ["#fff0dc", 4.1], fill: ["#a8c8ff", "#20406e", 1.1], rim: ["#7fb4ff", 3.2], stars: .9, expo: 1.12, ao: .9, vig: .22 },      // up there: stars, no haze, a hard sun
};
const LOOK = {
  strong: { back: "glow", top: "#050d20", mid: "#123a74", haze: "#3f86d8", sun: [-.75, 1.05, .8], key: ["#fff0dc", 4.1], fill: ["#a8c8ff", "#20406e", 1.1], rim: ["#7fb4ff", 3.2], expo: 1.12, ao: .9, blur: 0, vig: .22 },
  bright: { back: "paper", top: "#a5d6ea", mid: "#eaf7fb", haze: "#eaf7fb", ink: "#2f86ad", sun: [-.62, 1.0, .95], key: ["#fff6e6", 3.1], fill: ["#eef8ff", "#d8c8a8", 1.0], rim: ["#ffffff", 1.2], expo: 1.04, ao: .95, blur: 0, vig: .05, pale: true },
  macro: { back: "warm", top: "#6b3a1c", mid: "#e09a55", haze: "#ffdca6", sun: [-.8, .75, .5], key: ["#ffdba6", 4.2], fill: ["#ffe6c4", "#a8824a", 1.2], rim: ["#9fd0ff", 4.2], expo: 1.12, thick: .5, ao: 1, blur: .6, dust: 1, rough: 1, vig: .18 },
};
export const air = q => q?.type !== "scene" ? null : LOOK[q.look] && !(q.sky && q.look === "bright") ? { ...LOOK[q.look], ...(q.sky ? { ...SKY[q.sky], ao: LOOK[q.look].ao, blur: LOOK[q.look].blur, rough: LOOK[q.look].rough, dust: LOOK[q.look].dust } : {}) } : SKY[q.sky] || null;

const col = h => new T.Color(h), dirOf = v => new T.Vector3(...v).normalize();
const BACK = `varying vec3 vD; uniform vec3 top, mid, haze, sun, disc, cl, cs, hill; uniform float cloud, stars, kind, far, uT;\n${NOISE}
float dots(vec3 d) { if (stars <= 0.) return 0.; vec3 g = d * 90., i = floor(g); float h = h3(i + 3.); vec3 o = i + .5 + .3 * (vec3(h3(i + 9.), h3(i + 17.), h3(i + 29.)) - .5); return stars * step(.955, h) * smoothstep(.16 + .2 * h3(i + 5.), 0., length(g - o)) * (.4 + h3(i + 7.)); }
vec3 heaven(vec3 d) {
  float y = d.y; vec3 c = mix(haze, mid, smoothstep(0., .26, y)); c = mix(c, top, smoothstep(.12, .75, y));
  if (kind > 1.5) { c = mix(top, mid, smoothstep(-.9, .2, y)); c = mix(c, haze, pow(max(0., dot(d, normalize(sun * vec3(1., .5, -1.)))), 3.)); return c + dots(d); }
  if (kind > .5) { return mix(top, mid, smoothstep(-.6, .5, y)); }
  float s = max(0., dot(d, sun)); c += disc * (.32 * pow(s, 6.) + .5 * pow(s, 90.)) * (1. - .5 * stars);
  if (stars > 0.) { c += dots(d) * smoothstep(.02, .3, y); }
  if (cloud > 0. && y > -.02) { float a = atan(d.x, -d.z); vec3 p = vec3(a * 2.1 + uT * .006, y * 5.4, 3.); float f = fbm(p) + .16 * fbm(p * 4.3) - .08, u = fbm(p + vec3(sun.x * .1, .14, 0.)); float m = smoothstep(1. - cloud, 1.13 - cloud, f + .1 * smoothstep(.34, .1, y)) * smoothstep(.015, .11, y) * smoothstep(1., .45, y); c = mix(c, mix(cl, cs, clamp((u - f) * 3.4 + .55, 0., 1.)), m * .93); }
  if (far > 0.) for (int k = 0; k < 3; k++) { float w = float(k), a = atan(d.x, -d.z) * 1.; float hi = far * (.115 - .03 * w) * (.35 + fbm(vec3(a * (far > 1.5 ? 3.6 : 2.) + w * 9., w * 4., 1.)) + (far > 1.5 ? .5 * abs(n3(vec3(a * 9. + w * 7., 2., 1.)) - .5) : 0.)) * .8; c = mix(c, mix(haze, hill, .22 + .2 * w), smoothstep(-.0012, .0012, hi - y)); }
  return mix(c, haze, smoothstep(.012, -.01, y));
}
void main() { gl_FragColor = vec4(heaven(normalize(vD)), 0.); }`;
function dome(A, q) {
  const sun = dirOf(q.light || A.sun), c = A.cloud || ["#ffffff", "#ffffff", 0], u = { top: { value: col(A.top) }, mid: { value: col(A.mid) }, haze: { value: col(A.haze) }, sun: { value: sun }, disc: { value: col(A.disc || "#ffffff") }, cl: { value: col(c[0]) }, cs: { value: col(c[1]) }, hill: { value: col(A.hill || A.haze) }, cloud: { value: q.clouds ?? c[2] }, stars: { value: A.stars || (q.stars ? .8 : 0) }, kind: { value: { sky: 0, paper: 1, glow: 2, warm: 2 }[A.back] }, far: { value: { hills: 1, mountains: 2 }[q.far] || 0 }, uT: { value: 0 } };
  const m = new T.Mesh(new T.SphereGeometry(1, 48, 32), new T.ShaderMaterial({ uniforms: u, side: 1, depthWrite: false, vertexShader: "varying vec3 vD; void main() { vD = position; gl_Position = (projectionMatrix * vec4(mat3(viewMatrix) * position, 1.)).xyww; }", fragmentShader: BACK }));
  m.frustumCulled = false; m.renderOrder = -20; m.u = u; return m;
}
const envs = new Map();
/** what shines back in metal, glass and water: the same sky, and lamps in a studio */
export function mirrored(gl, q) {
  const A = { ...air(q), ...(air(q).back === "paper" ? { mid: "#8fb4c6", top: "#5f8ba3" } : {}) }, key = JSON.stringify([q.look, q.sky, q.light]); if (envs.has(key)) return envs.get(key);
  const s = new T.Scene(), d = dome({ ...A }, { ...q, far: "none" }); d.material.depthTest = false; d.material.fragmentShader = BACK.replace("0.); }", "1.); }"); d.scale.setScalar(50); d.material.vertexShader = "varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }"; s.add(d);
  const p = (x, y, z, w, h, c, k) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: col(c).multiplyScalar(k), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  if (A.back === "sky") { const g = new T.Mesh(new T.CircleGeometry(60, 32), new T.MeshBasicMaterial({ color: col(A.fill[1]).multiplyScalar(.8) })); g.rotation.x = -Math.PI / 2; g.position.y = -4; s.add(g); const v = dirOf(q.light || A.sun).multiplyScalar(14); p(v.x, v.y, v.z, 3, 3, A.key[0], 14); }
  if (A.back === "glow") { p(-9, 5, 7, 3, 13, 0xe4eeff, 10); p(9, 4, 6, 2, 12, 0xffdcb0, 8); p(0, 12, -1, 13, 6, 0xd4e4ff, 5); p(8, 2, -10, 2, 9, 0x66a4ff, 3); p(-9, 0, -8, 1.6, 10, 0x4f8cf0, 3); p(0, -9, 3, 14, 8, 0x1d4a8c, 1.6); }
  if (A.back === "paper") { p(-9, 6, 8, 5, 13, 0xffffff, 3.4); p(10, 3, 5, 3, 12, 0xffffff, 2.4); p(0, 12, 0, 12, 8, 0xffffff, 2.4); p(-3.2, 1, 12, 1.6, 16, 0x24384e, .5); p(6, 0, 12, 2.4, 16, 0x24384e, .5); p(-12, 0, -3, 3, 14, 0x2b4660, .5); p(12, 0, -4, 3, 14, 0x2b4660, .5); }
  if (A.back === "warm") { p(-9, 5, 7, 4, 10, 0xffe6b8, 9); p(10, 2, 3, 2, 14, 0x86bdff, 7); p(2, 2, -12, 16, 4, 0xffc684, 5); p(5, -2, 11, 5, 9, 0x2a1408, .6); p(0, 12, 0, 12, 6, 0xffd9a4, 2.5); p(0, -9, 3, 14, 8, 0x7a3e1c, 1.4); }
  const e = new T.PMREMGenerator(gl).fromScene(s, .02).texture; envs.set(key, e); return e;
}

// --- surfaces: small unevenness that a real surface has. The first text is its height at P, the second changes the colour and the shine. see(k): fine things fade before they get smaller than a point of the picture
const BUMP = `float px; float see(float k) { return 1. - smoothstep(.25, .8, px * k); }\nvec3 bumped(vec3 n, float h, float hx, float hy) { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition), r1 = cross(dy, n), r2 = cross(n, dx); float det = dot(dx, r1); return normalize(abs(det) * n - sign(det) * ((hx - h) * r1 + (hy - h) * r2)); }\n`;
const SURFACE = {
  rock: [`float w = fbm(P * .55), s = n3(vec3((P.y * 1.7 + 2.2 * w + .3 * P.x) * 2.6, 2., 1.)), c = smoothstep(.03, 0., abs(fbm(P * vec3(.9, .35, .9)) - .47)); return .6 * fbm(P * 2.1) + .22 * s + .12 * fbm(P * 9.) * see(20.) - .16 * c;`, `float w = fbm(P * .55), s = n3(vec3((P.y * 1.7 + 2.2 * w + .3 * P.x) * 2.6, 2., 1.)), c = smoothstep(.03, 0., abs(fbm(P * vec3(.9, .35, .9)) - .47)); diffuseColor.rgb *= mix(vec3(.74, .72, .74), vec3(1.42, 1.24, 1.02), s) * (.74 + .6 * fbm(P * 1.3)) * (1. - .5 * c);`],
  concrete: [`return .006 * fbm(P * 14.) * see(28.) + .012 * fbm(P * 3.);`, `diffuseColor.rgb *= .84 + .32 * fbm(P * vec3(1.6, .5, 1.6)); diffuseColor.rgb *= 1. - .12 * smoothstep(.5, .75, fbm(P * vec3(5., .5, 5.) + 3.));`],
  grass: [`return .06 * fbm(P * 16.) * see(30.) + .1 * fbm(P);`, `diffuseColor.rgb *= mix(vec3(.78, .86, .6), vec3(1.25, 1.16, .9), fbm(P * .5)) * (.72 + .56 * mix(.5, fbm(P * 16.), see(30.)));`],
  sand: [`float q = P.x * 5. + 3. * fbm(P * .7); return .03 * sin(q) * see(5.) + .03 * fbm(P * 14.) * see(28.);`, `diffuseColor.rgb *= .84 + .34 * fbm(P * 1.1) + .05 * sin(P.x * 5. + 3. * fbm(P * .7)) * see(5.);`],
  snow: [`return .3 * fbm(P * 1.2);`, `diffuseColor.rgb *= .95 + .08 * fbm(P * 2.);`],
  wood: [`return .02 * fbm(P * vec3(1.2, 9., 9.)) * see(18.);`, `diffuseColor.rgb *= .7 + .65 * fbm(P * vec3(1.2, 9., 9.));`],
  foil: [`vec3 z = P * uS + .6 * n3(P * uS * .7); float a = n3(z), b = n3(z * 2.3 + 5.), c = n3(z * 5.1 + 2.); return (.5 * abs(a - .5) + .24 * abs(b - .5) + .07 * abs(c - .5) * see(uS * 5.)) / uS;`, `roughnessFactor = clamp(roughnessFactor + .2 * (n3(P * uS * 2.) - .5), .12, 1.);`],
  solar: ["", `vec3 z = P * uS; vec2 q = abs(N0.z) > .7 ? z.xy : abs(N0.y) > .7 ? z.xz : z.zy; vec2 c = fract(q), w = fwidth(q); vec2 e = min(c, 1. - c); float gap = 1. - smoothstep(.022, .022 + max(w.x, w.y) * 1.2, min(e.x, e.y)), wire = (1. - smoothstep(0., max(.02, w.y * 5.), abs(fract(q.y * 5.) - .5) - .02)) * see(uS * 5.); float h = h3(vec3(floor(q), 2.)); diffuseColor.rgb = mix(diffuseColor.rgb * (.7 + .7 * h), vec3(.52, .64, .78), max(gap, wire * .22)); roughnessFactor = mix(roughnessFactor + .1 * h, .5, gap);`],
  brushed: [`vec3 z = P * uS; return .0006 * n3(vec3(z.x * 2., z.y * 40., z.z * 2.)) * see(uS * 40.) / uS;`, `roughnessFactor = clamp(roughnessFactor * (.86 + .4 * fbm(P * uS * 2.)), .04, 1.);`],
  rough: [`vec3 z = P * uS; float pit = smoothstep(.62, .78, n3(z * 6. + 4.)), scr = smoothstep(.86, 1., n3(vec3(z.x * 3. + z.z * 30., z.y * 30., z.z * 2. - z.x * 1.3))); float turned = abs(vN0.y) > .7 ? sin(length(P.xz) * uS * 26.) * see(uS * 13.) : 0.; return (.035 * fbm(z * 2.) + .006 * fbm(z * 14.) * see(uS * 28.) - .02 * pit + .006 * scr * see(uS * 30.) + .0075 * turned) / uS;`, `vec3 z = P * uS; float f = fbm(z * 3.), pit = smoothstep(.62, .78, n3(z * 6. + 4.)), scr = smoothstep(.86, 1., n3(vec3(z.x * 3. + z.z * 30., z.y * 30., z.z * 2. - z.x * 1.3))) * see(uS * 30.); diffuseColor.rgb *= (.8 + .4 * f) * (1. - .3 * pit) * (1. + .35 * scr); roughnessFactor = clamp(roughnessFactor + .22 * (f - .4) + .2 * pit, .05, 1.);`],
};
const OUT = { rock: [0x9a8470, .95], concrete: [0xc2bcb0, .9], grass: [0x5f9440, .95], sand: [0xdcc08c, .95], snow: [0xf2f6fa, .7], wood: [0xa8713f, .65], water: [0x0e5f78, .07], foil: [0xe8a22c, .4], solar: [0x173a86, .22], white: [0xf1f0ec, .45], steel: [0xaab4c2, .3], dark: [0x2a3a54, .5], orange: [0xe0702a, .6], copper: [0xd07a42, .28] };
/** a material of the kit gets the light and the unevenness of a look or a sky */
export function dress(x, name, q, size, u) {
  const A = air(q), o = OUT[name]; if (!A || !x.isMeshStandardMaterial) return x;
  if (o) { x.color.set(o[0]); x.roughness = o[1]; } x.envMapIntensity = name === "water" ? 1 : name === "foil" ? (A.back === "glow" ? .5 : .8) : x.metalness > .5 ? 1 : A.back === "sky" ? .5 : .7;
  if (name === "water") { x.metalness = 0; const c = [q.camera].flat()[0]; sea(x, A, Math.hypot(...c.eye.map((v, i) => v - c.look[i])) || 1, u); return x; }
  const metal = ["steel", "brass", "silver", "copper", "gold", "dark", "grey", "black", "white", "orange"].includes(name), kind = SURFACE[name] ? name : metal ? (A.rough && size > 4 ? "rough" : x.metalness > .5 ? "brushed" : "") : ""; if (!kind) return x;
  const [high, tint] = SURFACE[kind], S = { value: { solar: 6, foil: 9, rough: 9 }[kind] / Math.max(.001, size) || 6 / Math.max(.001, size) }; if (q.grain && size > 4 && (kind === "rough" || kind === "foil")) S.value = q.grain;
  x.customProgramCacheKey = () => "light-" + kind;
  x.onBeforeCompile = s => { s.uniforms.uS = S; s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vP, vN0;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvP = position; vN0 = normal;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vP, vN0; uniform float uS;\n" + NOISE + BUMP + (high ? `float high(vec3 P) { ${high} }\n` : "")).replace("#include <roughnessmap_fragment>", `#include <roughnessmap_fragment>\npx = max(length(dFdx(vP)), length(dFdy(vP))); { vec3 P = vP, N0 = vN0; ${tint} }`).replace("#include <normal_fragment_maps>", "#include <normal_fragment_maps>\n" + (high ? "normal = bumped(normal, high(vP), high(vP + dFdx(vP)), high(vP + dFdy(vP)));" : "")); };
  return x;
}
/** open water: long and short waves that get calmer far away, clear green where one looks down into it, and the sky where one looks along it */
function sea(x, A, size, u) {
  Object.assign(u, { uT: { value: 0 }, uK: { value: 14 / size } }); x.userData.u = u; x.customProgramCacheKey = () => "light-sea";
  const up = { value: col(A.stars ? "#1b5a86" : "#2fb0b4") };
  x.onBeforeCompile = s => { Object.assign(s.uniforms, u, { uUp: up }); s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vW;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.)).xyz;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vW; uniform float uT, uK; uniform vec3 uUp;\n" + NOISE).replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
      { vec3 up = (viewMatrix * vec4(0., 1., 0., 0.)).xyz; float f = smoothstep(.6, .95, dot(normal, up)); vec2 q = vW.xz * uK, g = vec2(0.); q += .8 * vec2(n3(vec3(q * .35, uT * .1)), n3(vec3(q * .35 + 9., uT * .1)));
        for (int i = 0; i < 9; i++) { float n = float(i), a = n * 2.4 + .4, k = .55 * pow(1.52, n); vec2 d = vec2(cos(a), sin(a)); float p = dot(q, d) * k; g += d * cos(p + uT * (.7 + .3 * n) + a * 3.) * (1. - smoothstep(.5, 2.2, fwidth(p))) * (i < 3 ? .8 : 1.); }
        g += 1.6 * (vec2(n3(vec3(q * 5., uT * .7)), n3(vec3(q * 5. + 31., uT * .7))) - .5) * (1. - smoothstep(.1, .5, fwidth(q.x * 5.)));
        normal = normalize(normal + (viewMatrix * vec4(-g.x, 0., -g.y, 0.)).xyz * f * .065); float look = max(0., dot(normal, normalize(vViewPosition))); diffuseColor.rgb = mix(diffuseColor.rgb, uUp, .6 * look * look + .1 * clamp(g.x, 0., 1.)); }`); };
}

/** the soft shine around a lamp */
let shineOf = null;
export function halo(color) {
  if (!shineOf) { const q = new OffscreenCanvas(128, 128), x = q.getContext("2d"), r = x.createRadialGradient(64, 64, 6, 64, 64, 64); for (const [u, a] of [[0, .6], [.18, .36], [.45, .08], [1, 0]]) r.addColorStop(u, `rgba(255,255,255,${a})`); x.fillStyle = r; x.fillRect(0, 0, 128, 128); shineOf = new T.CanvasTexture(q); }
  const o = new T.Sprite(new T.SpriteMaterial({ map: shineOf, color, blending: T.AdditiveBlending, transparent: true, depthWrite: false })), v = new T.Vector3(), c = new T.Vector3();
  o.onBeforeRender = (_, __, cam) => { v.setFromMatrixPosition(o.matrixWorld); c.setFromMatrixPosition(cam.matrixWorld).sub(v).setLength(Math.min(o.scale.x * .95, .4 * c.length())); o.matrixWorld.setPosition(v.add(c)); };      // in front of the thing on which the lamp sits, or its wall cuts the shine
  return o;
}
// --- millimeter paper: the room of the bright look. A wall behind the thing and a floor, one sheet bent softly between them
function paper(A, q) {
  const c = q.camera[0], all = q.camera, mid = all.reduce((s, k) => [s[0] + k.eye[0] - k.look[0], s[1] + k.eye[2] - k.look[2]], [0, 0]), l = Math.hypot(...mid) || 1, back = [-mid[0] / l, -mid[1] / l], side = [-back[1], back[0]], D = Math.hypot(...c.eye.map((v, i) => v - c.look[i]));
  const far = (q.wall ?? .55) * D, R = D * .45, floor = q.floor, P = [], uv = [], I = [], L = 60 * D, prof = [];
  if (floor === undefined) prof.push([far, c.look[1] - L, -L], [far, c.look[1] + L, L]); else { prof.push([-L, floor, 0], [far - R, floor, L + far - R]); for (let i = 1; i <= 24; i++) { const a = i / 24 * Math.PI / 2; prof.push([far - R + R * Math.sin(a), floor + R * (1 - Math.cos(a)), L + far - R + R * a]); } prof.push([far, floor + L, prof.at(-1)[2] + L - R]); }
  for (const [z, y, s] of prof) for (const x of [-L, L]) { P.push(c.look[0] + back[0] * z + side[0] * x, y, c.look[2] + back[1] * z + side[1] * x); uv.push(x, s); }
  for (let i = 0; i + 1 < prof.length; i++) { const b = i * 2; I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new T.Float32BufferAttribute(uv, 2)); g.setIndex(I); g.computeVertexNormals();
  const u = { mm: { value: D * .0125 }, ink: { value: col(A.ink) }, a: { value: col(A.mid) }, b: { value: col(A.top) }, mitte: { value: new T.Vector3(...c.look) }, D: { value: D } };
  const sheet = new T.Mesh(g, new T.ShaderMaterial({ uniforms: u, side: 2, vertexShader: "varying vec2 vU; varying vec3 vW; void main() { vU = uv; vW = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }",
    fragmentShader: `varying vec2 vU; varying vec3 vW; uniform float mm, D; uniform vec3 ink, a, b, mitte;
      float net(vec2 p, float w) { vec2 f = fwidth(p), d = abs(fract(p - .5) - .5) / f; float o = 1. - smoothstep(w - .5, w + .7, min(d.x, d.y)); return o * (1. - smoothstep(.12, .42, max(f.x, f.y))); }
      void main() { vec2 p = vU / mm; vec3 c = mix(a, b, smoothstep(.1, 1.3, length(vW - mitte) / D)); float l = max(max(.17 * net(p, .4), .3 * net(p / 5., .7)), .62 * net(p / 10., 1.2)); gl_FragColor = vec4(mix(c, ink, l), 0.); }` }));
  const shade = new T.Mesh(g, new T.ShadowMaterial({ color: col("#1d3650"), opacity: .34, side: 2 })); shade.receiveShadow = true; shade.renderOrder = -1; shade.material.polygonOffset = true; shade.material.polygonOffsetFactor = -1; shade.material.polygonOffsetUnits = -2; sheet.renderOrder = -10;
  return [sheet, shade];
}
/** the room around the things of a scene: background, ground and lamps. material: the materials of the kit */
export function room(q, sc, material) {
  const A = air(q), d = dome(A, q), key = new T.DirectionalLight(col(A.key[0]), A.key[1]), warm = new T.DirectionalLight(0xffffff, 0), rim = new T.DirectionalLight(col(A.rim?.[0] || "#ffffff"), A.rim?.[1] || 0); sc.add(d);
  if (A.back === "paper") sc.add(...paper(A, q));
  sc.add(new T.HemisphereLight(col(A.fill[0]), col(A.fill[1]), A.fill[2] * 1.15));
  if (q.floor !== undefined && A.back !== "paper") { const name = q.ground || (A.back === "sky" ? "concrete" : "dark"), m = new T.Mesh(new T.CircleGeometry(6000, 96), material(name, 60)); m.geometry.rotateX(-Math.PI / 2); m.position.y = q.floor - .003; m.receiveShadow = true; m.ground = m.material.userData.u; sc.add(m); d.ground = m; }
  if (A.back === "paper") key.shadow.mapSize.set(1536, 1536); key.shadow.radius = A.back === "paper" ? 7 : 5; return { A, dome: d, key, warm, rim };
}

// --- the last step: soft shade in corners, haze far away, blur outside of the sharp part, clear colours
const FULL = "varying vec2 v; void main() { v = uv; gl_Position = vec4(position.xy, 0., 1.); }", DEEP = `uniform sampler2D tD; uniform float near, far, tanY, asp; varying vec2 v; float deep(vec2 u) { float d = texture2D(tD, u).x; return near * far / (far - (far - near) * d); } vec3 spot(vec2 u, float z) { return vec3((u * 2. - 1.) * vec2(asp, 1.) * tanY * z, -z); }\n`;
let F = null;
function studio() {
  if (F) return F; const pass = (fragmentShader, names) => { const uniforms = {}; for (const n of names) uniforms[n] = { value: null }; return new T.ShaderMaterial({ uniforms, vertexShader: FULL, fragmentShader, depthTest: false, depthWrite: false }); }, base = ["tD", "near", "far", "tanY", "asp"];
  F = { cam: new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), sc: new T.Scene(), quad: new T.Mesh(new T.PlaneGeometry(2, 2)),
    // c: the middle of a point of the big picture. This pass is half as wide, so v lies exactly between two points, and the rounding would draw stripes on flat things
    shade: pass(DEEP + `uniform float R; uniform vec2 px; void main() { vec2 c = (floor(v / px + .25) + .5) * px; float z = deep(c); if (z > far * .9) { gl_FragColor = vec4(1.); return; } vec3 p = spot(c, z), a = spot(c + vec2(px.x, 0.), deep(c + vec2(px.x, 0.))) - p, a2 = p - spot(c - vec2(px.x, 0.), deep(c - vec2(px.x, 0.))), b = spot(c + vec2(0., px.y), deep(c + vec2(0., px.y))) - p, b2 = p - spot(c - vec2(0., px.y), deep(c - vec2(0., px.y))); vec3 n = normalize(cross(abs(a.z) < abs(a2.z) ? a : a2, abs(b.z) < abs(b2.z) ? b : b2));
      float r = min(.12, R / (2. * tanY * z)), o = 0., turn = 6.2832 * fract(52.9829 * fract(dot(gl_FragCoord.xy, vec2(.06711, .00584)))); for (int i = 0; i < 16; i++) { float k = (float(i) + .5) / 16., t = turn + float(i) * 2.39996; vec2 u = c + vec2(cos(t) / asp, sin(t)) * r * k; vec3 q = spot(u, deep(u)) - p; float l = length(q) + 1e-6; o += max(0., dot(q / l, n) - .08) * smoothstep(R * 1.6, R * .2, l); } gl_FragColor = vec4(vec3(clamp(1. - o / 16. * 2.1, 0., 1.)), 1.); }`, [...base, "R", "px"]),
    tone: pass(DEEP + `uniform sampler2D tC, tA; uniform vec3 haze; uniform vec2 px; uniform float expo, ao, thick, dist, focus, blur, fin, on, behind;
      vec3 clear(vec3 c) { float x = min(c.r, min(c.g, c.b)), o = x < .08 ? x - 6.25 * x * x : .04; c -= o; float p = max(c.r, max(c.g, c.b)); if (p < .76) return c; float d = .24, n = 1. - d * d / (p + d - .76); c *= n / p; return mix(vec3(n), c, 1. / (.15 * (p - n) + 1.)); }
      void main() { vec4 c = texture2D(tC, v); float z = deep(v), s = 0., w = 0.; for (int x = -2; x < 2; x++) for (int y = -2; y < 2; y++) { vec2 u = v + (vec2(float(x), float(y)) + .5) * px * 2.; float k = exp(-abs(deep(u) - z) / (.03 * z)) + 1e-4; s += k * texture2D(tA, u).r; w += k; } float a = mix(1., s / w, ao); a = mix(a, 1., smoothstep(.6, 2.5, max(c.r, c.g) * c.a));
        vec3 k = mix(c.rgb * mix(1., a, .6), clear(c.rgb * expo * mix(vec3(a), sqrt(vec3(a)), c.rgb)), clamp(c.a, 0., 1.)); if (thick > 0. && z < far * .9) k = mix(k, haze, 1. - exp(-pow(z / (dist * 9. / thick), 1.5)));
        k = mix(k * vec3(.16, .26, .52), k, on);
        float o = clamp(blur * abs(z - focus) / z * (z < focus ? .9 : 1.), 0., 1.); if (behind > .5 && z > focus) o = -o; gl_FragColor = vec4(k, o); if (fin > .5) { gl_FragColor = linearToOutputTexel(vec4(k, 1.)); } }`, [...base, "tC", "tA", "haze", "px", "expo", "ao", "thick", "dist", "focus", "blur", "fin", "on", "behind"]),
    lens: pass(`uniform sampler2D tC; uniform vec2 px; uniform float rad; varying vec2 v; void main() { vec4 m = texture2D(tC, v); vec3 s = vec3(0.); float w = 0., c = 0., turn = 0.; for (int i = 0; i < 48; i++) { float k = sqrt((float(i) + .5) / 48.), t = float(i) * 2.39996 ; vec4 q = texture2D(tC, v + vec2(cos(t), sin(t)) * k * rad * px); if (q.a < 0.) q.a = min(-q.a, abs(m.a) + .04); float in_ = smoothstep(k - .12, k + .04, q.a); float hot = 1. + 4. * smoothstep(.75, 1., max(q.r, q.g)); s += q.rgb * in_ * hot; w += in_ * hot; c += in_; } gl_FragColor = vec4(w > 0. ? s / w : m.rgb, c / 48.); }`, ["tC", "px", "rad"]),
    join: pass(`uniform sampler2D tC, tB; varying vec2 v; void main() { vec4 a = texture2D(tC, v), b = texture2D(tB, v); float k = max(smoothstep(.02, .14, abs(a.a)), smoothstep(.1, .5, b.a)); gl_FragColor = linearToOutputTexel(vec4(mix(a.rgb, b.rgb, k), 1.)); }`, ["tC", "tB"]) };
  F.quad.frustumCulled = false; F.sc.add(F.quad); return F;
}
/** how bright the light of the scene is now: 1 as always, 0 almost dark and blue */
const lamps = (q, t) => (q.lamps || []).reduce((a, m) => { const k = Math.min(1, Math.max(0, (t - m.at) / (m.for || .6))); return a + (m.to - a) * k * k * (3 - 2 * k); }, 1);
/** draws the scene on the canvas of gl */
export function shine(gl, w, q, t, dist, W, H) {
  const f = studio(), A = w.air.A, v = w.cam, soft = q.focus ?? A.blur ?? 0; w.air.dome.u.uT.value = t; if (w.air.dome.ground) { const g = w.air.dome.ground; if (g.ground) g.ground.uT.value = t; }
  if (f.W !== W || f.H !== H) { for (const k of ["all", "sh", "col", "low"]) f[k]?.dispose(); const o = { type: T.HalfFloatType }; f.all = new T.WebGLRenderTarget(W, H, { ...o, samples: 4, depthTexture: new T.DepthTexture(W, H, T.FloatType) }); f.sh = new T.WebGLRenderTarget(W >> 1, H >> 1, { depthBuffer: false }); f.col = new T.WebGLRenderTarget(W, H, { ...o, depthBuffer: false }); f.low = new T.WebGLRenderTarget(W >> 1, H >> 1, { ...o, depthBuffer: false }); f.W = W; f.H = H; }
  const go = (m, to, u) => { for (const k in u) if (m.uniforms[k]) m.uniforms[k].value = u[k]; f.quad.material = m; gl.setRenderTarget(to); gl.render(f.sc, f.cam); };
  gl.setClearColor(0x000000, 0); gl.setRenderTarget(f.all); gl.clear(); gl.render(w.sc, v);
  const u = { tD: f.all.depthTexture, tC: f.all.texture, near: v.near, far: v.far, tanY: Math.tan(v.fov * Math.PI / 360), asp: v.aspect, px: new T.Vector2(1 / W, 1 / H), R: dist * (q.look === "macro" ? .09 : .055) };
  go(f.shade, f.sh, u); go(f.tone, soft ? f.col : null, { ...u, tA: f.sh.texture, haze: w.air.haze ||= col(A.haze), expo: A.expo, ao: A.ao, thick: A.thick || 0, dist: w.air.dist ||= dist, focus: dist, on: lamps(q, t), blur: soft * 1.15, fin: soft ? 0 : 1, behind: w.wild ? 1 : 0 });      // behind: what is far away and soft does not run over a black bird before it
  if (soft) { go(f.lens, f.low, { tC: f.col.texture, px: new T.Vector2(1 / W, 1 / H), rad: H * .024 }); go(f.join, null, { tC: f.col.texture, tB: f.low.texture }); }
  gl.setRenderTarget(null);
}
/** dust that floats in the light, some of it near and soft, some far and sharp. Drawn on the finished picture */
const DUST = (() => { let s = 5; const r = () => (s = s * 16807 % 2147483647) / 2147483647; return Array.from({ length: 170 }, () => [r() * 2 - 1, r() * 2 - 1, r(), r(), r() * 6.28]); })();
export function dust(g, w, q, t, dist, W, H) {
  const k = (w.air.A.dust || 0) * (q.dust ?? 1); if (!k) return; const v = w.cam, p = new T.Vector3(), tan = Math.tan(v.fov * Math.PI / 360), wrap = x => ((x + 1) % 2 + 2) % 2 - 1; g.save(); g.globalCompositeOperation = "lighter";
  const right = new T.Vector3().setFromMatrixColumn(v.matrixWorld, 0), up = new T.Vector3().setFromMatrixColumn(v.matrixWorld, 1), D = w.air.dist || dist;
  for (const [x, y, z, a, f] of DUST) { const deep = D * (.18 + 2.2 * z * z), half = deep * tan, X = wrap(x - right.dot(v.position) / (half * v.aspect * 1.2) + .03 * Math.sin(t * .5 + f) + t * .012), Y = wrap(y - up.dot(v.position) / (half * 1.2) + .02 * Math.cos(t * .4 + f * 2) - t * .008);
    const c = Math.abs(deep - D) / deep, r = H * (.0011 * (.5 + a) * D / deep + .009 * Math.min(1.6, c)), o = k * Math.min(.85, .2 + .6 * a) / (1 + (r / (H * .0028)) ** 1.5) * (.6 + .4 * Math.sin(t * 1.7 + f * 3)); const sx = (X * 1.2 + 1) / 2 * W, sy = (Y * 1.2 + 1) / 2 * H, G = g.createRadialGradient(sx, sy, 0, sx, sy, r); G.addColorStop(0, `rgba(255,226,170,${o})`); G.addColorStop(.7, `rgba(255,214,150,${o * .75})`); G.addColorStop(1, "rgba(255,200,130,0)"); g.fillStyle = G; g.fillRect(sx - r, sy - r, 2 * r, 2 * r); }
  g.restore();
}
