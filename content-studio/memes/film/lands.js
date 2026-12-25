// Whole places in 3D for the look "paper", one file for each place. The key is the name of the place in a film plan ("place": "wall").
//
// export default {
//   light: { color, power, sky, ground, fill, reach, fog: [color, from, to] },   the sun and the light of the sky; reach: so many metres around the people have shadows; fog in metres behind the people. All of it can be left out
//   sky(g, x) {},            paints what is far away behind the 3D place into the 2D context g: the picture is x.W wide and x.H high, the ground ends at .4 of the height, x.t is the time
//   floor(K, x) {},          gives the ground: { map, bump, size, color, rough, deep }, two canvases that repeat every "size" metres
//   build(land, x, q) {},    puts the solid things into the group "land". q is the picture of the film plan
//   move(land, x) {},        for every picture: what moves, always computed from x.t alone
//   over(g, x) {},           paints what is in front of everybody into the 2D context g, like rain
// }
// In "land" one unit is one metre: x to the right, y up, z to the viewer. 0, 0, 0 is the middle of the line where the people stand (a man is 1.7 high). The viewer is 7.6 m in front of it and 1.46 m high in a wide picture, 3 m and 1.16 m in an upright one, and at a distance of d metres he sees .36 * d metres to the left and to the right.
// Every direct child of "land" is one piece of the pop-up book: it stands upright and rises alone when the place unfolds, the first child first.
// x holds the tools: T (three.js), K.noise(seed) (a function that gives numbers from 0 to 1, always the same ones), mesh(group, geometry, material, [x, y, z], [rx, ry, rz], { line, cast }) (line: a dark edge so many metres wide, like the lines of the figures; cast: false has no shadow),
// stuff({ color, map, roughness ... }) (a material), tex(canvas, { repeat: [a, b], flat }) , canvas(w, h) -> [canvas, context], once(name, f) (keeps what was made), masonry, cobbles, planks, weave, straws, specks, clouds, cumulus (painted textures, see world.js), clamp, mix, io, hsl, PI.
import wall from "./lands/wall.js";
import cricket from "./lands/cricket.js";
import paris from "./lands/paris.js";
import field from "./lands/field.js";
export const LANDS = { wall, cricket, paris, field };
