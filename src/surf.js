// Surfaces seen on the college tour: pavers, stone, wood, tile, jali, corrugated sheet.
import { T, U, mk, hash } from './gfx.js';
import { surf } from './scan.js';
import { MAT, cv, tex, rng, noise, paint, normal } from './build.js';
const frac = x => x - Math.floor(x), ST = (o, k, x) => mk(new T.MeshStandardMaterial({ vertexColors: true, ...o }), k, x), rep = (t, m, n = m) => { t.repeat.set(1 / m, 1 / n); return t; };
export function initSurf() {
  const S = 512, PO = { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 };
  MAT.herr = surf('herr', 1.5, { gain: 1.0, color: 0x9a7f74, bump: 1.3, flags: 'laid out', ...PO });
  MAT.tumble = surf('tumble', [1.5, 1.3], { gain: 1.1, bump: 1.1, flags: 'laid out', ...PO });
  MAT.kota = surf('kota', 2.4, { gain: .62, bump: .5, rough: [.45, .08], flags: 'laid', ...PO });
  MAT.terra = surf('terra', 1.5, { gain: 1.35, bump: .9, flags: 'laid out', ...PO });
  /* patterned cement tile */
  { const q = 128, [c, g] = cv(S, S), K = ['#e8dcc0', '#2f6f86', '#b8502e', '#d6a23a', '#1f3f52']; for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) { const X = i * q + 64, Y = j * q + 64, t = (i + j * 2) % 4; g.fillStyle = K[t % 2 ? 1 : 0]; g.fillRect(X - 64, Y - 64, q, q); g.save(); g.translate(X, Y); for (let k = 0; k < 8; k++) { g.rotate(Math.PI / 4); g.fillStyle = K[(t + k % 2 + 2) % 5]; g.beginPath(); g.moveTo(0, 0); g.quadraticCurveTo(26, -34, 0, -58); g.quadraticCurveTo(-26, -34, 0, 0); g.fill(); } g.fillStyle = K[(t + 3) % 5]; g.beginPath(); g.arc(0, 0, 14, 0, 7); g.fill(); g.strokeStyle = 'rgba(40,30,20,.5)'; g.lineWidth = 2; g.strokeRect(-64, -64, q, q); g.restore(); } MAT.moroc = ST({ map: rep(tex(c), 1.6), roughness: .4 }, 'mo'); }
  MAT.wood = surf('wood', 1.1, { gain: 1.0, bump: .4, rough: [.5, .12] });
  MAT.granite = surf('granite', 1.8, { gain: .55, bump: .3, rough: [.2, .05], flags: 'laid', color: 0xc97a68 });
  /* perforated concrete block: daylight comes through the holes */
  { const [c, g] = cv(256, 256), [e, h] = cv(256, 256); g.fillStyle = '#b9a987'; g.fillRect(0, 0, 256, 256); h.fillStyle = '#000'; h.fillRect(0, 0, 256, 256); for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) { const X = i * 64 + 32, Y = j * 64 + 32; g.fillStyle = 'rgba(60,45,30,.55)'; g.fillRect(X - 32, Y - 32, 64, 3); g.fillRect(X - 32, Y - 32, 3, 64); for (const [q, s, k] of [[g, 25, '#5d5340'], [h, 21, '#f4f8ff']]) { q.fillStyle = k; q.beginPath(); q.moveTo(X, Y - s); q.lineTo(X + s, Y); q.lineTo(X, Y + s); q.lineTo(X - s, Y); q.fill(); } g.fillStyle = '#b9a987'; g.fillRect(X - 3, Y - 25, 6, 50); h.fillStyle = '#000'; h.fillRect(X - 3, Y - 25, 6, 50); } MAT.jali = ST({ map: rep(tex(c), .9), emissive: 0xffffff, emissiveMap: rep(tex(e), .9), emissiveIntensity: 2.4, roughness: .95 }, 'jl', { f: [['emissivemap_fragment', '#include <emissivemap_fragment>\n totalEmissiveRadiance*=1.-uNight*.97;']] }); }
  MAT.corr = surf('corr', 1.9, { gain: 1.7, bump: 1.2, flags: 'laid out wall', metalness: .35, side: T.DoubleSide });
  MAT.brick = surf('brick', 2, { gain: 1.9, bump: 1.2, flags: 'laid out wall' });
  MAT.old = surf('old', 3.2, { gain: 1.75, color: 0xffedc6, bump: 1.2, soft: .3, flags: 'wall out', stain: .4, shadowSide: T.DoubleSide });
  /* tensile roof cloth, lit from above */
  MAT.cloth = ST({ color: 0xf1ecde, side: T.DoubleSide, roughness: .8, emissive: 0xe9e2cf }, 'cloth', { f: [['emissivemap_fragment', 'float wv=texture2D(uNoise,(vFW+cameraPosition).xz*.02).r; totalEmissiveRadiance=emissive*(1.-uNight*.96)*(.42+wv*.12);']] });
  MAT.net = ST({ side: T.DoubleSide, roughness: 1, transparent: true, opacity: .82 }, 'nt'); MAT.day = mk(new T.MeshBasicMaterial({ color: 0xe6f0f4 }), 'dy', { f: [['color_fragment', 'diffuseColor.rgb*=mix(1.9,.04,uNight);']] });
}
