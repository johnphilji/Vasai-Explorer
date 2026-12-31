"""Packs Microsoft Rocketbox avatars (MIT licence) for the game.
usage: python3 -I build_people.py <avatar json dir> <Rocketbox Assets dir> <old people.json/.bin dir for the bag> <out dir> [geo|tex:<i>/<n>]
The json files come from scripts/rocketbox.html, which reads the FBX files with three.js."""
import sys, json, glob, os, numpy as np
from PIL import Image
AV, RB, BAG, OUT, PART = sys.argv[1:6]
#      id    avatar               sex role            hair cover
SET = [('m0', 'Male_Adult_17', 'm'), ('m1', 'Male_Adult_08', 'm'), ('m2', 'Male_Adult_10', 'm'), ('m3', 'Male_Adult_12', 'm'), ('m4', 'Male_Adult_09', 'm'), ('m5', 'Male_Adult_20', 'm'), ('m6', 'Male_Adult_07', 'm'),
       ('f0', 'Female_Adult_05', 'f'), ('f1', 'Female_Adult_08', 'f'), ('f2', 'Female_Adult_07', 'f'), ('f3', 'Female_Adult_09', 'f'), ('f4', 'Female_Adult_03', 'f'), ('f5', 'Female_Adult_06', 'f'),
       ('t0', 'Business_Male_06', 'm'), ('t1', 'Business_Female_01', 'f'), ('t2', 'Male_Adult_14', 'm'), ('t3', 'Male_Adult_15', 'm'), ('g0', 'Security_Male_01', 'm'), ('c0', 'Chef_Female_01', 'f')]
W, H = 1728, 1024; RECT = {'body': (0, 0, 1024, 1024), 'head': (1024, 0, 704, 704), 'hair': (1024, 704, 704, 320)}
kind = lambda n: 'body' if '_body' in n else 'head' if '_head' in n else 'hair'
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def skin(name):  # median colour of the lit part of the face
    d = glob.glob(f'{RB}/Avatars/*/{name}/Textures')[0]; face = [f for f in os.listdir(d) if 'head_color' in f][0]; q = lin(np.asarray(Image.open(f'{d}/{face}').convert('RGB').resize((512, 512)))[110:290, 190:300].reshape(-1, 3) / 255.); l = q.sum(1); return [round(float(v), 4) for v in np.median(q[(l > np.percentile(l, 55)) & (l < np.percentile(l, 85))], 0)]
