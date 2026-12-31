"""Packs baked models for the game: python3 -I build_models.py <dir with *.json from bake.html> <out dir>
Every model becomes one entry in models.json, its numbers go to models.bin and its pictures to webp files."""
import sys, json, glob, os, io, base64, numpy as np
from PIL import Image
IN, OUT = sys.argv[1:3]; out = bytearray(); idx = {}
def ref(a): out.extend(b'\0' * (-len(out) % 4)); r = [len(out), int(a.size)]; out.extend(a.tobytes()); return r
f32 = lambda s: np.frombuffer(base64.b64decode(s), '<f4'); u32 = lambda s: np.frombuffer(base64.b64decode(s), '<u4'); png = lambda s: Image.open(io.BytesIO(base64.b64decode(s.split(',')[1])))
def geo(q, c=None, flip=0):
    p = f32(q['p']).reshape(-1, 3); k = float(np.abs(p).max()) / 32000 or 1e-6; u = f32(q['u']).reshape(-1, 2).copy()
    if flip: u[:, 1] = 1 - u[:, 1]  # glTF counts v from the top
    n = f32(q['n']).reshape(-1, 3); r = {'k': round(k, 9), 'p': ref(np.round(p / k).astype('<i2')), 'n': ref(np.round(np.clip(n, -1, 1) * 127).astype('i1')), 'u': ref(u.astype('<f2')), 'i': ref(u32(q['i']).astype('<u2'))}; assert len(p) < 65536
    if c is not None: r['c'] = ref(np.round(np.clip(c, 0, 1) * 255).astype('u1'))
    return r
for f in sorted(glob.glob(f'{IN}/*.json')):
    d = json.load(open(f)); name = os.path.basename(f)[:-5]
    if name == '_plants':
        e = {'parts': []}
        for k, q in d['tree'].items(): e['parts'].append({'name': k, **geo(q, f32(q['c']), k in ('wood', 'twig'))})
        idx['tree'] = e; a = png(d['a']).convert('RGBA'); A = np.asarray(a).astype('f4') / 255; al = A[..., 3:]; col = A[..., :3]
        lv = [(col * al, al)]  # push leaf colour into the empty parts so edges stay green when small
        while lv[-1][0].shape[0] > 8: c, w = lv[-1]; s = c.shape[0] // 2; g = lambda z: z.reshape(s, 2, s, 2, -1).mean((1, 3)); lv.append((g(c), g(w)))
        r = lv[-1][0] / np.maximum(lv[-1][1], 1e-4)
        for c, w in lv[-2::-1]: r = np.repeat(np.repeat(r, 2, 0), 2, 1); r = c + r * (1 - w)
        Image.fromarray((np.clip(np.concatenate([r, al], -1), 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/leaves.webp', quality=82, method=4, alpha_quality=75, exact=True); png(d['an']).convert('RGB').resize((1024, 1024), Image.LANCZOS).save(f'{OUT}/leaves_n.webp', quality=82, method=4)
        w = d['woodMat']; png(w['map']).convert('RGB').save(f'{OUT}/bark.webp', quality=80, method=4); continue
    e = {'size': [round(v, 3) for v in d['size']], 'parts': []}; plain = []
    for i, q in enumerate(d['parts']):
        m = q['mat']; al = m['alpha']
        if q['name'] in ('Disc', 'Tireside'): m.pop('map', None); m.update(color=[.45] * 3 if q['name'] == 'Disc' else [.018] * 3, rough=.4 if q['name'] == 'Disc' else .85, metal=1 if q['name'] == 'Disc' else 0)  # no brand marks
        glass = 'lass' in q['name'] or 'indows' in q['name']
        if 'map' not in m: plain.append((q, m, glass)); continue
        t = f'{name}{i}'; im = png(m['map']); im = im.convert('RGBA' if al else 'RGB'); im.save(f'{OUT}/{t}.webp', quality=80, method=4); g = {'name': q['name'], 'map': t, 'rough': round(m['rough'], 3), 'metal': round(m['metal'], 3), **geo(q, None, not d['job']['u'].endswith('.obj'))}
        if 'nor' in m: png(m['nor']).convert('RGB').save(f'{OUT}/{t}_n.webp', quality=82, method=4); g['nor'] = 1
        if al: g['alpha'] = 'glass' if glass else 'cut'
        e['parts'].append(g)
    for gl in (0, 1):  # untextured parts share one mesh: colour, roughness, metal and a paint flag per vertex
        L = [(q, m) for q, m, g in plain if g == gl]
        if not L: continue
        P, N, U, I, C = [], [], [], [], []; o = 0
        for q, m in L:
            p = f32(q['p']).reshape(-1, 3); n = len(p); P.append(p); N.append(f32(q['n']).reshape(-1, 3)); I.append(u32(q['i']) + o); o += n; paint = 1. if q['name'].startswith('Paint') else 0.; c = m['color']; nm = q['name']; lamp = 1 if nm == 'Headlight' else 2 if nm == 'Brakelight' else 3 if nm == 'Signallight' else 0
            if paint: c = [.8, .8, .8]
            C.append(np.tile([*c, 1.], (n, 1))); U.append(np.tile([m['rough'] if not paint else .28, (m['metal'] if not paint else .0) + paint * 2 + lamp * 4], (n, 1)))
        enc = lambda a: base64.b64encode(a.tobytes()).decode(); g = geo({'p': enc(np.concatenate(P).astype('<f4')), 'n': enc(np.concatenate(N).astype('<f4')), 'u': enc(np.concatenate(U).astype('<f4')), 'i': enc(np.concatenate(I).astype('<u4'))}, np.concatenate(C)[:, :3]); g['name'] = 'glass' if gl else 'plain'; g['alpha' if gl else 'plain'] = 'glass' if gl else 1; e['parts'].append(g)
    idx[name] = e
open(f'{OUT}/models.bin', 'wb').write(out); json.dump(idx, open(f'{OUT}/models.json', 'w'), separators=(',', ':')); print(len(idx), 'models', len(out) // 1024, 'KB')
