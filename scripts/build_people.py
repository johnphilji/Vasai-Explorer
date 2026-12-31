"""Builds data/people.{json,bin,png}: eight fictional students and staff.
Body shape, clothing guide shapes and skeleton: MakeHuman base mesh and targets (CC0). Clothes, hair, colours: made here.
usage: python3 -I build_people.py <makehuman/data> <out dir> [extra python path]"""
import sys, json, os, numpy as np
D, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2]
if len(sys.argv) > 3: sys.path.insert(0, sys.argv[3])
import fast_simplification as fs
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree
rng = np.random.default_rng(4)
V0, UV, F, g = [], [], {}, None
for l in open(D + '3dobjs/base.obj'):
    if l.startswith('v '): V0.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('g '): g = l[2:].strip(); F.setdefault(g, [])
    elif l.startswith('f '): F[g].append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
V0 = np.array(V0); N = len(V0)
def target(p):
    o = np.zeros((N, 3))
    for l in open(D + 'targets/' + p + '.target'):
        a = l.split()
        if len(a) > 3 and l[0] != '#': o[int(a[0])] = [float(x) for x in a[1:4]]
    return o
def tris(q): return np.array([t for f in q for t in ([f[0], f[1], f[2]], [f[0], f[2], f[3]])] if q else [], int).reshape(-1, 3)
BODY, TIGHT, SKIRT = tris(F['body']), tris(F['helper-tights']), tris(F['helper-skirt'])
# ---- skeleton: 163 bones folded into 27
BN = ['pelvis', 'spine1', 'spine2', 'chest', 'neck', 'head', 'jaw', 'claL', 'claR', 'uarL', 'uarR', 'larL', 'larR', 'hanL', 'hanR', 'finL', 'finR', 'tipL', 'tipR', 'uleL', 'uleR', 'lleL', 'lleR', 'fooL', 'fooR', 'toeL', 'toeR']
PAR = [-1, 0, 1, 2, 3, 4, 5, 3, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 0, 0, 19, 20, 21, 22, 23, 24]
HEAD = {'pelvis': 'root', 'spine1': 'spine05', 'spine2': 'spine03', 'chest': 'spine01', 'neck': 'neck01', 'head': 'head', 'jaw': 'jaw', 'cla': 'clavicle', 'uar': 'upperarm01', 'lar': 'lowerarm01', 'han': 'wrist', 'fin': 'finger3-1', 'tip': 'finger3-2', 'ule': 'upperleg01', 'lle': 'lowerleg01', 'foo': 'foot', 'toe': 'toe1-1'}
def fold(b):
    s = b[-1] if b[-2:] in ('.L', '.R') else ''; r = b.split('.')[0]
    for a, c in (('root', 'pelvis'), ('pelvis', 'pelvis'), ('spine05', 'spine1'), ('spine04', 'spine1'), ('spine03', 'spine2'), ('spine02', 'spine2'), ('breast', 'spine2'), ('spine01', 'chest'), ('neck', 'neck')):
        if r.startswith(a): return c
    for a, c in (('clavicle', 'cla'), ('shoulder', 'cla'), ('upperarm', 'uar'), ('lowerarm', 'lar'), ('wrist', 'han'), ('metacarpal', 'han'), ('upperleg', 'ule'), ('lowerleg', 'lle'), ('foot', 'foo'), ('toe', 'toe')):
        if r.startswith(a): return c + s
    if r.startswith('finger1'): return ('han' if r.endswith('-1') else 'fin') + s
    if r.startswith('finger'): return ('fin' if r.endswith('-1') else 'tip') + s
    if r in ('jaw', 'special04') or r.startswith('tongue') or r in ('oris01', 'oris02', 'oris06', 'oris07') and True and b != 'oris06' : return 'jaw'
    return 'head'
W = np.zeros((N, 27))
for b, L in json.load(open(D + 'rigs/default_weights.mhw'))['weights'].items():
    k = BN.index(fold(b))
    for i, w in L: W[int(i), k] += w
s = W.sum(1); W[s == 0, 0] = 1; W /= W.sum(1, keepdims=True)
rig = json.load(open(D + 'rigs/default.mhskel'))
JV = [rig['joints'][rig['bones'][HEAD[b[:3]] + '.' + b[3] if b[-1] in 'LR' and b[:3] in HEAD and b != 'pelvis' else HEAD[b]]['head']] for b in BN]
# ---- masks in base-mesh space, the same for every variant
X, Y, Z = V0.T; lerp = lambda a, b, t: a + (b - a) * t; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def scalp(x, y, z, lift=0):
    h = np.interp(z, [-.7, -.15, .1, .25, .55, .6, .74, .8, .92, 1.1, 1.35], [6.5, 6.55, 6.8, 7.42, 7.42, 7.05, 7.05, 7.55, 7.78, 7.98, 8.04]) + lift * (z > .5)
    return ss(0, .13, y - h) * (1 - ((abs(x) > .7) & (y < 7.62) & (z > .05) & (z < .72)))
def beard(x, y, z):
    ch = np.interp(z, [.55, .62, .8, 1.0, 1.3, 1.6], [7.2, 7.05, 6.95, 6.82, 6.7, 6.74]); lo = np.interp(z, [.3, .6, 1.0, 1.4], [6.5, 6.3, 6.02, 5.95])
    return np.maximum(ss(0, .12, ch - y) * ss(0, .1, y - lo) * (z > .56), (z > 1.3) * ss(.3, .22, abs(x)) * ss(6.88, 6.82, y) * ss(6.62, 6.7, y))
