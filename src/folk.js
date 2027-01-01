// People: photo-textured characters and motion capture (Microsoft Rocketbox, MIT licence), posed on the GPU.
import { eye, sees, sent, join, shadeOnly } from './lod.js';
import { T, U, mk, hash, lerp } from './gfx.js';
import { image, small, art, artJSON } from './scan.js';
const D2 = Math.PI / 180, Qn = () => new T.Quaternion(), V3 = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), eul = (x, y = 0, z = 0) => Qn().setFromEuler(new T.Euler(x * D2, y * D2, z * D2, 'YXZ')), aim = (a, b) => Qn().setFromUnitVectors(a.clone().normalize(), V3(...b).normalize());
const S = Math.sin, C = Math.cos, TAU = Math.PI * 2;
/* poses made in code for things the motion library has no clip for: arms as directions (upper, fore), legs as angles, x for the right side and mirrored for the left */
const hang = (s = 0, e = 14) => ({ u: [.10, -1, .03 + s], f: [.05, -1, -S(e * D2)], h: 4 }), stand = (sh = 0) => [{ t: 1 + sh * 3, k: 2 + sh * 5, f: 0, ab: 2 }, { t: 1 - sh * 3, k: 2, f: 0, ab: 2 }], seat = (o = {}) => [{ t: 86, k: 84 + (o.k || 0), f: 0, ab: o.ab ?? 5 }, { t: 85, k: 88 - (o.k || 0), f: 0, ab: o.ab ?? 5 }];
const CLIP = {
  write: [64, .22, t => { const b = S(t * TAU), c = S(t * TAU * 6); return { leg: seat({ k: 6 }), arm: [{ u: [.32, -.72, -.62], f: [-.45 + c * .04, -.18, -.88], h: 0, tw: 70 }, { u: [.36, -.7, -.6], f: [-.75, -.16, -.62], h: 0, tw: 70 }], pel: [-4, 0, 0], sp: [-7, 0, 0], ch: [-6, 0, 0], neck: [-10, 0, 0], head: [-12 + b * 8, b * 10, 0], curl: 38 }; }],
  type: [32, .5, t => { const a = S(t * TAU * 3), b = C(t * TAU * 4); return { leg: seat({ k: -4 }), arm: [{ u: [.2, -.9, -.4], f: [-.14, -.03, -1], h: 4 + a * 5, tw: 70 }, { u: [.2, -.9, -.4], f: [-.14, -.03, -1], h: 4 + b * 5, tw: 70 }], pel: [-2, 0, 0], sp: [-3, 0, 0], ch: [-3, 0, 0], neck: [-3, 0, 0], head: [-2, S(t * TAU) * 6, 0], curl: 34 }; }],
  eat: [64, .2, t => { const c = Math.max(0, S(t * TAU)) ** 2; return { leg: seat({ k: 8 }), arm: [{ u: [.3, -.8, -.5], f: [-.4, -.1 + c * .95, -.85 + c * .3], h: 0, tw: 60 }, { u: [.34, -.75, -.55], f: [-.7, -.14, -.65], h: 0, tw: 70 }], pel: [-3, 0, 0], sp: [-5, 0, 0], ch: [-4, 0, 0], head: [-5 + c * 4, S(t * TAU * 2) * 12, 0], curl: 46 }; }],
  play: [32, .8, t => { const a = S(t * TAU), b = C(t * TAU); return { leg: [{ t: 26 + b * 5, k: 38, f: 0, ab: 14 }, { t: 24 - b * 5, k: 36, f: 0, ab: 14 }], arm: [{ u: [.5, -.7 + a * .15, -.35 - a * .3], f: [.3 - a * .8, .1 + a * .25, -.9], h: 0, tw: 40 }, { u: [.5, -.8, -.1], f: [.1, -.2, -.9], h: 0 }], pel: [-10, a * 12, 0], sp: [-8, a * 10, 0], ch: [-6, a * 12, 0], head: [16, -a * 26, 0], curl: 58 }; }],
  drive: [32, .3, t => { const a = S(t * TAU); return { y: .0, leg: [{ t: 78, k: 52, f: 26, ab: 5 }, { t: 72, k: 58, f: 14, ab: 12 }], arm: [{ u: [.18, -.72, -.66], f: [-.02, .34 + a * .03, -.94], h: 0, tw: 20 }, { u: [.18, -.72, -.66], f: [-.02, .34 - a * .03, -.94], h: 0, tw: 20 }], pel: [14, 0, 0], sp: [1, 0, 0], ch: [-2, 0, 0], head: [-10, a * 5, 0], curl: 74, seat: 1 }; }],
  ride: [32, .3, t => { const a = S(t * TAU); return { leg: [{ t: 70, k: 78, f: 0, ab: 13 }, { t: 70, k: 78, f: 0, ab: 13 }], arm: [{ u: [.34, -.62, -.72], f: [.0, -.12, -1], h: 0, tw: 50 }, { u: [.34, -.62, -.72], f: [.0, -.12, -1], h: 0, tw: 50 }], pel: [-4, 0, 0], sp: [-5, 0, 0], ch: [-4, 0, 0], head: [8, a * 6, 0], curl: 76, seat: 1 }; }],
  jump: [8, 1, t => ({ leg: [{ t: 52, k: 74, f: -22, ab: 5 }, { t: 14, k: 44, f: -34, ab: 5 }], arm: [{ u: [.55, -.55, .25], f: [.3, -.2, -.8], h: 0 }, { u: [.6, -.35, -.55], f: [.2, .3, -.8], h: 0 }], pel: [-6, 0, 0], sp: [-4, 0, 0], ch: [-2, 0, 0], head: [4, 0, 0], curl: 40 })],
  shoot: [16, 1, t => ({ leg: stand(.2), arm: [{ u: [.18, .62, -.75], f: [-.12, .95, -.12], h: -30 }, { u: [.22, .6, -.75], f: [-.3, .9, -.2], h: -10 }], pel: [0, 0, 0], sp: [2, 0, 0], ch: [3, 0, 0], head: [10, 0, 0], curl: 30 })],
};
export const folk = { ready: 0, V: {}, clip: { m: {}, f: {} }, tex: {} };
const SKIN = `attribute vec4 aB,aW; attribute vec4 iA; uniform sampler2D uB; mat4 SK;
mat4 bm(float b,int r){ int x=int(b+.5)*3; vec4 p=texelFetch(uB,ivec2(x,r),0),q=texelFetch(uB,ivec2(x+1,r),0),s=texelFetch(uB,ivec2(x+2,r),0); return mat4(p.x,q.x,s.x,0.,p.y,q.y,s.y,0.,p.z,q.z,s.z,0.,p.w,q.w,s.w,1.); }
mat4 row(int r){ mat4 m=bm(aB.x,r)*aW.x; if(aW.y>0.) m+=bm(aB.y,r)*aW.y; if(aW.z>0.) m+=bm(aB.z,r)*aW.z; if(aW.w>0.) m+=bm(aB.w,r)*aW.w; return m; }
mat4 at(float f){ float i=floor(f); return row(int(i))*(1.-f+i)+row(int(i)+1)*(f-i); }
#ifdef FAR
void pose(){ SK=row(int(iA.x+fract(uTime*iA.z+iA.w)*iA.y*.9999+.5)); }
#elif defined(HERO)
void pose(){ SK=at(iA.x); if(iA.z>.001) SK=SK*(1.-iA.z)+at(iA.y)*iA.z; }
#else
void pose(){ SK=at(iA.x+fract(uTime*iA.z+iA.w)*iA.y*.9999); }
#endif\n`;
const VERT = 'vec3 transformed=(SK*vec4(position/14000.,1.)).xyz;', VAR = 'varying vec3 vRest,vTop; varying vec4 vSk; varying float vHand;\n';
// skin is moved to the person's own tone, cloth above the waist is re-dyed, hair goes to black or dark brown
const FRAG = `
 vec3 kc=texture2D(map,vMapUv).rgb; vec4 kn=texture2D(normalMap,vMapUv); float sk=kn.b, L0=dot(kc,vec3(.3,.6,.1)), rgh=.86; if(vMapUv.x<.5926) sk=max(sk,smoothstep(.35,.8,vHand)*uHands);
#ifdef BAG
 float h=fract(vSk.z*7.3+vSk.x*3.1); kc=h<.45?vec3(.022,.023,.026):h<.7?vec3(.03,.05,.10):h<.85?vec3(.10,.10,.105):vec3(.045,.06,.05); kc*=.75+.5*texture2D(uNoise,vRest.xy*3.+vRest.z).r; if(abs(fract(vRest.y*5.5)-.5)<.012) kc*=.3; kn=vec4(.5,.5,0.,1.); sk=0.;
#else
 if(vMapUv.x<.5926){ float up=smoothstep(.96,1.0,vRest.y); vec3 dy=kc; if(vSk.z>.01){ float a=vSk.z*6.2832,c=cos(a),s=sin(a); vec3 k=vec3(.57735); dy=max(vec3(0.),kc*c+cross(k,kc)*s+k*dot(k,kc)*(1.-c)); } kc=mix(kc,mix(kc*mix(.62,1.12,vSk.w),dy*vTop,up),1.-sk); if(vRest.y<.12) rgh=.55; }
 else { float fl=dot(uFace,vec3(.3,.6,.1)), hr=max((1.-sk)*smoothstep(min(.34,fl*.8),min(.12,fl*.3),L0),vMapUv.y<.3125?uHair:0.); kc=mix(kc,mix(vec3(L0),kc,.45)*vSk.y,hr); rgh=mix(rgh,.68,hr); if(vMapUv.y>.3125&&vMapUv.x<.62&&vRest.y>1.5) rgh=.25; }
 { vec3 tn=mix(vec3(.17,.082,.043),vec3(.50,.275,.165),vSk.x); kc=mix(kc,kc*min(tn/uFace,vec3(1.7)),sk); rgh=mix(rgh,.50,sk); }
#endif
 diffuseColor.rgb=kc;`;
