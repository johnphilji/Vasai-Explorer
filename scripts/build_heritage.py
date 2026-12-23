"""Detailed layout for Kaul's Heritage City (Bhabola, Vasai West). Run after build_world.py. Writes data/heritage.json.
Outlines, roads and shop positions are map data. Floors: Kingston Tower and Agarwal Peace Heaven are listed as 7 upper floors;
the other towers are assumed to match."""
import json, math, os, re, collections, numpy as np, shapely, pyarrow.parquet as pq
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CX, CZ, R = -1868, 1368, 335                       # the roundabout, metres from Vasai Road station
X0, Z0, SEC = -10240, -11264, 2048
centre = Point(CX, CZ); area = centre.buffer(R)
P = lambda lon, lat: ((lon - 72.832) * 105010, (lat - 19.382) * -110700)

# ---- roads
U = []
for r in json.load(open("data/roads.json")):
    if r[0] > 5: continue
    d = np.array(r[6:], float).reshape(-1, 3).cumsum(0) / 10; pts = d[:, :2]
    if len(pts) > 1 and LineString(pts).distance(centre) < R + 60: U.append(LineString(pts).buffer(r[3] / 20 - .12, cap_style="round"))
U = unary_union(U)

# ---- buildings
bld = []
for i in range(int((CX - 500 - X0) // SEC), int((CX + 500 - X0) // SEC) + 1):
    for j in range(int((CZ - 500 - Z0) // SEC), int((CZ + 500 - Z0) // SEC) + 1):
        for b in json.load(open(f"data/b_{i}_{j}.json")):
            pts = np.array(b[3:], float).reshape(-1, 2).cumsum(0) / 10
            if math.hypot(*(pts.mean(0) - [CX, CZ])) < R + 80: bld.append((b[0], b[1], pts, Polygon(pts).buffer(0)))
NAMES = [  # name, x, z of its map pin, floors above ground, style
    ("Agarwal Peace Heaven", -1814, 1374, 7, 0), ("Kingston Tower", -1843, 1274, 7, 1), ("Landmark Tower", -1892, 1327, 7, 2), ("Lotus", -1921, 1360, 7, 3),
    ("Agarwal & Doshi Complex", -2014, 1325, 7, 3), ("Dream Tower", -1865, 1407, 7, 4), ("Regency City", -1817, 1479, 7, 5), ("Pyramid Galaxy", -1784, 1455, 7, 6),
    ("Riveria Tower", -1754, 1332, 7, 7), ("Mahavir Symphony", -1753, 1216, 7, 6), ("Newan Sky", -1813, 1249, 7, 5), ("Empress Tower", -2028, 1153, 7, 2),
    ("K Movie Star", -1950, 1240, 3, 8), ("The Royal Club", -1962, 1218, 2, 9), ("Platinum Galaxy", -1687, 1247, 7, 4)]
H = []; used = {}
for n, x, z, f, st in NAMES:
    q = sorted((g.distance(Point(x, z)), k) for k, (_, _, _, g) in enumerate(bld) if g.area > 180 and k not in used)
    if q and q[0][0] < 45: used[q[0][1]] = (n, f, st); print(f"{n:26s} {q[0][0]:5.1f} m from its pin, {bld[q[0][1]][3].area:.0f} m2")
for k, (kind, fl, pts, g) in enumerate(bld):
    if g.centroid.distance(centre) > R or g.area < 180 or kind in (4, 5, 6): continue
    n, f, st = used.get(k, ("", 7 if g.area > 420 else max(3, min(fl, 5)), (int(abs(pts[0][0]) * 7) + k) % 8)); c = pts.mean(0)
    H.append({"x": round(float(c[0]), 1), "z": round(float(c[1]), 1), "n": f, "s": st, "name": n})

# ---- shops: drop default pins (many businesses on one coordinate) and home offices
T = pq.read_table("raw/place.parquet").to_pylist(); pin = collections.Counter(); S = []
for r in T:
    g = shapely.from_wkb(r["geometry"]); pin[(round(g.x, 5), round(g.y, 5))] += 1
bad = re.compile(r"apartment|residency|park phase|complex$|tower$|township|heritage city|heaven$|bishop|school|ashram|atm\b|agent|angel one|event|supplier|church|temple|mandir|co-operative|bldg|multiplex|royal club|galaxy$|plaza$|solutions$|dj |property and finance", re.I)
seen = set()
for r in T:
    n = ((r.get("names") or {}).get("primary") or "").strip(); g = shapely.from_wkb(r["geometry"]); x, z = P(g.x, g.y)
    if not n or n.lower() in seen or bad.search(n) or pin[(round(g.x, 5), round(g.y, 5))] > 4 or math.hypot(x - CX, z - CZ) > R: continue
    seen.add(n.lower()); S.append([re.split(r"\s+[-|]\s+", n)[0][:34], round(x, 1), round(z, 1)])

# ---- ground: medians and the roundabout island, pavements and forecourts
B = unary_union([g for *_, g in bld]); BH = unary_union([g for *_, g in bld if g.area > 180 and g.centroid.distance(centre) < R])
hull = U.buffer(6.5).buffer(-6.5); med = hull.difference(U).buffer(-.05).intersection(area)
polys = lambda g: [p for p in (getattr(g, "geoms", None) or [g]) if p.geom_type == "Polygon"]
isl = [Polygon(i).buffer(-.05) for q in polys(U) for i in q.interiors if 40 < Polygon(i).area < 1500 and Polygon(i).centroid.distance(centre) < 40]; med = unary_union([med] + isl); print('island', [round(i.area) for i in isl])
med = [p.simplify(.15) for p in polys(med) if p.area > 40 and not p.intersects(B)]
base = U.buffer(3.2).union(BH.buffer(7)).buffer(2).buffer(-2); base = unary_union([base] + [Polygon(i) for q in polys(base) for i in q.interiors if Polygon(i).area < 500])  # pave small leftover gaps
walk = base.difference(unary_union([U, B] + med)).intersection(area).simplify(.15)
walk = [p for p in polys(walk) if p.area > 4]
ring = lambda c: [round(v, 2) for q in list(c.coords)[:-1] for v in q[:2]]
out = {"c": [CX, CZ, R], "b": H, "shops": S, "med": [ring(p.exterior) for p in med], "walk": [[ring(p.exterior)] + [ring(i) for i in p.interiors if Polygon(i).area > .5] for p in walk]}
json.dump(out, open("data/heritage.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(H), "buildings", len(S), "shops", len(med), "medians", [round(p.area) for p in med], len(walk), "pavements", os.path.getsize("data/heritage.json") // 1024, "KB")