LIP = np.maximum(*[np.linalg.norm(target('mouth/mouth-' + p), axis=1) for p in ('upperlip-volume-incr', 'lowerlip-volume-incr')]); LIP = np.clip(LIP / LIP.max() * 2.2, 0, 1)
def faceuv(p): return np.stack([(.5 + p[:, 0] / 2.7) * .5, np.clip((p[:, 1] - 5.9) / 2.7, 0.002, .998)], 1)
NEUTRAL = np.array([.01, .01])
# ---- atlas: face masks | shirt detail, eye | hair strands
def atlas():
    S = 1024; A = np.zeros((S, 2 * S, 3), np.float32); im = np.zeros((S, S)); U = faceuv(V0); px = np.stack([U[:, 0] * 2 * S, (1 - U[:, 1]) * S], 1); T = BODY[(V0[BODY][:, :, 1] > 5.9).all(1) & (V0[BODY][:, :, 2] > .8).all(1)]; T = T[(LIP[T] > 0).any(1)]
    for t in T:
        a, b, c = px[t]; x0, y0 = np.floor(px[t].min(0)).astype(int); x1, y1 = np.ceil(px[t].max(0)).astype(int); q = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(q) < 1e-9: continue
        xx, yy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); u = ((b[1] - c[1]) * (xx - c[0]) + (c[0] - b[0]) * (yy - c[1])) / q; v = ((c[1] - a[1]) * (xx - c[0]) + (a[0] - c[0]) * (yy - c[1])) / q; m = (u >= -.01) & (v >= -.01) & (u + v <= 1.01); r = u * LIP[t[0]] + v * LIP[t[1]] + (1 - u - v) * LIP[t[2]]; s = im[y0:y1 + 1, x0:x1 + 1]; s[m] = np.maximum(s[m], r[m])
    lip = Image.fromarray((np.clip(im * 1.5, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(3)); A[:, :S, 0] = np.asarray(lip) / 255
    P = lambda x, y: ((.5 + x / 2.7) * S * 4, (1 - (y - 5.9) / 2.7) * S * 4); bi = Image.new('L', (S * 4, S * 4)); d = ImageDraw.Draw(bi)
    for sd in (-1, 1):
        for i in range(620):
            t = rng.random(); x = lerp(.125, .555, t); y = 7.435 + .075 * np.sin(min(t * 1.25, 1) * np.pi * .62) - .055 * max(0, t - .62) * 2.6; th = lerp(.048, .012, t ** 1.4) * (min(1, .45 + t * 5)); y += rng.normal() * th * .55; a = lerp(1.15, .12, min(1, t * 1.5)) + rng.normal() * .15; L = .055 + rng.random() * .035; d.line([P(sd * x, y), P(sd * (x + np.cos(a) * L), y + np.sin(a) * L * .8)], fill=int(120 + rng.random() * 135), width=5)
    A[:, :S, 1] = np.asarray(bi.resize((S, S), Image.LANCZOS)) / 255 * 1.1
    for sd in (-1, 1): # upper lash line
        li = Image.new('L', (S * 2, S * 2)); d = ImageDraw.Draw(li); Q = lambda x, y: ((.5 + x / 2.7) * S * 2, (1 - (y - 5.9) / 2.7) * S * 2); d.line([Q(sd * x, y) for x, y in ((.145, 7.245), (.2, 7.3), (.28, 7.335), (.36, 7.33), (.43, 7.285), (.465, 7.26))], fill=255, width=9, joint='curve'); A[:, :S, 1] = np.maximum(A[:, :S, 1], np.asarray(li.filter(ImageFilter.GaussianBlur(2)).resize((S, S), Image.LANCZOS)) / 255 * .8)
    n = rng.random((S, S)); f = np.asarray(Image.fromarray((n * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.8))) / 255; A[:, :S, 2] = np.clip((f - .5) * 5 + .5, 0, 1) # stubble grain and pores
    H = 512; dt = Image.new('RGB', (H, H)); d = ImageDraw.Draw(dt); px = lambda x: int((x / 5 + .5) * H); py = lambda y: int((1 - (y + 1.6) / 7.6) * H) # shirt front, x -2.5..2.5, y -1.6..6
    for x in (-.17, .17): d.line([px(x), 0, px(x), H], fill=(110, 0, 0), width=2)
    d.line([px(.17) + 2, 0, px(.17) + 2, H], fill=(60, 0, 0), width=2)
    for i in range(7): y = py(4.9 - i * .92); d.ellipse([px(0) - 3, y - 3, px(0) + 3, y + 3], fill=(255, 0, 0)); d.ellipse([px(0) - 1, y - 1, px(0) + 1, y + 1], fill=(90, 0, 0))
    d.rectangle([px(.55), py(4.0), px(1.35), py(2.95)], outline=(105, 0, 0), width=2); d.line([px(.55), py(3.82), px(1.35), py(3.82)], fill=(80, 0, 0), width=1)
    from PIL import ImageFont
    try: fn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 46); d.text((px(0), py(3.35)), 'CRCE', font=fn, fill=(0, 255, 0), anchor='mm'); d.text((px(0), py(2.62)), 'ENGINEERING', font=ImageFont.truetype(fn.path, 19), fill=(0, 255, 0), anchor='mm')
    except OSError: pass
    A[:H, S:S + H] = np.asarray(dt) / 255
    yy, xx = np.mgrid[0:H, 0:H] / H * 2 - 1; r = np.hypot(xx, yy); an = np.arctan2(yy, xx); sc = np.stack([.86 - r * .12, .82 - r * .2, .78 - r * .2], -1); fib = .5 + .5 * np.sin(an * 61 + np.sin(an * 17) * 3); ir = np.stack([.20 + fib * .11, .10 + fib * .065, .05 + fib * .03], -1) * (1.15 - ss(.30, .44, r))[..., None]
    E = lerp(ir, sc, ss(.415, .455, r)[..., None]); E = lerp(np.full_like(E, .008), E, ss(.165, .195, r)[..., None]); A[:H, S + H:] = E
    st = np.zeros((H, S)); tn = np.zeros((H, S))
    for i in range(5200):
        x = rng.integers(S); w = rng.integers(1, 3); h = rng.random() ** .7; y = rng.integers(H); L = rng.integers(150, H); ys = (y + np.arange(L)) % H; xs = (x + np.round(np.sin(np.arange(L) / 90 + i) * 2).astype(int)) % S; q = h * np.sin(np.arange(L) / L * np.pi) ** .35
        for k in range(w): xk = (xs + k) % S; m = q > st[ys, xk]; st[ys[m], xk[m]] = q[m]; tn[ys[m], xk[m]] = (i * 7919 % 97) / 97
    A[H:, S:, 0] = st; A[H:, S:, 1] = tn
    Image.fromarray((np.clip(A, 0, 1) * 255).astype('uint8')).save(OUT + '/people.png', optimize=True)
atlas()
# ---- mesh helpers
def compact(T): i, inv = np.unique(T, return_inverse=True); return i, inv.reshape(T.shape)
def normals(P, T):
    n = np.zeros_like(P); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3): np.add.at(n, T[:, k], f)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def edges(T): E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); return np.unique(E, axis=0, return_counts=True)
