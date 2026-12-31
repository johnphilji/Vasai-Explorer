"""Turns Poly Haven scans (CC0) into the small files in data/scan.
usage: python3 -I build_scan.py <folder with id_diff/nor/rough.jpg> <folder with sky .npy> <out dir>
  name.webp   colour. "flat" ones are divided by their own mean so the game can tint them
  name_n.webp red/green = surface slope, blue = roughness
  sky_*.webp  upper sky, c/(1+c), square-root coded"""
import sys, json, numpy as np
from PIL import Image
TX, SKY, OUT = sys.argv[1:4]
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)
load = lambda p, s: np.asarray(Image.open(p).convert('RGB').resize((s, s), Image.LANCZOS)).astype(np.float32) / 255
def save(a, n, q=82): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(f'{OUT}/{n}.webp', quality=q, method=6)
FLAT = .45  # mean of a flat texture, linear
def flat(c, keep=.35, k=1.):  # c linear
    m = c.mean((0, 1)); r = c / m; g = (r @ [.3, .55, .15])[..., None]; return np.clip((g + (r - g) * keep) ** k * FLAT, 0, 1)
#        scan                     colour px, normal px, treatment
SET = {'wall': ('white_plaster_02', 1024, 1024, lambda c: flat(c, .5)), 'old': ('worn_mossy_plasterwall', 1024, 1024, lambda c: flat(c, .7)),
 'road': ('asphalt_04', 1024, 1024, lambda c: flat(c, .4)), 'pave': ('concrete_pavers_02', 1024, 1024, lambda c: flat(c, .35)), 'herr': ('herringbone_brick_02', 1024, 1024, lambda c: flat(c, .5)), 'conc': ('brushed_concrete', 1024, 1024, lambda c: flat(c, .5)),
 'grass': ('leafy_grass', 1024, 512, lambda c: flat(c, .9)), 'dirt': ('brown_mud_leaves_01', 1024, 1024, None), 'stone': ('old_stone_wall', 1024, 1024, None), 'granite': ('granite_tile_03', 512, 512, lambda c: flat(c, .6)), 'kota': ('grey_tiles', 1024, 512, lambda c: flat(c, .3)),
 'terra': ('patterned_terracotta_tiling', 1024, 512, None), 'wood': ('cherry_veneer', 512, 256, lambda c: flat(c, .8, 1.5)), 'plank': ('wood_floor', 1024, 512, None), 'corr': ('corrugated_iron_02', 512, 512, lambda c: flat(c, .5)), 'brick': ('red_brick_03', 1024, 1024, None), 'palm': ('palm_tree_bark', 512, 512, None), 'floor': ('terrazzo_tiles', 1024, 512, lambda c: flat(c, .35))}
