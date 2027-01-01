// Draws only what can be seen, in only as much detail as the distance needs. Lists are refilled just before each frame.
import { T } from './gfx.js';
const all = new Set(), shades = new Set(), PM = new T.Matrix4(), sph = new T.Sphere();
/** what the camera and the sun see; k shortens the detail distances on slower devices */
export const eye = { x: 0, y: 0, z: 0, k: 1, F: new T.Frustum(), S: null, moved: true, hooks: [] };
const last = new Float32Array(16);
export function watch(scene, sun) {
  scene.onBeforeRender = (R, s, cam) => { PM.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); eye.moved = PM.elements.some((v, i) => Math.abs(v - last[i]) > 1e-5) || eye.k !== eye.k0; eye.k0 = eye.k; last.set(PM.elements); eye.F.setFromProjectionMatrix(PM); const e = cam.matrixWorld.elements; eye.x = e[12]; eye.y = e[13]; eye.z = e[14]; for (const f of eye.hooks) f(); for (const o of all) if (shown(o.parent)) o.view(); };
  // stand-ins that only throw shadows are switched on while the shadow map is drawn
  const up = sun.shadow.updateMatrices; sun.shadow.updateMatrices = function (...a) { up.apply(this, a); eye.S = this.getFrustum(); for (const o of all) if (o.shade && shown(o.parent)) o.shade(); for (const m of shades) m.visible = m.count > 0; };
  scene.onAfterRender = () => { for (const m of shades) m.visible = false; };
}
const shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
export const sees = (F, x, y, z, r) => { sph.center.set(x, y, z); sph.radius = r; return F.intersectsSphere(sph); };
export const join = o => (all.add(o), o), leave = o => all.delete(o);
/** marks a mesh as shadow only */
export const shadeOnly = m => { m.visible = false; m.castShadow = true; m.receiveShadow = false; shades.add(m); return m; };
/** tells the card which part of a list changed */
export const sent = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; };
/** many still copies. L: [matrix, x, y, z, radius, scale]; levels: [[up to metres, [[geo, mat, depthMat]...]]...]; shadow: [metres, parts] */
export class Scatter {
  constructor(parent, L, levels, shadow) {
    this.parent = parent; this.q = []; this.D = new Float32Array(L.length); const n = this.n = L.length; this.M = new Float32Array(n * 16); this.C = new Float32Array(n * 5); L.forEach(([m, x, y, z, r, s], i) => { m.toArray(this.M, i * 16); this.C.set([x, y, z, r, s], i * 5); });
    const set = (parts, sh) => { const at = new T.InstancedBufferAttribute(new Float32Array(n * 16), 16); at.setUsage(T.DynamicDrawUsage); return { at, n: 0, ms: parts.map(([g, m, d]) => { const I = new T.InstancedMesh(g, m, 1); I.instanceMatrix = at; I.count = 0; I.frustumCulled = false; I.receiveShadow = true; if (d) I.customDepthMaterial = d; if (sh) shadeOnly(I); parent.add(I); return I; }) }; };
    this.lv = levels.map(([d, p]) => ({ d, ...set(p) })); if (shadow) this.sh = { d: shadow[0], ...set(shadow[1], 1) }; join(this);
  }
  put(l, i) { l.at.array.set(this.M.subarray(i * 16, i * 16 + 16), l.n++ * 16); }
  end(l) { if (l.n) sent(l.at, l.n); for (const m of l.ms) m.count = l.n; }
  /* nearest first, so the card can skip what ends up hidden */
  view() { if (!eye.moved) return; const { C, lv, q, D } = this; q.length = 0; for (const l of lv) l.n = 0; for (let i = 0; i < this.n; i++) { const j = i * 5, x = C[j], y = C[j + 1], z = C[j + 2]; if (!sees(eye.F, x, y, z, C[j + 3])) continue; D[i] = Math.hypot(x - eye.x, y - eye.y, z - eye.z) / C[j + 4] / eye.k; q.push(i); } q.sort((a, b) => D[a] - D[b]); for (const i of q) for (const l of lv) if (D[i] < l.d) { this.put(l, i); break; } lv.forEach((l, k) => { this.end(l); l.ms.forEach((m, j) => { m.visible = l.n > 0; m.renderOrder = (j ? -3 : 3) + k; }); }); }
  shade() { const { C, sh } = this; if (!sh) return; sh.n = 0; for (let i = 0; i < this.n; i++) { const j = i * 5, x = C[j], y = C[j + 1], z = C[j + 2]; if (Math.hypot(x - eye.x, z - eye.z) < sh.d && sees(eye.S, x, y, z, C[j + 3])) this.put(sh, i); } this.end(sh); }
}
/** several shapes in one draw */
export function merge(L) { const g = new T.BufferGeometry(), ix = []; let b = 0; for (const q of L) { const n = q.attributes.position.count; if (q.index) for (const i of q.index.array) ix.push(i + b); else for (let i = 0; i < n; i++) ix.push(i + b); b += n; } for (const k in L[0].attributes) { const A = L[0].attributes[k], o = new A.array.constructor(b * A.itemSize); let at = 0; for (const q of L) { o.set(q.attributes[k].array, at); at += q.attributes[k].array.length; } g.setAttribute(k, new T.BufferAttribute(o, A.itemSize, A.normalized)); } g.setIndex(ix); return g; }
/* ---------- hidden things cost nothing: walls are drawn into the depth buffer first, without colour ---------- */
const depthOnly = new T.MeshBasicMaterial({ colorWrite: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
const still = m => m.isMesh && !m.isInstancedMesh && m.visible && m.renderOrder === 0 && m.material.isMeshStandardMaterial && !m.material.transparent && !m.material.alphaTest && m.material.side === T.FrontSide && m.position.lengthSq() === 0 && m.scale.x === 1 && m.quaternion.w === 1;
export function fill(group) { const todo = [group]; group.traverse(o => { if (o !== group && o.isGroup) todo.push(o); }); for (const g of todo) { const L = g.children.filter(still); if (!L.length || g.userData.filled) continue; g.userData.filled = 1; const m = new T.Mesh(merge(L.map(o => ({ index: o.geometry.index, attributes: { position: o.geometry.attributes.position } }))), depthOnly); m.renderOrder = -10; g.add(m); } }
