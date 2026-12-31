// Surfaces scanned from real materials (Poly Haven, CC0) and the shader that lays them on the college.
import { T, U, mk } from './gfx.js';
export const small = matchMedia('(pointer: coarse)').matches || (navigator.deviceMemory || 8) < 4;
const got = async u => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r; }; let idx = null; const packs = {};
/** progress of the art download, 0 to 1 */
export const pulled = { n: 0, on: null };
async function pull(k, L) { const all = L.reduce((a, e) => a + e[2], 0), out = new Uint8Array(L.reduce((a, e) => e[0] === k ? a + e[2] : a, 0)), rd = (await got(`data/art${k}.bin`)).body.getReader(); let at = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; out.set(value, at); at += value.length; pulled.n += value.length / all; pulled.on?.(pulled.n); } if (at !== out.length) throw new Error('art' + k + ' cut short'); return out.buffer; }
/** one art file, cut out of the packs made by scripts/pack.py */
export async function art(p) { const I = await (idx ||= got('data/art.json').then(r => r.json())), e = I[p]; if (!e) throw new Error('no art ' + p); const b = await (packs[e[0]] ||= pull(e[0], Object.values(I))); return b.slice(e[1], e[1] + e[2]); }
export const artJSON = async p => JSON.parse(new TextDecoder().decode(await art(p)));
/** decoded off the main thread; half size on phones */
export async function image(url, { srgb = 1, mip = 1, wrap = 1, half = small, aniso = 8 } = {}) {
  const b = new Blob([await art(url)], { type: 'image/webp' }), o = { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' }; let i = await createImageBitmap(b, o);
  if (half && i.width > 512) { const w = i.width >> 1, h = i.height >> 1; i.close(); i = await createImageBitmap(b, { ...o, resizeWidth: w, resizeHeight: h, resizeQuality: 'medium' }); }
  const t = new T.Texture(i); t.flipY = false; if (srgb) t.colorSpace = T.SRGBColorSpace; if (wrap) t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = mip ? aniso : 1; t.generateMipmaps = !!mip; if (!mip) t.minFilter = T.LinearFilter; t.needsUpdate = true; return t;
}
const TX = {}, NAMES = 'brick conc corr dirt floor granite grass herr kota old palm pave plank road stone terra tumble wall wood'.split(' ');
export async function loadScan(tick) { await Promise.all(NAMES.flatMap(n => [image(`scan/${n}.webp`).then(t => { TX[n] = t; tick?.(); }), image(`scan/${n}_n.webp`, { srgb: 0 }).then(t => { TX[n + '_n'] = t; tick?.(); })])); }
export const scan = n => TX[n];
/** Material from a scan. m = metres per repeat. flags: laid (has a pattern, never blended), out (gets rain), wall (monsoon stains), lawn */
export function surf(name, m, { gain = 1, soft = 0, bump = 1, rough = [1, 0], flags = '', stain = .75, u = {}, f = [], ...o } = {}) {
  const S = t => { t = t.clone(); t.repeat.set(1 / (m[0] || m), 1 / (m[1] || m)); t.needsUpdate = true; return t; }, F = flags.split(' ').filter(Boolean), def = F.map(x => `#define S_${x.toUpperCase()}\n`).join('');
  return mk(new T.MeshStandardMaterial({ vertexColors: true, map: S(TX[name]), normalMap: S(TX[name + '_n']), normalScale: new T.Vector2(bump, bump), ...o }), 'sc' + F.join(''), {
    u: { uGR: { value: new T.Vector4(gain, rough[0], rough[1], stain) }, uSoft: { value: soft }, ...u }, fh: def + 'uniform vec4 uGR; uniform float uSoft; vec3 sNR; vec3 sWP; vec3 sG; float sPud;\n', f: [['map_fragment', `
 vec2 su=vMapUv; vec4 sc=texture2D(map,su); sNR=texture2D(normalMap,su).rgb;
#ifndef S_LAID
 { float kk=smoothstep(.42,.58,texture2D(uNoise,su*.083+.13).r); vec2 s2=su*.79+vec2(.37,.61); sc=mix(sc,texture2D(map,s2),kk); sNR=mix(sNR,texture2D(normalMap,s2).rgb,kk); }
#endif
 diffuseColor.rgb*=mix(sc.rgb,vec3(.45),uSoft)*uGR.x; sWP=vFW+cameraPosition; sG=normalize(cross(dFdx(vFW),dFdy(vFW))); sPud=0.;`],
    ['color_fragment', `#include <color_fragment>
 { float hs=dot(sWP.xz,vec2(-sG.z,sG.x)), m1=texture2D(uNoise,sWP.xz*.021+sWP.y*.017).r, m2=texture2D(uNoise,sWP.xz*.13+sWP.y*.09).g;
#ifdef S_WALL
  if(abs(sG.y)<.5){ float s1=texture2D(uNoise,vec2(hs*.21,sWP.y*.012)).r,s2=texture2D(uNoise,vec2(hs*.043,sWP.y*.05)).g,s3=texture2D(uNoise,vec2(hs*.83,sWP.y*.035)).r;
   float st=smoothstep(.47,.74,s1*.5+s2*.5)*(.35+1.1*s3)*uGR.w, sp=smoothstep(.9,.0,sWP.y)*(.2+m2*.7)*uGR.w; diffuseColor.rgb*=mix(vec3(1.),vec3(.40,.37,.32),clamp(st,0.,.85)); diffuseColor.rgb*=mix(vec3(1.),vec3(.50,.45,.38),clamp(sp,0.,.8)); }
  diffuseColor.rgb*=.86+m1*.28;
#else
  diffuseColor.rgb*=.80+m1*.26+m2*.14;
#endif
#ifdef S_LAWN
  diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.35,1.02,.62),smoothstep(.45,.7,m2)*.6);
#endif
#ifdef S_OUT
  float up=smoothstep(.6,.9,abs(sG.y)); sPud=smoothstep(.47,.60,texture2D(uNoise,sWP.xz*.037+.4).r*.75+(1.-sc.r)*.12)*uWet*up; diffuseColor.rgb*=1.-uWet*mix(.18,.42,up)*(1.-sPud*.2);
#endif
 }`],
    ['roughnessmap_fragment', `float roughnessFactor=clamp(sNR.b*uGR.y+uGR.z,.04,1.);
#ifdef S_OUT
 roughnessFactor=mix(roughnessFactor,roughnessFactor*.55,uWet); roughnessFactor=mix(roughnessFactor,.05,sPud);
#endif`],
    ['normal_fragment_maps', `{ vec3 mn; mn.xy=(sNR.xy*2.-1.)*normalScale*(1.-sPud*.93); mn.z=sqrt(max(.05,1.-dot(mn.xy,mn.xy))); normal=normalize(tbn*mn);
#ifdef S_OUT
  if(sPud>.01){ vec2 rp=texture2D(uNoise,sWP.xz*.9+uTime*.21).rg-texture2D(uNoise,sWP.xz*1.1-uTime*.17).gr; normal=normalize(normal+(viewMatrix*vec4(rp.x,0.,rp.y,0.)).xyz*.10*sPud); }
#endif
 }`], ...f] });
}
/* ---------- photographed skies ---------- */
export const SK = { t: {}, i: null };
export async function loadSky(tick) { SK.i = await artJSON('scan/sky.json'); await Promise.all(Object.keys(SK.i).map(n => image(`scan/sky_${n}.webp`, { srgb: 0, mip: 0 }).then(t => { t.wrapT = T.ClampToEdgeWrapping; SK.t[n] = t; tick?.(); }))); }