if len(sys.argv) < 5 or 'tex' in sys.argv[4]:
    for n, (s, a, b, f) in SET.items():
        c = lin(load(f'{TX}/{s}_diff.jpg', a)); save(srgb(f(c) if f else c), n); m = load(f'{TX}/{s}_nor.jpg', b); r = load(f'{TX}/{s}_rough.jpg', b)[..., 0]; save(np.stack([m[..., 0], m[..., 1], r], -1), n + '_n', 88)
    # tumbling-block pavers: the pattern on the plaza, laid with scanned concrete
    S = 1024; C = R = 4; y, x = np.mgrid[0:S, 0:S].astype(np.float32); sx, sy = S / C, S / R; best = np.full((S, S), 1e9); I = np.zeros((4, S, S))
    for j in range(-1, R + 1):
        for i in range(-1, C + 1):
            dx = (x - (i + (j & 1) * .5) * sx - sx / 2) / sx; dy = (y - j * sy - sy / 2) / sy * .866; d = dx * dx + dy * dy; m = d < best; best = np.where(m, d, best); I = np.where(m, np.stack(np.broadcast_arrays(np.float64(i % C), np.float64(j % R), dx, dy)), I)
    an = (np.arctan2(I[3], I[2]) + np.pi * 2 + np.pi / 6) % (np.pi * 2); s = np.floor(an / (np.pi * 2 / 3)).astype(int) % 3; rel = an - s * np.pi * 2 / 3; e = np.min([.5 - (I[2] * np.cos(k * np.pi / 3) + I[3] * np.sin(k * np.pi / 3)) for k in range(6)], 0); e = np.minimum(e, np.hypot(I[2], I[3]) * np.sin(np.minimum(np.minimum(rel, np.pi * 2 / 3 - rel), 1.57)))
    det = flat(lin(load(f'{TX}/brushed_concrete_diff.jpg', S)), .5) / FLAT; k = (I[0] * 7 + I[1] * 13 + s * 5).astype(int); xi, yi = x.astype(int), y.astype(int); det = det[(yi + k * 97) % S, (xi + k * 211) % S]; tone = .82 + ((k * 7919) % 97 / 97)[..., None] * .34
    K = np.array([[.36, .155, .105], [.17, .172, .175], [.44, .35, .27]])[s]; edge = np.clip((e - .012) / .02, 0, 1)[..., None]; dirt = flat(lin(load(f'{TX}/worn_mossy_plasterwall_diff.jpg', S)), .2) / FLAT; save(srgb(K * det ** 1.6 * tone * (.38 + .62 * edge) * np.clip(dirt, .55, 1.2) ** .6), 'tumble')
    h = np.clip(e / .035, 0, 1) * 2.2; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)); nm = load(f'{TX}/brushed_concrete_nor.jpg', S); rr = load(f'{TX}/brushed_concrete_rough.jpg', S)[..., 0]; save(np.stack([nm[..., 0] - gx * .5, nm[..., 1] + gy * .5, np.clip(rr * .8 + .1 * (1 - edge[..., 0]), 0, 1)], -1), 'tumble_n', 88)
if len(sys.argv) < 5 or 'sky' in sys.argv[4]:
    info = {}
    for n, (f, gain) in {'day': ('kloofendal_48d_partly_cloudy_puresky', 1.25), 'gold': ('kloppenheim_06_puresky', .62), 'set': ('belfast_sunset_puresky', .34), 'rain': ('overcast_soil_puresky', .40), 'night': ('qwantani_night_puresky', .020)}.items():
        a = np.load(f'{SKY}/{f}.npy') * gain; h, w, _ = a.shape; L = a @ [.25, .6, .15]; Y, X = np.unravel_index(np.where(np.arange(h)[:, None] < h // 2, L, 0).argmax(), L.shape); sm = L * (L > np.percentile(L[:h // 2], 99.7)) * (np.arange(h) < h // 2)[:, None]; sm = np.minimum(sm, 60) if n != 'night' else sm; xs = np.arange(w); az = float(np.angle((sm.sum(0) * np.exp(1j * 2 * np.pi * (xs + .5) / w)).sum()) % (2 * np.pi)); el = float(np.radians((sm.sum(1) * (90 - 180 * (np.arange(h) + .5) / h)).sum() / sm.sum()))
        rows = int(93 / 180 * h); c = a[:rows]; save(np.sqrt(c / (1 + c)), 'sky_' + n, 88); band = a[int(86 / 180 * h):int(90 / 180 * h)]; ix = (np.arange(-w // 16, w // 16) + int(az / 2 / np.pi * w)) % w; info[n] = {'az': round(az, 4), 'el': round(el, 4), 'hor': [round(float(v), 4) for v in np.minimum(band, 4).mean((0, 1))], 'glow': [round(float(v), 4) for v in np.minimum(band[:, ix], 4).mean((0, 1))], 'mean': [round(float(v), 4) for v in np.minimum(a[:h // 2], 8).mean((0, 1))]}
    json.dump(info, open(f'{OUT}/sky.json', 'w')); print(json.dumps(info))
