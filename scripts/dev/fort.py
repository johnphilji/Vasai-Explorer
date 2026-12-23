import pyarrow.parquet as pq,shapely,re
from shapely.geometry import Point,box
b=box(72.808,19.325,72.823,19.336)
for n in("land_use","land","infrastructure","water","segment","building"):
  t=pq.read_table(f"raw/{n}.parquet",columns=["geometry","names","class"]).to_pylist()
  k=0
  for r in t:
    g=shapely.from_wkb(r["geometry"]);nm=(r["names"]or{}).get("primary")
    if g.intersects(b) and g.area<1e-3 and (n not in("building","segment") or nm):
      print(n,r["class"],nm,g.geom_type,[round(v,4) for v in g.bounds],shapely.get_num_coordinates(g),len(g.exterior.coords) if g.geom_type=="Polygon" else "")
  if n=="segment":
    print(sum(shapely.from_wkb(r["geometry"]).intersects(b) for r in t))
for r in pq.read_table("raw/place.parquet",columns=["geometry","names","basic_category","confidence"]).to_pylist():
    nm=(r["names"]or{}).get("primary") or ""; g=shapely.from_wkb(r["geometry"])
    if re.search(r"tungareshwar|vajreshwari|chimaji|vasai fort|global city|jivdani|water ?park|parnaka|par naka|nirmal|chakreshwar|stupa|panju|golden chariot|capital mall|d.?mart|babhola|papdy|market",nm,re.I) and r["confidence"]>.8: print(nm,"|",round(g.x,4),round(g.y,4),end="; ")