def smooth(P, T, n, k=.5, pin=None):
    E, c = edges(T); d = np.zeros(len(P)); np.add.at(d, E[:, 0], 1); np.add.at(d, E[:, 1], 1); b = np.zeros(len(P), bool); b[E[c == 1].ravel()] = 1
    if pin is not None: b |= pin
    for _ in range(n): a = np.zeros_like(P); np.add.at(a, E[:, 0], P[E[:, 1]]); np.add.at(a, E[:, 1], P[E[:, 0]]); q = P + (a / np.maximum(d, 1)[:, None] - P) * k; q[b] = P[b]; P = q
    return P
def subdiv(M): # midpoint split, then a light smooth so facets round off
    T = M['t']; E, _ = edges(T); key = {(a, b): i for i, (a, b) in enumerate(E)}; o = len(M['p']); mid = lambda a, b: o + np.array([key[(min(x, y), max(x, y))] for x, y in zip(a, b)]); a, b, c = T.T; ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
    R = {k: np.concatenate([v, (v[E[:, 0]] + v[E[:, 1]]) / 2]) for k, v in M.items() if k not in ('t', 'm')}; R['t'] = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]); R['m'] = M['m']; return R
def clip(M, f): # keep f > 0, cutting triangles along the zero line so edges come out clean
    T = M['t']; f = np.where(abs(f) < 1e-4, 1e-4, f); n0 = len(f); new = {}; add = []; out = []
    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in new: new[k] = n0 + len(add); add.append((a, b, f[a] / (f[a] - f[b])))
        return new[k]
    pos = f[T] > 0; out += T[pos.all(1)].tolist()
    for t in T[pos.any(1) & ~pos.all(1)]:
        q = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if f[a] > 0: q.append(a)
            if (f[a] > 0) != (f[b] > 0): q.append(cut(a, b))
        out += [[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)]
    R = {k: v for k, v in M.items()}; A = np.array([x[0] for x in add], int); B = np.array([x[1] for x in add], int); u = np.array([x[2] for x in add])[:, None]
    i, t = compact(np.array(out)); 
    for k in M:
        if k in ('t', 'm'): continue
        v = M[k]; uu = u if v.ndim > 1 else u[:, 0]; R[k] = (np.concatenate([v, v[A] * (1 - uu) + v[B] * uu]) if len(add) else v)[i]
    R['t'] = t; return R
def loops(T): # boundary loops, ordered
    D_ = {}; 
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); S_ = {(a, b) for a, b in map(tuple, E)}
    for a, b in S_:
        if (b, a) not in S_: D_[a] = b
    o = []
    while D_:
        a = next(iter(D_)); L = [a]; n = D_.pop(a)
        while n != a and n in D_: L.append(n); n = D_.pop(n)
        o.append(L)
    return o
def patch(V, T, m, uv=None, shade=None, extra=None, base=None): i, t = compact(T); n = len(i); return dict(p=V[i].copy(), t=t, w=W[i].copy(), b=(V0[i] if base is None else base[i]).copy(), uv=np.tile(NEUTRAL, (n, 1)) if uv is None else uv[i], s=np.full(n, .5) if shade is None else shade[i], e=np.zeros(n) if extra is None else extra[i], m=m)
def ring(M, L, pts, **kw): # stitch a new ring of points onto a loop
    o = len(M['p']); k = len(L); M['p'] = np.concatenate([M['p'], pts]); 
    for a in ('w', 'b', 'uv', 's', 'e'): M[a] = np.concatenate([M[a], M[a][L]])
    for a, v in kw.items(): M[a][o:] = v
    new = list(range(o, o + k)); q = []
    for i in range(k): j = (i + 1) % k; q += [[L[j], L[i], new[i]], [L[j], new[i], new[j]]]
    M['t'] = np.concatenate([M['t'], np.array(q)]); return new
def hem(M, inset=.07, up=.12, skip=None):
    for L in loops(M['t']):
        if len(L) < 6: continue
        P = M['p'][L]; c = P.mean(0); n = normals(M['p'], M['t'])[L]
        if skip is not None and skip(c): continue
        d = np.linalg.svd(P - c)[2][2]; b = M['p'].mean(0) - c; d = d * np.sign(d @ b); r = P - c; r -= np.outer(r @ d, d); r /= np.linalg.norm(r, axis=1, keepdims=True); a = ring(M, L, P - r * inset, s=.25); ring(M, a, M['p'][a] + d * up, s=.1)
def cavity(P, T, n=6):
    q = P.copy(); q = smooth(q, T, n, .6, np.zeros(len(P), bool)); return np.clip(.5 - ((q - P) * normals(P, T)).sum(1) * 7, 0, 1)
def lod(M, k):
    if len(M['t']) <= k: return M
    p, t = fs.simplify(M['p'].astype(np.float32), M['t'].astype(np.int32), target_count=int(k), agg=7); i = cKDTree(M['p']).query(p)[1]; R = {a: M[a][i] for a in ('w', 'b', 'uv', 's', 'e')}; R.update(p=p.astype(float), t=t.astype(int), m=M['m']); return R
