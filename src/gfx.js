// Shared rendering helpers: uniforms, fog, sky, light and the painted textures.
import * as T from '../vendor/three.module.min.js';
export { T };
/* skip work that adds nothing: lamps that are off or out of reach, and sun shadows on faces turned away from the sun */
{ const C = T.ShaderChunk, n = 'lights_fragment_begin'; let c = C[n]; const a = c.indexOf('getPointLightInfo( pointLight'), b = c.indexOf('RE_Direct(', a), d = c.indexOf('getShadow( directionalShadowMap'), e = c.lastIndexOf('receiveShadow )', d); if (a > 0 && b > a && d > b && e > b) C[n] = c.slice(0, b) + 'if ( directLight.visible ) ' + c.slice(b, e) + 'receiveShadow && dot( geometryNormal, directLight.direction ) > 0.0 )' + c.slice(e + 15); }
export const U = {
  uSunDir: { value: new T.Vector3(0, 1, 0) }, uGlow: { value: new T.Vector3() }, uSky: { value: new T.Vector3() }, uHor: { value: new T.Vector3() },
  uNight: { value: 0 }, uTime: { value: 0 }, uWet: { value: 0 }, uFar: { value: 600 }, uNoise: { value: null }, uWalk: { value: new T.Vector2() },
};
const FOGV = `#include <fog_vertex>
 vFW=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;`;
const FOGF = `
#ifdef USE_FOG
 float fd=length(vFW); float ff=1.-exp(-pow(fd*fogDensity,1.5));
 vec3 fc=mix(uHor,uGlow,pow(max(dot(vFW/fd,uSunDir),0.),5.)*.6);
 gl_FragColor.rgb=mix(gl_FragColor.rgb,fc,ff);
#endif`;
const HEAD = `varying vec3 vFW; uniform vec3 uSunDir,uGlow,uSky,uHor; uniform float uNight,uTime,uWet,uFar; uniform sampler2D uNoise;\n`;
/** Adds sun-tinted haze and shared uniforms to a material. v/f are [chunk, code] replacements. */
export function mk(mat, key, { vh = '', fh = '', v = [], f = [], u = {} } = {}) {
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, u);
    let a = s.vertexShader.replace('#include <fog_vertex>', FOGV), b = s.fragmentShader.replace('#include <fog_fragment>', FOGF);
    for (const [k, c] of v) a = a.replace(`#include <${k}>`, c);
    for (const [k, c] of f) b = b.replace(`#include <${k}>`, c);
    s.vertexShader = HEAD + vh + a; s.fragmentShader = HEAD + fh + b;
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


