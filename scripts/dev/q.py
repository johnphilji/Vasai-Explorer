import pyarrow.parquet as pq,shapely,collections as C
def L(n): return pq.read_table(f"raw/{n}.parquet").to_pylist()
G=lambda r:shapely.from_wkb(r["geometry"])
for n in("water","land"):
  for r in L(n):
    g=G(r)
    if g.geom_type[-7:]=="Polygon" and g.area>1e-5 or r["class"] in("river","ocean","beach","land"): print(n,r["class"],(r["names"]or{}).get("primary"),g.geom_type,round(g.area*1e6),[round(v,3) for v in g.bounds])
for r in L("segment"):
  if r["class"] in("trunk","motorway") or r["subtype"]=="rail": pass
print(C.Counter(str([s["value"] for s in r["road_surface"] or[]]) for r in L("segment")).most_common(6))
print(C.Counter(str((r["names"]or{}).get("primary")) for r in L("segment") if r["subtype"]=="rail"))
from numpy import *
from PIL import Image
for n in("5753-3646","5752-3644","5754-3645","5752-3647","5755-3645"):
  a=asarray(Image.open(f"raw/elev/{n}.png").convert("RGB")).astype(float);e=a[...,0]*256+a[...,1]+a[...,2]/256-32768;print(n,percentile(e,[0,5,50,95,100]))
