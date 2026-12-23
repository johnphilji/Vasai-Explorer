import pyarrow.parquet as pq, shapely, numpy as np, collections as C
from PIL import Image, ImageDraw
def L(n): 
    t=pq.read_table(f"raw/{n}.parquet"); return t.to_pylist() if n!="building" else t
def g(r): return shapely.from_wkb(r["geometry"])
seg=L("segment"); print(C.Counter((r["subtype"],r["class"]) for r in seg).most_common(40))
print("flags",C.Counter(str(f["values"]) for r in seg for f in (r["road_flags"] or [])+(r["rail_flags"] or [])))
nm=C.Counter((r["names"] or {}).get("primary") for r in seg if r["class"] in("trunk","primary","secondary","tertiary","motorway")); print(nm.most_common(45))
b=L("building"); 
for c in ("height","num_floors","class","names"): print(c,b.num_rows-b[c].null_count)
print(C.Counter(s[0]["dataset"] for s in b["sources"].to_pylist()))
h=[x for x in b["height"].to_pylist() if x]; print(np.percentile(h,[5,25,50,75,95,99,100]) if h else 0)
for n in("water","land_use","land","infrastructure"):
    r=L(n); print(n,C.Counter((x["class"],shapely.from_wkb(x["geometry"]).geom_type[-7:]) for x in r).most_common(40))
print([( (r["names"] or{}).get("primary"),r["subtype"],r["class"],g(r).x.__round__(3),g(r).y.__round__(3)) for r in L("division")])
P=L("place"); print(C.Counter(r["basic_category"] for r in P).most_common(60))
import re
for r in P+L("infrastructure")+L("land_use"):
    n=(r["names"] or{}).get("primary") or ""
    if re.search(r"fort|suruchi|railway station|church|beach|lake|jetty|bhuigaon|depot|cathedral",n,re.I) and (r.get("confidence") or 1)>.75:
        p=g(r).centroid; print(n,"|",r.get("basic_category") or r.get("class"),round(p.x,4),round(p.y,4),end=" ; ")
W=1500;x0,y0,x1,y1=72.74,19.29,72.92,19.48;k=W/(x1-x0);H=int((y1-y0)*k*1.06)
T=lambda q:[((x-x0)*k,H-(y-y0)*k*1.06) for x,y in q]
im=Image.new("RGB",(W,H),"#eee");d=ImageDraw.Draw(im)
def poly(G,c):
    for p in getattr(G,"geoms",[G]):
        if p.geom_type=="Polygon": d.polygon(T(p.exterior.coords),c)
        elif p.geom_type=="LineString": d.line(T(p.coords),c,2)
for r in L("land_use"): poly(g(r),"#cdc")
for r in L("land"): poly(g(r),{"wetland":"#9b9","sand":"#ec8","beach":"#ec8"}.get(r["class"],"#bda") if g(r).geom_type[-7:]=="Polygon" and r["class"]!="land" else "#eee")
for r in L("water"): poly(g(r),"#59d")
for G in shapely.from_wkb(b["geometry"].to_pylist()): poly(G,"#a77")
for r in seg: poly(g(r),"#000" if r["subtype"]=="rail" else "#d40" if r["class"] in("trunk","primary","secondary","motorway") else "#777")
im.save("raw/map.png")