/* hour, photo, sun colour, sun power, extra sky light. Each photo keeps its own sun height, so light and picture agree */
const KEY = [[0, 'night', '#9db4e0', .42], [5.1, 'night', '#9db4e0', .42], [6.1, 'set', '#ff9a5a', 1.3], [6.9, 'gold', '#ffc48a', 3.0], [8.3, 'gold', '#ffd9ae', 3.6], [9.6, 'day', '#ffeeda', 4.0], [15.2, 'day', '#ffeeda', 4.0], [16.5, 'gold', '#ffcf9c', 3.6], [17.4, 'gold', '#ffb878', 3.0], [18.1, 'set', '#ff8f50', 1.4], [18.7, 'set', '#ff8f50', .5], [19.5, 'night', '#9db4e0', .42], [24, 'night', '#9db4e0', .42]];
export class Sky {
  constructor(scene, SK) {
    this.K = SK; this.sun = new T.DirectionalLight(0xffffff, 3); this.sun.castShadow = true; const c = this.sun.shadow.camera; this.sun.shadow.mapSize.set(2048, 2048); this.ext(80); c.near = 10; c.far = 700; this.sun.shadow.bias = -.0004; this.sun.shadow.normalBias = .12; this.sun.shadow.radius = 2.2;
    this.hemi = new T.HemisphereLight(0xffffff, 0x888888, 0); scene.fog = new T.FogExp2(0xffffff, .0003); this.scene = scene; scene.add(this.sun, this.sun.target, this.hemi); const V = v => ({ value: v });
    this.u = { a: V(SK.t.day), b: V(SK.t.day), r: V(SK.t.rain), w: V(new T.Vector3()), z: V(new T.Vector3()), cap: V(200) };
    this.mesh = new T.Mesh(new T.SphereGeometry(1, 40, 20), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, toneMapped: false, uniforms: { ...U, ...this.u },
      vertexShader: `varying vec3 d; void main(){ d=position; vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.); gl_Position=p.xyww; }`,
      fragmentShader: `varying vec3 d; uniform sampler2D a,b,r,uNoise; uniform vec3 w,z,uHor,uGlow,uSunDir; uniform float cap,uNight,uTime;
      vec3 px(sampler2D t,vec3 v,float o){ float el=asin(clamp(v.y,-1.,1.))*57.29578; vec2 q=vec2(fract((atan(v.z,v.x)+o)/6.2831853),clamp((el+3.)/93.,.002,.999)); vec3 c=textureLod(t,q,0.).rgb; c*=c; return min(c/(1.004-c),vec3(cap)); }
      void main(){ vec3 v=normalize(d); vec3 c=vec3(0.); if(w.x>.001) c+=px(a,v,z.x)*w.x; if(w.y>.001) c+=px(b,v,z.y)*w.y; if(w.z>.001) c+=px(r,v,z.z)*w.z;
       vec3 hz=mix(uHor,uGlow,pow(max(dot(normalize(vec3(v.x,0.,v.z)),uSunDir),0.),5.)*.6); c=mix(hz,c,smoothstep(-.005,.11,v.y)*.75+.25*step(0.,v.y)); c+=vec3(1.,.62,.34)*.030*uNight*exp(-max(v.y,0.)*7.); gl_FragColor=vec4(c,1.); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 20; // after everything solid, so hidden sky costs nothing
    scene.add(this.mesh); this.A = new T.Color(); this.B = new T.Color();
  }
  ext(e) { const c = this.sun.shadow.camera; c.left = c.bottom = -e; c.right = c.top = e; c.updateProjectionMatrix(); this.e = e; }
  /** hour 0-24, rain 0-1 */
  set(hour, rain, p) {
    let i = 0; while (i < KEY.length - 2 && hour >= KEY[i + 1][0]) i++; const A = KEY[i], B = KEY[i + 1], t = clamp((hour - A[0]) / (B[0] - A[0])), k = t * t * (3 - 2 * t), I = this.K.i, P = I[A[1]], Q = I[B[1]], u = this.u, wet = smooth(0, .8, rain);
    // the sun crosses from the east (+x) over the south to the west; at night the moon stays put
    const nt = A[1] === 'night' && B[1] === 'night', el = n => n === 'night' ? .75 : Math.max(I[n].el, .10), day = clamp((hour - 6) / 12), az = lerp(-.25, Math.PI + .25, day * day * (3 - 2 * day) * .5 + day * .5), moon = 2.2, az2 = nt || (A[1] === 'night' || B[1] === 'night') && this.w0(A, B, k) > .5 ? moon : az, e = lerp(el(A[1]), el(B[1]), k);
    U.uSunDir.value.set(Math.cos(az2) * Math.cos(e), Math.sin(e), Math.sin(az2) * Math.cos(e)); u.a.value = this.K.t[A[1]]; u.b.value = this.K.t[B[1]]; const f = A[1] === B[1] ? 0 : k; u.w.value.set((1 - f) * (1 - wet), f * (1 - wet), 0);
    const nk = this.w0(A, B, k), dim = lerp(1, .035, nk) * (.55 + .45 * smooth(.05, .5, e)); u.w.value.z = wet * dim; u.z.value.set(P.az - az, Q.az - az, I.rain.az - az);
    const m = q => P[q].map((v, j) => lerp(lerp(v, Q[q][j], f), I.rain[q][j] * dim, wet)), h = m('hor'), g = m('glow'), z = m('mean'), add = [.030, .019, .011]; U.uHor.value.set(...h.map((v, j) => v + add[j] * nk)); U.uGlow.value.set(...g.map((v, j) => v + add[j] * nk)); U.uSky.value.set(...z);
    this.scene.fog.density = lerp(lerp(.00042, .0006, nk), .0013, wet); this.night = U.uNight.value = Math.max(nk, smooth(.22, .06, e) * .55 * (1 - nk)); this.sun.color.copy(this.A.set(A[2])).lerp(this.B.set(B[2]), k); this.sun.intensity = lerp(A[3], B[3], k) * (1 - wet * .93) * (1 - .9 * (nk > .3 && nk < .7 ? 1 - Math.abs(nk - .5) * 5 : 0));
    this.hemi.color.setRGB(...z); this.hemi.groundColor.setRGB(...z.map((v, j) => v * [.5, .44, .36][j]));
    const D = U.uSunDir.value, q = this.e * 2 / this.sun.shadow.mapSize.x * 4, tx = Math.round(p.x / q) * q, tz = Math.round(p.z / q) * q; this.sun.target.position.set(tx, p.y, tz); this.sun.position.copy(D).multiplyScalar(320).add(this.sun.target.position);
  }
  w0(A, B, k) { return (A[1] === 'night' ? 1 - k : 0) + (B[1] === 'night' ? k : 0); }
}