if PART == 'geo':
    out = bytearray(); ref = lambda a: (out.extend(b'\0' * (-len(out) % 4)), (len(out), a.size), out.extend(a.tobytes()))[1]; people = []
    for pid, name, sex in SET:
        d = json.load(open(f'{AV}/{name}.json')); n = d['n']; p = np.array(d['pos']).reshape(n, 3); nr = np.array(d['nor']).reshape(n, 3); uv = np.clip(np.array(d['uv']).reshape(n, 2), .001, .999); mt = np.array(d['mt'], int); u = np.zeros((n, 2))
        for i, m in enumerate(d['mats']):
            x, y, w, h = RECT[kind(m)]; k = mt == i; u[k, 0] = (x + uv[k, 0] * w) / W; u[k, 1] = 1 - (y + (1 - uv[k, 1]) * h) / H
        w = np.array(d['w']).reshape(n, 4); wb = np.round(w * 255).astype(int); wb[:, 0] += 255 - wb.sum(1); pad = lambda a, v=0: np.concatenate([a, np.full((n, 1), v)], 1)
        o = {'p': ref(np.round(pad(p) * 14000).astype('<i2')), 'n': ref(np.round(pad(nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-6)) * 127).astype('i1')), 'uv': ref(np.round(u * 65535).astype('<u2')), 'b': ref(np.array(d['b']).reshape(n, 4).astype('u1')), 'w': ref(wb.astype('u1')), 'hero': ref(np.array(d['idx']).astype('<u2')), 'crowd': ref(np.array(d['idxLo']).astype('<u2'))}
        people.append({'id': pid, 'skin': skin(name), 'sex': sex, 'J': [[round(v, 4) for v in j] for j in d['J']], 'Q': [[round(v, 5) for v in q] for q in d['Q']], 'top': round(float(p[:, 1].max()), 3), **o})
    # backpack kept from the first version, moved to the new chest
    old = json.load(open(f'{BAG}/people.json')); ob = open(f'{BAG}/people.bin', 'rb').read(); q = old['people'][0]['bag']; A = lambda k, t, c: np.frombuffer(ob, t, q[k][1], q[k][0]).reshape(-1, c).copy(); bp = A('p', '<i2', 4); bp[:, 1] = np.round((bp[:, 1] / 14000 - 1.3077) * 1.04 * 14000 + 1.321 * 14000 + 60); bp[:, 2] = np.round((bp[:, 2] / 14000 * 1.12 - .022) * 14000); bp[:, 0] = np.round(bp[:, 0] * 1.06); nb = len(bp); B = np.zeros((nb, 4), 'u1'); B[:, 0] = 3; WW = np.zeros((nb, 4), 'u1'); WW[:, 0] = 255
    bag = {'p': ref(bp.astype('<i2')), 'n': ref(A('n', 'i1', 4)), 'uv': ref((np.abs(A('uv', '<i2', 2)).astype(int) * 8 % 65535).astype('<u2')), 'b': ref(B), 'w': ref(WW), 'crowd': ref(A('i', '<u2', 1).ravel())}
    # ---------- motion capture
    # name: (male clip, female clip or None, frames a second, min s, max s, seconds to skip at each end; 0 = use the whole clip)
    CL = {'idle': ('m_idle_neutral_01', 'f_idle_neutral_01', 10, 7, 10, .6), 'strap': ('m_idle_look_around_01', 'f_idle_look_around_01', 12, 0, 0, 0), 'phone': ('m_cell_phone_textmessage', 'f_cell_phone_textmessage', 10, 6, 10, 4.5), 'talk': ('m_gestic_talk_neutral_01', 'f_gestic_talk_neutral_01', 15, 8, 12, 1.5), 'chat': ('m_gestic_talk_relaxed_01', None, 15, 7, 11, 1.5), 'hear': ('m_gestic_listen_neutral_01', None, 12, 7, 11, 1.5),
          'walk': ('m_walk_neutral', 'f_walk_neutral', 30, 0, 0, 0), 'run': ('m_run_neutral', 'f_run_neutral', 30, 0, 0, 0), 'sit': ('m_sit_chair_idle_neutral_01', 'f_sit_chair_idle_neutral_01', 10, 7, 11, 1.5), 'listen': ('m_sit_table_idle_neutral_01', 'f_sit_table_idle_neutral_01', 10, 7, 11, 1.5), 'think': ('m_sit_table_gestic_thoughtful', None, 12, 6, 11, 2), 'work': ('m_work_table', None, 15, 4, 8, 1.5), 'bench': ('m_work_mid', None, 15, 4, 8, 1.5),
          'teach': ('m_gestic_presentation_right_01', None, 15, 8, 12, 1.5), 'wave': ('m_wave_01', 'f_wave_01', 15, 0, 0, 0), 'dance': ('m_dancing_neutral', 'f_dancing_neutral', 20, 7, 9, 2), 'groove': ('m_dancing_cool', None, 20, 7, 9, 2), 'clap': ('m_claphands_01', None, 20, 2, 4, 1.5)}
    clips = {}
    def take(src, fps, lo, hi, skip):
        d = json.load(open(f'{AV}/an_{src}.json')); F = np.array(d['F']); P = np.array(d['P']); n = len(F); stride = round(float(-P[-1][2]), 3)
        if src.split('_')[1] in ('walk', 'run'): P[:, 2] += stride * np.arange(n) / (n - 1)  # walk on the spot; the game moves the body
        for i in range(1, n): F[i] *= np.sign((F[i] * F[i - 1]).sum(-1, keepdims=True) + 1e-9)
        if hi:
            s, ov = int(skip * 30), 14; best = None; core = F[:, :26].reshape(n, -1)
            for a in range(s, n - s - int(lo * 30), 3):
                for b in range(a + int(lo * 30), min(n - s, a + int(hi * 30)), 3):
                    e = np.abs(core[a] - core[b]).mean() + np.abs(core[a + 3] - core[min(b + 3, n - 1)]).mean() + np.abs(P[a] - P[b]).sum() * .5
                    if best is None or e < best[0]: best = (e, a, b)
            e, a, b = best; G, R = F[a:b + 1].copy(), P[a:b + 1].copy()
            for i in range(ov + 1):
                k = i / ov; k = k * k * (3 - 2 * k); j = b - ov + i; t = a - ov + i; o = F[max(t, 0)]; o = o * np.sign((o * F[j]).sum(-1, keepdims=True) + 1e-9); q = F[j] * (1 - k) + o * k; G[j - a] = q / np.linalg.norm(q, axis=-1, keepdims=True); R[j - a] = P[j] * (1 - k) + P[max(t, 0)] * k
        else: e, G, R = 0, F, P
        dur = (len(G) - 1) / 30; m = max(2, round(dur * fps)); ts = np.linspace(0, len(G) - 1, m + 1); i0 = np.minimum(ts.astype(int), len(G) - 2); f = (ts - i0)[:, None, None]; q = G[i0] * (1 - f) + G[i0 + 1] * f; q /= np.linalg.norm(q, axis=-1, keepdims=True); r = R[i0] * (1 - f[:, 0]) + R[i0 + 1] * f[:, 0]; c = {'n': m, 'dur': round(dur, 3), 'q': ref(np.round(q * 32000).astype('<i2')), 'p': ref(np.round(r * 10000).astype('<i2'))}
        if src.split('_')[1] in ('walk', 'run'): c['stride'] = stride
        print(src, 'loop error', round(float(e), 3), 'frames', m, 'dur', round(dur, 2), c.get('stride', '')); return c
    for k, (m, f, fps, lo, hi, sk) in CL.items(): clips[k] = {'m': take(m, fps, lo, hi, sk)}; clips[k]['f'] = take(f, fps, lo, hi, sk) if f else clips[k]['m']
    open(f'{OUT}/people.bin', 'wb').write(out); json.dump({'bones': 'pelvis spine1 spine2 chest neck head jaw claL claR uarL uarR larL larR hanL hanR finL finR tipL tipR uleL uleR lleL lleR fooL fooR toeL toeR thuL thuR'.split(), 'parent': [-1, 0, 1, 2, 3, 4, 5, 3, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 0, 0, 19, 20, 21, 22, 23, 24, 13, 14], 'people': people, 'bag': bag, 'clips': clips}, open(f'{OUT}/people.json', 'w'), separators=(',', ':')); print('bin MB', len(out) / 1e6)
