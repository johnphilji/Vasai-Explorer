// Shared rendering helpers: uniforms, fog, sky, light and the painted textures.
import * as T from '../vendor/three.module.min.js';
export { T };
export const U = {
  uSunDir: { value: new T.Vector3(0, 1, 0) }, uGlow: { value: new T.Vector3() }, uSky: { value: new T.Vector3() }, uHor: { value: new T.Vector3() },
  uNight: { value: 0 }, uTime: { value: 0 }, uWet: { value: 0 }, uFar: { value: 600 }, uNoise: { value: null }, uWalk: { value: new T.Vector2() },
};
const FOGV = `#include <fog_vertex>
 vFW=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;`;
const FOGF = `
#ifdef USE_FOG
 float fd=length(vFW); float ff=1.-exp(-pow(fd*fogDensity,1.5));
 vec3 fc=inv(mix(uHor,uGlow,pow(max(dot(vFW/fd,uSunDir),0.),6.)*.75));
 gl_FragColor.rgb=mix(gl_FragColor.rgb,fc,ff);
#endif`;
/* sky and haze are chosen as screen colours; this undoes the film curve in post.js */
export const INV = `vec3 inv(vec3 c){ c=pow(clamp(c,0.,.985),vec3(2.2)); vec3 b=.59*c-.03,a=2.43*c-2.51; return max(vec3(0.),(-b-sqrt(max(b*b-.56*a*c,0.)))/(2.*a)); }\n`;
const HEAD = `varying vec3 vFW; uniform vec3 uSunDir,uGlow,uSky,uHor; uniform float uNight,uTime,uWet,uFar; uniform sampler2D uNoise;\n`;
/** Adds sun-tinted haze and shared uniforms to a material. v/f are [chunk, code] replacements. */
export function mk(mat, key, { vh = '', fh = '', v = [], f = [], u = {} } = {}) {
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, u);
    let a = s.vertexShader.replace('#include <fog_vertex>', FOGV), b = s.fragmentShader.replace('#include <fog_fragment>', FOGF);
    for (const [k, c] of v) a = a.replace(`#include <${k}>`, c);
    for (const [k, c] of f) b = b.replace(`#include <${k}>`, c);
    s.vertexShader = HEAD + vh + a; s.fragmentShader = HEAD + INV + fh + b;
  };
  mat.customProgramCacheKey = () => key;
  return mat;
}
export const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const hash = (a, b = 0) => { let h = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
export const col = h => new T.Color(h);
const cv = (w, h = w) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

export function noiseTex() {
  const n = 256, d = new Uint8Array(n * n * 4);
  const oct = (x, y, f, s) => { const X = x / n * f, Y = y / n * f, i = X | 0, j = Y | 0, u = smooth(0, 1, X - i), v = smooth(0, 1, Y - j), g = (a, b) => hash((a % f) + s * 91, (b % f) + s * 37); return lerp(lerp(g(i, j), g(i + 1, j), u), lerp(g(i, j + 1), g(i + 1, j + 1), u), v); };
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let a = 0, b = 0, w = .5; for (let o = 0; o < 5; o++, w /= 2) { a += w * oct(x, y, 4 << o, o + 1); b += w * oct(x, y, 4 << o, o + 20); }
    const k = (y * n + x) * 4; d[k] = a * 262; d[k + 1] = b * 262; d[k + 2] = hash(x, y + 999) * 255; d[k + 3] = 255;
  }
  const t = new T.DataTexture(d, n, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; t.anisotropy = 4;
  return U.uNoise.value = t;
}

/* Facade layers. Each is 6.4 m wide and 6.1 m (two floors) tall; alpha marks glass that lights up at night. */
export const L = { APT: 0, BALC: 1, MOD: 2, OLD: 3, SHOP: 4, SHOP2: 5, HOUSE: 6, SHED: 7, TERR: 8, TILE: 9, TIN: 10, STONE: 11, PLAIN: 12, GLASS: 13, CHURCH: 14 };
export function facades() {
  const S = 512, N = 15, data = new Uint8Array(S * S * 4 * N), R = (() => { let s = 5; return (a = 1, b = 0) => { s = (s * 16807) % 2147483647; return b + (a - b) * (s / 2147483647); }; })();
  const paint = (k, fn) => {
    const c = cv(S), g = c.getContext('2d', { willReadFrequently: true }), m = cv(S), q = m.getContext('2d', { willReadFrequently: true });
    const r = (f, x, y, w, h) => { g.fillStyle = f; g.fillRect(x, y, w, h); }, lit = (x, y, w, h) => { q.fillStyle = '#fff'; q.fillRect(x, y, w, h); };
    const grime = (n, a = .05) => { for (let i = 0; i < n; i++) { const x = R(S), y = R(S), w = R(26, 3), h = R(190, 40), l = g.createRadialGradient(0, 0, 0, 0, 0, 1); l.addColorStop(0, `rgba(44,36,27,${a * R(2.4)})`); l.addColorStop(1, 'rgba(44,36,27,0)'); g.save(); g.translate(x, y); g.scale(w, h / 2); g.fillStyle = l; g.fillRect(-1, -1, 2, 2); g.restore(); } };
    fn(g, r, lit, grime);
    const A = g.getImageData(0, 0, S, S).data, M = q.getImageData(0, 0, S, S).data, o = k * S * S * 4;
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const i = (y * S + x) * 4, j = o + ((S - 1 - y) * S + x) * 4, n = R(9) - 4; data[j] = clamp(A[i] + n, 0, 255); data[j + 1] = clamp(A[i + 1] + n, 0, 255); data[j + 2] = clamp(A[i + 2] + n, 0, 255); data[j + 3] = M[i + 3] ? 90 : 255; }
  };
  const win = (g, r, lit, x, y, w, h, grill = 1) => {
    r('#fff', x - 5, y - 5, w + 10, h + 10); r('#2b3a42', x, y, w, h); lit(x, y, w, h);
    const l = g.createLinearGradient(x, y, x + w, y + h); l.addColorStop(0, 'rgba(170,200,210,.75)'); l.addColorStop(.5, 'rgba(60,85,95,.5)'); l.addColorStop(1, 'rgba(20,30,36,.6)'); r(l, x, y, w, h);
    if (R() < .45) r(['#b9574a99', '#d8c48a99', '#6f8f7a99', '#93749c99'][R(4) | 0], x, y, w * R(.5, .25), h);
    r('#d9dcd8', x + w / 2 - 2, y, 4, h); r('#d9dcd8', x, y + h * .3, w, 3);
    if (grill) { g.strokeStyle = '#3a3a3aaa'; g.lineWidth = 1.6; g.beginPath(); for (let i = 1; i < 9; i++) { g.moveTo(x + w * i / 9, y); g.lineTo(x + w * i / 9, y + h); } for (let i = 1; i < 5; i++) { g.moveTo(x, y + h * i / 5); g.lineTo(x + w, y + h * i / 5); } g.stroke(); }
    r('#c9c2b6', x - 14, y - 22, w + 28, 11); r('rgba(0,0,0,.28)', x - 10, y - 11, w + 20, 12); r('#bdb5a8', x - 8, y + h + 4, w + 16, 6);
  };
  const base = r => { r('#efebe3', 0, 0, S, S); };
  paint(L.APT, (g, r, lit, gr) => { base(r); for (const y of [0, 256]) { r('#d6cfc3', 0, y + 246, S, 10); win(g, r, lit, 56, y + 74, 130, 108); win(g, r, lit, 320, y + 74, 104, 108); r('#8a8d8c', 462, y, 8, 256); r('#6d6f6e', 476, y, 5, 256); if (R() < .7) { r('#e8e8e4', 214, y + 150, 62, 40); r('#9da2a2', 220, y + 156, 34, 28); } } gr(60); });
  paint(L.BALC, (g, r, lit, gr) => { base(r); for (const y of [0, 256]) { r('#8f877b', 40, y + 36, 236, 200); r('#5c5750', 40, y + 36, 236, 18); r('#2c3438', 70, y + 74, 76, 162); lit(70, y + 74, 76, 162); r('#59432f', 176, y + 84, 62, 152); for (let i = 0; i < 6; i++) r(['#c8433a', '#e7c44b', '#3b7fa6', '#f0f0ea', '#4d9367', '#a04f86'][R(6) | 0], 48 + i * 36, y + 66, 26, R(66, 34)); r('#e2dccf', 32, y + 168, 252, 74); g.strokeStyle = '#4448'; g.lineWidth = 5; for (let i = 0; i < 15; i++) { g.beginPath(); g.moveTo(44 + i * 16.5, y + 172); g.lineTo(44 + i * 16.5, y + 234); g.stroke(); } r('#cfc7b8', 28, y + 160, 260, 10); r('#d6cfc3', 0, y + 246, S, 10); win(g, r, lit, 346, y + 74, 108, 104); } gr(50); });
  paint(L.MOD, (g, r, lit, gr) => { r('#f4f2ee', 0, 0, S, S); for (const y of [0, 256]) { r('#dcd6cc', 0, y + 226, S, 30); r('#b7afa3', 236, y, 40, 256); win(g, r, lit, 24, y + 56, 186, 150, 0); win(g, r, lit, 304, y + 56, 176, 150, 0); } gr(20, .03); });
  paint(L.OLD, (g, r, lit, gr) => { base(r); for (let i = 0; i < 26; i++) { g.fillStyle = `rgba(${R(150, 90)},${R(120, 80)},${R(90, 60)},.07)`; g.beginPath(); g.ellipse(R(S), R(S), R(90, 10), R(60, 10), R(3), 0, 7); g.fill(); } for (const y of [0, 256]) { win(g, r, lit, 90, y + 90, 80, 90); r('#4c6b63', 340, y + 66, 78, 180); r('#3a534d', 350, y + 78, 26, 150); r('#3a534d', 382, y + 78, 26, 150); r('#d0c8ba', 326, y + 54, 106, 12); } gr(130, .09); });
  const shop = (seed) => (g, r, lit, gr) => {
    base(r); r('#d6cfc3', 0, 246, S, 10); win(g, r, lit, 60, 76, 120, 100); win(g, r, lit, 320, 76, 120, 100);
    r('#97908a', 0, 256, S, 256); const P = [['#c4322b', '#1f6aa5', '#e0a51e'], ['#2a8a57', '#d9612c', '#7a3f8f']][seed];
    [0, 172, 342].forEach((x, i) => {
      r(P[i], x + 4, 258, 164, 58); r('rgba(255,255,255,.88)', x + 20, 276, R(130, 90), 12); r('rgba(255,255,255,.6)', x + 34, 294, R(80, 50), 7); lit(x + 4, 258, 164, 58);
      if ((i + seed) % 3 === 1) { r('#9aa3a6', x + 10, 322, 152, 182); for (let y = 326; y < 504; y += 9) r('rgba(40,48,52,.35)', x + 10, y, 152, 3); }
      else { r('#2c241d', x + 10, 322, 152, 182); lit(x + 10, 322, 152, 120); for (let s = 0; s < 4; s++) { r('#7c6a55', x + 14, 362 + s * 34, 144, 4); for (let k = 0; k < 14; k++) r(`hsl(${R(360)},${R(75, 35)}%,${R(66, 40)}%)`, x + 15 + k * 10.2, 338 + s * 34 + R(6), 8.5, 22); } r('#a5835a', x + 12, 466, 92, 40); r('#6b4f33', x + 12, 466, 92, 5); }
      r('#b9b1a5', x, 256, 6, 256);
    }); gr(26, .06);
  };
  paint(L.SHOP, shop(0)); paint(L.SHOP2, shop(1));
  paint(L.HOUSE, (g, r, lit, gr) => { base(r); for (const y of [0, 256]) { r('rgba(120,80,60,.35)', 0, y + 226, S, 30); for (const x of [50, 330]) { r('#6b3f26', x - 8, y + 82, 116, 112); r('#25333a', x, y + 90, 100, 96); lit(x, y + 90, 100, 96); r('#3f7a68', x - 2, y + 90, 24, 96); r('#3f7a68', x + 78, y + 90, 24, 96); r('#c9c2b6', x - 14, y + 66, 128, 10); } r('#6e4427', 212, y + 74, 70, 180); r('#4f2f1a', 220, y + 84, 24, 160); r('#4f2f1a', 250, y + 84, 24, 160); } gr(60, .07); });
  paint(L.SHED, (g, r, lit, gr) => { r('#dfe3e4', 0, 0, S, S); for (let x = 0; x < S; x += 16) { r('rgba(0,0,0,.14)', x, 0, 5, S); r('rgba(255,255,255,.5)', x + 7, 0, 4, S); } r('#46565c', 30, 40, 450, 46); lit(30, 40, 450, 46); for (let x = 30; x < 480; x += 50) r('#cfd4d4', x, 40, 5, 46); gr(90, .12); });
  paint(L.TERR, (g, r, l, gr) => { r('#b8b1a6', 0, 0, S, S); for (let i = 0; i < 160; i++) { g.fillStyle = `rgba(${R(70, 30)},${R(66, 30)},${R(56, 26)},.07)`; g.beginPath(); g.ellipse(R(S), R(S), R(80, 8), R(60, 8), R(3), 0, 7); g.fill(); } g.strokeStyle = '#7a746a66'; for (let i = 0; i <= S; i += 128) { g.strokeRect(i, 0, 1, S); g.strokeRect(0, i, S, 1); } });
  paint(L.TILE, (g, r) => { for (let y = 0, j = 0; y < S; y += 21.33, j++) for (let x = 0; x < S; x += 16) { const v = R(38) - 19; r(`rgb(${176 + v},${84 + v * .7},${54 + v * .5})`, x, y, 16, 22); r('rgba(255,190,150,.28)', x + 5, y, 4, 22); r('rgba(40,10,0,.36)', x + 13, y, 3, 22); } for (let y = 0; y < S; y += 21.33) r('rgba(40,12,4,.45)', 0, y, S, 4); for (let i = 0; i < 40; i++) r('rgba(40,44,28,.14)', R(S), R(S), R(90), R(60)); });
  paint(L.TIN, (g, r, l, gr) => { r('#e4e6e6', 0, 0, S, S); for (let x = 0; x < S; x += 12.8) { r('rgba(0,0,0,.2)', x, 0, 5, S); r('rgba(255,255,255,.45)', x + 6, 0, 4, S); } for (let i = 0; i < 22; i++) r(`rgba(140,74,34,${R(.3)})`, R(S), R(S), R(90), R(150)); r('rgba(0,0,0,.3)', 0, 250, S, 4); });
  paint(L.STONE, (g, r, l, gr) => { r('#4a4238', 0, 0, S, S); for (let y = 0, j = 0; y < S; y += 42.7, j++) for (let x = -(j % 2) * 40; x < S; x += 80) { const v = R(46) - 22; r(`rgb(${126 + v},${112 + v},${92 + v})`, x + 2, y + 2, R(77, 70), 39); r('rgba(255,240,210,.13)', x + 2, y + 2, 74, 5); } for (let i = 0; i < 60; i++) r(`rgba(${R(70, 30)},${R(84, 50)},30,.2)`, R(S), R(S), R(70), R(90)); });
  paint(L.PLAIN, (g, r, l, gr) => { base(r); gr(60, .07); });
  paint(L.GLASS, (g, r, lit) => { for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const v = R(30); r(`rgb(${64 + v},${104 + v},${122 + v})`, x * 128, y * 128, 128, 128); lit(x * 128 + 6, y * 128 + 6, 116, 90); } for (let i = 0; i < 5; i++) { r('#dfe5e6', i * 128 - 4, 0, 8, S); r('#c2cacb', 0, i * 128 - 14, S, 24); } });
  paint(L.CHURCH, (g, r, lit, gr) => { r('#fbfaf6', 0, 0, S, S); for (const x of [128, 384]) { r('#d9d6cc', x - 62, 120, 124, 300); r('#33506a', x - 44, 200, 88, 210); g.fillStyle = '#33506a'; g.beginPath(); g.arc(x, 200, 44, 0, 7); g.fill(); lit(x - 44, 170, 88, 240); r('#e8c65a', x - 3, 156, 6, 254); r('#c65b4a99', x - 40, 230, 34, 60); r('#5aa06a99', x + 6, 300, 34, 60); } r('#e3dfd3', 0, 0, S, 26); r('#e3dfd3', 0, 486, S, 26); gr(16, .04); });
  const t = new T.DataArrayTexture(data, S, S, N); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}
