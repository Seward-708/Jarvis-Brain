// The raven: a smooth body that bends along one spine, under several thousand real feathers in rows.
// It stands at the origin with its feet on y = 0 and looks to +z. Its own right side is -x. 1 = from the tip of the beak to the end of the tail.
import * as T from "./three.js";

const { sin, cos, min, max, abs, sqrt, PI, floor, hypot, exp, atan2, round, sign } = Math, RAD = PI / 180;
const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), clamp = (x, a = 0, b = 1) => min(b, max(a, x)), mix = (a, b, k) => a + (b - a) * k, soft = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const random = seed => () => (seed = seed * 16807 % 2147483647) / 2147483647;
/** a row of a table at x, smooth between the rows. The first number of each row is its place */
function row(tab, x) {
  let i = 0; while (i < tab.length - 2 && tab[i + 1][0] < x) i++; const a = tab[max(0, i - 1)], b = tab[i], c = tab[i + 1], d = tab[min(tab.length - 1, i + 2)], u = clamp((x - b[0]) / (c[0] - b[0]));
  return b.map((_, k) => { const m = (c[k] - a[k]) / (c[0] - a[0]) * (c[0] - b[0]), n = (d[k] - b[k]) / (d[0] - b[0]) * (c[0] - b[0]), u2 = u * u, u3 = u2 * u; return k ? (2 * u3 - 3 * u2 + 1) * b[k] + (u3 - 2 * u2 + u) * m + (3 * u2 - 2 * u3) * c[k] + (u3 - u2) * n : x; });
}

// --- the measures ---
// trunk: z from the tail to the chest, height of its middle, how far the ring leans back, half width, up, down. The hip is at 0
const TRUNK = [[-.205, .0235, -6, .022, .015, .018], [-.185, .0212, -7, .032, .021, .028], [-.15, .0163, -8, .048, .034, .046], [-.1, .0088, -8, .061, .05, .07], [-.04, .0015, -5, .071, .064, .09], [.02, 0, 3, .077, .072, .098], [.07, .006, 13, .081, .077, .097], [.11, .019, 25, .081, .077, .092], [.14, .036, 36, .076, .072, .084]];
// face: z, middle, half width, up, down. The middle of the skull is at 0. The forehead is long and flat and runs onto the beak without a step
const FACE = [[-.004, 0, .0448, .0418, .0468], [.014, 0, .0412, .0414, .0424], [.032, -.0005, .0348, .0396, .0376], [.048, -.001, .0280, .0364, .0334], [.060, -.0015, .0226, .0334, .0300], [.069, -.002, .0165, .0272, .0245]];
// back of the head: its rings turn around the corner of the jaw, from the ears (0) to the neck (1), so it stays round wherever the neck comes from. Distance from the corner, half width, up, down
const NAPE = [[0, .056, .0448, .0418, .0468], [.2, .0568, .0462, .0452, .0476], [.4, .0577, .0476, .0464, .0488], [.7, .059, .0508, .0474, .0525], [1, .06, .0555, .0500, .0565]], JAW = [-.056, -.004];
const BIG = 1.1, NR = [26, 18, 22], NS = NR[0] + NR[1] + NR[2], NT = 36, HIP = [0, .262, -.022], LEAN = .45, SKULL = [0, .122, .1], NOD = .07;
// feathers: place (0 tail, 1 chest, 2 head, 3 beak), then for the back, the side and the belly: length, width, how far they stand up, shine, how pointed
const PLUME = [
  [0, .125, .042, .03, .9, .1, .1, .038, .05, .7, .1, .1, .034, .08, .4, .2],
  [.25, .085, .038, .05, 1, 0, .072, .034, .09, .6, 0, .082, .034, .13, .42, .15],
  [.5, .064, .034, .08, 1, 0, .066, .033, .1, .6, 0, .072, .032, .15, .48, .1],
  [.8, .054, .03, .09, 1, 0, .054, .029, .1, .7, 0, .06, .028, .14, .56, .1],
  [1, .046, .025, .1, .9, 0, .047, .024, .1, .62, .1, .050, .0205, .09, .5, .4],
  [1.3, .037, .0185, .1, .72, .1, .039, .0172, .11, .44, .3, .045, .0160, .10, .35, .9],
  [1.6, .029, .014, .1, .66, .1, .031, .0135, .11, .38, .4, .040, .0136, .14, .32, 1],
  [1.85, .022, .0115, .1, .66, .1, .024, .011, .11, .42, .4, .035, .0120, .15, .34, 1],
  [2.1, .0172, .0095, .1, .55, .1, .017, .0095, .1, .52, .2, .027, .0100, .14, .42, 1],
  [2.4, .0135, .008, .1, .48, .1, .0125, .0078, .1, .52, .1, .017, .0080, .12, .64, .6],
  [2.7, .0108, .007, .1, .46, .1, .0102, .0068, .1, .5, .1, .012, .0074, .1, .7, .2],
  [3, .0085, .006, .1, .44, .1, .0085, .006, .1, .47, .1, .0085, .006, .1, .6, .1]];

// --- shapes ---
/** a smooth skin over rings: at(u, w) gives a place for u along 0..1 and w around 0..1 */
function skin(n, m, at) {
  const P = [], I = []; for (let i = 0; i <= n; i++) for (let j = 0; j < m; j++) P.push(...at(i / n, j / m));
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * m + j, b = i * m + (j + 1) % m; I.push(a, b, a + m, b, b + m, a + m); }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g;
}
/** a rod with a round section along a line of points, each [x, y, z, r, flat] */
function rod(pts, m = 12, n = pts.length * 3) {
  const X = V(), Y = V(), Z = V(), tab = pts.map((p, i) => [i / (pts.length - 1), ...p]), P = u => row(tab, u), F = u => { const a = P(max(0, u - .01)), b = P(min(1, u + .01)); Z.set(b[1] - a[1], b[2] - a[2], b[3] - a[3]).normalize(); if (abs(Z.x) > .9) X.set(0, 0, 1).addScaledVector(Z, -Z.z).normalize(); else X.set(1, 0, 0).addScaledVector(Z, -Z.x).normalize(); Y.crossVectors(Z, X); };
  return skin(n, m, (u, w) => { F(u); const p = P(u), a = w * 2 * PI, r = p[4], q = p[5] || 1; return [0, 1, 2].map(k => p[k + 1] + (X.getComponent(k) * cos(a) + Y.getComponent(k) * sin(a) * q) * r); });
}
/** one feather: the shaft runs from 0 to 1 along y, the upper side looks to +z. out and inn are the half widths of its two sides */
function vane({ rows, across, out = () => 1, inn = () => 1, sweep = 0, bow = .1, arch = .1, flip = 1 }) {
  const P = [], U = [], O = [], I = [], m = across.length;
  for (const v of rows) for (const s of across) { const h = s > 0 ? out(v) : inn(v), x = s * h; P.push(flip * (x + sweep * v * v), v, bow * 2 * v * (1 - v * .86) - arch * s * s); U.push(flip * s, v); O.push(flip * x); }
  for (let i = 0; i + 1 < rows.length; i++) for (let j = 0; j + 1 < m; j++) { const a = i * m + j, t = flip > 0 ? [a, a + 1, a + m, a + 1, a + m + 1, a + m] : [a, a + m, a + 1, a + 1, a + m, a + m + 1]; I.push(...t); }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new T.Float32BufferAttribute(U, 2)); g.setAttribute("aOff", new T.Float32BufferAttribute(O, 1)); g.setIndex(I); g.computeVertexNormals(); return g;
}