else:
    i, n = map(int, PART.split(':')[1].split('/'))
    def fill(a, m):  # spread colours into empty texture space so far-away mips have no dark seams
        lv = [(a * m[..., None], m)]
        while min(lv[-1][1].shape) > 4: c, k = lv[-1]; h, w = k.shape; f = lambda z: z[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3)); lv.append((f(c), f(k[..., None])[..., 0]))
        c, k = lv[-1]; r = c / np.maximum(k, 1e-4)[..., None]
        for c, k in lv[-2::-1]: up = np.asarray([np.asarray(Image.fromarray(r[..., j].astype('f4')).resize((k.shape[1], k.shape[0]), Image.BILINEAR)) for j in range(r.shape[2])]).transpose(1, 2, 0); q = np.minimum(k, 1)[..., None]; r = np.where(q > .999, c, c + up * (1 - q))
        return r
    for pid, name, sex in SET[i::n]:
        d = glob.glob(f'{RB}/Avatars/*/{name}/Textures')[0]; fs = os.listdir(d); col = np.zeros((H, W, 4), 'f4'); col[..., 3] = 1; nor = np.full((H // 2, W // 2, 3), .5, 'f4'); nor[..., 2] = 0; ref_ = None
        sk = np.array(skin(name)); chroma = sk / sk.sum()
        for f in sorted(fs):
            if '_color' not in f: continue
            k = kind(f); x, y, w, h = RECT[k]; im = Image.open(f'{d}/{f}'); a = np.asarray(im.convert('RGBA').resize((w, h), Image.LANCZOS)).astype('f4') / 255; alpha = a[..., 3] if im.mode == 'RGBA' else np.ones((h, w), 'f4'); c = a[..., :3]
            if k != 'hair': c = fill(c, (c.sum(-1) > .02).astype('f4'))
            l = lin(c); L = l.sum(-1); s = np.clip(1.6 - np.abs(l / np.maximum(L, 1e-4)[..., None] - chroma).sum(-1) / .085, 0, 1) * np.clip((L / sk.sum() - .22) / .2, 0, 1)
            if k == 'hair': s *= 0
            s = np.asarray(Image.fromarray((s * 255).astype('u1')).resize((w // 4, h // 4), Image.BOX).resize((w // 2, h // 2), Image.BICUBIC)) / 255.
            col[y:y + h, x:x + w, :3] = c; col[y:y + h, x:x + w, 3] = alpha; g = f.replace('_color', '_normal')
            if g in fs: nn = np.asarray(Image.open(f'{d}/{g}').convert('RGB').resize((w // 2, h // 2), Image.LANCZOS)) / 255.; bg = (nn.sum(-1) > .1)[..., None]; nor[y // 2:(y + h) // 2, x // 2:(x + w) // 2, :2] = np.where(bg, nn[..., :2], .5)
            nor[y // 2:(y + h) // 2, x // 2:(x + w) // 2, 2] = np.clip(s * 1.5 - .25, 0, 1)
        Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{pid}.webp', quality=84, method=4, alpha_quality=70, exact=True); Image.fromarray((np.clip(nor, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{pid}_n.webp', quality=88, method=4); print(pid, name, sk.round(3))