export function leafTex() {   // quarters: palm frond | leaf cluster / bush | bark
  const S = 1024, c = cv(S), g = c.getContext('2d'), h = S / 2; let s = 9; const R = (a = 1, b = 0) => { s = (s * 16807) % 2147483647; return b + (a - b) * (s / 2147483647); };
  g.strokeStyle = '#8f9a4c'; g.lineWidth = 9; g.beginPath(); g.moveTo(h / 2, h); g.lineTo(h / 2, 8); g.stroke();
  for (let y = 14; y < h - 40; y += 7) { const w = Math.sin(Math.pow(1 - y / h, .55) * 3.0) * 215 + 24; for (const d of [-1, 1]) { g.strokeStyle = `hsl(${R(88, 70)},${R(58, 40)}%,${R(40, 24)}%)`; g.lineWidth = 6; g.beginPath(); g.moveTo(h / 2, y); g.quadraticCurveTo(h / 2 + d * w * .6, y - 6, h / 2 + d * w, y + 40 + R(16)); g.stroke(); } }
  const cluster = (ox, oy, n, rx, ry, hu, li) => { for (let i = 0; i < n; i++) { const a = R(6.28), r = Math.sqrt(R()), x = ox + h / 2 + Math.cos(a) * r * rx, y = oy + h / 2 + Math.sin(a) * r * ry; g.fillStyle = `hsl(${hu - 8 + R(26) - 13},${R(40, 22)}%,${li - 3 + R(18) - 9 - (y - oy - h / 2) / 26}%)`; g.save(); g.translate(x, y); g.rotate(R(6.28)); g.beginPath(); g.ellipse(0, 0, R(30, 14), R(13, 7), 0, 0, 7); g.fill(); g.restore(); } };
  cluster(h, 0, 620, 215, 205, 95, 31); cluster(0, h, 520, 225, 180, 82, 34);
  for (let i = 0; i < 90; i++) { g.fillStyle = `hsl(28,${R(24, 12)}%,${R(44, 26)}%)`; g.fillRect(h, h + i * h / 90, h, h / 90 + 1); }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
}

