// Image pipeline: HDR frame, contact shadows from depth, bloom, film response.
import { T, U, lerp } from './gfx.js';
const VS = 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }';
const pass = (u, f) => new T.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: 'varying vec2 v;\n' + f, depthTest: false, depthWrite: false, toneMapped: false });
export class Post {
  constructor(R) {
    this.R = R; this.cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.q = new T.Mesh(new T.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.S = new T.Scene(); this.S.add(this.q); this.exp = 1; const V = x => ({ value: x });
    this.ao = pass({ d: V(null), P: V(new T.Matrix4()), I: V(new T.Matrix4()), px: V(new T.Vector2()), rad: V(.75) }, `uniform sampler2D d; uniform mat4 P,I; uniform vec2 px; uniform float rad;
vec3 pos(vec2 u){ vec4 p=I*vec4(vec3(u,texture2D(d,u).x)*2.-1.,1.); return p.xyz/p.w; }
void main(){ float z=texture2D(d,v).x; if(z>=1.){ gl_FragColor=vec4(1.,1e4,0.,1.); return; } vec3 p=pos(v),r=pos(v+vec2(px.x,0.)),l=pos(v-vec2(px.x,0.)),t=pos(v+vec2(0.,px.y)),b=pos(v-vec2(0.,px.y));
 vec3 dx=abs(r.z-p.z)<abs(l.z-p.z)?r-p:p-l, dy=abs(t.z-p.z)<abs(b.z-p.z)?t-p:p-b, n=normalize(cross(dx,dy)); float a0=fract(52.9829189*fract(dot(floor(v/px),vec2(.06711056,.00583715))))*6.2832, s=0., R=min(rad*P[1][1]*.5/-p.z,.11), asp=px.x/px.y;
 for(int i=0;i<14;i++){ float f=(float(i)+.6)/14.,a=a0+float(i)*2.39996; vec3 q=pos(v+vec2(cos(a)*asp,sin(a))*R*f*f)-p; float L=dot(q,q); s+=max(0.,(dot(q,n)-.0015*-p.z-.006)/sqrt(L+1e-4)-.1)*smoothstep(rad*rad*1.5,0.,L); }
 gl_FragColor=vec4(clamp(1.-s/14.*2.1,.38,1.),-p.z,0.,1.); }`);
    this.blur = pass({ a: V(null), dir: V(new T.Vector2()) }, `uniform sampler2D a; uniform vec2 dir; void main(){ vec2 c=texture2D(a,v).xy; float s=c.x,w=1.; for(int i=-3;i<=3;i++){ if(i==0) continue; vec2 q=texture2D(a,v+dir*float(i)).xy; float k=exp(-float(i*i)*.16)*max(0.,1.-abs(q.y-c.y)/(.05+c.y*.03)); s+=q.x*k; w+=k; } gl_FragColor=vec4(s/w,c.y,0.,1.); }`);
    this.down = pass({ t: V(null), px: V(new T.Vector2()), first: V(0) }, `uniform sampler2D t; uniform vec2 px; uniform float first; vec3 g(vec2 o){ vec3 c=min(texture2D(t,v+o*px).rgb,vec3(40.)); if(first>.5){ float l=max(c.r,max(c.g,c.b)); c*=smoothstep(.9,3.2,l)/(1.+l*.12); } return c; } void main(){ gl_FragColor=vec4((g(vec2(-1.,-1.))+g(vec2(1.,-1.))+g(vec2(-1.,1.))+g(vec2(1.,1.)))*.25,1.); }`);
    this.up = pass({ t: V(null), px: V(new T.Vector2()) }, `uniform sampler2D t; uniform vec2 px; void main(){ vec3 c=vec3(0.); for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) c+=texture2D(t,v+vec2(x,y)*px).rgb*float((2-abs(x))*(2-abs(y))); gl_FragColor=vec4(c/16.,1.); }`); this.up.blending = T.AdditiveBlending; this.up.transparent = true;
    this.fin = pass({ t: V(null), a: V(null), b: V(null), exp: V(1), on: V(1), tm: U.uTime, asp: V(1), warm: V(0) }, `uniform sampler2D t,a,b; uniform float exp,on,tm,asp,warm; void main(){ vec3 c=texture2D(t,v).rgb; if(on>.5){ vec2 o=texture2D(a,v).xy; float k=mix(o.x,1.,smoothstep(60.,260.,o.y)); c*=mix(vec3(k),vec3(1.),vec3(.10,.05,.03)); c+=texture2D(b,v).rgb*.055; } vec2 q=(v-.5)*vec2(min(asp,1.6),1.); c*=exp*(1.-dot(q,q)*.34);
 float l0=dot(c,vec3(.25,.6,.15)); c=mix(vec3(l0),c,1.06); c=max(c,0.); c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); float l=dot(c,vec3(.3,.6,.1)); c=mix(c,c*vec3(1.035,1.,.95),smoothstep(.3,.9,l)*.8); c=mix(c,c*vec3(.94,1.,1.07),smoothstep(.35,.0,l)*.7); c=clamp(c,0.,1.);
 c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); c+=(fract(sin(dot(gl_FragCoord.xy+fract(tm)*71.,vec2(12.9898,78.233)))*43758.5)-.5)*.018; gl_FragColor=vec4(c,1.); }`);
  }
  size(w, h, q) { this.dispose(); this.lv = q; const rt = (W, H, o) => new T.WebGLRenderTarget(Math.max(2, W | 0), Math.max(2, H | 0), { type: T.HalfFloatType, depthBuffer: false, ...o }); this.main = rt(w, h, { depthBuffer: true, samples: q > 0 ? 4 : 2, ...(q > 0 ? { depthTexture: new T.DepthTexture(w | 0, h | 0, T.UnsignedIntType) } : {}) }); if (q > 0) { const k = q > 1 ? 1.5 : 2; this.a = [0, 1].map(() => rt(w / k, h / k)); this.b = [2, 4, 8, 16, 32].map(d => rt(w / d, h / d)); } this.fin.uniforms.asp.value = w / h; }
  dispose() { for (const r of [this.main, ...(this.a || []), ...(this.b || [])]) { r?.depthTexture?.dispose(); r?.dispose(); } this.a = this.b = null; }
  run(m, to) { this.q.material = m; this.R.setRenderTarget(to || null); this.R.render(this.S, this.cam); }
  render(scene, cam) {
    const R = this.R, px = (u, r) => u.value.set(1 / r.width, 1 / r.height); R.setRenderTarget(this.main); R.render(scene, cam); const ac = R.autoClear, sh = R.shadowMap.autoUpdate; R.shadowMap.autoUpdate = false; const on = this.lv > 0; if (on) {
      const u = this.ao.uniforms; u.d.value = this.main.depthTexture; u.P.value.copy(cam.projectionMatrix); u.I.value.copy(cam.projectionMatrixInverse); px(u.px, this.a[0]); this.run(this.ao, this.a[0]); const B = this.blur.uniforms; B.a.value = this.a[0].texture; B.dir.value.set(1 / this.a[0].width, 0); this.run(this.blur, this.a[1]); B.a.value = this.a[1].texture; B.dir.value.set(0, 1 / this.a[0].height); this.run(this.blur, this.a[0]);
      let s = this.main; const D = this.down.uniforms; this.b.forEach((r, i) => { D.t.value = s.texture; px(D.px, s); D.first.value = i ? 0 : 1; this.run(this.down, r); s = r; }); R.autoClear = false; for (let i = this.b.length - 1; i > 0; i--) { this.up.uniforms.t.value = this.b[i].texture; px(this.up.uniforms.px, this.b[i]); this.run(this.up, this.b[i - 1]); } R.autoClear = ac; }
    const F = this.fin.uniforms; F.t.value = this.main.texture; F.on.value = on ? 1 : 0; if (on) { F.a.value = this.a[0].texture; F.b.value = this.b[0].texture; } F.exp.value = this.exp; this.run(this.fin, null); R.shadowMap.autoUpdate = sh;
  }
}