// --- surfaces ---
const HASH = `float hh(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 x) { vec2 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(hh(i), hh(i + vec2(1., 0.)), f.x), mix(hh(i + vec2(0., 1.)), hh(i + vec2(1., 1.)), f.x), f.y); }\n`;
const INK = (a, b, c, d) => `{ float l = dot(outgoingLight, vec3(.3, .5, .2)); outgoingLight = max(vec3(0.), mix(vec3(l), outgoingLight, ${c} * mix(.45, 1., smoothstep(.015, .16, l)))) * (l + ${a}) / (l + ${b}) / (1. + ${d} * l); }\n#include <opaque_fragment>`;
const VEIL = `{ if (uFade < .999) { float d = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); cover = clamp(cover * uFade + (d - .5) * .25 * step(.001, uFade), 0., 1.); } if (cover < .1) discard; diffuseColor.a = cover; }`;
/** black feathers. Per feather aI = seed + hue (0 violet, 1 blue, 2 green), shine, light that reaches it, kind (0 round, 1 pointed, 2 long feather of wing and tail, 3 the same mirrored) */
function plumage(env, u) {
  const m = new T.MeshPhysicalMaterial({ color: 0x07080c, roughness: .42, anisotropy: .6, envMap: env, envMapIntensity: 1, side: 2, alphaToCoverage: true });
  m.customProgramCacheKey = () => "raven-feather";
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace("#include <common>", `#include <common>\nattribute vec4 aI; attribute vec2 aCurl; attribute float aOff; varying vec2 vF, vM; flat varying vec4 vI; flat varying vec3 vS, vL;`)
      .replace("#include <beginnormal_vertex>", "#include <beginnormal_vertex>\nobjectNormal.xy += vec2(2. * aCurl.x * position.x - aCurl.y * (position.y - .45), -aCurl.y * position.x);").replace("#include <begin_vertex>", `#include <begin_vertex>\ntransformed.z += position.x * (aCurl.y * (position.y - .45) - aCurl.x * position.x); { vec3 a = instanceMatrix[0].xyz, b = instanceMatrix[1].xyz; vF = uv; vI = aI; vM = vec2(aOff * length(a), uv.y * length(b)); vS = normalize(normalMatrix * a); vL = normalize(normalMatrix * b); }`)
      .replace("#include <worldpos_vertex>", "#include <worldpos_vertex>\n#ifdef USE_SHADOWMAP\nif (aI.w < 1.5) worldPosition = mix(worldPosition, modelMatrix * instanceMatrix * vec4(0., .3, 0., 1.), .75);\n#endif");      // a small feather lies in the light or in the shadow as a whole
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>\nvarying vec2 vF, vM; flat varying vec4 vI; flat varying vec3 vS, vL; uniform float uFade, uRim;\n` + HASH)
      .replace("#include <alphatest_fragment>", `
        float seed = fract(vI.x), hue = floor(vI.x), side = vF.x < 0. ? -1. : 1., au = abs(vF.x), v = vF.y, am = abs(vM.x), kind = vI.w, b = (vM.y - am * 1.15) / (kind > 1.5 ? .0019 : .0008), id = floor(b), fr = fract(b), see = 1. - smoothstep(.3, .85, fwidth(b)), r1 = mix(hh(vec2(id, seed * 913. + side * 7.)), n2(vec2(b * .22, seed * 97. + side * 7.)), .7), lim;
        if (kind > 1.5) lim = 1. - .06 * r1 * see; else { float t = clamp((v - .4) / .6, 0., 1.), rnd = pow(1. - pow(t, 2.5), .62), point = min(1., 1.3 * pow(max(0., 1. - v), .62)); lim = mix(rnd, point, kind) * mix(.16, 1., smoothstep(0., .26, v)) * (1. - (.1 + .26 * kind) * r1 * mix(.6, 1., see)); }
        float cover = clamp((lim - au) / max(fwidth(au), 1e-5) + .5, 0., 1.), apart = smoothstep(lim - (kind > 1.5 ? .07 : .45), lim, au) * see * (kind > 1.5 ? step(.55, r1) : smoothstep(.42, .7, r1)); cover *= 1. - apart * smoothstep(.2, .42, abs(fr - .5));
        if (kind > 1.5) { float at = vM.y / max(v, .01) * (.35 + .5 * hh(vec2(seed * 77., side))), gap = (au - .45) * .0016 * step(.86, hh(vec2(seed * 31., side + 3.))); if (gap > 0.) cover *= smoothstep(-.0004, .0004, abs(vM.y - am * 1.15 - at) - gap); }
        ` + VEIL)
      .replace("#include <normal_fragment_maps>", `
        vec3 plain = normal; if (kind > 1.5) normal = normalize(normal + vS * vF.x * .16); vec3 B = kind > 1.5 ? normalize(vL * .72 + vS * side * .69) : normalize(vL + vS * vF.x * .5); B = normalize(B - normal * dot(B, normal)); vec3 Q = cross(normal, B);
        float far = kind > 1.5 ? .5 : .3, w1 = 1. - smoothstep(.35, .9, fwidth(b) * far), strand = mix(.5, n2(vec2(b * far, seed * 61. + side * 5.)), w1) * .55 + n2(vec2(b * far * .28, seed * 17. + side * 3. + au)) * .45, stem = am / ((kind > 1.5 ? .0024 : .0007) * (1.15 - v)), shaft = 1. - smoothstep(.55, 1., stem), dip = smoothstep(3.4, 1.4, stem) * (1. - shaft) * step(1.5, kind);
        normal = normalize(normal + vS * (kind > 1.5 ? side * .13 : vF.x * .12) + Q * sin(6.2832 * fr) * .24 * see + Q * (strand - .5) * .75 + vS * shaft * vM.x * 400.);`)
      .replace("#include <lights_physical_fragment>", `#include <lights_physical_fragment>
        float nv = saturate(dot(normal, normalize(vViewPosition))), h1 = fract(seed * 7.31), edge = smoothstep(lim - (kind > 1.5 ? .16 : .35), lim, au), g = vI.y, turn = h1 * .5 + (1. - nv) * .7;
        vec3 tint = hue < .5 ? mix(vec3(.030, .036, .088), vec3(.050, .037, .118), turn) : hue < 1.5 ? mix(vec3(.023, .045, .098), vec3(.036, .042, .120), turn) : mix(vec3(.022, .053, .084), vec3(.030, .046, .110), turn);
        tint = mix(vec3(.046, .047, .052), tint, .3 + .7 * g) * (.4 + .6 * g) * (1. + (vI.z > 1.5 ? 1.15 : .95) * edge) * (.42 + 1.16 * strand) * (1. - .5 * dip); tint = mix(tint, vec3(.075, .077, .086), shaft * .75); tint = mix(vec3(dot(tint, vec3(.3, .45, .25))), tint, .78); float below = kind > 1.5 ? (gl_FrontFacing ? 0. : 1.) : vI.y < .2 ? 1. : 0.; tint = mix(tint, (kind > 1.5 ? vec3(.078, .084, .112) : vec3(.044, .047, .064)) * (.5 + strand), below * .8);
        material.specularColor = tint; material.specularColorBlended = tint; material.specularF90 = kind > 1.5 ? .15 : .27; material.diffuseContribution = material.diffuseColor = mix(vec3(.0098, .01, .0135) * (1. + .8 * edge), kind > 1.5 ? vec3(.021, .0215, .026) : vec3(.011, .0112, .014), below);
        material.roughness = clamp(mix(.58, kind > 1.5 ? .46 : .37, g) + (vI.z > 1.5 ? .13 : 0.) + .12 * (h1 - .5), .2, 1.); material.anisotropyT = Q; material.anisotropyB = B; material.alphaT = mix(pow2(material.roughness), 1., .22);`)
      .replace("#include <opaque_fragment>", INK(".013", ".090", "1.08", "1.5"))
      .replace("#include <lights_fragment_end>", `#include <lights_fragment_end>
        { float calm = step(1.5, vI.z), ao = mix(kind > 1.5 ? .6 : mix(.26, .62, calm), 1., smoothstep(.05, .7, v)) * (vI.z - 2. * calm), long_ = kind > 1.5 ? mix(mix(.46, 1., min(1., fract(kind) / .45)), 1., smoothstep(-.3, .75, vF.x * (kind > 2.9 ? -1. : 1.) * (gl_FrontFacing ? 1. : -1.))) : 1.; ao *= long_; reflectedLight.directSpecular *= ao * vec3(.88, .94, 1.12); vec3 e = reflectedLight.indirectSpecular; reflectedLight.indirectSpecular = mix(vec3(dot(e, vec3(.25, .5, .25))), e, .8) * ao * .85; reflectedLight.directDiffuse *= ao; reflectedLight.indirectDiffuse *= ao;
          vec3 thru = vec3(0.);
          #if NUM_DIR_LIGHTS > 0
          if (kind > 1.5) for (int i = 0; i < NUM_DIR_LIGHTS; i++) thru += directionalLights[i].color * saturate(-dot(plain, directionalLights[i].direction));
          #endif
          totalEmissiveRadiance += thru * vec3(.036, .032, .038) * (.55 + .9 * strand) * smoothstep(.3, .95, v) * mix(.25, 1., smoothstep(.75, -.2, vF.x * (kind > 2.9 ? -1. : 1.) * (gl_FrontFacing ? 1. : -1.))) * (1. - .7 * shaft);
          float up = dot(plain, (viewMatrix * vec4(0., 1., 0., 0.)).xyz) * .5 + .5; totalEmissiveRadiance += uRim * ao * (tint * .24 * (.35 + .65 * nv) +  vec3(.14, .21, .42) * pow(1. - saturate(dot(plain, normalize(vViewPosition))), 3.5) * (.15 + .85 * up)); }`);
  };
  return m;
}
/** beak, legs, skin: hard or bare parts with small marks. code changes colour, roughness and the normal at the place P, form moves the points */
function horn(env, u, key, color, rough, code, o = {}, form = "", after = "") {
  const m = new T.MeshStandardMaterial({ color, roughness: rough, envMap: env, envMapIntensity: 1, alphaToCoverage: true, ...o });
  m.customProgramCacheKey = () => "raven-" + key;
  m.onBeforeCompile = s => { s.uniforms.uFade = u.uFade;
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vP; flat varying vec3 vA;" + (form ? " attribute float aIn;" : "")).replace("#include <begin_vertex>", "#include <begin_vertex>\nvP = position; vA = normalize(normalMatrix * vec3(0., 0., 1.)); " + form);
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vP; flat varying vec3 vA; uniform float uFade;\n" + HASH + `vec3 bump(vec3 n, float h) { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition), r1 = cross(dy, n), r2 = cross(n, dx); float det = dot(dx, r1); return normalize(abs(det) * n - sign(det) * (dFdx(h) * r1 + dFdy(h) * r2)); }\n`)
      .replace("#include <alphatest_fragment>", "float cover = 1.; " + VEIL).replace("#include <normal_fragment_maps>", `{ vec3 P = vP; float nv = abs(dot(normal, normalize(vViewPosition))); ${code} }`).replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\n" + after).replace("#include <opaque_fragment>", key === "eye" ? "#include <opaque_fragment>" : key === "beak" ? INK(".022", ".055", ".9", ".5") : INK(".016", ".07", "1.", ".25")); };
  return m;
}

export function raven(env = null) {
  const group = new T.Group(), inner = new T.Group(), rnd = random(20177), uni = { uFade: { value: 1 }, uRim: { value: 1 } }, UPV = V(0, 1, 0), mm = new T.Matrix4(); group.add(inner);
  const deep = new T.MeshDepthMaterial({ side: 2, polygonOffset: true, polygonOffsetFactor: 2.5, polygonOffsetUnits: 40 }); deep.onBeforeCompile = s => s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nattribute vec2 aCurl;").replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed.z += position.x * (aCurl.y * (position.y - .45) - aCurl.x * position.x);");      // thin things in many layers: their shadow starts a little behind them
  const ready = (m, cast) => { m.castShadow = cast; m.receiveShadow = true; m.frustumCulled = false; m.customDepthMaterial = deep; return m; }, add = (to, geo, mat, cast = true) => { const m = ready(new T.Mesh(geo, mat), cast); to.add(m); return m; };
  const feathers = plumage(env, uni), bare = horn(env, uni, "bare", 0x05060a, .9, "", { side: 2, envMapIntensity: .3 });
  /** many feathers of one form. Each has a seed, a hue, shine, dark, kind */
  const many = (geo, list, cast = true, to = inner) => { const m = ready(new T.InstancedMesh(geo.clone(), feathers, list.length), cast), a = new Float32Array(list.length * 4); list.forEach((f, k) => a.set([rnd() * .98 + (f.hue ?? 0), f.shine ?? 1, f.dark ?? 1, f.kind ?? 0], k * 4)); m.geometry.setAttribute("aI", new T.InstancedBufferAttribute(a, 4)); m.geometry.setAttribute("aCurl", new T.InstancedBufferAttribute(new Float32Array(list.length * 2), 2)); m.instanceMatrix.setUsage(T.DynamicDrawUsage); to.add(m); return m; };
  const sx = V(), sy = V();
  /** puts feather k: root p, direction d, upper side n, half width, length */
  const set = (mesh, k, p, d, n, W, L, Z = L) => { sx.copy(n).addScaledVector(d, -n.dot(d)).normalize(); sy.crossVectors(d, sx); const M = mesh.instanceMatrix.array, m = k * 16; M[m] = sy.x * W; M[m + 1] = sy.y * W; M[m + 2] = sy.z * W; M[m + 3] = 0; M[m + 4] = d.x * L; M[m + 5] = d.y * L; M[m + 6] = d.z * L; M[m + 7] = 0; M[m + 8] = sx.x * Z; M[m + 9] = sx.y * Z; M[m + 10] = sx.z * Z; M[m + 11] = 0; M[m + 12] = p.x; M[m + 13] = p.y; M[m + 14] = p.z; M[m + 15] = 1; };

  // ---- the body: rings around the spine. G holds the places, N the normals. Behind them lie the two thighs
  const LR = 9, LC = 14, nb = NS * NT, nl = LR * LC, G = new Float32Array((nb + 2 * nl) * 3), N = new Float32Array(G.length), OUT = new Float32Array(G.length), WAY = new Float32Array((NS + 2 * LR) * 3), ring = [];
  for (let i = 0; i < NS; i++) { const n = i - NR[0], h = n - NR[1]; if (n < 0) { const u = i / (NR[0] - 1), r = row(TRUNK, mix(TRUNK[0][0], TRUNK.at(-1)[0], u)); ring.push({ k: 0, q: u, z: r[0], y: r[1], a: r[2] * RAD, w: r[3], u: r[4], d: r[5] }); }
    else if (h < 0) ring.push({ k: 1, q: 1 + (n + 1) / (NR[1] + 1), t: (n + 1) / (NR[1] + 1) }); else if (h < 10) { const f = 1 - h / 10, r = row(NAPE, f); ring.push({ k: 2, q: 2.42 - .42 * f, f, c: r[1], w: r[2], u: r[3], d: r[4] }); } else { const u = (h - 10) / (NR[2] - 11), r = row(FACE, mix(FACE[0][0], FACE.at(-1)[0], u)); ring.push({ k: 2, q: 2.42 + .58 * u, f: 0, z: r[0], y: r[1], a: 0, w: r[2], u: r[3], d: r[4] }); } }
  const last = ring[NR[0] - 1], first = ring[NR[0] + NR[1]], SIN = Array.from({ length: NT }, (_, j) => sin(j / NT * 2 * PI)), COS = Array.from({ length: NT }, (_, j) => cos(j / NT * 2 * PI));
  const trunk = new T.Matrix4(), skull = new T.Matrix4(), [bx, by, bz, hx, hy, hz, bo, ho, a0, a1, a2, a3, c, tx, ty, tz, u0, u1, t0, t1, t2, t3] = Array.from({ length: 22 }, () => V());
  function normals(from, rows, cols) {
    for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) {
      const o = (from + i * cols + j) * 3, p = (from + min(rows - 1, i + 1) * cols + j) * 3, m = (from + max(0, i - 1) * cols + j) * 3, l = (from + i * cols + (j + 1) % cols) * 3, r = (from + i * cols + (j + cols - 1) % cols) * 3;
      const px = G[p] - G[m], py = G[p + 1] - G[m + 1], pz = G[p + 2] - G[m + 2], ax = G[l] - G[r], ay = G[l + 1] - G[r + 1], az = G[l + 2] - G[r + 2], x = az * py - ay * pz, y = ax * pz - az * px, z = ay * px - ax * py, n = 1 / (sqrt(x * x + y * y + z * z) + 4e-5), g = max(0, .6 - (x * OUT[o] + y * OUT[o + 1] + z * OUT[o + 2]) * n) * 1.2;      // where the skin folds, it still looks outwards
      const X = x * n + OUT[o] * g, Y = y * n + OUT[o + 1] * g, Z = z * n + OUT[o + 2] * g, q = 1 / sqrt(X * X + Y * Y + Z * Z + 1e-12); N[o] = X * q; N[o + 1] = Y * q; N[o + 2] = Z * q;
    }
  }
  const lay = (o, n, X, Y, w, u, d, S = SIN, C = COS) => { for (let j = 0; j < n; j++) { const x = w * S[j], y = (C[j] > 0 ? u : d) * C[j]; OUT[o] = X.x * S[j] + Y.x * C[j]; G[o++] = c.x + X.x * x + Y.x * y; OUT[o] = X.y * S[j] + Y.y * C[j]; G[o++] = c.y + X.y * x + Y.y * y; OUT[o] = X.z * S[j] + Y.z * C[j]; G[o++] = c.z + X.z * x + Y.z * y; } };
  const lean = (a, Y, Z, o) => o.set(Y.x * cos(a) - Z.x * sin(a), Y.y * cos(a) - Z.y * sin(a), Y.z * cos(a) - Z.z * sin(a));
  /** the chest bends with the neck; what lies on it (the folded wing) bends the same way. o in the space of the trunk */
  let BOW = 0, SWING = 0; const PZ = .045, follow = (o, k) => {
    const q = (o.z + .205) / .345, e = BOW * soft(.55, 1, q) * k * .6, a = SWING * soft(.45, 1, q) * k; if (o.z > PZ) { const y = o.y, z = o.z - PZ; o.y = y * cos(e) + z * sin(e); o.z = PZ + z * cos(e) - y * sin(e); }
    if (o.z > .02) { const x = o.x, z = o.z - .02; o.x = x * cos(a) + z * sin(a); o.z = .02 + z * cos(a) - x * sin(a); } return o; };
  const hx1 = V(), hz1 = V(), sideH = (b, X, Z) => { X.copy(hx).multiplyScalar(cos(b)).addScaledVector(hz, -sin(b)); Z.copy(hz).multiplyScalar(cos(b)).addScaledVector(hx, sin(b)); };
  /** lays the skin around the spine. m: how full it is now */
  function body(m) {
    trunk.extractBasis(bx, by, bz); bo.setFromMatrixPosition(trunk); skull.extractBasis(hx, hy, hz); ho.setFromMatrixPosition(skull);
    // the back of the head turns to where the neck comes from (A: how far down, B: how far to the side), the chest follows the head
    a0.copy(bo).addScaledVector(by, last.y).addScaledVector(bz, last.z); let A = 1, B = 0; for (let n = 0; n < 4; n++) { sideH(B, hx1, hz1); t0.copy(ho).addScaledVector(hy, JAW[0] + cos(A) * first.c).addScaledVector(hz, JAW[1]).addScaledVector(hz1, -sin(A) * first.c).sub(a0);
      const x = t0.dot(hx), z = t0.dot(hz), flat = hypot(x, z) / (BIG * t0.length()); B = clamp(atan2(x, max(.02, z)) * .9 * soft(.1, .5, flat), -1.2, 1.2); A = clamp(atan2(t0.dot(hy), z * cos(B) + x * sin(B)), .3, 1.75); }
    sideH(B, hx1, hz1);
    const bow = clamp((atan2(t0.dot(by), t0.dot(bz)) - .62) * .6, -.95, .35); BOW = bow;
    const swing = clamp(atan2(hz.dot(bx), max(.2, hz.dot(bz))) * .4, -.5, .5); SWING = swing;
    const g = soft(.25, 1, A); for (const r of ring) if (r.k === 2) { r.W = mix(FACE[0][2] * (1 + .03 * r.f), r.w, r.f ? g : 1); r.U = mix(FACE[0][3], r.u, r.f ? g : 1); r.D = mix(FACE[0][4] * (1 + .03 * r.f), r.d, r.f ? g : 1); }
    for (const r of ring) if (r.k === 2 && r.f) { r.a = A * r.f; r.y = JAW[0] + cos(r.a) * r.c; r.z = JAW[1] - sin(r.a) * r.c; } else if (!r.k) { const e = bow * soft(.55, 1, r.q), c1 = cos(e * .6), s1 = sin(e * .6), z = r.z - PZ; r.Y = z > 0 ? r.y * c1 + z * s1 : r.y; r.Z = z > 0 ? PZ + z * c1 - r.y * s1 : r.z; r.A = r.a + e; r.S = swing * soft(.45, 1, r.q); r.X = max(0, r.Z - .02) * sin(r.S); r.Z = r.Z > .02 ? .02 + (r.Z - .02) * cos(r.S) : r.Z; }
    // bx, by, bz stay those of the trunk; the last ring looks a little to the side
    const sideX = (r, o) => o.copy(bx).multiplyScalar(cos(r.S)).addScaledVector(bz, -sin(r.S)), sideZ = (r, o) => o.copy(bz).multiplyScalar(cos(r.S)).addScaledVector(bx, sin(r.S)), x0 = sideX(last, V()), z0 = sideZ(last, V());
    lean(last.A, by, z0, u0); lean(first.a, hy, hz1, u1); a0.copy(bo).addScaledVector(by, last.Y).addScaledVector(bz, last.Z).addScaledVector(bx, last.X); a3.copy(ho).addScaledVector(hy, first.y).addScaledVector(hz, JAW[1]).addScaledVector(hz1, first.z - JAW[1]); const long = a0.distanceTo(a3), far = long * .38, thin = clamp(sqrt(.118 / long), .82, 1.2);
    a1.copy(a0).addScaledVector(t0.crossVectors(x0, u0), far); a2.copy(a3).addScaledVector(t0.crossVectors(hx1, u1).normalize(), -far);
    for (let i = 0; i < NS; i++) {
      const r = ring[i], fat = 1 + m.ruff * .07; let w, u, d;
      if (r.k === 1) {
        const t = r.t, s = 1 - t, k = t * t * (3 - 2 * t), th = 1 + (thin - 1) * 4 * t * s;
        c.set(0, 0, 0).addScaledVector(a0, s * s * s).addScaledVector(a1, 3 * s * s * t).addScaledVector(a2, 3 * s * t * t).addScaledVector(a3, t * t * t); tz.set(0, 0, 0).addScaledVector(a0, -s * s).addScaledVector(a1, s * s - 2 * s * t).addScaledVector(a2, 2 * s * t - t * t).addScaledVector(a3, t * t).normalize();
        tx.copy(x0).lerp(t1.copy(hx1).normalize(), k).normalize(); ty.copy(u0).lerp(t2.copy(u1).normalize(), k); ty.addScaledVector(tx, -ty.dot(tx)).normalize(); const slant = mix(1, min(1.3, 1 / max(.5, abs(t3.crossVectors(tx, ty).dot(tz)))), soft(0, .4, t) * soft(0, .4, s));
        w = mix(last.w, first.W * BIG, k) * th; u = mix(last.u, first.U * BIG, k) * th * slant; d = mix(last.d, first.D * BIG, k) * th * slant * (1 + .1 * sin(PI * t)); if (m.gulp > 0) d *= 1 + .24 * exp(-((1 - t - m.gulp) ** 2) / .02) * soft(0, .12, m.gulp) * (1 - soft(.7, 1, m.gulp));
      } else {
        if (r.k) { sideH(B * r.f, tx, t1); c.copy(ho).addScaledVector(hy, r.y); if (r.f) c.addScaledVector(hz, JAW[1]).addScaledVector(t1, r.z - JAW[1]); else c.addScaledVector(hz, r.z); lean(r.a, hy, t1, ty); } else { c.copy(bo).addScaledVector(by, r.Y).addScaledVector(bz, r.Z).addScaledVector(bx, r.X); sideX(r, tx); lean(r.A, by, sideZ(r, t1), ty); } w = r.k ? r.W : r.w; u = r.k ? r.U : r.u; d = r.k ? r.D : r.d;
        if (!r.k) { const b = 1 + m.breath * soft(.2, .7, r.q); w *= b; u *= b; d *= b; } else if (r.q > 2.4) d += m.open * .016 * soft(2.4, 2.8, r.q);
      }
      lay(i * NT * 3, NT, tx, ty, w * fat, u * (1 + m.ruff * .04), d * fat); t3.crossVectors(tx, ty).toArray(WAY, i * 3);
    }
    normals(0, NS, NT);
  }

  // ---- the legs: hip, knee and heel, the foot stays where it is put
  const KNEE = [.044, -.062, .042], TIBIA = .122, TARSUS = .113, THIGH = [[0, .0125, .0125], [.2, .0175, .019], [.45, .0255, .031], [.7, .032, .046], [1, .034, .056]], LS = Array.from({ length: LC }, (_, j) => sin(j / LC * 2 * PI)), LCO = Array.from({ length: LC }, (_, j) => cos(j / LC * 2 * PI));
  const bend = (a, b, l1, l2, pole) => { const d = b.clone().sub(a), l = clamp(d.length(), abs(l1 - l2) + .01, (l1 + l2) * .998); d.normalize(); const x = (l1 * l1 - l2 * l2 + l * l) / (2 * l), y = sqrt(max(0, l1 * l1 - x * x)), p = pole.clone().addScaledVector(d, -pole.dot(d)).normalize(); return a.clone().addScaledVector(d, x).addScaledVector(p, y); };
  const leg = [1, -1].map(s => ({ s, ankle: V(s * .048, .0105, .012), heel: V(), knee: V(), turn: 0, curl: 0 }));
  function thighs() {
    for (const [n, l] of leg.entries()) {
      const s = l.s; l.knee.set(s * KNEE[0], KNEE[1], KNEE[2]).applyMatrix4(trunk); l.heel.copy(bend(l.knee, l.ankle, TIBIA, TARSUS, V(s * .1, .1, -1))); const A = V(s * .043, -.022, .004).applyMatrix4(trunk), M = l.knee.clone().lerp(A, .35), X = bx;
      for (let i = 0; i < LR; i++) { const t = i / (LR - 1), q = 1 - t, r = row(THIGH, t); c.set(0, 0, 0).addScaledVector(l.heel, q * q).addScaledVector(M, 2 * q * t).addScaledVector(A, t * t); tz.set(0, 0, 0).addScaledVector(l.heel, -2 * q).addScaledVector(M, 2 * (q - t)).addScaledVector(A, 2 * t).normalize(); ty.crossVectors(tz, X).normalize(); tx.crossVectors(ty, tz); lay((nb + n * nl + i * LC) * 3, LC, tx, ty, r[1], r[2], r[2], LS, LCO);  tz.toArray(WAY, (NS + n * LR + i) * 3); }
      normals(nb + n * nl, LR, LC);
    }
  }

  // ---- the rest: where everything stands before anything moves
  { trunk.makeRotationX(-LEAN).setPosition(...HIP); const f = V(0, last.y, last.z).applyMatrix4(trunk); skull.makeRotationX(NOD).scale(a0.setScalar(BIG)).setPosition(f.x, f.y + SKULL[1], f.z + SKULL[2]); body({ breath: 0, ruff: 0, gulp: 0, open: 0 }); thighs(); }

  // ---- feathers in rows, from the beak to the tail: every row lies under the one before it
  const F = [], gap = (a, b) => hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), EYE = V(.0343, .0100, .0195), eyeAt = V().copy(EYE).add(V(.003, 0, .0012)).applyMatrix4(skull);
  function grow(from, rows, cols, start, stop, plume, more) {
    const spot = (i, j) => { const a = min(rows - 2, floor(i)), b = floor(j), u = i - a, w = j - b, q = (r, s, k) => G[(from + r * cols + (s % cols + cols) % cols) * 3 + k]; return [0, 1, 2].map(k => mix(mix(q(a, b, k), q(a, b + 1, k), w), mix(q(a + 1, b, k), q(a + 1, b + 1, k), w), u)); };
    for (let i = start, n = 0; i > stop; n++) {
      const all = []; let sum = 0, step = 0; for (let j = 0; j < cols; j++) { const p = plume(i, j); all.push(sum); sum += gap(spot(i, j), spot(i, j + 1)) / (p[1] * .62); step = max(step, gap(spot(i, j), spot(max(0, i - .5), j)) * 2 / p[0]); }
      const m = max(5, round(sum)); for (let k = 0; k < m; k++) {
        const s = ((k + (n % 2) * .5 + (rnd() - .5) * .35) / m % 1 + 1) % 1 * sum; let j = cols - 1; while (j && all[j] > s) j--; const J = j + (s - all[j]) / ((all[j + 1] ?? sum) - all[j]), p = plume(i, J), I = clamp(i + (rnd() - .5) * .22 / step, .1, rows - 1.05), root = spot(I, J), o = more(I, J, root); if (!o) continue;
        let L = p[0] * (.85 + .3 * rnd()), b = I, way = 0, was = root; while (way < L && b > 0) { b = max(0, b - .25); const is = spot(b, J); way += gap(was, is); was = is; }
        F.push({ from, rows, cols, i: I, j: J, i2: b, j2: J + (rnd() - .5) * .014 * cols + (o.drift || 0), L, W: p[1] * (.9 + .2 * rnd()) / 2, lift: p[2] * (.8 + .4 * rnd()), shine: p[3], kind: p[4], out: 0, ...o });
      }
      i -= .36 / step;
    }
  }
  const place = i => { const a = min(NS - 2, floor(i)); return mix(ring[a].q, ring[a + 1].q, i - a); }, plume = (i, j) => { const ct = cos(j / NT * 2 * PI), r = row(PLUME, place(i)), k = ct > 0 ? ct ** 1.2 : (-ct) ** .9, o = ct > 0 ? 1 : 11; return [0, 1, 2, 3, 4].map(n => mix(r[6 + n], r[o + n], k)); };
  grow(0, NS, NT, NS - 1.2, .3, plume, (i, j, p) => { const q = place(i), ct = cos(j / NT * 2 * PI), near = hypot(abs(p[0]) - eyeAt.x, p[1] - eyeAt.y, p[2] - eyeAt.z); if (near < .0180) return null;                       // the eye stays free
    return { up: q > 1.1 && q < 2.4 ? mix(.25, .9, clamp(.5 - ct * .6)) : q > 2.4 ? .5 * soft(.022, .05, near) : .35, dark: mix(1, .74, soft(.2, -.9, ct) * (q < 1 ? 1 : .3)), hang: q > 1.1 && q < 2.5 ? clamp(-ct) * .25 : 0, hue: q > 1.4 ? (rnd() < .75 ? 0 : 1) : ct > 0 ? (rnd() < .55 ? 0 : 1) : 1 }; });
  for (const n of [0, 1]) grow(nb + n * nl, LR, LC, LR - 2.5, .25, i => { const t = i / (LR - 1); return [mix(.028, .056, t), mix(.012, .028, t), .1, .45, .35]; }, () => ({ up: .4, dark: .75, hang: 0, hue: 1 }));
  // long feathers of the shoulder: they lie over the upper edge of the folded wing
  for (const s of [1, -1]) for (let r = 0; r < 5; r++) for (let k = 0; k < 9; k++) { const i = 23.2 - k * 1.6 - (r % 2) * .8, a = 62 - r * 12, L = mix(.07, .1, clamp(k / 6)) * (.92 + .16 * rnd()), j = ((s * a / 360 * NT) + NT) % NT; F.push({ from: 0, rows: NS, cols: NT, i, j, i2: max(0, i - L / .0138), j2: j + s * (1.7 - r * .3 + (rnd() - .5) * .5), L, W: .0185, lift: .05, up: .2, shine: 1, kind: 0, out: [.021, .017, .011, .005, .001][r] / L * s, dark: 1, hang: 0, hue: rnd() < .6 ? 0 : 1 }); }
  for (const s of [1, -1]) for (let r = 0; r < 6; r++) for (let k = 0; k < 12; k++) { const i = 29.8 - r * 1.35 + (rnd() - .5) * 1.1, a = 24 + k * 9.4 + (r % 2) * 4.7 + (rnd() - .5) * 5, L = (.058 + r * .004) * (.85 + .3 * rnd()), j = ((s * a / 360 * NT) + NT) % NT; F.push({ from: 0, rows: NS, cols: NT, i, j, i2: max(0, i - L / .0112), j2: j - s * ((a > 95 ? .3 : -.1) + (rnd() - .5) * .7), L, W: .0155 * (.9 + .2 * rnd()), lift: .07 + .05 * rnd(), up: .3, shine: .85, kind: .12, out: (.1 + .04 * rnd()) * s, dark: 2.95, hang: 0, hue: rnd() < .5 ? 0 : 1 }); }
  const leaf = vane({ rows: [0, .3, .55, .78, 1], across: [-1, 0, 1], bow: .1, arch: .07 }), nf = F.length, coat = many(leaf, F, false), cage = new Int32Array(nf * 8), share = new Float32Array(nf * 8), F6 = new Float32Array(nf * 7), axis = F.map(f => (f.from < nb ? 0 : NS + (f.from - nb) / nl * LR) + floor(f.i));
  F.forEach((f, k) => { for (const [o, i, j] of [[0, f.i, f.j], [4, f.i2, f.j2]]) { const a = min(f.rows - 2, floor(i)), b = floor(j), u = i - a, w = j - b, J = (b % f.cols + f.cols) % f.cols, K = (J + 1) % f.cols, q = (r, c) => (f.from + r * f.cols + c) * 3; cage.set([q(a, J), q(a, K), q(a + 1, J), q(a + 1, K)], k * 8 + o); share.set([(1 - u) * (1 - w), (1 - u) * w, u * (1 - w), u * w], k * 8 + o); } F6.set([f.W, f.L, f.lift, f.up, f.hang, f.out, 0], k * 7);
    for (let e = 0; e < 3; e++) { let d = 0; for (let q = 0; q < 4; q++) d += share[k * 8 + 4 + q] * G[cage[k * 8 + 4 + q] + e] - share[k * 8 + q] * G[cage[k * 8 + q] + e]; F6[k * 7 + 6] += d * d; } F6[k * 7 + 6] = sqrt(F6[k * 7 + 6]) || 1; });
  function dress(ruff, closedL, closedR) {
    const M = coat.instanceMatrix.array;
    for (let k = 0, o = 0, q = 0, m = 0; k < nf; k++, o += 8, q += 7, m += 16) { const y = axis[k] * 3;
      let px = 0, py = 0, pz = 0, nx = 0, ny = 0, nz = 0, dx = 0, dy = 0, dz = 0;
      for (let e = 0; e < 4; e++) { const a = cage[o + e], w = share[o + e], b = cage[o + 4 + e], u = share[o + 4 + e]; px += w * G[a]; py += w * G[a + 1]; pz += w * G[a + 2]; nx += w * N[a]; ny += w * N[a + 1]; nz += w * N[a + 2]; dx += u * G[b]; dy += u * G[b + 1]; dz += u * G[b + 2]; }
      dx -= px; dy -= py; dz -= pz; let l = 1 / sqrt(dx * dx + dy * dy + dz * dz + 1e-12); const far = min(1.7, max(1, 1 / (l * F6[q + 6]))), fold = max(0, .62 - 1 / (l * F6[q + 1])) * 1.6 * F6[q + 1]; if (fold > 0) { dx -= WAY[y] * fold; dy -= WAY[y + 1] * fold; dz -= WAY[y + 2] * fold; l = 1 / sqrt(dx * dx + dy * dy + dz * dz + 1e-12); } dx *= l; dy = dy * l - F6[q + 4]; dz *= l; l = 1 / sqrt(dx * dx + dy * dy + dz * dz); dx *= l; dy *= l; dz *= l;
      const e = nx * dx + ny * dy + nz * dz; nx -= e * dx; ny -= e * dy; nz -= e * dz; l = 1 / sqrt(nx * nx + ny * ny + nz * nz); nx *= l; ny *= l; nz *= l;
      const out = F6[q + 5], a = F6[q + 2] + ruff * F6[q + 3] + (out > 0 ? out * closedL : -out * closedR), sink = out ? -.0045 : -.05 * F6[q + 1], sa = sin(a), ca = cos(a), Dx = dx * ca + nx * sa, Dy = dy * ca + ny * sa, Dz = dz * ca + nz * sa; nx = nx * ca - dx * sa; ny = ny * ca - dy * sa; nz = nz * ca - dz * sa;
      const W = F6[q] * (.5 + .5 * far), L = F6[q + 1] * far; M[m] = (Dy * nz - Dz * ny) * W; M[m + 1] = (Dz * nx - Dx * nz) * W; M[m + 2] = (Dx * ny - Dy * nx) * W; M[m + 4] = Dx * L; M[m + 5] = Dy * L; M[m + 6] = Dz * L; M[m + 8] = nx * L; M[m + 9] = ny * L; M[m + 10] = nz * L; M[m + 12] = px + nx * sink; M[m + 13] = py + ny * sink; M[m + 14] = pz + nz * sink; M[m + 15] = 1;
    }
    coat.instanceMatrix.needsUpdate = true;
  }
  const hide = new T.BufferGeometry(); { const I = [], tie = (from, rows, cols) => { for (let i = 0; i + 1 < rows; i++) for (let j = 0; j < cols; j++) { const a = from + i * cols + j, b = from + i * cols + (j + 1) % cols; I.push(a, a + cols, b, b, a + cols, b + cols); } }; tie(0, NS, NT); tie(nb, LR, LC); tie(nb + nl, LR, LC); hide.setIndex(I);
    hide.setAttribute("position", new T.BufferAttribute(G, 3)); hide.setAttribute("normal", new T.BufferAttribute(N, 3)); hide.setAttribute("aIn", new T.BufferAttribute(new Float32Array(nb + 2 * nl).map((_, k) => k < nb ? mix(.009, .0015, soft(.9, 2.4, ring[floor(k / NT)].q)) : .004), 1)); }
  add(inner, hide, horn(env, uni, "under", 0x05060a, .95, "", { side: 2, envMapIntensity: .22 }, "transformed -= normal * aIn;"));

  // ---- the head: beak, eyes, bristles
  const head = new T.Group(), jaw = new T.Group(), mouth = new T.Group(); inner.add(head); head.add(jaw, mouth); head.matrixAutoUpdate = false; mouth.position.set(0, -.0135, .15);
  const UP = [[.03, .030, -.005, .0214], [.045, .0314, -.0042, .0208], [.06, .032, -.0036, .0197], [.08, .0316, -.0034, .0179], [.1, .0298, -.004, .0157], [.12, .0262, -.0054, .0131], [.14, .0204, -.0076, .0103], [.158, .0128, -.0106, .0075], [.172, .0044, -.0142, .005], [.183, -.0046, -.0182, .0029], [.190, -.0130, -.0216, .0014], [.1935, -.0214, -.0232, .0002]];
  const LOW = [[.03, -.0025, -.0276, .0196], [.05, -.0016, -.0282, .0187], [.07, -.0010, -.0280, .0170], [.09, -.0012, -.0268, .0148], [.11, -.0022, -.0247, .0123], [.13, -.0042, -.0222, .0097], [.15, -.0074, -.0200, .0069], [.166, -.0112, -.0190, .0044], [.177, -.0146, -.0184, .0022], [.1815, -.0164, -.0168, .0004]];
  /** the rings of one half: a roof with a hollow below (the upper beak bites over the lower one), or the same upside down */
  const side_ = k => sign(k) * abs(k) ** .88, half = (tab, low) => (u, w) => { const r = row(tab, mix(tab[0][0], tab.at(-1)[0], u ** .85)), a = w * 2 * PI, s = sin(a), k = cos(a), [edge, end] = low ? [r[1], r[2]] : [r[2], r[1]];
    return (low ? -s : s) >= -1e-9 ? [r[3] * side_(k), mix(edge, end, abs(s) ** 1.08), r[0]] : [r[3] * .9 * k, mix(edge, end, .34 * abs(s)), r[0]]; };
  const keratin = horn(env, uni, "beak", 0x0b0c10, .34, `float a = n2(vec2(P.z * 45., P.y * 700. + P.x * 240.)), l = n2(vec2(P.z * 210. - P.y * 300., 3.)), f = n2(P.zy * 260.); diffuseColor.rgb *= .75 + .5 * f; diffuseColor.rgb += vec3(.010, .010, .011) * smoothstep(.13, .19, P.z); roughnessFactor = clamp(roughnessFactor + .22 * (a - .5) + .14 * (f - .5), .16, 1.); normal = bump(normal, .00008 * a + .00007 * l); totalEmissiveRadiance += vec3(.07, .09, .15) * pow(1. - nv, 2.5) * (1. - .85 * smoothstep(.72, .97, abs(dot(vA, normalize(vViewPosition)))));`, { envMapIntensity: .95 }, "", `{ float f = smoothstep(.72, .97, abs(dot(vA, normalize(vViewPosition)))); reflectedLight.directSpecular *= 1. - .55 * f; reflectedLight.indirectSpecular *= 1. - .6 * f; }`);
  add(head, skin(44, 28, half(UP)), keratin); const low = add(jaw, skin(36, 24, half(LOW, true)), keratin), gum = horn(env, uni, "gum", 0x1a1216, .5, "", { side: 2, envMapIntensity: .25 }), trough = (tab, up) => (u, w) => { const r = row(tab, mix(tab[0][0], tab.at(-2)[0], u)), a = w * 2 * PI, [edge, end] = up > 0 ? [r[2], r[1]] : [r[1], r[2]]; return [r[3] * .87 * cos(a), mix(edge, end, .34 * abs(sin(a))) - up * .0005, r[0]]; };
  add(head, skin(20, 14, trough(UP, 1)), gum, false); const floor_ = add(jaw, skin(20, 14, trough(LOW, -1)), gum, false), tongue = add(jaw, rod([[0, -.0085, .035, .0075, .5], [0, -.0065, .06, .0072, .45], [0, -.006, .09, .006, .42], [0, -.0065, .115, .0042, .4], [0, -.0075, .134, .0012, .4]], 10, 18), horn(env, uni, "tongue", 0x4a2a2e, .32, "", { envMapIntensity: .4 }), false);
  for (const m of [low, floor_, tongue]) m.position.set(0, .012, -.004); jaw.position.set(0, -.012, .004);
  const TIP = V(0, -.0228, .1934), wet = horn(env, uni, "eye", 0x050505, .16, `vec3 q = normalize(P); float r = length(q.xy), a = atan(q.y, q.x), ray = .5 + .5 * sin(a * 41. + 3. * sin(a * 7.)) * sin(a * 17. + 1.); if (q.z < 0.) r = 1.;
    vec3 iris = mix(vec3(.042, .017, .008), vec3(.112, .047, .020), smoothstep(.50, .80, r)) * (.82 + .34 * ray) * mix(.42, 2.1, smoothstep(.45, -.72, q.y)); iris *= 1. - .95 * smoothstep(.80, .91, r); iris = mix(vec3(.0012), iris, smoothstep(.505, .545, r)); diffuseColor.rgb = iris; totalEmissiveRadiance += iris * .3;`,
    { envMapIntensity: .3 }, "", `{ vec3 h = normalize(vA * .8 + vec3(-.20, .36, .55)); float s = dot(normal, h), t = dot(normal, normalize(vA * .8 + vec3(.26, -.42, .45))); reflectedLight.directSpecular *= 0.; reflectedLight.indirectSpecular *= smoothstep(.45, .95, dot(normal, normalize(vec3(0., 1., .25)))); reflectedLight.directDiffuse *= .6;
    totalEmissiveRadiance += mix(vec3(.30, .40, .58), vec3(1.5, 1.48, 1.44), smoothstep(.966, .981, s)) * smoothstep(.9600, .9725, s) * smoothstep(.02, .3, dot(vA, normalize(vViewPosition))) + vec3(.42, .5, .7) * .05 * smoothstep(.80, .97, t) * smoothstep(.5, .7, length(normalize(vP).xy)); }`);
  const lidskin = horn(env, uni, "lid", 0x23252d, .62, `float w = n2(vec2(P.y * 1500., P.x * 200.)); diffuseColor.rgb *= .8 + .4 * w; normal = bump(normal, .00005 * w);`, { side: 2 }), R = .0159;
  const eyes = [-1, 1].map(s => { const e = new T.Group(); e.position.set(s * EYE.x, EYE.y, EYE.z); e.rotation.set(-.08, s * 73 * RAD, 0, "YXZ"); e.scale.z = .64; head.add(e); add(e, new T.SphereGeometry(R, 32, 24), wet, false); const lid = k => { const g = new T.Group(); add(g, new T.SphereGeometry(R * k, 32, 10, 0, 2 * PI, 0, PI / 2), lidskin, false); e.add(g); return g; }; const rim = new T.TorusGeometry(R * .94, R * .10, 10, 48); add(e, rim, lidskin, false).position.z = R * .37; return { up: lid(1.05), low: lid(1.04) }; });
  // bristles: they begin between the feathers of the forehead and lie flat on the beak. a goes from its edge (0) to its ridge (90 degrees). Both ends of each lie on what is there: beak or face
  const hair = [], onto = (s, z, a, h) => { const f = row(FACE, clamp(z, -.004, .069)), r = row(UP, z), l = row(LOW, z), A = a * RAD, c = cos(A), t = sin(A), p = a < 0 ? V(l[3] * c ** .88, mix(l[1], l[2], abs(t) ** 1.08), z) : V(r[3] * abs(c) ** .88 * sign(c), mix(r[2], r[1], t ** 1.08), z), q = V(f[2] * c, f[1] + (t > 0 ? f[3] : f[4]) * t, z), o = z < .069 && hypot(q.x, q.y) > hypot(p.x, p.y) ? q : p, n = V(c, t, .12).normalize(); o.addScaledVector(n, h); o.x *= s; n.x *= s; return [o, n]; };
  for (const s of [-1, 1]) for (let k = 0; k < 215; k++) { const low = k > 185, chin = k > 197, a = chin ? mix(-86, -30, rnd()) : low ? mix(-16, 6, rnd()) : mix(14, 94, rnd() ** .8), z = low ? mix(.050, .060, rnd()) : mix(.043, .066, rnd() ** .7), L = low ? mix(.010, .020, rnd()) : mix(.022, .050, rnd()) * mix(.62, 1, soft(10, 70, a));
    const [p, n] = onto(s, z, a, .0006), [e] = onto(s, z + L, a - (low ? 0 : 7 * rnd() + 5 * L / .05), .0002 + .0005 * rnd()); e.sub(p); hair.push({ p, d: e.clone().normalize(), n, L: e.length(), W: .0007 + .0009 * rnd(), shine: .3, dark: .55 + .35 * rnd(), kind: 1 }); }
  const beard = many(vane({ rows: [0, .25, .5, .75, 1], across: [-1, 0, 1], bow: .05, arch: .02 }), hair, false, head); hair.forEach((f, k) => set(beard, k, f.p, f.d, f.n, f.W, f.L));

  // ---- the wings. Each is flat in itself: three bones in a plane, folded like a Z. x goes out along the wing (folded: down), y goes back
  const BONE = [.148, .183, .16], FOLD = [91, -66, 91], OPEN = [25, -22, 8], S = V(.066, .03, .085);
  const P_LEN = [.395, .405, .42, .44, .47, .505, .535, .54, .50, .41], P_AT = [.05, .13, .23, .33, .44, .55, .67, .78, .89, .99], P_OPEN = [85, 80, 74.5, 68.5, 61.5, 53.5, 45, 36, 27, 18], P_WIDE = [.074, .074, .075, .077, .080, .084, .086, .084, .080, .072];
  const A = [], put = (set_, bone, t, off, fold, open, L, W, h, o = {}) => A.push({ set: set_, bone, t, off, fold: fold * RAD, open: open * RAD, L, W: W / 2, h, twist: (rnd() - .5) * .09, hue: rnd() < .5 ? 1 : 2, ...o });
  for (let i = 0; i < 10; i++) put(i > 4 ? 0 : 1, 2, P_AT[i], 0, 94.5 + i * .4, P_OPEN[i], P_LEN[i], P_WIDE[i], -.0075 - i * .0008, { free: i > 8 ? .5 : 0, slim: (i > 7 ? .030 : .036) / P_WIDE[i] });
  for (let i = 0; i < 14; i++) put(2, i > 8 ? 0 : 1, i > 8 ? 1.12 - (i - 8) * .19 : .97 - i * .105, 0, i > 7 ? 94 + (i - 8) * .9 : 92.5 - i * .35, 87 + i * 1.25, [.375, .37, .365, .36, .355, .35, .34, .325, .3, .275, .25, .225, .2, .18][i], .066 - max(0, i - 8) * .004, -.0065 + i * .0007, { free: clamp((i - 8) / 3), ...(i > 8 ? { at: [-.002 - (i - 8) * .005, .138 - (i - 9) * .028] } : { slim: .6 }) });
  // coverts lie in rows like tiles on the folded wing (at = their place there), and in rows along the bones on the open one
  const cov = (bone, t, off, fold, open, L, W, h, o) => { const e = (rnd() - .5) * 7; put(4, bone, t, off, fold + e, open + e * .6, L * (.86 + .28 * rnd()), W * (1.08 + .3 * rnd()), h, { dark: 3.2 - .22 * rnd(), kind: .2 * rnd(), shine: .84 + .12 * rnd(), ...o }); }, tiles = (n, y0, open, each) => { for (let i = 0; i < n; i++) { const u = i / (n - 1), hid = i % 3 === 1 ? 1 : 0, x = .094 - u * .142 + (rnd() - .5) * .004, y = y0 + .2 * (.08 - x) + 6 * max(0, x - .06) ** 2 + (rnd() - .5) * .014 - hid * .01; each(u, open(u), { at: [x, y] }, hid ? -.0012 : 0, hid ? .85 : 1); } };
  tiles(23, .064, u => [1, 1 - u, -.004, 86 + 14 * u], (u, o, at, h, k) => cov(o[0], o[1], o[2], 89 - 3 * u, o[3], (.142 - .02 * u) * k, .047, .0035 + h + u * .004, at));
  tiles(23, .044, u => [1, 1.02 - 1.05 * u, -.026, 84 + 14 * u], (u, o, at, h, k) => cov(o[0], o[1], o[2], 89 - 3 * u, o[3], .084 * k, .039, .0066 + h + u * .0035, at));
  for (let r = 0; r < 6; r++) tiles(23, .028 - r * .0132, u => [3, 1 - u, .86 - r * .16, [82, 80, 74, 62, 46, 30][r]], (u, o, at, h, k) => cov(3, o[1], o[2], 88 - 2 * u, o[3], (.06 - r * .0035) * k, .033 - r * .0014, .009 + r * .0006 + h + u * .003, at));
  for (let i = 0; i < 10; i++) cov(2, P_AT[i], -.004, 89, P_OPEN[i] * .9, .17 - i * .006, .03, -.001 - i * .0004, { kind: .3 });
  for (let i = 0; i < 10; i++) cov(2, P_AT[i], -.014, 88, P_OPEN[i] * .85, .085 - i * .003, .026, .002 - i * .0004);
  for (let i = 0; i < 9; i++) cov(2, i / 9, -.02, 88, P_OPEN[i] * .8, .05, .022, .004 - i * .0003);
  for (let i = 0; i < 3; i++) put(3, 2, .04 + i * .05, -.012, 88, 14 + 6 * (2 - i), [.09, .115, .14][i], .03, .0045 - i * .001, { kind: 2 });
  for (let i = 0; i < 14; i++) cov(1, 1 - i / 13, -.002, 89, 86 + i, .125, .046, -.0095, { under: 1, dark: .95, shine: .19 });
  for (let i = 0; i < 14; i++) cov(1, 1 - i / 13, -.03, 89, 86 + i, .08, .036, -.012, { under: 1, dark: .95, shine: .19 });
  for (let r = 0; r < 3; r++) for (let i = 0; i < 13; i++) cov(3, (i + (r % 2) * .5) / 12, .7 - r * .28, 87, 82, .06, .032, -.013 - r * .001, { under: 1, dark: .95, shine: .19 });
  for (let i = 0; i < 10; i++) cov(2, P_AT[i], -.004, 89, P_OPEN[i] * .9, .15 - i * .005, .032, -.0125, { under: 1, dark: .95, shine: .19 });
  for (let i = 0; i < 10; i++) cov(2, P_AT[i], -.018, 89, P_OPEN[i] * .85, .075, .028, -.0135, { under: 1, dark: .95, shine: .19 });
  const LONG = [0, .06, .16, .27, .38, .47, .55, .63, .71, .79, .86, .915, .955, .985, 1], end = (v, c, k = 2.2, e = .55) => v > c ? max(.02, 1 - ((v - c) / (1 - c)) ** k) ** e : 1, start = v => mix(.3, 1, soft(0, .14, v)), wide = [-1, -.5, -.12, 0, .12, .5, 1];
  const KINDS = [
    { out: v => .30 * start(v) * mix(1, .74, soft(.46, .64, v)) * end(v, .72, 1.9, .7), inn: v => 1.0 * start(v) * mix(1, .60, soft(.52, .70, v)) * end(v, .74, 1.9, .7), sweep: -.35, bow: .05, arch: .022 },
    { out: v => .36 * start(v) * end(v, .74, 2, .65), inn: v => 1.0 * start(v) * end(v, .66, 2, .65), sweep: -.25, bow: .05, arch: .022 },
    { out: v => .56 * start(v) * end(v, .7, 2), inn: v => 1.0 * start(v) * end(v, .62, 2), sweep: -.12, bow: .06, arch: .03 },
    { out: v => .5 * start(v) * end(v, .8), inn: v => 1.0 * start(v) * end(v, .7), sweep: -.1, bow: .06, arch: .02 }];
  const wings = [1, -1].map(s => { const sets = KINDS.map((k, n) => { const l = A.filter(f => f.set === n); return { l, m: many(vane({ rows: LONG, across: wide, ...k, flip: s }), l.map(f => ({ ...f, kind: (s > 0 ? 2 : 3) + (f.free || 0) * .45 }))) }; }); const l = A.filter(f => f.set === 4); sets.push({ l, m: many(leaf, l, false) }); return { s, sets, arm: [.0135, .011, .0085].map(r => add(inner, new T.CapsuleGeometry(r, 1, 6, 14), bare)) }; });
  const qF = new T.Quaternion(), qO = new T.Quaternion(), qq = new T.Quaternion(), q2 = new T.Quaternion(), e1 = V(), e2 = V(), en = V(), r1 = V(), r2 = V(), dd = V(), nn = V(), basis = (x, y, q) => { x.normalize(); y.addScaledVector(x, -x.dot(y)).normalize(); return q.setFromRotationMatrix(mm.makeBasis(x, y, V().crossVectors(x, y))); };
  { const back = V(-.05, .055, -1).normalize(), n = V(.985, .15, 0); n.addScaledVector(back, -n.dot(back)).normalize(); basis(V().crossVectors(back, n), back.clone(), qF); basis(V(1, .06, 0), V(0, .02, -1), qO); }
  // the folded wing lies on the body like a roof. For y, the way back from the shoulder: half width, height of the widest place, from there up to the ridge, x of the widest place
  const BED = [[-.06, .071, .006, .084, .028], [-.03, .0835, .004, .093, .028], [0, .0915, .002, .097, .028], [.065, .0915, 0, .088, .028], [.125, .086, .002, .078, .027], [.185, .077, .010, .064, .025], [.235, .067, .018, .047, .020], [.29, .056, .026, .033, .010], [.35, .051, .030, .019, .006], [.41, .047, .036, .015, .008], [.48, .044, .043, .0135, .022], [.56, .041, .051, .013, .032], [.66, .038, .061, .013, .040]];
  const NB = 72, bed = new Float32Array((NB + 1) * 4).map((_, i) => row(BED, mix(-.06, .66, floor(i / 4) / NB))[i % 4 + 1]), [f1, f2, f3] = [V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)].map(v => v.applyQuaternion(qF)), pa = V(), pb = V(), pc = V(), p0 = V(), ax = V();
  function lie(x, y, h, lift, over, o) {
    const q = clamp((y + .06) / .72) * NB, i = min(NB - 1, floor(q)), k = q - i, g = n => bed[i * 4 + n] + (bed[i * 4 + 4 + n] - bed[i * 4 + n]) * k, A = g(0), Y = g(1) + lift * max(0, y - .28), B = g(2), X = x - g(3);
    if (X > 0) { const a = X / .13; return o.set(A + h * cos(a) - .13 * (1 - cos(a)), Y - (.13 + h) * sin(a), S.z - y); }
    let a = -2 * X / (A + B); if (a > 1.1) { const m = over ? .62 : .33; a = 1.1 + m * (1 - exp((1.1 - a) / m)); } if (over) h += .005 * soft(.6, 1.3, a); h -= .017 * soft(.5, 1.15, a) * (1 - soft(.12, .27, y)); return o.set((A + h) * cos(a), Y + (B + h) * sin(a), S.z - y);
  }
  function wing(W, w, flap, m) {
    const k = soft(.05, 1, w), turn = soft(0, .75, w), th = [0, 1, 2].map(i => mix(FOLD[i], OPEN[i], k) * RAD), J = [[0, 0]]; for (let i = 0; i < 3; i++) J.push([J[i][0] + cos(th[i]) * BONE[i], J[i][1] + sin(th[i]) * BONE[i]]);
    qq.copy(qF).slerp(qO, turn); q2.setFromAxisAngle(a0.set(0, 0, 1), flap * .95 * turn); qq.premultiply(q2); e1.set(1, 0, 0).applyQuaternion(qq); e2.set(0, 1, 0).applyQuaternion(qq); en.set(0, 0, 1).applyQuaternion(qq);
    const s = W.s, bow = m.bend ?? 0, SH = follow(V(s * S.x, S.y, S.z), 1).sub(V(s * S.x, S.y, S.z)).multiplyScalar(turn), out = (x, y, h, o) => {
      let z = .028 * (1 - ((y - .1) / .24) ** 2) + (.05 + bow) * x * x + h; if (turn < 1) { lie(x, y, h, m.lift, s > 0, o).sub(S); x = mix(o.dot(f1), x, turn); y = mix(o.dot(f2), y, turn); z = mix(o.dot(f3), z, turn); }
      return follow(o.set(s * (S.x + e1.x * x + e2.x * y + en.x * z), S.y + e1.y * x + e2.y * y + en.y * z, S.z + e1.z * x + e2.z * y + en.z * z), 1 - turn).add(SH).applyMatrix4(trunk); };
    const lead = t => [mix(0, J[2][0], t), mix(0, J[2][1], t) - .012 - .008 * sin(PI * t) * (1 - k)], bone = t => t < .42 ? [mix(0, J[1][0], t / .42), mix(0, J[1][1], t / .42)] : [mix(J[1][0], J[2][0], (t - .42) / .58), mix(J[1][1], J[2][1], (t - .42) / .58)];
    for (const { l, m: mesh } of W.sets) { const curl = mesh.geometry.attributes.aCurl; l.forEach((a, i) => {
      const g = mix(a.fold, a.open, k), cx = cos(g), cy = sin(g); let x, y; if (a.bone === 3) { const p = lead(clamp(a.t)), q = bone(clamp(a.t)); x = mix(p[0], q[0], a.off); y = mix(p[1], q[1], a.off); } else { const b = J[a.bone], e = J[a.bone + 1]; x = mix(b[0], e[0], a.t) + cx * a.off; y = mix(b[1], e[1], a.t) + cy * a.off; } if (a.at) { x = mix(a.at[0], x, k); y = mix(a.at[1], y, k); }
      out(x, y, a.h, r1); out(x + cx * a.L, y + cy * a.L, a.h, r2); dd.subVectors(r2, r1).normalize();
      // its upper side: across the feather and along it on the bed. How round the bed is there, that much a long feather bends
      const X = x + cx * a.L * .45, Y = y + cy * a.L * .45, D = .016, W = a.W * (a.set < 4 ? 1 / .75 : 1) * mix(a.slim ?? 1, 1, k); out(X, Y, 0, p0); out(X + cy * D, Y - cx * D, 0, pa); out(X - cy * D, Y + cx * D, 0, pb); out(X + cx * D, Y + cy * D, 0, pc); nn.crossVectors(ax.subVectors(pa, pb), pc.sub(p0)).multiplyScalar(s).normalize();
      if (a.set < 4) { curl.array[i * 2] = clamp(-pa.add(pb).addScaledVector(p0, -2).dot(nn) / (D * D), 0, 15) * W * W / (2 * a.L);
        const X2 = x + cx * a.L * .85, Y2 = y + cy * a.L * .85; out(X2, Y2, 0, p0); out(X2 - cy * D, Y2 + cx * D, 0, pb); curl.array[i * 2 + 1] = s * clamp(-pb.sub(p0).dot(nn) / hypot(pb.dot(ax) / ax.length(), 1e-4) / .4, -2.2, 2.2) * W / a.L; }
      if (a.under) nn.negate(); if (a.set === 4) dd.addScaledVector(nn, .035); else nn.addScaledVector(t0.crossVectors(dd, nn), -s * (.09 + a.twist));
      dd.normalize(); set(mesh, i, r1, dd, nn, W, a.L); }); curl.needsUpdate = mesh.instanceMatrix.needsUpdate = true; }
    const deepIn = mix(-.014, -.002, k), fat = mix(.5, 1, k); W.arm.forEach((q, i) => { out(J[i][0], J[i][1], deepIn, r1); out(J[i + 1][0], J[i + 1][1], deepIn, r2); q.position.copy(r1).lerp(r2, .5); q.quaternion.setFromUnitVectors(UPV, dd.subVectors(r2, r1).normalize()); q.scale.set(fat, r1.distanceTo(r2), fat); });
  }

  // ---- the tail: twelve feathers, the middle ones on top and longest
  const tails = [1, -1].map(s => { const l = [.392, .386, .372, .352, .33, .306].map((L, i) => ({ i, L, kind: (s > 0 ? 2 : 3) + (i ? 0 : .3), hue: i % 2 + 1 })); return { s, l, m: many(vane({ rows: LONG, across: wide, out: v => .62 * start(v) * end(v, .84), inn: v => 1.0 * start(v) * end(v, .8), sweep: .1, bow: .03, arch: .026, flip: s }), l) }; }), ROOT = V(0, .027, -.2);
  function tail(up, fan) {
    for (const o of tails) { o.l.forEach((f, i) => { const a = o.s * mix(.006 + i * .022, .05 + i * .145, fan), e = .1 + up; r1.set(o.s * i * .0035, ROOT.y - i * .0011 - .00055 * (o.s > 0 ? 0 : 1) - i * i * .0004 * (1 - fan), ROOT.z).applyMatrix4(trunk); dd.set(sin(a), cos(a) * sin(e), -cos(a) * cos(e)).transformDirection(trunk); nn.set(o.s * i * mix(.05, .02, fan), cos(e), sin(e)).transformDirection(trunk); set(o.m, i, r1, dd, nn, .036, f.L); }); o.m.instanceMatrix.needsUpdate = true; }
  }

  // ---- the feet: scales, pads and claws
  const scale = horn(env, uni, "leg", 0x14151a, .45, `float f = smoothstep(-.35, .35, P.z / .006), y = P.y * mix(150., 78., f) + .5 * n2(P.yx * 60.) + sign(P.x) * .5 * (1. - f), s = fract(y), a = smoothstep(0., .25, s) * smoothstep(1., .7, s); diffuseColor.rgb *= .75 + .3 * a + .3 * (hh(vec2(floor(y), f)) - .5); normal = bump(normal, .00034 * a * smoothstep(.0002, .002, abs(P.x))); roughnessFactor += .15 * (1. - a);`), toeskin = horn(env, uni, "toe", 0x14151a, .45, `float s = fract(length(P.xz) * 105.), a = smoothstep(0., .15, s) * smoothstep(1., .75, s); diffuseColor.rgb *= .7 + .4 * a; normal = bump(normal, .0008 * a * step(.004, P.y));`), claw = horn(env, uni, "claw", 0x0b0b0e, .28, "");
  for (const l of leg) { const s = l.s;
    l.shank = add(inner, rod([[0, 0, 0, .0084, 1], [0, .012, 0, .0073, 1.1], [0, .04, 0, .0066, 1.18], [0, .08, 0, .007, 1.18], [0, .104, 0, .0088, 1.1], [0, .116, -.001, .0095, 1], [0, .125, 0, .006, 1]], 14, 24), scale); l.foot = new T.Group(); inner.add(l.foot);
    const toe = (a, L, C, r) => { const g = new T.Group(); g.rotation.set(0, a, 0, "YXZ"); l.foot.add(g); const p = [[0, .0105, 0, .0078], [0, .0095, L * .2, r * 1.02], [0, .0074, L * .38, r * .86], [0, .0078, L * .5, r * 1.02], [0, .0066, L * .68, r * .8], [0, .0072, L * .82, r * .95], [0, .0062, L * .95, r * .75], [0, .0058, L * 1.02, r * .45]]; add(g, rod(p.map(q => [q[0], q[1], q[2], q[3], .92]), 12, 30), toeskin); add(g, rod([[0, .0072, L * .93, r * .5], [0, .0092, L + C * .25, r * .5], [0, .0078, L + C * .6, r * .32], [0, .0012, L + C, .0004]], 10, 16), claw); return g; };
    add(l.foot, new T.SphereGeometry(.0092, 14, 10), scale).position.y = .0112;
    l.toes = [toe(s * .02, .07, .03, .0072), toe(-s * .46, .05, .027, .0066), toe(s * .5, .053, .026, .0066), toe(PI - s * .12, .043, .036, .0074)]; }
  function feet() {
    for (const l of leg) { l.foot.rotation.set(l.turn, l.s * .12, 0, "YXZ"); l.foot.position.set(0, -.0105, 0).applyEuler(l.foot.rotation).add(l.ankle); l.toes.forEach((t, i) => t.rotation.x = l.curl * (i === 3 ? 1.2 : .8)); l.shank.position.copy(l.ankle); l.shank.quaternion.setFromUnitVectors(UPV, t0.copy(l.heel).sub(l.ankle).normalize()); }
  }

  // ---- the pose
  let K = 1; const tip = V(), NECK = V(0, -.03, -.052), qa = new T.Quaternion(), qb = new T.Quaternion(), turned = (p, y, r, q) => q.setFromEuler(new T.Euler(p, y, r, "YXZ"));
  /** Everything rests at 0. Asked for: peck, back, yaw, pitch, roll, open, blink, swallow, ruff, wingL, wingR, flap, tail, fan, step, crouch, breath, fade.
   *  More: at [x, y, z] the place it pecks at, up (height over the ground), go (way forward), lean (+ upright), twist and bank (body turns, rolls), legs (1 stretched out to land, -1 pulled in to fly), lag (tips of the wings bend up), stride (how much it walks), gulp (a lump on its way down the throat) */
  function pose(p = {}) {
    const g = (k, d = 0) => p[k] ?? d, peck = g("peck"), back = g("back"), sw = g("swallow"), crouch = g("crouch"), up = g("up") / K, open = g("open"), L = clamp(g("wingL")), Rr = clamp(g("wingR")), step = g("step"), walk = g("stride", min(1, abs(step) * 2)), legs = g("legs"), sway = walk * sin(step * PI), ruff = g("ruff"), at = g("at", [0, 0, .322]);
    // the body turns around the hip
    trunk.makeRotationFromEuler(new T.Euler(-(LEAN - .76 * peck + .1 * back + .12 * sw - .14 * crouch - .07 * walk + g("lean")), g("twist") - .05 * sway, g("bank") + .035 * sway, "YXZ")).setPosition(HIP[0] - .011 * sway, HIP[1] + up - .09 * crouch - .018 * peck + .014 * back + walk * .005 * cos(step * 2 * PI), HIP[2] - .022 * peck - .012 * back);
    // the head: at rest, pulled back, thrown back, or with the tip of the beak on its way to the ice. When it walks, the head waits and then catches up
    const h = ((step % 1) + 1) % 1, bob = walk * .02 * (h < .62 ? mix(1, -1, h / .62) : mix(-1, 1, soft(.62, 1, h))), yaw = g("yaw"), pitch = g("pitch");
    t1.set(0, last.y, last.z).applyMatrix4(trunk); turned(NOD + .3 * back - 1.12 * sw + pitch, yaw + g("twist"), g("roll"), qa); turned(NOD + .3 * back - 1.12 * sw + pitch, g("twist"), 0, qb);
    t2.set(0, SKULL[1] + .034 * back + .02 * sw - .03 * max(0, pitch) + .012 * soft(0, 1, abs(yaw)), SKULL[2] - .06 * back - .06 * sw + bob).applyAxisAngle(UPV, g("twist")).add(t1).add(t3.copy(NECK).applyQuaternion(qb)).sub(t3.copy(NECK).applyQuaternion(qa)); skull.makeRotationFromQuaternion(qa).scale(a0.setScalar(BIG)).setPosition(t2);
    if (peck > 0) { turned(1.12 + .3 * pitch, atan2(at[0], at[2] + .02) + .35 * yaw, g("roll") * .5, qb); t0.copy(TIP).applyMatrix4(skull); t0.lerp(t3.set(at[0] / K, at[1] / K, at[2] / K), peck); const arc = sin(PI * clamp(peck)); t0.y += .022 * arc; t0.z += .046 * arc; qa.slerp(qb, peck); t0.sub(t3.copy(TIP).multiplyScalar(BIG).applyQuaternion(qa)); skull.makeRotationFromQuaternion(qa).scale(a0.setScalar(BIG)).setPosition(t0); }
    for (const l of leg) {
      const s = l.s, u = (((step + (s > 0 ? 1 : 0)) % 2) + 2) % 2, k = u - 1, still = u < 1, z = PACE / K * (still ? .5 - u : -.5 + k * k * (3 - 2 * k)), roll = still ? .55 * soft(.72, 1, u) : mix(.55, -.12, soft(0, .75, k)) * (1 - soft(.85, 1, k)) + .75 * sin(PI * k) * (1 - k); l.turn = walk * roll; l.curl = walk * (still ? -.5 * soft(.72, 1, u) : .9 * sin(PI * min(1, k * 1.25)));
      l.ankle.set(s * (.048 - .012 * walk), .0105 + up + walk * (still ? 0 : .042 * sin(PI * k)) + .042 * sin(max(0, l.turn)), .012 + walk * z + .01 * walk);
      if (legs) { const f = abs(legs), t = legs > 0; l.ankle.lerp(t3.set(s * (t ? .062 : .03), t ? -.2 : -.075, t ? .085 : -.12).add(t2.setFromMatrixPosition(trunk)), f); l.turn = mix(l.turn, t ? -.5 : 1.3, f); l.curl = mix(l.curl, t ? .28 : 1, f); }
    }
    body({ breath: .013 * sin(g("breath")) + .012 * ruff, ruff, gulp: g("gulp", sw > .55 && sw < 1 ? (sw - .55) / .45 : 0), open }); thighs(); hide.attributes.position.needsUpdate = hide.attributes.normal.needsUpdate = true; dress(ruff, 1 - soft(0, .5, L), 1 - soft(0, .5, Rr));
    head.matrix.copy(skull); head.matrixWorldNeedsUpdate = true; jaw.rotation.x = open * .5; mouth.position.y = -.0135 - open * .036; const b = g("blink"); for (const e of eyes) { e.up.rotation.x = mix(-60, 6, b) * RAD; e.low.rotation.x = PI - mix(-64, 6, b) * RAD; }
    const w = { bend: g("lag"), lift: max(0, g("tail")) * .35 }; wing(wings[0], L, g("flap"), w); wing(wings[1], Rr, g("flap"), w); tail(g("tail") * .5, g("fan")); feet(); uni.uFade.value = g("fade", 1); inner.visible = g("fade", 1) > .004; tip.copy(TIP).applyMatrix4(skull); inner.position.z = g("go");
  }
  pose(); { const e = V().copy(ROOT).applyMatrix4(trunk).add(V().fromArray(tails[0].m.instanceMatrix.array, 4)); K = 1 / e.distanceTo(tip); inner.scale.setScalar(K); pose(); }
  let tris = 0; inner.traverse(o => { if (o.isMesh) tris += o.geometry.index.count / 3 * (o.isInstancedMesh ? o.count : 1); });
  return { group, pose, beak: () => tip.clone().multiplyScalar(K).add(inner.position), mouth, facts: { feathers: nf + 2 * A.length + 12 + hair.length, triangles: tris, scale: K }, uni };
}

// --- ready movements ---
/** a value along t: k = [time, value, how it gets there]. 0 or nothing = softly, 1 = faster and faster (a strike), -1 = slower and slower (a bounce) */
function way(t, ...k) { if (t <= k[0][0]) return k[0][1]; for (let i = 1; i < k.length; i++) if (t < k[i][0]) { const [a, x] = k[i - 1], [b, y, e = 0] = k[i], u = (t - a) / (b - a); return x + (y - x) * (e > 0 ? u * u * u : e < 0 ? 1 - (1 - u) ** 2 : u * u * (3 - 2 * u)); } return k.at(-1)[1]; }
const ring_ = (t, at, f, fall) => t < at ? 0 : sin((t - at) * f) * exp(-(t - at) * fall), wink = (t, ...at) => max(0, ...at.map(a => 1 - abs(t - a - .06) / .07)) ** .6;
/** the way of the group for one step. Move the group by this for each 1 of step (or hand in go) */
export const PACE = .2;
/** t in seconds. us: where the camera is, seen from the bird (0 in front of it, + to its left, in radians) */
export function acts(name, t, us = 0) {
  const breath = t * 2.1, A = {
    peck: () => { const hit = 2.0, r = ring_(t, hit, 21, 5.5), r1 = ring_(t, .07, 26, 11) + ring_(t, .55, 26, 11); return {
      peck: way(t, [0, .985], [.07, 1, 1], [.15, .945, -1], [.34, .7], [.455, .68], [.55, 1, 1], [.63, .935, -1], [.78, .95], [1.0, .93], [1.62, .16], [1.9, .1], [hit, 1, 1], [2.09, .9, -1], [2.2, .955], [2.45, .94], [2.95, .55], [3.5, .53], [3.9, .58]),
      back: way(t, [1.0, 0], [1.62, .92], [1.9, 1.06], [hit, 0, 1]), crouch: way(t, [0, .05], [.07, .12, 1], [.34, 0], [.455, 0], [.55, .14, 1], [.75, .05], [1.2, .1], [1.62, -.12], [1.9, -.16], [hit, .36, 1], [2.3, .16], [2.9, .04]),
      pitch: way(t, [2.45, 0], [2.95, .3]), roll: way(t, [.66, 0], [.8, .32], [1.0, .3], [1.3, 0], [2.5, 0], [2.68, -.55], [3.42, -.6], [3.56, -.2]), yaw: way(t, [2.5, 0], [2.68, .42], [3.42, .45], [3.56, .1]), open: way(t, [1.5, 0], [1.75, .1], [1.95, 0], [2.03, .0], [2.1, .16], [2.3, 0]),
      blink: max(wink(t, .05, .53, 3.0), way(t, [1.93, 0], [1.99, 1], [2.1, 1], [2.24, 0])), tail: .45 * r1 + way(t, [1.0, 0], [1.62, -.35], [1.9, -.42], [hit, .1, 1]) * (t < hit ? 1 : 0) + (t >= hit ? .1 * exp(-(t - hit) * 6) + .85 * r : 0), fan: way(t, [1.1, 0], [1.7, .12], [hit, .1], [2.08, .3], [2.6, 0]), ruff: way(t, [0, .1], [1.1, .1], [1.7, .5], [hit, .15, 1], [2.06, .6, -1], [2.7, .12]), wingL: .02 * abs(r), wingR: .02 * abs(r) }; },
    look: () => ({ yaw: way(t, [.35, 0], [.5, us + .04], [1.5, us], [1.62, us + .95], [2.9, us + 1.0], [3.05, us], [3.6, us]), pitch: way(t, [.35, 0], [.5, .1], [1.5, .08], [1.62, .02], [2.9, .04], [3.05, .06]), roll: way(t, [.72, 0], [.86, .5], [1.45, .46], [1.6, 0], [2.05, 0], [2.18, -.3], [2.85, -.28], [3.05, 0], [3.35, 0], [3.5, -.42]), blink: wink(t, .4, 1.15, 1.55, 2.5, 2.98), ruff: way(t, [.6, 0], [1.0, .25], [1.6, .05]), lean: way(t, [.3, 0], [.6, .07], [1.5, .06], [1.8, 0]), crouch: way(t, [1.5, 0], [1.75, .08], [2.6, .05]), tail: .25 * ring_(t, .4, 14, 6) + .25 * ring_(t, 1.55, 14, 6) }),
    swallow: () => ({ peck: way(t, [0, 1], [.1, .97], [.55, .35], [.8, 0]), open: way(t, [0, .3], [.8, .3], [.98, .62], [1.1, .3], [1.24, .7], [1.4, .22], [1.6, 0]), swallow: way(t, [.45, 0], [.92, .86], [1.1, .72], [1.24, 1.0], [2.0, .96], [2.5, 0]), gulp: way(t, [1.36, 0], [2.05, 1]) % 1, blink: max(wink(t, 2.3), way(t, [1.3, 0], [1.45, .75], [1.95, .7], [2.1, 0])), ruff: way(t, [1.2, 0], [1.6, .35], [2.6, .5], [3.0, .05]), crouch: way(t, [0, .15], [.9, 0], [1.24, -.1], [2.4, 0]), roll: t > 2.45 ? .3 * ring_(t, 2.5, 34, 5) : 0, tail: -.2 * way(t, [.6, 0], [1.24, 1], [2.4, 0]) + .3 * ring_(t, 2.45, 16, 5) }),
    land: () => { const down = .95, k = way(t, [0, 1], [down, 0, -1]), f = t < down ? cos((t - .1) * 2 * PI * 3.1) : 0, l = way(t, [down - .1, 0], [down + .1, 1, 1]), q = way(t, [down, 1], [down + .12, .92], [down + .3, .95], [down + .85, 0]); return {
      up: .62 * k * (1 + .06 * f), go: -.75 * k, lean: way(t, [0, .3], [.45, .62], [down, .5], [down + .13, -.12], [down + .55, .05], [down + .9, 0]), legs: 1 - way(t, [down - .06, 0], [down, 1]), wingL: q, wingR: way(t, [down, 1], [down + .16, .92], [down + .36, .95], [down + .95, 0]), flap: t < down ? .95 * (.12 + .62 * f) : way(t, [down, .95 * (.12 + .62 * cos((down - .1) * 2 * PI * 3.1))], [down + .16, .42], [down + .4, .52], [down + .85, 0]), lag: t < down ? .28 * sin((t - .1) * 2 * PI * 3.1) : .28 * sin((down - .1) * 2 * PI * 3.1) * exp((down - t) * 9) + .12 * ring_(t, down, 18, 6),
      fan: way(t, [0, .8], [.4, 1], [down + .1, 1], [down + .8, 0]), tail: way(t, [0, -.6], [.45, -.75], [down - .13, -.05], [down + .1, .5, 1], [down + .32, -.25], [down + .55, .1], [down + .8, 0]), crouch: way(t, [down - .02, 0], [down + .1, .85, -1], [down + .36, .15], [down + .5, .25], [down + .8, 0]), pitch: way(t, [0, .2], [down, .3], [down + .4, .1], [down + .9, 0]), ruff: way(t, [down + .8, 0], [down + 1.1, .6], [down + 1.5, .05]), roll: t > down + 1.05 ? .22 * ring_(t, down + 1.05, 40, 7) : 0, blink: wink(t, down + .02, down + 1.15), open: way(t, [0, .2], [down, .25], [down + .3, 0]) }; },
    walk: () => { const n = t * 2.3; return { step: n, stride: soft(0, .6, n), go: n * PACE, yaw: way(t, [1.2, 0], [1.32, .4], [1.8, .4], [1.95, -.1], [2.6, 0]), tail: .1 * sin(n * PI * 2), blink: wink(t, 1.24, 2.7) }; },
    sweep: () => { const o = way(t, [.1, 0], [.62, 1], [1.25, 1], [1.95, 0]); return { wingL: o, wingR: .12 * o, flap: way(t, [.1, .1], [.55, .75], [1.2, -.55], [1.9, 0]), lag: way(t, [.3, 0], [.6, -.15], [.95, .35], [1.3, .05], [1.8, 0]), bank: way(t, [.1, 0], [.6, -.16], [1.2, .1], [1.9, 0]), twist: way(t, [.1, 0], [.55, .12], [1.2, -.22], [1.9, 0]), crouch: way(t, [0, 0], [.2, .3], [.6, .02], [1.3, .15], [1.9, 0]), tail: way(t, [.2, 0], [.6, .3], [1.2, -.2], [1.8, 0]), fan: way(t, [.2, 0], [.6, .6], [1.3, .5], [1.9, 0]), yaw: way(t, [.2, 0], [.5, .35], [1.3, -.2], [1.9, 0]), blink: wink(t, .3, 1.8) }; },
    shake: () => { const k = way(t, [.1, 0], [.35, 1], [1.05, 1], [1.35, 0]), f = sin(t * 2 * PI * 7.5); return { ruff: way(t, [0, 0], [.3, 1], [1.05, 1], [1.7, .05]), bank: .11 * k * f, roll: .42 * k * sin(t * 2 * PI * 7.5 - .9), twist: .05 * k * f, wingL: .05 * k * (1 + f), wingR: .05 * k * (1 - f), tail: .25 * k * sin(t * 2 * PI * 7.5 + 1), fan: .4 * k, crouch: .2 * k, blink: way(t, [.2, 0], [.35, 1], [1.05, 1], [1.25, 0]) }; },
    hop: () => { const u = (t % .55) / .55, a = clamp((u - .3) / .5), n = floor(t / .55); return { up: .3 * a * (1 - a), go: .26 * (n + a), crouch: way(u, [0, .35], [.22, .45], [.34, -.1], [.8, 0], [.88, .5, -1], [1, .35]), wingL: .1 * sin(PI * a), wingR: .1 * sin(PI * a), legs: .35 * sin(PI * a), tail: way(u, [0, .1], [.35, -.3], [.8, -.2], [.9, .5], [1, .1]) }; } };
  return { breath, ...(A[name] || (() => ({ blink: wink(t % 3.7, 2.2) })))() };
}