function mats(V, kind) {
  const hero = kind === 'hero', def = hero ? '#define HERO\n' : kind === 'bag' ? '#define BAG\n' : kind === 'far' ? '#define FAR\n' : '', u = { uB: { value: folk.tex[V.sex] }, uFace: { value: new T.Vector3(...V.skin) }, uHair: { value: /f5|g0/.test(V.id) ? 0 : 1 }, uHands: { value: 1 } }, bag = kind === 'bag';
  const m = mk(new T.MeshStandardMaterial({ map: V.map, normalMap: V.nor, normalScale: new T.Vector2(.9, .9), alphaTest: bag ? 0 : .38, alphaToCoverage: !bag, side: bag ? T.FrontSide : T.DoubleSide }), 'fk' + kind, { u, vh: def + SKIN + VAR + 'attribute vec3 iTop; attribute vec4 iSk;\n', fh: def + VAR + 'uniform vec3 uFace; uniform float uHair,uHands;\n',
    v: [['beginnormal_vertex', 'pose(); vec3 objectNormal=mat3(SK)*normal; vRest=position/14000.; vTop=iTop; vSk=iSk; vHand=aB.x>12.5&&aB.x<18.5||aB.x>26.5?1.:0.;'], ['begin_vertex', VERT]],
    f: [['map_fragment', 'diffuseColor.a*=' + (bag ? '1.' : 'texture2D(map,vMapUv).a') + ';'], ['color_fragment', FRAG], ['roughnessmap_fragment', 'float roughnessFactor=rgh;'],
      ['normal_fragment_maps', '{ vec3 mn=vec3((kn.xy*2.-1.)*normalScale,0.); mn.z=sqrt(max(.05,1.-dot(mn.xy,mn.xy))); normal=normalize(tbn*mn); }'], ['lights_physical_fragment', '#include <lights_physical_fragment>\n material.specularColor=vec3(mix(.022,.034,sk));'],
      ['lights_fragment_end', '#include <lights_fragment_end>\n { float wr=pow(1.-saturate(dot(normal,normalize(vViewPosition))),2.); reflectedLight.indirectDiffuse*=1.+(1.-sk)*wr*.35; reflectedLight.directDiffuse+=reflectedLight.directDiffuse*vec3(.16,.02,.0)*sk; reflectedLight.indirectDiffuse+=reflectedLight.indirectDiffuse*vec3(.10,.01,.0)*sk; }']] });
  const d = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }); d.onBeforeCompile = s => { Object.assign(s.uniforms, U, u); s.vertexShader = def + 'uniform float uTime;\n' + SKIN + s.vertexShader.replace('#include <begin_vertex>', 'pose(); ' + VERT); }; d.customProgramCacheKey = () => 'fkd' + kind; return { m, d };
}
const geoOf = (buf, P, i) => { const g = new T.BufferGeometry(), A = (k, C_, n, z) => new T.BufferAttribute(new C_(buf, P[k][0], P[k][1]), n, z); P.at ||= { position: A('p', Int16Array, 4), normal: A('n', Int8Array, 4, true), uv: A('uv', Uint16Array, 2, true), aB: A('b', Uint8Array, 4), aW: A('w', Uint8Array, 4, true) }; for (const k in P.at) g.setAttribute(k, P.at[k]); g.setIndex(new T.BufferAttribute(new Uint16Array(buf, P[i][0], P[i][1]), 1)); g.boundingSphere = new T.Sphere(V3(0, .9, 0), 1.4); g.boundingBox = new T.Box3(V3(-1, 0, -1), V3(1, 2, 1)); return g; };
/** every frame of every clip as bone matrices, for one skeleton */
function bake(p0, M, buf, sex) {
  const J = p0.J.map(j => V3(...j)), Qi = p0.Q.map(q => new T.Quaternion(...q).invert()), N = M.bones.length, id = n => M.bones.indexOf(n), W = N * 3, CL = folk.clip[sex]; let tot = 0; for (const k in M.clips) tot += M.clips[k][sex].n + 1; for (const k in CLIP) tot += CLIP[k][0] + 1;
  const D = new Uint16Array(W * tot * 4), H = T.DataUtils.toHalfFloat, G = Array.from({ length: N }, Qn), P = J.map(j => j.clone()), dir = (a, b) => J[id(b)].clone().sub(J[id(a)]), v = V3(), m = new T.Matrix4(); let r = 0;
  const fk = () => { for (let b = 0; b < N; b++) { const q = M.parent[b]; if (q >= 0) P[b].copy(J[b]).sub(J[q]).applyQuaternion(G[q]).add(P[q]); } }, put = (ox, oy) => { for (let b = 0; b < N; b++) { m.makeRotationFromQuaternion(G[b]); const E = m.elements, j = J[b], o = (r * W + b * 3) * 4; for (let k = 0; k < 3; k++) { D[o + k * 4] = H(E[k]); D[o + k * 4 + 1] = H(E[4 + k]); D[o + k * 4 + 2] = H(E[8 + k]); D[o + k * 4 + 3] = H([P[b].x + ox, P[b].y + oy, P[b].z][k] - (E[k] * j.x + E[4 + k] * j.y + E[8 + k] * j.z)); } } r++; };
  for (const k in M.clips) { const c = M.clips[k][sex], q = new Int16Array(buf, ...c.q), p = new Int16Array(buf, ...c.p); CL[k] = { r, n: c.n, rate: 1 / c.dur, stride: c.stride }; for (let f = 0; f <= c.n; f++) { for (let b = 0; b < N; b++) { const o = (f * N + b) * 4; G[b].set(q[o], q[o + 1], q[o + 2], q[o + 3]).normalize().multiply(Qi[b]); } P[0].set(p[f * 3] / 1e4, p[f * 3 + 1] / 1e4, p[f * 3 + 2] / 1e4); fk(); put(0, 0); } }
  for (const [name, [n, rate, fn]] of Object.entries(CLIP)) {
    CL[name] = { r, n, rate }; for (let f = 0; f <= n; f++) {
      const p = fn(f / n), set = (b, q) => G[id(b)].copy(q), mul = (a, b) => a.clone().multiply(b), e = (x = [0, 0, 0]) => eul(...x), pel = e(p.pel), s1 = mul(pel, e(p.sp.map(v => v / 2))), s2 = mul(s1, e(p.sp.map(v => v / 2))), ch = mul(s2, e(p.ch)), nk = mul(ch, e(p.neck || [0, 0, 0])), hd = mul(nk, e(p.head)); set('pelvis', pel); set('spine1', s1); set('spine2', s2); set('chest', ch); set('neck', nk); set('head', hd); set('jaw', mul(hd, eul(p.jaw || 0)));
      [['R', 1], ['L', -1]].forEach(([s, k], i) => { const a = p.arm[i], X = d => [d[0] * k, d[1], d[2]], up = mul(ch, aim(dir('uar' + s, 'lar' + s), X(a.u))), fd = V3(...X(a.f)).normalize(), ud = V3(...X(a.u)).normalize(), b0 = aim(dir('uar' + s, 'lar' + s), X(a.u)), cur = dir('lar' + s, 'han' + s).applyQuaternion(b0), q = Qn().setFromUnitVectors(cur.normalize(), fd), lo = mul(ch, mul(q, b0)), tw = Qn().setFromAxisAngle(fd, (a.tw || 0) * D2 * -k), ha = mul(ch, mul(tw, mul(q, b0))); lo.slerp(mul(ch, mul(Qn().setFromAxisAngle(fd, (a.tw || 0) * D2 * -k * .45), mul(q, b0))), 1); set('cla' + s, mul(ch, eul(0, 0, k * Math.max(0, ud.y + .55) * 16))); set('uar' + s, up); set('lar' + s, lo);
        const hx = dir('han' + s, 'fin' + s).normalize(), ax = V3().crossVectors(V3(0, 0, -1), hx).normalize(), fl = d => Qn().setFromAxisAngle(ax, -d * D2 * k * (s === 'R' ? 1 : 1)); set('han' + s, mul(ha, fl(a.h || 0))); set('fin' + s, mul(ha, fl((a.h || 0) + p.curl * .7))); set('tip' + s, mul(ha, fl((a.h || 0) + p.curl * 1.7))); set('thu' + s, mul(ha, fl((a.h || 0) + p.curl * .35)));
        const l = p.leg[i], T1 = mul(e([0, p.pel[1], 0]), aim(dir('ule' + s, 'lle' + s), [k * S(l.ab * D2), -C(l.t * D2), -S(l.t * D2)])), kn = l.t - l.k, T2 = mul(e([0, p.pel[1], 0]), aim(dir('lle' + s, 'foo' + s), [k * S(l.ab * .5 * D2), -C(kn * D2), -S(kn * D2)])), ft = mul(e([0, p.pel[1] * .5, 0]), eul(l.f, -k * (l.ab * .8))); set('ule' + s, T1); set('lle' + s, T2); set('foo' + s, ft); set('toe' + s, l.f < -3 ? mul(ft, eul(-l.f * .75)) : ft); });
      P[0].copy(J[0]); fk(); let lo = 9; if (p.seat) lo = P[0].y; else for (const s of 'LR') { const f_ = id('foo' + s), t = id('toe' + s), aH = J[f_].y; for (const [b, x, y, z] of [[f_, 0, -aH, .05], [f_, 0, -J[t].y - (aH - J[t].y), J[t].z - J[f_].z], [t, 0, -J[t].y, -.07]]) lo = Math.min(lo, P[b].y + v.set(x, y, z).applyQuaternion(G[b]).y); } put(p.x || 0, -lo + (p.bob || 0));
    }
  } const t = new T.DataTexture(D, W, tot, T.RGBAFormat, T.HalfFloatType); t.needsUpdate = true; return t;
}
export async function loadFolk(tick) {
  const [M, buf] = await Promise.all([artJSON('people/people.json'), art('people/people.bin')]);
  for (const s of ['m', 'f']) { folk.tex[s] = bake(M.people.find(p => p.sex === s), M, buf, s); await new Promise(r => setTimeout(r)); } const bag = geoOf(buf, M.bag, 'crowd');
  await Promise.all(M.people.map(async p => { const V = { ...p }; [V.map, V.nor] = await Promise.all([image(`people/${p.id}.webp`, { wrap: 0, aniso: 4 }), image(`people/${p.id}_n.webp`, { srgb: 0, wrap: 0, aniso: 2 })]); V.g = { hero: geoOf(buf, V, 'hero'), crowd: geoOf(buf, V, 'crowd'), far: geoOf(buf, V, 'far'), bag }; V.mat = {}; for (const k of ['hero', 'crowd', 'far', 'bag']) V.mat[k] = mats(V, k); folk.V[p.id] = V; tick?.(); })); folk.ready = 1;
}
/* cloth dyes: mostly faded and dark, the way a real corridor looks */
const DYE = [[1, 1, 1], [1, 1, 1], [.55, .62, .78], [.85, .55, .50], [.42, .44, .48], [.95, .86, .66], [.60, .74, .60], [.72, .60, .78], [.9, .9, .92], [.50, .66, .72], [.80, .66, .52]], STUD = ['m0', 'f0', 'm1', 'f1', 'm4', 'f2', 'm5', 'f3', 'm6', 'f4', 'm2', 'f5', 'm3', 'm1', 'f0', 'm5'];
/** look: {id, skin 0-1, hair 0-1, dye [r,g,b], hue 0-1, low 0-1, bag} */
export const lookOf = (n, id) => { id ||= STUD[hash(n, 8) * STUD.length | 0]; return { id, skin: .10 + hash(n, 13) * .72, hair: hash(n, 14) ** 2, dye: DYE[hash(n, 9) * DYE.length | 0], hue: hash(n, 10) < .5 ? 0 : hash(n, 12), low: hash(n, 11), bag: hash(n, 18) < .5 }; };
/** many people sharing a body: InstancedMesh with pose and colour per instance */
export class Bunch {
  constructor(id, kind, n, shadow = kind !== 'bag') { const V = folk.V[id], src = V.g[kind], g = new T.BufferGeometry(), M = V.mat[kind]; this.clip = folk.clip[V.sex]; g.index = src.index; for (const k in src.attributes) g.setAttribute(k, src.attributes[k]); g.boundingSphere = src.boundingSphere; g.boundingBox = src.boundingBox; const A = (k, s) => { const a = new T.InstancedBufferAttribute(new Float32Array(n * s), s); g.setAttribute(k, a); return this[k] = a; }; A('iA', 4).setUsage(T.DynamicDrawUsage); A('iTop', 3); A('iSk', 4); const m = this.m = new T.InstancedMesh(g, M.m, n); m.customDepthMaterial = M.d; m.castShadow = shadow; m.receiveShadow = true; m.frustumCulled = false; m.renderOrder = -5; }
  look(i, o) { this.iTop.array.set(o.dye || [1, 1, 1], i * 3); this.iSk.array.set([o.skin ?? .4, .22 + (o.hair ?? .1) * .75, o.hue || 0, o.low ?? .8], i * 4); for (const k of ['iTop', 'iSk']) this[k].needsUpdate = true; return this; }
  /** crowd clip: rate in cycles a second; for walk and run it is the speed over 1.42 or 2.7 m */
  play(i, clip, phase = 0, rate) { const c = this.clip[clip]; this.iA.array.set([c.r, c.n, rate === undefined ? c.rate : c.stride ? rate * (clip === 'run' ? 2.7 : 1.42) / c.stride : rate, phase], i * 4); this.iA.needsUpdate = true; return this; }
  rows(i, a, b, k) { this.iA.array.set([a, b, k, 0], i * 4); this.iA.needsUpdate = true; }
}
/** a crowd of one body: full detail close by, a light version further off, nothing out of sight. Matrices are in the parent's space */
export class Crowd {
  constructor(parent, id, n, { shadow = true, near = 17, far = 140 } = {}) { this.parent = parent; this.n = n; this.near = near; this.far = far; this.clip = folk.clip[folk.V[id].sex]; const A = s => ({ array: new Float32Array(n * s) }); this.iA = A(4); this.iTop = A(3); this.iSk = A(4); this.M = new Float32Array(n * 16); this.on = new Uint8Array(n); this.bag = new Uint8Array(n); const B = k => { const b = new Bunch(id, k, n, false); b.m.instanceMatrix.setUsage(T.DynamicDrawUsage); b.m.count = 0; parent.add(b.m); return b; }; this.a = B('crowd'); this.b = B('far'); this.c = B('bag'); if (shadow) { this.s = B('far'); shadeOnly(this.s.m); } join(this); }
  set(i, m, on = 1) { m.toArray(this.M, i * 16); this.on[i] = on ? 1 : 0; return this; }
  put(b, i) { const j = b.m.count++; b.m.instanceMatrix.array.set(this.M.subarray(i * 16, i * 16 + 16), j * 16); b.iA.array.set(this.iA.array.subarray(i * 4, i * 4 + 4), j * 4); b.iSk.array.set(this.iSk.array.subarray(i * 4, i * 4 + 4), j * 4); b.iTop.array.set(this.iTop.array.subarray(i * 3, i * 3 + 3), j * 3); }
  end(b) { const n = b.m.count; if (n) for (const a of [b.m.instanceMatrix, b.iA, b.iTop, b.iSk]) sent(a, n); }
  each(f) { const e = this.parent.matrixWorld.elements, M = this.M; for (let i = 0; i < this.n; i++) if (this.on[i]) { const j = i * 16, x = M[j + 12], y = M[j + 13], z = M[j + 14], X = e[0] * x + e[4] * y + e[8] * z + e[12], Y = e[1] * x + e[5] * y + e[9] * z + e[13] + .9, Z = e[2] * x + e[6] * y + e[10] * z + e[14]; f(i, X, Y, Z, Math.hypot(X - eye.x, Y - eye.y, Z - eye.z)); } }
  view() { const { a, b, c } = this; a.m.count = b.m.count = c.m.count = 0; this.each((i, x, y, z, d) => { if (d > this.far || !sees(eye.F, x, y, z, 1.3)) return; const close = d < this.near * eye.k; this.put(close ? a : b, i); if (close && this.bag[i]) this.put(c, i); }); for (const q of [a, b, c]) { this.end(q); q.m.visible = q.m.count > 0; } }
  shade() { const s = this.s; if (!s) return; s.m.count = 0; this.each((i, x, y, z, d) => { if (d < 48 && sees(eye.S, x, y, z, 1.3)) this.put(s, i); }); this.end(s); }
}
Crowd.prototype.look = Bunch.prototype.look; Crowd.prototype.play = Bunch.prototype.play;
/** one close-up person with blended animation. Add .root to a scene, call update(dt) */
export class Actor {
  constructor(look) { this.root = new T.Group(); this.a = ['idle', 0]; this.b = null; this.k = 0; this.dress(look); }
  dress(look) { for (const b of this.parts || []) this.root.remove(b.m); this.look = look; this.parts = ['hero', ...(look.bag ? ['bag'] : [])].map(k => { const b = new Bunch(look.id, k, 1); b.look(0, look); b.m.setMatrixAt(0, new T.Matrix4()); b.m.frustumCulled = true; this.root.add(b.m); return b; }); this.update(0); }
  play(n, fade = .25) { if ((this.b || this.a)[0] === n) return this; if (this.b) this.a = this.k > .5 ? this.b : this.a; const w = c => c === 'walk' || c === 'run'; this.b = [n, w(n) && w(this.a[0]) ? this.a[1] : w(n) ? 0 : Math.random() * .3]; this.k = 0; this.fade = fade; if (!fade) { this.a = this.b; this.b = null; } return this; }
  /** rate: cycles per second for the moving clip, null keeps the clip's own */
  update(dt, rate = null) { const go = c => { const q = this.parts[0].clip[c[0]]; c[1] = (c[1] + dt * (rate !== null && q.stride ? rate * (c[0] === 'run' ? 2.7 : 1.42) / q.stride : q.rate)) % 1; return q.r + c[1] * q.n * .9999; }; const a = go(this.a); let b = a; if (this.b) { this.k += dt / this.fade; b = go(this.b); if (this.k >= 1) { this.a = this.b; this.b = null; } } const k = this.b ? this.k * this.k * (3 - 2 * this.k) : 0; this.parts.forEach((p, i) => i ? p.bag(a, b, k, !!this.b) : p.rows(0, this.b ? a : b, b, k)); }
}
/* the bag moves with the same pose; its shader reads a clip row, so freeze the clip on the current frame */
Bunch.prototype.bag = function (a, b, k, two) { this.iA.array.set([two && k < .5 ? a : b, 0, 0, 0], 0); this.iA.needsUpdate = true; };