# ---- one person
SKIN, TOP, LOW, SHOE, HAIR, EYE, KIT, SCARF = range(8)
def build(o):
    g = o['sex']; V = V0.copy(); r = o.get('race', (.55, .3, .15))
    for n, w in zip(('caucasian', 'african', 'asian'), r): V += target(f'macrodetails/{n}-{g}-young') * w
    for (mu, wt), w in o['shape'].items(): V += target(f'macrodetails/universal-{g}-young-{mu}muscle-{wt}weight') * w
    for p, w in o.get('face', {}).items(): V += target(p) * w
    J = np.array([V[j].mean(0) for j in JV]); arm = {}
    for s, k in ((1, 'L'), (-1, 'R')): a, b, c = J[BN.index('uar' + k)], J[BN.index('lar' + k)], J[BN.index('han' + k)]; arm[s] = (a, b, c)
    def along(P): # 0 shoulder, 1 elbow, 2 wrist
        t = np.zeros(len(P))
        for s in (1, -1): a, b, c = arm[s]; m = P[:, 0] * s > 0; u = ((P - a) @ (b - a)) / ((b - a) @ (b - a)); v = ((P - b) @ (c - b)) / ((c - b) @ (c - b)); t[m] = np.where(v > 0, 1 + v, np.minimum(u, 1))[m]
        return t
    aw = W[:, [7, 8]].sum(1) * 0 + W[:, 9:19].sum(1); lw = W[:, 19:27].sum(1); hero, low = [], []; put = lambda M, k, sub=0: (hero.append(subdiv(M) if sub else M), low.append(lod(M, k)))
    sl, al = o['sleeve'], along(V)
    # skin: head and neck, forearms, hands
    ny = J[4][1]; body = BODY; B = V[body].mean(1); bw = aw[body].mean(1); ba = al[body].mean(1); hd = (B[:, 1] > ny - .55 - o.get('neck', 0)) & (bw < .3) & ((B[:, 1] > ny - .1) | (B[:, 2] > -.2) & (abs(B[:, 0]) < .95)); hn = (bw > .5) & (ba > sl - .22)
    eye = np.zeros(N); cav = cavity(V, BODY); be = beard(X, Y, Z) * o.get('beard', 0); fu = faceuv(V0); fu[(V0[:, 1] < 5.95) | (Z < .55)] = NEUTRAL
    put(patch(V, body[hd], SKIN, fu, cav, be), 1300); 
    for s in (1, -1): put(patch(V, body[hn & (B[:, 0] * s > 0)], SKIN, None, cav), 170 if sl > 1.5 else 230)
    for k, s in (('l', 1), ('r', -1)):
        T = tris(F[f'helper-{k}-eye']); i = np.unique(T); c = V[i].mean(0); u = np.tile(NEUTRAL, (N, 1)); q = (V[i] - c) / (np.ptp(V[i][:, 0]) / 2); u[i] = np.stack([.75 + (np.clip(q[:, 0], -.98, .98) * .5 + .5) * .25, .5 + (np.clip(q[:, 1], -.98, .98) * .5 + .5) * .5], 1); f = V[T].mean(1)[:, 2] > c[2] - .02; M = patch(V, T[f], EYE, u); put(M, 60, 1)
    # shirt
    tv = TIGHT; C = V[tv].mean(1); ta, tb, tl = aw[tv].mean(1), al[tv].mean(1), lw[tv].mean(1); hip = J[19][1]; ch = J[3][1]; low_ = hip + (o.get('hem', .55 if o.get('kurta') else -.25)); neckc = J[4] * [0, 1, 1]
    nn = normals(V, TIGHT); M = patch(V, tv, TOP); i = np.unique(tv); P = M['p']; M['n'] = nn[i]; M['a'] = al[i]; w9 = M['w'][:, 9:19].sum(1); ar = w9 > .5
    neck = np.where(abs(P[:, 0]) < 1.5, ny + (.10 if g == 'male' else .20) - o.get('neck', 0) - .62 * (P[:, 2] - J[4][2]) - P[:, 1], 9); M = clip(M, np.minimum(np.where(ar, (sl - M['a']) * 2.4, P[:, 1] - low_), neck)); P = M['p']; n = M.pop('n'); a = M.pop('a'); w9 = M['w'][:, 9:19].sum(1); arm_ = np.clip(w9 * 1.3, 0, 1); lo = o.get('loose', 1)
    zc = lerp(J[1][2], J[3][2], .5); th = np.arctan2(P[:, 0], P[:, 2] - zc); rd = np.hypot(P[:, 0], P[:, 2] - zc); bodyv = (w9 < .35); top = ch - .7; nb = 40; bins = ((th + np.pi) / (2 * np.pi) * nb).astype(int) % nb; rr = rd.copy()
    for q in range(nb):
        i = np.where((np.minimum((bins - q) % nb, (q - bins) % nb) <= 1) & bodyv & (P[:, 1] < top + .5))[0]
        if not len(i): continue
        i = i[np.argsort(-P[i, 1])]; best = 0; py = P[i[0], 1]
        for j in i: best = max(best - (py - P[j, 1]) * .10 / lo, rd[j]); py = P[j, 1]; rr[j] = max(rr[j], best) if bins[j] == q else rr[j]
    f = np.where(bodyv & (P[:, 1] < top + .5), lerp(1, rr / np.maximum(rd, .1), min(1, .62 * lo)), 1); f = np.clip(f, 1, 1.45); P[:, 0] *= f; P[:, 2] = zc + (P[:, 2] - zc) * f
    P += n * (.055 + .03 * lo * (1 - arm_) + arm_ * (.03 + .09 * lo * ss(.1, sl, a) * (sl < 1.4) + .05 * lo * (sl > 1.4)))[:, None]; M['p'] = smooth(P, M['t'], 4 if sl > 1.4 else 3, .5); 
    M = subdiv(M); M['p'] = smooth(M['p'], M['t'], 1, .5); P = M['p']; M['uv'] = np.stack([.5 + (np.clip(P[:, 0] / 5 + .5, .01, .99)) * .25, .5 + np.clip((P[:, 1] - ny + 5.9 + 1.6) / 7.6, .01, .99) * .5], 1); M['e'] = np.where(normals(P, M['t'])[:, 2] > .3, o.get('front', 0), 0.); nk = [L for L in loops(M['t']) if abs(M['p'][L].mean(0)[1] - ny) < .8 and abs(M['p'][L].mean(0)[0]) < .3]
    if nk and o.get('collar'):
        L = nk[0]; P = M['p'][L]; c = P.mean(0); r = P - c; r[:, 1] = 0; r /= np.linalg.norm(r, axis=1, keepdims=True); fr = ss(.3, .95, r[:, 2]); g_ = 1 - .75 * ss(.93, 1, r[:, 2])[:, None]; a = ring(M, L, P + np.array([0, .13, 0]) * g_ - r * .02, uv=[.501, .501], s=.62, e=0); a = ring(M, a, P + np.array([0, .24, 0]) * g_ + r * .03, s=.75); a = ring(M, a, P + np.array([0, .19, 0]) * g_ + r * .10, s=.7); ring(M, a, P + r * (.17 + .05 * fr[:, None]) + np.outer(-.10 - .22 * fr, [0, 1, 0]), s=.55)
    elif nk: L = nk[0]; P = M['p'][L]; c = P.mean(0); r = P - c; r[:, 1] = 0; r /= np.linalg.norm(r, axis=1, keepdims=True); a = ring(M, L, P + r * .035 + [0, .03, 0], uv=[.501, .501], s=.35, e=0); a = ring(M, a, P - r * .05 + [0, .1, 0], s=.6); ring(M, a, P - r * .1, s=.2)
    hem(M, skip=lambda c: c[1] > ny - .5 and abs(c[0]) < .3); hero.append(M); low.append(lod(M, 800)); chestM = M
    # trousers
    fl = o.get('flare', .8); T = tv[(C[:, 1] < hip + 1.3) & (ta < .3)]; i = np.unique(T); M = patch(V, T, LOW); M['n'] = nn[i]; M = clip(M, np.minimum(hip + .75 - M['p'][:, 1], M['p'][:, 1] - J[23][1] - .02)); P = M['p']; n = M.pop('n')
    for s, k in ((1, 'L'), (-1, 'R')):
        A, K, Q = J[BN.index('ule' + k)], J[BN.index('lle' + k)], J[BN.index('foo' + k)]; m = (P[:, 0] * s > 0) & (P[:, 1] < hip - .55); y = P[:, 1]; t = np.clip((A[1] - y) / (A[1] - Q[1]), 0, 1); kt = (A[1] - K[1]) / (A[1] - Q[1]); ax = np.where((t < kt)[:, None], lerp(A, K, (t / kt)[:, None]), lerp(K, Q, ((t - kt) / (1 - kt))[:, None])); d = P - ax; d[:, 1] = 0; R = np.linalg.norm(d, axis=1); want = np.interp(t, [0, .25, .5, .75, 1], np.array([.98, .88, .76, .70, .69]) * fl + .08); k2 = ss(.12, .35, t); R2 = lerp(R + (.05 if not o.get('kurta') else .02), np.maximum(R + .07, want) if not o.get('kurta') else R + .045, k2); q = ax + d / np.maximum(R, .05)[:, None] * R2[:, None]; q[:, 1] = y; P[m] = q[m]; q_ = ~m & (P[:, 0] * s > 0); P[q_] += n[q_] * np.interp(P[q_, 1], [hip - .5, hip - .1, hip + .3], [.07, .03, -.03])[:, None]
    M['p'] = smooth(P, M['t'], 5, .5); M = subdiv(M); M['p'] = smooth(M['p'], M['t'], 1, .5); hem(M, .06, .15, lambda c: c[1] > hip - 1); put(M, 560)
    # shoes: the guide foot, squared off with a sole
    for s in (1, -1):
        T = tv[(C[:, 1] < J[23][1] + .32) & (C[:, 0] * s > 0)]; i = np.unique(T); M = patch(V, T, SHOE); P = M['p'] + nn[i] * .1; y0 = V[TIGHT][:, :, 1].min() - .06; P[:, 1] = np.where(P[:, 1] < y0 + .24, y0, P[:, 1]); M['p'] = smooth(P, M['t'], 2, .4); M = subdiv(M); M['p'] = smooth(M['p'], M['t'], 1, .4); P = M['p']; P[:, 1] = np.maximum(P[:, 1], y0); M['s'] = np.where(P[:, 1] < y0 + .27, 1.0, .5); M['e'] = np.where((P[:, 2] > J[25][2] - .9) & (P[:, 2] < J[25][2] + .05) & (P[:, 1] > y0 + .55), 1., 0.); put(M, 130)
    if o.get('kurta'): # long skirt guide cut at the knee
        kn = J[21][1] + o['kurta']; sk = normals(V, SKIRT); T = SKIRT; i = np.unique(T); M = patch(V, T, TOP); M['n'] = sk[i]; M = clip(M, np.minimum(M['p'][:, 1] - kn, hip + 1 - M['p'][:, 1])); sk = M.pop('n'); i = slice(None); q = ss(hip + 1, hip - .3, M['p'][:, 1]); M['p'] += sk[i] * (.0 + q * .19)[:, None]; an = np.arctan2(M['p'][:, 0], M['p'][:, 2]); fo = np.cos(an * 9) * .06 * ss(hip, kn, M['p'][:, 1]); M['p'] += sk[i] * fo[:, None]; c = M['p'].mean(0); pull = 1 - .06 * ss(hip, kn, M['p'][:, 1]); M['p'][:, 0] *= pull; M['p'][:, 2] = c[2] + (M['p'][:, 2] - c[2]) * pull; M = subdiv(M); M['p'] = smooth(M['p'], M['t'], 2, .5); M['s'][:] = .5; hem(M, .05, .1, lambda c: c[1] > hip); put(M, 300)
    if o.get('scarf'): # dupatta: a strip over both shoulders, hanging in front
        S = chestM['p']; tr = cKDTree(S); cn = normals(S, chestM['t']); fr_ = np.concatenate([m['p'] for m in hero if m['m'] in (TOP, LOW)]); fr_ = fr_[fr_[:, 2] > J[4][2]]; f2 = cKDTree(fr_[:, :2]); pts = []; ws = []; ns = 46; wd = 7
        for i in range(ns):
            t = i / (ns - 1) * 2 - 1; sd = np.sign(t) or 1; q = abs(t); 
            for j in range(wd):
                e = j / (wd - 1) - .5
                if q < .34: a = t / .34 * np.pi * .5; c = np.array([np.sin(a) * (.60 + e * .45), ny - .22 - abs(e) * .1 - .1 * np.sin(abs(a)) * (1 + e), J[4][2] - np.cos(a) * (.55 + e * .5) + .1])
                else: u = (q - .34) / .66; c = np.array([sd * (.62 + e * .50 + .10 * np.sin(u * 5 + sd)), ny - .35 - e * .12 - u * (5.2 + sd * .5), J[4][2] + .15 + 1.0 * ss(0, .16, u)])
                dd, k = tr.query(c); out = cn[k] if q >= .1 else cn[k]; 
                if q < .34 or c[1] > hip - .1: k = tr.query(c)[1]; h = S[k] + cn[k] * .2; c = np.array([lerp(c[0], h[0], .85), c[1] if q > .45 else lerp(c[1], h[1], .8), h[2] if q > .45 else lerp(c[2], h[2], .8)])
                pts.append(c + np.array([0, 0, 1]) * .03 * np.cos(j * 2.4)); ws.append(chestM['w'][tr.query(c)[1]]);
                if q >= .40: k = f2.query_ball_point(pts[-1][:2], .3); pts[-1][2] = (fr_[k, 2].max() if len(k) else pts[-1][2]) + .12 + .03 * np.cos(j * 2.4)
        pts = np.array(pts); T = []
        for i in range(ns - 1):
            for j in range(wd - 1): a = i * wd + j; T += [[a, a + 1, a + wd], [a + 1, a + wd + 1, a + wd]]
        T = np.array([q for q in T if abs(q[0] // wd / (ns - 1) * 2 - 1) > .2]); T = np.concatenate([T, T[:, ::-1] + len(pts)]); M = dict(p=np.concatenate([smooth(pts, T[:len(T) // 2], 3), smooth(pts, T[:len(T) // 2], 3) * 1]), t=T, w=np.tile(np.array(ws), (2, 1)), b=np.tile(pts, (2, 1)), uv=np.tile(NEUTRAL, (len(pts) * 2, 1)), s=np.full(len(pts) * 2, .5), e=np.zeros(len(pts) * 2), m=SCARF); hero.append(M); low.append(M)
    # hair
    hb = HAIRS[o['hair']]; hs = scalp(X, Y, Z, hb.get('lift', 0)); T = BODY[(hs[BODY] > .02).any(1) & (V0[BODY][:, :, 1] > 6.3).all(1)]; M = patch(V, T, HAIR, None, None, hs); M = subdiv(M); M['p'] = smooth(M['p'], M['t'], 1, .4); b0 = M['b']; hc = np.array([0, 7.55, .35]); nrm = normals(M['p'], M['t']); crown = np.array([0, 8.35, -.15]); dv = b0 - crown; an = np.arctan2(dv[:, 0], dv[:, 2]); ds = np.linalg.norm(dv, axis=1); M['uv'] = np.stack([.5 + ((an / (2 * np.pi) + .5) * 1.0 % 1) * .5, (ds * .33 % 1) * .5], 1); U0 = np.stack([(an / (2 * np.pi) + .5) * 2, ds * .30], 1)
    def shells(M, U0, L, K, comb, len_, mat=HAIR):
        out = dict(p=[], t=[], w=[], b=[], uv=[], s=[], e=[]); n0 = len(M['p']); nr = normals(M['p'], M['t'])
        for k in range(K): h = k / max(1, K - 1); out['p'].append(M['p'] + nr * (.015 + (len_ * h))[:, None] + comb * (len_ * h ** 1.6)[:, None]); out['t'].append(M['t'] + k * n0); out['w'].append(M['w']); out['b'].append(M['b']); out['uv'].append(U0); out['s'].append(np.full(n0, h)); out['e'].append(M['e'])
        R = {a: np.concatenate(v) for a, v in out.items()}; R['m'] = mat; return R
    top_ = ss(7.6, 8.25, b0[:, 1]); front = ss(.5, 1.25, b0[:, 2]); len_ = lerp(hb['side'], hb['top'], top_) + hb.get('quiff', 0) * top_ * front; comb = np.stack([np.where(b0[:, 0] > hb.get('part', 9), 1, -1) * hb.get('sweep', 0) * top_, -.25 * (1 - top_), hb.get('fwd', 0) * top_ + hb.get('back', 0) * front * top_ * -1], 1)
    wrap = lambda S: dict(S, uv=S['uv']); H = shells(M, U0, 0, hb.get('K', 9), comb, len_); hero.append(H)
    Ml = lod(M, 280); il = cKDTree(M['p']).query(Ml['p'])[1]; low.append(shells(Ml, U0[il], 0, 3, comb[il], len_[il]))
    if hb.get('long') or hb.get('tail') or hb.get('bun'):
        bodyp = np.concatenate([V[np.unique(BODY)][(aw[np.unique(BODY)] < .2)], chestM['p'][chestM['w'][:, 9:19].sum(1) < .3]]); hw = np.zeros(27)
        def sheet(P, U, w, nu, nv, layers): # nu across, nv down
            t = []
            for i in range(nv - 1):
                for j in range(nu - 1): a = i * nu + j; t += [[a, a + nu, a + 1], [a + 1, a + nu, a + nu + 1]]
            t = np.array(t); n = normals(P, t); c_ = P.mean(0); fl = (n * (P - c_) * [1, 0, 1]).sum() < 0; n = -n if fl else n; t = t[:, ::-1] if fl else t; layers = [(layers[0][0], layers[0][1], 1)] + [(*q, 0) for q in layers]; o_ = dict(p=[], t=[], w=[], b=[], uv=[], s=[], e=[])
            for k, (of, h, inn_) in enumerate(layers): o_['p'].append(P + n * of); o_['t'].append((t[:, ::-1] if inn_ else t) + k * len(P)); o_['w'].append(w); o_['b'].append(P); o_['uv'].append(U + [k * .37, k * .21]); o_['s'].append(np.full(len(P), h)); o_['e'].append(np.ones(len(P)))
            R = {a: np.concatenate(v) for a, v in o_.items()}; R['m'] = HAIR; return R
        if hb.get('long'):
            nu, nv = 41, 26; y0, y1 = 8.0, hb['long']; dy = V[13000 % N][1] * 0; Pp = np.zeros((nv, nu, 3)); head = V[BODY[(V0[BODY][:, :, 1] > 6.3).all(1)]].reshape(-1, 3); hx = head[:, 1].max() - 8.49
            for j in range(nu):
                ph = (j / (nu - 1) * 2 - 1) * hb.get('wrap', 2.15); dx, dz = np.sin(ph), -np.cos(ph); rp = None
                for i in range(nv):
                    y = lerp(y0, y1, (i / (nv - 1)) ** .9) + hx; cz = lerp(.35, J[4][2] - .0, np.clip((7.4 + hx - y) / 1.0, 0, 1)); q = bodyp[abs(bodyp[:, 1] - y) < .14]; rel = q - [0, 0, cz]; al_ = rel[:, 0] * dx + rel[:, 2] * dz; la = abs(rel[:, 0] * dz - rel[:, 2] * dx); m = (la < .2) & (al_ > 0); R = al_[m].max() if m.any() else .3; R = min(R, 1.9); want = R + .13
                    rp = want if rp is None else max(want, rp - .05); rp = min(rp, 1.05 + max(0, 6.3 + hx - y) * .5) if y > 5.6 + hx else rp; rq = rp - .16 * (1 - ss(0, .2, i / (nv - 1))); Pp[i, j] = [dx * rq, y, cz + dz * rq]
            for _ in range(5): q = Pp.copy(); q[1:-1] = (Pp[:-2] + Pp[2:] + 2 * Pp[1:-1]) / 4; Pp = q; q = Pp.copy(); q[:, 1:-1] = (Pp[:, :-2] + Pp[:, 2:] + 2 * Pp[:, 1:-1]) / 4; Pp = q
            P = Pp.reshape(-1, 3); U = np.array([[j / (nu - 1) * 1.4, i / (nv - 1) * .95 + .1] for i in range(nv) for j in range(nu)]); tt = np.array([i / (nv - 1) for i in range(nv) for j in range(nu)]); w = np.zeros((len(P), 27)); k = ss(.3, .75, tt); w[:, 5] = 1 - k; w[:, 4] = k * .5; w[:, 3] = k * .5
            H = sheet(P, U, w, nu, nv, [(-.03, .0), (.02, .25), (.06, .5), (.10, .72)]); ti = np.tile(tt, 5); H['s'] = np.clip(H['s'] + ss(.8, 1, ti) * .35, 0, .97); hero.append(H); ii = [i * nu + j for i in range(0, nv, 3) for j in range(0, nu, 4)]; nv2, nu2 = len(range(0, nv, 3)), len(range(0, nu, 4)); low.append(sheet(P[ii], U[ii], w[ii], nu2, nv2, [(0, .1), (.07, .5)]))
        if hb.get('tail') or hb.get('bun'):
            hx = V[BODY][:, :, 1].max() - 8.49; c0 = np.array([0, 7.72 + hx, -.62 - .0]); 
            if hb.get('bun'): cv = [c0 + [0, -.02 + .3 * np.cos(t * np.pi), -.16 - .0 * t] for t in np.linspace(0, 1, 9)]; rad = [.02 + .30 * np.sin(np.linspace(0, 1, 9)[i] * np.pi) ** .6 for i in range(9)]; nv = 9
            else: nv = 16; cv = [c0 + [0, .06 * np.sin(t * 3) - t * hb['tail'] + .05, -.12 - .34 * np.sin(min(1, t * 1.6) * np.pi * .75) + .10 * t] for t in np.linspace(0, 1, nv)]; rad = [np.interp(t, [0, .06, .3, .75, 1], [.09, .1, .17, .13, .03]) for t in np.linspace(0, 1, nv)]
            nu = 15; P = np.array([[cv[i][0] + np.cos(a) * rad[i], cv[i][1] + (0 if not hb.get('bun') else 0), cv[i][2] + np.sin(a) * rad[i]] for i in range(nv) for a in np.linspace(0, 2 * np.pi, nu)]); U = np.array([[j / (nu - 1) * .5, i / (nv - 1) * .8] for i in range(nv) for j in range(nu)]); w = np.zeros((len(P), 27)); w[:, 5] = 1; H = sheet(P, U, w, nu, nv, [(0, 0), (.03, .35), (.055, .7)]); hero.append(H); low.append(lod(sheet(P, U, w, nu, nv, [(0, 0), (.04, .5)]), 260))
    if o.get('bag'): # backpack, separate so it can be left off
        S = chestM['p']; tr = cKDTree(S); yb0, yb1 = hip + 1.0, ny - .75; back = S[(abs(S[:, 0]) < .8) & (S[:, 1] > yb0) & (S[:, 1] < yb1)][:, 2].min(); P = []; T = []; nu, nv = 24, 9
        for i in range(nv):
            v = i / (nv - 1); y = lerp(yb0, yb1, v); sx = 1.28 * (1 - .10 * v) * (.9 + .1 * np.sin(v * np.pi)); dp = (.95 - .38 * v) * (.8 + .2 * np.sin(v * np.pi))
            for j in range(nu): a = j / nu * 2 * np.pi; c, s_ = np.cos(a), np.sin(a); P.append([np.sign(c) * abs(c) ** .45 * sx, y, back - .06 - dp * .5 + np.sign(s_) * abs(s_) ** .55 * dp * .5])
        for i in range(nv - 1):
            for j in range(nu): a, b = i * nu + j, i * nu + (j + 1) % nu; T += [[a, a + nu, b], [b, a + nu, b + nu]]
        for r0, fl_ in ((0, 0), ((nv - 1) * nu, 1)): c = len(P); P.append(np.mean(P[r0:r0 + nu], 0) + [0, .12 if fl_ else -.05, 0]); T += [[r0 + j, r0 + (j + 1) % nu, c] if not fl_ else [r0 + (j + 1) % nu, r0 + j, c] for j in range(nu)]
        P = np.array(P); T = np.array(T); mk = lambda P, T, w: dict(p=P, t=T, w=w, b=P.copy(), uv=np.tile(NEUTRAL, (len(P), 1)), s=np.full(len(P), .5), e=np.zeros(len(P)), m=KIT); w = np.zeros((len(P), 27)); w[:, 3] = .6; w[:, 2] = .4
        if ((np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])) * (P[T].mean(1) - P.mean(0))).sum() < 0: T = T[:, ::-1]
        M = subdiv(mk(P, T, w)); M['p'] = smooth(M['p'], M['t'], 2, .5); pk = [M]
        q = lerp(P.min(0), P.max(0), .5); fr = P[:, 2].min(); pb = np.array([[x * .85, lerp(yb0 + .12, yb0 + 1.25, y), fr + .12 - z * .24] for x, y, z in ((-1, 0, 0), (1, 0, 0), (1, 1, 0), (-1, 1, 0), (-.9, .08, 1), (.9, .08, 1), (.9, .92, 1), (-.9, .92, 1))]); bt = np.array([[4, 7, 6], [4, 6, 5], [0, 4, 5], [0, 5, 1], [3, 2, 6], [3, 6, 7], [0, 3, 7], [0, 7, 4], [1, 5, 6], [1, 6, 2]]); 
        if np.cross(pb[7] - pb[4], pb[6] - pb[4])[2] > 0: bt = bt[:, ::-1]
        pw = np.zeros((8, 27)); pw[:, 3] = .5; pw[:, 2] = .5; M2 = mk(pb, bt, pw); M2 = subdiv(subdiv(M2)); M2['p'] = smooth(M2['p'], M2['t'], 1, .5); M2['s'][:] = .42; pk.append(M2)
        for sd in (1, -1): # straps
            L = []
            for t in np.linspace(0, 1, 17):
                if t < .3: c = np.array([sd * lerp(.62, .78, t / .3), ny - .55 + .25 * np.sin(t / .3 * np.pi / 2), lerp(back - .1, J[4][2], t / .3)])
                else: u = (t - .3) / .7; c = np.array([sd * (.80 + .55 * u ** 2), ny - .3 - 2.75 * u, J[4][2] + 1.0 * np.sin(min(1, u * 1.25 + .1) * np.pi * .93)])
                k = tr.query(c)[1]; L.append(c * .25 + (S[k] + normals(S, chestM['t'])[k] * .11) * .75)
            L = np.array(L); L = np.concatenate([L[:1], (L[:-2] + 2 * L[1:-1] + L[2:]) / 4, L[-1:]]); cn = normals(S, chestM['t'])[tr.query(L)[1]]; ta_ = np.gradient(L, axis=0); si = np.cross(ta_, cn); si /= np.linalg.norm(si, axis=1, keepdims=True); PP = np.concatenate([np.stack([L - si * .16, L - si * .15 + cn * .06, L + si * .15 + cn * .06, L + si * .16], 1).reshape(-1, 3)]); TT = np.array([[i * 4 + a, i * 4 + a + 1, i * 4 + a + 4 + e * 1] if e == 0 else [i * 4 + a + 1, i * 4 + a + 5, i * 4 + a + 4] for i in range(16) for a in range(3) for e in (0, 1)])
            if (normals(PP, TT)[1::4] * cn).sum() < 0: TT = TT[:, ::-1]
            pk.append(mk(PP, TT, np.repeat(chestM['w'][tr.query(L)[1]], 4, 0)))
        return hero, low, J, pk
    return hero, low, J, None
HAIRS = {'short': dict(side=.05, top=.20, quiff=.06, sweep=.35, part=.25, back=.75, K=7), 'crop': dict(side=.035, top=.12, fwd=.5, quiff=.05), 'messy': dict(side=.09, top=.26, fwd=.15, sweep=-.45, part=9, quiff=.02, K=8), 'neat': dict(side=.045, top=.13, sweep=.7, part=.3, back=.6, lift=.05, K=6), 'long': dict(lift=-.16, part=0, side=.07, top=.10, back=.5, long=3.9, wrap=2.28, K=6), 'pony': dict(lift=-.14, side=.035, top=.06, back=.8, tail=2.3, K=6), 'bun': dict(lift=-.14, part=0, side=.035, top=.06, back=.8, bun=1, K=6), 'bob': dict(lift=-.16, part=.3, side=.07, top=.12, back=.3, long=5.6, wrap=2.4, K=6)}
A_, X_, N_ = 'average', 'max', 'min'
PEOPLE = [
 dict(id='m0', sex='male', shape={(A_, A_): .5, (A_, N_): .5}, sleeve=.62, front=1, hair='short', beard=.25, bag=1, face={'nose/nose-scale-horiz-incr': .3, 'head/head-oval': .5}),
 dict(id='m1', sex='male', race=(.45, .35, .2), shape={(A_, A_): 1}, sleeve=1.12, collar=1, front=.5, hair='neat', beard=.45, bag=1, flare=.92, face={'head/head-rectangular': .5, 'chin/chin-width-incr': .4}),
 dict(id='m2', sex='male', race=(.6, .3, .1), shape={(A_, A_): .45, (A_, X_): .55}, sleeve=1.9, collar=1, front=.5, hair='neat', beard=.8, flare=1.02, face={'head/head-round': .5, 'nose/nose-scale-vert-incr': .3}),
 dict(id='m3', sex='male', race=(.5, .4, .1), shape={(X_, A_): .45, (A_, A_): .55}, sleeve=.66, collar=1, front=.5, hair='messy', beard=1, bag=1, face={'head/head-square': .4, 'nose/nose-hump-incr': .3}),
 dict(id='f0', sex='female', shape={(A_, A_): .5, (A_, N_): .5}, sleeve=.55, front=1, hair='long', bag=1, flare=.72, face={'head/head-oval': .6}),
 dict(id='f1', sex='female', race=(.5, .35, .15), shape={(A_, A_): 1}, sleeve=1.3, front=0, hair='pony', kurta=-.4, scarf=1, flare=.62, bag=1, face={'head/head-round': .3}),
 dict(id='f2', sex='female', race=(.4, .3, .3), shape={(A_, A_): .7, (A_, N_): .3}, sleeve=1.86, collar=1, front=.5, hair='bob', bag=1, flare=.8, loose=1.25, face={'head/head-diamond': .4}),
 dict(id='f3', sex='female', race=(.55, .3, .15), shape={(A_, A_): .5, (A_, X_): .5}, sleeve=1.1, front=0, hair='bun', kurta=-.9, scarf=1, flare=.7, face={'head/head-oval': .4, 'chin/chin-width-incr': .2}),
]
blob = bytearray(); meta = dict(bones=BN, parent=PAR, atlas='people.png', people=[])
def pack(parts):
    P = np.concatenate([m['p'] for m in parts]); o = 0; T = []; Nn = []
    for m in parts:
        n = normals(m['p'], m['t'])
        T.append(m['t'] + o); Nn.append(n); o += len(m['p'])
    T = np.concatenate(T); Nn = np.concatenate(Nn); ww = np.concatenate([m['w'] for m in parts]); ix = np.argsort(-ww, 1)[:, :4]; wt = np.take_along_axis(ww, ix, 1); wt /= wt.sum(1, keepdims=True); wt = np.round(wt * 255); wt[:, 0] += 255 - wt.sum(1)
    uv = np.concatenate([m['uv'] for m in parts]); K = np.concatenate([np.stack([np.full(len(m['p']), m['m'] * 30), m['s'] * 255, m['e'] * 255, np.zeros(len(m['p']))], 1) for m in parts]); r = {}
    y0 = pack.y0; Q = (P - [0, y0, 0]) * [-.1, .1, -.1]; Nn = Nn * [-1, 1, -1]
    for k, a, t in (('p', Q * 14000, 'i2'), ('n', Nn * 127, 'i1'), ('uv', np.clip(uv, -4, 4) * 8000, 'i2'), ('b', ix, 'u1'), ('w', wt, 'u1'), ('k', K, 'u1'), ('i', T, 'u2')):
        a = np.asarray(a); 
        if k in ('p', 'n'): a = np.concatenate([a, np.zeros((len(a), 1))], 1)
        assert k != 'i' or a.max() < 65536, a.max(); 
        while len(blob) % 4: blob.append(0)
        d = np.round(a).astype('<' + t).tobytes(); r[k] = [len(blob), int(a.size)]; blob.extend(d)
    return r, len(P), len(T)
for o in PEOPLE:
    h, l, J, bag = build(o); pack.y0 = min(m['p'][:, 1].min() for m in h); e = dict(id=o['id'], sex=o['sex'][0], joints=np.round((J - [0, pack.y0, 0]) * [-.1, .1, -.1], 4).tolist())
    e['hero'], a, b = pack(h); e['crowd'], c, d = pack(l)
    if bag: e['bag'], *_ = pack(bag)
    print([(m['m'], len(m['t'])) for m in l]) if o['id'] in ('m0', 'f1') else 0; print(o['id'], 'hero', a, 'verts', b, 'tris | crowd', c, d, '| height', round((max(m['p'][:, 1].max() for m in h) - pack.y0) / 10, 2)); meta['people'].append(e)
open(OUT + '/people.bin', 'wb').write(blob); json.dump(meta, open(OUT + '/people.json', 'w'), separators=(',', ':')); print(len(blob) // 1024, 'KB', os.path.getsize(OUT + '/people.png') // 1024, 'KB')
