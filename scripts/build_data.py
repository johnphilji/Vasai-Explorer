"""Turns Overture / OpenStreetMap extracts in raw/ into data/campus.json. Metres, origin at the campus, +x east, +z south."""
import pyarrow.parquet as pq, shapely.wkb as W, shapely, numpy as np, json, math, os
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union, substring
P=(72.8205,19.0443)
m=lambda g: shapely.transform(g,lambda a:np.c_[(a[:,0]-P[0])*105300,(P[1]-a[:,1])*110700])
T=lambda n:[(r,m(W.loads(r['geometry']))) for r in pq.read_table(f'raw/{n}.parquet').to_pylist()]
nm=lambda r:(r.get('names') or {}).get('primary')
polys=lambda g:[g] if g.geom_type=='Polygon' else [p for q in getattr(g,'geoms',[]) for p in polys(q)]
ring=lambda c:[round(v,1) for x,z,*_ in list(c)[:-1] for v in (x,z)]
line=lambda c:[round(v,1) for x,z,*_ in c for v in (x,z)]
V=box(-620,-760,760,560); O={}
use=T('land_use'); campus=next(g for r,g in use if 'Rodrigues' in (nm(r) or '')); O['campus']=ring(campus.exterior.coords)
O['pitch']=ring(next(g for r,g in use if r['class']=='pitch' and g.centroid.distance(Point(102,-20))<30).exterior.coords)
B=[]; plots={}
for r,g in T('building'):
    n=nm(r) or ''
    if n in('Taj Lands End','Taj Bandstand'): plots[n]=ring(g.exterior.coords); continue
    if n=='Bandra Fort': O['fort']=ring(polys(g)[0].exterior.coords); continue
    if r['class']=='college' and g.centroid.distance(Point(50,0))<20: O['school']=ring(g.exterior.coords); continue   # Fr. Agnel Technical School, next to the main building
    if r['class']=='college' or 'Agnel Ashram' in n: O['main' if g.centroid.distance(Point(-2,-19))<8 else 'tech' if r['class']=='college' else 'ashram']=ring(g.exterior.coords); continue
    if not V.contains(g.centroid) or r['class'] in('roof',) : continue
    for p in polys(g):
        p=p.simplify(.3)
        if p.area<14: continue
        a=p.area; f=r['num_floors']; k=(math.sin(p.centroid.x*12.99+p.centroid.y*78.2)*43758.5)%1
        if not f: f=1 if a<60 else 2+int(k*2) if a<150 else 3+int(k*4) if a<330 else 5+int(k*6)
        if g.centroid.y>150 or (g.centroid.x>150 and a<200): f=min(f,2)
        B.append([int(f),n if n and a>60 else '',ring(p.exterior.coords),round(k,3)])
O['b']=B; O['plots']=plots
RW={'tertiary':11,'secondary':12,'residential':7,'living_street':5.5,'service':5,'unclassified':5.5,'unknown':5,'footway':2.6,'path':2,'steps':2.6,'cycleway':3}
nodes={}; E=[]
def node(p):
    k=(round(p[0],1),round(p[1],1)); return nodes.setdefault(k,len(nodes))
main=Polygon(np.array(O['main']).reshape(-1,2)); tech=Polygon(np.array(O['tech']).reshape(-1,2)); solid=unary_union([main,tech]).buffer(1)
for r,g in T('segment'):
    c=r['class']
    if r['subtype']!='road' or c not in RW or g.geom_type!='LineString' or not g.intersects(V) or g.length<3: continue
    if solid.intersects(g) and g.length and g.intersection(solid).length>6: continue   # mapped links that run through buildings
    ats=sorted({round(q['at'],6) for q in r['connectors']}|{0,1})
    for a,b in zip(ats,ats[1:]):
        s=substring(g,a,b,normalized=True)
        if s.geom_type!='LineString' or s.length<1: continue
        s=s.simplify(.2); q=list(s.coords); E.append([node(q[0]),node(q[-1]),RW[c],1 if c in('footway','path','steps','cycleway') else 0,nm(r) or '',line(q)])
O['roads']=E
O['link']=[line(g.intersection(box(-1200,-700,1900,3400)).simplify(1).coords) for r,g in T('link') if nm(r)=='Rajiv Gandhi Sea Link' and g.length>300 and g.intersection(box(-1200,-700,1900,3400)).geom_type=='LineString']
land=unary_union([g.buffer(0).intersection(box(-3500,-3500,4500,5000)) for r,g in T('land') if r['class'] in('land','island')]).buffer(0)
O['land']=[ring(p.simplify(1.2).exterior.coords) for p in polys(land) if p.area>400]
O['green']=[ring(p.simplify(.4).exterior.coords) for r,g in use for p in polys(g) if r['class'] in('grass','park','garden','cemetery') and V.intersects(p)]
O['pool']=[ring(p.exterior.coords) for r,g in T('water') if r['class']=='swimming_pool' for p in polys(g) if V.contains(p)]
json.dump(O,open('data/campus.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(B),'buildings',len(E),'roads',len(O['link']),'link',[len(l)//2 for l in O['land']],len(O['green']),os.path.getsize('data/campus.json')//1024,'KB')