const SKY = [ // sun height, zenith, horizon, glow, sun colour, sun power, ambient sky, ambient ground, ambient power
  [-.30, '#070b1c', '#1a2036', '#262b45', '#8fa6d8', .55, '#4a5c92', '#1d1a22', .75],
  [-.08, '#1d2b55', '#7c6478', '#e08a5e', '#ff9e66', .35, '#6d74a4', '#3c3238', 1.0],
  [.06, '#3f6496', '#e2b08c', '#ffb469', '#ffa45c', 2.1, '#b3a9b4', '#7a604a', 1.35],
  [.24, '#4a86bd', '#d9cdb8', '#ffe0a8', '#ffd09a', 3.0, '#c9c6c2', '#8f7860', 1.45],
  [.75, '#3f86c8', '#c3d5de', '#e6ecea', '#fff1dc', 3.5, '#cfd8dc', '#9c8a70', 1.5]];
export class Sky {
  constructor(scene) {
    this.sun = new T.DirectionalLight(0xffffff, 3); this.sun.castShadow = true; const c = this.sun.shadow.camera; this.sun.shadow.mapSize.set(2048, 2048); this.ext(95); c.near = 10; c.far = 700; this.sun.shadow.bias = -.0004; this.sun.shadow.normalBias = .25;
    this.hemi = new T.HemisphereLight(0xffffff, 0x888888, 1); scene.fog = new T.FogExp2(0xffffff, .0003); this.scene = scene; scene.add(this.sun, this.sun.target, this.hemi);
    this.zen = { value: new T.Vector3() }; this.cl = { value: .45 };
    this.mesh = new T.Mesh(new T.SphereGeometry(1, 40, 20), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, depthTest: false, toneMapped: false, uniforms: { ...U, zen: this.zen, cl: this.cl },
      vertexShader: `varying vec3 d; void main(){ d=position; vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.); gl_Position=p.xyww; }`,
      fragmentShader: `varying vec3 d; uniform vec3 zen,uHor,uGlow,uSunDir; uniform float uTime,uNight,cl,uWet; uniform sampler2D uNoise; ${INV}
      float fb(vec2 p){ float t=uTime*.0006; return texture2D(uNoise,p*.021+t).r*.5+texture2D(uNoise,p*.052-t).g*.27+texture2D(uNoise,p*.13+t*2.).r*.14+texture2D(uNoise,p*.33).g*.09; }
      void main(){ vec3 v=normalize(d); float y=max(v.y,0.); float s=max(dot(v,uSunDir),0.);
       vec3 c=mix(uHor,zen,pow(y,.48)); c=mix(c,uGlow,pow(s,6.)*.75*(1.-y*.6)); 
       if(v.y>.015){ vec2 p=v.xz/(v.y+.12); float n=fb(p),n2=fb(p+uSunDir.xz/(uSunDir.y+.35)*.55),e=1.-cl; float k=smoothstep(e,e+.13,n+.08)*smoothstep(.015,.16,v.y),lit=clamp(.62+(n-n2)*3.4-(n-e)*.75,0.,1.); vec3 hi_=mix(mix(uHor,vec3(1.),.72*(1.-uNight)),uGlow,.25+pow(s,3.)*.5),lo_=mix(uHor*.80,zen*.72+.10*(1.-uNight),.45); vec3 cc=mix(lo_,hi_,lit)*(1.-.30*uWet); c=mix(c,cc,k*.94);
        vec2 q=floor(v.xz/(v.y+.4)*190.); float h=fract(sin(dot(q,vec2(12.98,78.23)))*43758.5); c+=step(.9965,h)*uNight*(1.-k)*fract(h*991.)*.9; }
       float hi=1.-uWet; c+=(uNight>.6?vec3(.8,.85,.95)*smoothstep(.9993,.9995,s):vec3(1.,.93,.75)*(smoothstep(.9990,.9996,s)+pow(s,350.)*.45))*hi; vec3 o_=inv(c); if(uNight<.6) o_+=vec3(1.,.9,.7)*(smoothstep(.9990,.9996,s)*22.+pow(s,900.)*5.)*hi*(1.-clamp(length(c-uGlow),0.,.4)); gl_FragColor=vec4(o_,1.); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = -10; scene.add(this.mesh); this.v = new T.Vector3();
  }
  ext(e) { const c = this.sun.shadow.camera; c.left = c.bottom = -e; c.right = c.top = e; c.updateProjectionMatrix(); this.e = e; }
  /** hour 0-24, rain 0-1 */
  set(hour, rain, p) {
    const a = (hour - 6) / 12 * Math.PI, y = Math.sin(a) * .92; let i = 0; while (i < SKY.length - 2 && y > SKY[i + 1][0]) i++;
    const A = SKY[i], B = SKY[i + 1], t = clamp((y - A[0]) / (B[0] - A[0])), mix = k => { const a = parseInt(A[k].slice(1), 16), b = parseInt(B[k].slice(1), 16), o = []; for (const s of [16, 8, 0]) o.push(lerp(a >> s & 255, b >> s & 255, t) / 255); return o; };
    const grey = (c, g, k) => c.map((x, j) => lerp(x, g[j] * (.25 + .75 * clamp(y * 3 + .4)), k));
    const h = grey(mix(2), [.60, .65, .68], rain * .85), g = grey(mix(3), [.64, .68, .7], rain * .9), z = grey(mix(1), [.40, .45, .50], rain * .9);
    U.uHor.value.set(...h); U.uGlow.value.set(...g); this.zen.value.set(...z); U.uSky.value.set(...z.map((v, j) => Math.pow(lerp(v, h[j], .45), 2.2)));
    this.scene.fog.color.setRGB(...h, T.SRGBColorSpace); this.scene.fog.density = lerp(.00026, .00085, rain); this.cl.value = lerp(.42, .95, rain);
    const night = y < -.02, D = U.uSunDir.value; D.set(Math.cos(a), y, .38).normalize(); if (night) D.set(-.35, .72, .5).normalize(); else if (D.y < .06) { D.y = .06; D.normalize(); }
    this.night = U.uNight.value = 1 - smooth(-.06, .1, y) ; this.night = Math.max(this.night, rain * .25 * (1 - y));
    this.sun.color.setRGB(...mix(4), T.SRGBColorSpace); this.sun.intensity = lerp(A[5], B[5], t) * (1 - rain * .8) * (night ? 1 : smooth(-.03, .06, y) * .9 + .1) * 1.35;
    this.hemi.color.setRGB(...mix(6), T.SRGBColorSpace); this.hemi.groundColor.setRGB(...mix(7), T.SRGBColorSpace); this.hemi.intensity = lerp(A[8], B[8], t) * (1 + rain * .35) * 2.3;
    const q = this.e * 2 / this.sun.shadow.mapSize.x * 4, tx = Math.round(p.x / q) * q, tz = Math.round(p.z / q) * q; this.sun.target.position.set(tx, p.y, tz); this.sun.position.copy(D).multiplyScalar(320).add(this.sun.target.position);
  }
}
