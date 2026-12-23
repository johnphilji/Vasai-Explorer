// The 12-car local: a coach you can stand inside, and a light version for distance.
import { T } from '../world/gfx.js';
import { Kit, person } from '../world/models.js';
export const DOORS = [-7.3, -2.43, 2.43, 7.3], FLOOR = 1.22, HALF = 9.75;
const BAND = '#efdfae', SEAT = '#2f5f8f', STEEL = '#c3c8ca', CREAM = '#e6e3d6';
function shell(k, detailed) {
  const p = { paint: 1, gloss: .35 };
  k.box(3.1, .1, 19.7, 0, FLOOR - .05, 0, '#6b6a66'); k.box(2.7, .6, 18.8, 0, .82, 0, '#26282a');
  for (const d of [-1, 1]) for (const z of [-7.6, -5.6, 5.6, 7.6]) k.cyl(.45, .45, .14, d * .84, .45, z, '#4a4d50', { rz: Math.PI / 2 }, detailed ? 14 : 7);
  k.add(new T.CylinderGeometry(1.6, 1.6, 19.7, 12, 1, false, -1.32, 2.64).rotateX(-Math.PI / 2).scale(1, .42, 1), '#a7adaf', { y: 3.5 });
  const E = [-9.85, ...DOORS.flatMap(z => [z - .75, z + .75]), 9.85];
  for (const s of [-1, 1]) {
    k.box(.07, .42, 19.7, s * 1.52, 3.55, 0, '#fff', p); k.box(.075, .1, 19.7, s * 1.525, 3.36, 0, BAND);
    for (let i = 0; i < E.length; i += 2) { const a = E[i], b = E[i + 1], l = b - a, m = (a + b) / 2; k.box(.07, .95, l, s * 1.52, FLOOR + .42, m, '#fff', p); k.box(.078, .22, l, s * 1.522, 2.02, m, BAND); const n = Math.max(1, Math.round(l / 1.1)); for (let j = 0; j <= n; j++) k.box(.07, 1.2, .1, s * 1.52, 2.75, a + l * j / n, '#fff', p); if (detailed) for (let y = 0; y < 5; y++) k.box(.02, .02, l, s * 1.52, 2.3 + y * .2, m, '#4b5052'); else k.box(.03, 1.1, l, s * 1.5, 2.72, m, '#161b1e'); }
    for (const z of DOORS) for (const d of [-1, 1]) k.box(.05, 2.1, .1, s * 1.5, 2.28, z + d * .72, STEEL, { gloss: .6 });
  }
}
export function coachFar() { const k = new Kit(); shell(k, false); for (const z of [-9.85, 9.85]) k.box(3, 2.3, .06, 0, 2.4, z, '#fff', { paint: 1 }); return k.geo(); }
export function coachNear(crowd = 0) {
  const k = new Kit(); shell(k, true); k.box(2.95, .04, 19.6, 0, 3.72, 0, CREAM);
  for (const z of [-9.8, 9.8]) for (const s of [-1, 1]) { k.box(.98, 2.5, .08, s * 1.02, 2.45, z, '#fff', { paint: 1 }); k.box(.96, 2.4, .03, s * 1.02, 2.42, z - Math.sign(z) * .06, CREAM); }
  const bays = [[-4.87], [0], [4.87]].flat(); for (const c of bays) for (const s of [-1, 1]) { for (const d of [-1, 1]) { const z = c + d * .62; k.box(1.0, .08, .46, s * .98, FLOOR + .45, z, SEAT, { gloss: .3 }); k.box(1.0, .55, .06, s * .98, FLOOR + .78, z + d * .25, SEAT, { gloss: .3 }); k.box(.05, .42, .4, s * .55, FLOOR + .2, z, STEEL, { gloss: .5 }); } k.box(.42, .03, 3.0, s * 1.24, 3.02, c, STEEL, { gloss: .8 }); k.box(.03, .1, 3.0, s * 1.03, 3.06, c, STEEL, { gloss: .8 }); if ((c + s) % 2) k.box(.35, .24, .5, s * 1.22, 3.16, c + .5, ['#7a2f3a', '#2f4a3a', '#8a6a3a'][(c + 5) / 5 | 0]); }
  for (const s of [-1, 1]) { k.tube([s * .38, 3.2, -9.4], [s * .38, 3.2, 9.4], .018, STEEL, { gloss: 1 }); for (let z = -9; z <= 9; z += .6) { k.box(.03, .22, .012, s * .38, 3.08, z, '#8b8f91'); k.box(.015, .025, .15, s * .38, 2.96, z, '#e8c23c'); k.box(.015, .1, .02, s * .38, 2.93, z - .065, '#e8c23c'); k.box(.015, .1, .02, s * .38, 2.93, z + .065, '#e8c23c'); k.box(.015, .025, .15, s * .38, 2.88, z, '#e8c23c'); } for (const z of DOORS) k.tube([s * .62, FLOOR, z], [s * .62, 3.68, z], .022, STEEL, { gloss: 1 }); }
  for (let z = -7.8; z < 9; z += 2.6) { k.box(.9, .04, .16, 0, 3.68, z, '#fdf9e8', { lamp: 1 }); k.cyl(.26, .26, .05, 0, 3.6, z + 1.3, '#555a5c', {}, 12); }
  const C = ['#d8d2c2', '#527ba0', '#b0473c', '#6f8f58', '#7a5a90', '#e0c065', '#40505f', '#c98a7a']; let n = 0; const sit = (s, c, d, x) => person(k, { x: s * x, y: FLOOR + .55, z: c + d * .6, pose: 'sit', shirt: C[n++ % 8], bars: [.12, .12, d > 0 ? -.35 : -.35], legs: 1, tint: 0 });
  for (const c of bays) for (const s of [-1, 1]) if ((c * 3 + s + crowd * 2) % 4 < 2) sit(s, c, 1, crowd ? 1.2 : .85); for (const [x, z] of crowd ? [[1.28, 7.0], [-1.25, -2.0], [.45, 5.0]] : [[-1.27, 2.1], [1.25, -7.6], [-.45, -.4], [.42, -4.9]]) person(k, { x, y: FLOOR, z, shirt: C[n++ % 8], tint: 0, saree: n % 3 === 0 }); // standing passengers
  return k.geo();
}
export function cabEnd() { const k = new Kit(); k.box(3.02, 2.45, .1, 0, 2.42, -9.9, '#fff', { paint: 1, gloss: .4 }); k.box(2.5, .85, .06, 0, 2.85, -9.96, '#141c20', { gloss: 1.2 }); k.box(2.98, .22, .12, 0, 2.05, -9.92, BAND); k.box(1.5, .28, .08, 0, 3.47, -9.96, '#1a1a1a'); k.box(1.35, .2, .09, 0, 3.47, -9.97, '#ffab2a', { lamp: 3 }); for (const s of [-1, 1]) { k.cyl(.14, .14, .06, s * 1.0, 1.62, -9.98, '#fff6da', { rx: 1.57, lamp: 1 }); k.cyl(.09, .09, .06, s * .66, 1.62, -9.98, '#b3150f', { rx: 1.57, lamp: 2 }); } k.box(2.6, .4, .3, 0, .6, -9.9, '#2a2c2e'); return k.geo(); }
export function panto() { const k = new Kit(); k.box(1.5, .25, 2.2, 0, 4.2, 0, '#7d8486'); for (const s of [-1, 1]) { k.tube([s * .5, 4.3, .8], [s * .35, 5.1, -.5], .03, '#444'); k.tube([s * .35, 5.1, -.5], [s * .4, 5.85, .4], .025, '#444'); } k.box(1.6, .05, .25, 0, 5.87, .4, '#333'); return k.geo(); }
/** keeps a walker inside the coach: returns allowed [x,z] in coach space */
export function walkInside(x, z, ox, oz) {
  const door = DOORS.some(d => Math.abs(z - d) < .72), lim = door ? 1.5 : 1.3; x = Math.max(-lim, Math.min(lim, x)); if (Math.abs(z) > HALF - .15 && Math.abs(x) > .38) { if (Math.abs(oz) <= HALF - .15) z = Math.sign(z) * (HALF - .15); else x = Math.sign(x) * .38; }
  for (const c of [-4.87, 0, 4.87]) if (Math.abs(z - c) < 1.1 && Math.abs(x) > .36) { if (Math.abs(oz - c) >= 1.1) z = c + Math.sign(oz - c) * 1.1; else x = Math.sign(x) * .36; } return [x, z];
}
