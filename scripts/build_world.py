"""Turns the raw Overture + terrain extracts into the compact files the game loads."""
import os, json, math, heapq, re, collections as C, numpy as np, pyarrow.parquet as pq, shapely, glob, time
from shapely.geometry import Polygon, LineString, Point, box
from shapely import STRtree
from shapely.ops import unary_union
from scipy import ndimage as nd
from PIL import Image, ImageDraw
T0=time.time(); log=lambda *a: print(f"[{time.time()-T0:5.1f}s]",*a,flush=True)
LON0,LAT0=72.832,19.382; KX,KZ=105010.0,-110700.0       # metres per degree; +x east, +z south
X0,Z0,NX,NZ=-10240,-11264,18432,20480; SEC=2048; CELL=32; PX=8
def P(a): a=np.asarray(a,float)[...,:2]; return np.stack([(a[...,0]-LON0)*KX,(a[...,1]-LAT0)*KZ],-1)
proj=lambda g: shapely.transform(g,P)
world=box(X0,Z0,X0+NX,Z0+NZ)
def rows(n): return pq.read_table(f"raw/{n}.parquet").to_pylist()
name=lambda r:((r["names"] or {}).get("primary") or "")
def geo(r): return proj(shapely.from_wkb(r["geometry"]))
def polys(g):
    if g.is_empty: return []
    if g.geom_type=="Polygon": return [g]
    return [p for p in getattr(g,"geoms",[]) for p in polys(p)]
# the far (Bhayandar) bank of the creek is left as bare scenery
SOUTH=proj(Polygon([(72.7,19.2),(72.7,19.3225),(72.866,19.3225),(72.874,19.3135),(72.884,19.303),(72.93,19.303),(72.93,19.2)]))

# ---------- land cover ----------
W,H=NX//PX,NZ//PX
def raster(gs,ss=2):
    im=Image.new("L",(W*ss,H*ss));d=ImageDraw.Draw(im)
    f=lambda c:[((x-X0)/PX*ss,(z-Z0)/PX*ss) for x,z in np.asarray(c)[:,:2]]
    for g in gs:
        g=shapely.make_valid(g).intersection(world.buffer(400))
        for p in polys(g):
            d.polygon(f(p.exterior.coords),255)
            for h in p.interiors: d.polygon(f(h.coords),0)
    return np.asarray(im).reshape(H,ss,W,ss).mean((1,3))/255
def sdf(m): b=m>.5; return (nd.distance_transform_edt(b)-nd.distance_transform_edt(~b))*PX   # +inside
water,land,lu,infra=rows("water"),rows("land"),rows("land_use"),rows("infrastructure")
isl=unary_union([shapely.make_valid(geo(r)) for r in land if r["class"] in("island","islet") and "Salsette" not in name(r) and geo(r).geom_type!="Point"])
sea=[shapely.make_valid(geo(r)).difference(isl) for r in water if r["class"] in("ocean","river") and "olygon" in geo(r).geom_type]
WID={"river":18,"canal":8,"tidal_channel":10,"stream":5,"drain":4}
lines=[geo(r).buffer(WID[r["class"]]/2) for r in water if r["class"] in WID and geo(r).geom_type.endswith("LineString")]
still=[geo(r) for r in water if r["class"] in("pond","lake","water","reservoir","fishpond") and "olygon" in geo(r).geom_type]
salt=[geo(r) for r in water if r["class"]=="salt_pond"]
of=lambda R,cs:[geo(r) for r in R if r["class"] in cs and "olygon" in geo(r).geom_type]
seaM=raster(sea); seaS=sdf(seaM)
coast=np.where(seaS>-1,1,0)
log("sea",seaM.mean())
wat=np.maximum.reduce([seaM,raster(still),raster(lines)])
enc=lambda s,r=48: np.clip(128+s/r*127,0,255).astype(np.uint8)
blur=lambda m,s=1.2:(np.clip(nd.gaussian_filter(m,s),0,1)*255).astype(np.uint8)
wood=raster(of(land,("wood","forest","scrub"))+of(lu,("park","garden","orchard","nature_reserve")))
saltM=raster(salt); wet=raster(of(land,("wetland",)))*(saltM<.5)
# sandy shore: the open west-facing Arabian Sea coast only
oce=raster([shapely.make_valid(geo(r)) for r in water if r["class"]=="ocean"]); od=nd.distance_transform_edt(oce<.5)*PX
zz=(np.arange(H)*PX+Z0)[:,None]; xx=(np.arange(W)*PX+X0)[None]
sand=np.clip(1-od/75,0,1)*(xx<-1500)*(wet<.5)*(zz<5700); sand=np.maximum(sand,raster(of(land,("sand","beach"))))

# ---------- buildings (raw) ----------
bt=pq.read_table("raw/building.parquet",columns=["geometry","height","num_floors","class","subtype","names"])
bg=proj(shapely.from_wkb(np.array(bt["geometry"].to_pylist(),object)))
bh=bt["height"].to_pylist();bf=bt["num_floors"].to_pylist();bc=bt["class"].to_pylist();bs=bt["subtype"].to_pylist();bn=[(n or{}).get("primary") for n in bt["names"].to_pylist()]
cen=shapely.centroid(bg);cx,cz=shapely.get_x(cen),shapely.get_y(cen)
osm="cache/osm_buildings.json"
if os.path.exists(osm):   # real building:levels / height tags win over estimates
    el=[x for x in json.load(open(osm))["elements"] if x.get("geometry") and (x["tags"].get("building:levels") or x["tags"].get("height"))]
    if el:
        ot=STRtree(bg); hits=0
        for x in el:
            p=Point(P([np.mean([q["lon"] for q in x["geometry"]]),np.mean([q["lat"] for q in x["geometry"]])]))
            for k in ot.query(p,predicate="within"):
                num=lambda v: float(re.match(r"[\d.]+",v).group()) if v and re.match(r"[\d.]+",v) else None
                l,h_=num(x["tags"].get("building:levels")),num(x["tags"].get("height"))
                if l: bf[k]=l
                elif h_: bh[k]=h_
                hits+=1
        log("OSM level/height tags applied",hits)
keep=(cx>X0+50)&(cx<7850)&(cz>Z0+50)&(cz<Z0+NZ-50)&~shapely.contains(SOUTH,cen)&(shapely.area(bg)>9)
idx=np.flatnonzero(keep); B=[max(polys(shapely.make_valid(bg[i])),key=lambda p:p.area,default=None) for i in idx]
ok=[k for k,p in enumerate(B) if p is not None]; idx=idx[ok]; B=np.array([B[k] for k in ok],object)
log("buildings",len(B))
dens=np.zeros((H,W)); bx=((cx[idx]-X0)/PX).astype(int); bz=((cz[idx]-Z0)/PX).astype(int)
np.add.at(dens,(bz,bx),np.minimum(shapely.area(B),1500)); dens=nd.gaussian_filter(dens,14)/(PX*PX)
built=np.clip(dens*2.6,0,1)
Image.fromarray(np.dstack([enc(sdf(wat)),blur(wood),(built*255).astype(np.uint8)])).save("data/cover1.png",optimize=True)
Image.fromarray(np.dstack([blur(sand,.8),blur(saltM,.8),blur(wet)])).save("data/cover2.png",optimize=True)

# ---------- terrain ----------
Z=13; n=2**Z*256
mos=np.zeros((6*256,5*256))
for f in glob.glob("raw/elev/*.png"):
    x,y=map(int,re.findall(r"(\d+)-(\d+)",f)[0]); a=np.asarray(Image.open(f).convert("RGB")).astype(float)
    mos[(y-3643)*256:(y-3642)*256,(x-5751)*256:(x-5750)*256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
gx=np.arange(NX//CELL+1)*CELL+X0; gz=np.arange(NZ//CELL+1)*CELL+Z0
lon=gx/KX+LON0; lat=np.radians(gz/KZ+LAT0)
px=(lon+180)/360*n-5751*256; py=(1-np.arcsinh(np.tan(lat))/math.pi)/2*n-3643*256
e=nd.map_coordinates(nd.gaussian_filter(mos,2.2),np.meshgrid(py,px,indexing="ij"),order=1,mode="nearest")
big=nd.gaussian_filter(e,5)
lift=np.clip((np.maximum(big,e*.6)-13)/14,0,1); lift=lift*lift*(3-2*lift)
BASE=2.2
hgt=BASE+lift*np.maximum(e-12,0)
sg=nd.map_coordinates(seaS,np.meshgrid((gz-Z0)/PX,(gx-X0)/PX,indexing="ij"),order=1,mode="nearest")
hgt=np.where(sg>-70,np.minimum(hgt,np.clip(-sg*BASE/45,-4,BASE)),hgt)
stillM=nd.maximum_filter(raster(still),5)
for lab,sl in enumerate(nd.find_objects(nd.label(stillM>.3)[0])):     # level out hill lakes
    a=slice(sl[0].start*PX//CELL,sl[0].stop*PX//CELL+2);b=slice(sl[1].start*PX//CELL,sl[1].stop*PX//CELL+2)
    s=hgt[a,b]
    if s.size and s.max()>BASE+1: hgt[a,b]=np.percentile(s,20)
hi=np.round((hgt+10)*50).astype(int)
Image.fromarray(np.dstack([hi>>8,hi&255,hi*0]).astype(np.uint8)).save("data/height.png",optimize=True)
hgt=hi/50-10
def ground(x,z):      # exact match of the mesh triangulation used in the game
    fx=np.clip((np.asarray(x,float)-X0)/CELL,0,NX/CELL-1e-6);fz=np.clip((np.asarray(z,float)-Z0)/CELL,0,NZ/CELL-1e-6)
    i=fx.astype(int);j=fz.astype(int);u=fx-i;v=fz-j
    a,b,c,d=hgt[j,i],hgt[j,i+1],hgt[j+1,i],hgt[j+1,i+1]
    return np.where(u+v<1,a+(b-a)*u+(c-a)*v,d+(c-d)*(1-u)+(b-d)*(1-v))
log("terrain max",hgt.max())

# ---------- roads + rail ----------
RC={"motorway":0,"trunk":0,"primary":1,"secondary":2,"tertiary":3,"residential":4,"unclassified":4,"living_street":4,"unknown":5,"service":5,"track":6,"footway":7,"path":7,"pedestrian":7}
RW=[10.5,10,9,7.5,6,4.4,3.2,2]
seg=rows("segment")
def flagged(fl,t):
    o=set()
    for f in fl or []:
        b=f.get("between")
        if not b or b[0]-1e-6<=t<=b[1]+1e-6: o|=set(f["values"])
    return o
def split(r,flags):
    g=geo(r)
    if g.geom_type!="LineString" or g.length<.5: return
    cs=sorted({(round(c["at"],7),c["connector_id"]) for c in r["connectors"] or []})
    cuts=[(max(0,min(1,a)),c) for a,c in cs]
    if not cuts or cuts[0][0]>1e-4: cuts=[(0,r["id"]+"s")]+cuts
    if cuts[-1][0]<1-1e-4: cuts.append((1,r["id"]+"e"))
    for (a,na),(b,nb) in zip(cuts,cuts[1:]):
        if b-a<1e-7: continue
        s=shapely.ops.substring(g,a,b,normalized=True)
        if s.length>.3: yield na,nb,s,flagged(flags,(a+b)/2)
stree=STRtree(B)
def width(s,c):
    if c==7: return RW[c]
    k=max(2,int(s.length/12)); pts=[s.interpolate((i+.5)/k,normalized=True) for i in range(k)]
    d=stree.query_nearest(pts,return_distance=True,all_matches=False)[1]
    lim=np.percentile(d,20)*2-.4; lo=[10,8,6.6,5.4,3.8,3.2,2.8,2][c]
    return float(np.clip(lim,lo,RW[c]))
E=[];R=[]
for r in seg:
    if r["subtype"]=="road":
        c=RC.get(r["class"])
        if c is None: continue
        for a,b,s,f in split(r,r["road_flags"]):
            if "is_indoor" in f or not world.contains(s) or SOUTH.contains(s.centroid): continue
            surf=[x["value"] for x in r["road_surface"] or []]
            E.append(dict(a=a,b=b,s=s,f=f,c=c,n=name(r),w=width(s,c),dirt=c==6 or "unpaved" in surf or "dirt" in surf,
              one=any((x.get("access_type")=="denied" and (x.get("when") or{}).get("heading")=="backward") for x in r["access_restrictions"] or [])))
    elif r["subtype"]=="rail":
        for a,b,s,f in split(r,r["rail_flags"]):
            if not world.intersects(s): continue
            R.append(dict(a=a,b=b,s=s,f=f,n=name(r),w=3.4,hs="high-speed" in name(r)))
log("road edges",len(E),"rail",len(R))
rt=STRtree([r["s"] for r in R]); et=STRtree([x["s"] for x in E])
def ramps(L,grade,rail):
    adj=C.defaultdict(list)
    for i,x in enumerate(L): adj[x["a"]].append(i);adj[x["b"]].append(i)
    off=C.defaultdict(float);pq_=[]
    for i,x in enumerate(L):
        if "is_bridge" not in x["f"] and not x.get("hs"): x["o"]=0;continue
        s=x["s"]
        if rail: o=10 if x.get("hs") else (6.5 if any(E[j]["c"]<=4 and "is_bridge" not in E[j]["f"] and E[j]["s"].crosses(s) for j in et.query(s)) else 1.2)
        else:
            rr=any(R[j]["s"].crosses(s) for j in rt.query(s))
            ov=any("is_bridge" not in E[j]["f"] and E[j]["c"]<=5 and E[j]["s"].crosses(s) for j in et.query(s))
            o=7.6 if rr else 6 if ov or s.length>260 and x["c"]<=2 else .8
        x["o"]=o
    ch=True
    while ch:   # connected bridge pieces share the tallest deck
        ch=False
        for i,x in enumerate(L):
            if x["o"]:
                for nd_ in(x["a"],x["b"]):
                    for j in adj[nd_]:
                        if L[j]["o"] and L[j]["o"]<x["o"]: L[j]["o"]=x["o"];ch=True
    for x in L:
        if x["o"]:
            for q in(x["a"],x["b"]):
                if off[q]<x["o"]: off[q]=x["o"]
    pq_=[(-o,q) for q,o in list(off.items())];heapq.heapify(pq_)
    while pq_:
        o,q=heapq.heappop(pq_);o=-o
        if o<off[q]-1e-9: continue
        for j in adj[q]:
            x=L[j]; t=x["b"] if x["a"]==q else x["a"]; v=o-grade*x["s"].length
            if v>.05 and v>off[t]: off[t]=v;heapq.heappush(pq_,(-v,t))
    for x in L: x["oa"],x["ob"]=off[x["a"]],off[x["b"]]
ramps(E,.055,False); ramps(R,.02,True)
def pts3(x,rail=False):
    s=x["s"].simplify(.35); L=s.length; oa,ob=x["oa"],x["ob"]; g=.02 if rail else .055
    hilly=max(ground(*np.array(s.coords)[:,:2].T))>BASE+.3
    st=12 if hilly else 14 if oa or ob or x["o"] else 60
    s=s.segmentize(st); c=np.array(s.coords)[:,:2]; d=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    gr=np.maximum(ground(c[:,0],c[:,1]),BASE-.5 if not rail else BASE)
    if x["o"]: o=np.full(len(c),x["o"]); base=np.interp(d,[0,d[-1]],[gr[0],gr[-1]]); gr=np.maximum(gr,base) if x["o"]>2 else base
    else: o=np.maximum(np.maximum(oa-g*d,ob-g*(d[-1]-d)),0); 
    if x["o"]==0 and d[-1]>0:  # meet both ends exactly
        o=np.maximum(o,0); o[0]=oa;o[-1]=ob
    return c,gr+o,o
# buildings give way to roads and rails
bufs=[x["s"].buffer(x["w"]/2+.35,cap_style="flat") for x in E if x["c"]<7]+[x["s"].buffer(2.6) for x in R if not x.get("hs")]
qi=stree.query(bufs,predicate="intersects"); hit=C.defaultdict(list)
for a,b in qi.T: hit[b].append(bufs[a])
drop=set();cut=0
for b,l in hit.items():
    q=B[b].difference(unary_union(l)); q=max(polys(q),key=lambda p:p.area,default=None)
    if q is None or q.area<max(12,B[b].area*.35): drop.add(b)
    else: B[b]=q;cut+=1
log("buildings trimmed",cut,"dropped",len(drop))

rl=[]
for x in R:
    c,y,o=pts3(x,True); rl.append([(1 if x["o"] else 0)|(2 if x.get("hs") else 0)]+[int(round(k)) for (X,Zz),yy in zip(c,y) for k in(X*10,Zz*10,yy*100)])
dump=lambda o:json.dumps(o,separators=(",",":"),ensure_ascii=False)
wr=lambda f,L:open(f"data/{f}.json","w").write("[\n"+",\n".join(map(dump,L))+"\n]")
wr("rails",rl)

# local-train running lines: two routes along the Western Railway main line
adj=C.defaultdict(list); xy={}
for i,x in enumerate(R):
    if x.get("hs"): continue
    adj[x["a"]].append((x["b"],i));adj[x["b"]].append((x["a"],i)); k=x["s"].coords; xy[x["a"]]=k[0];xy[x["b"]]=k[-1]
tgt=lambda lo,la:P([lo,la]); near=lambda p,F=lambda q:True:min((q for q in xy if F(q)),key=lambda q:math.dist(xy[q],p))
def ends(i,q):   # unit direction leaving node q along edge i
    c=np.array(R[i]["s"].coords)[:,:2]; 
    if R[i]["a"]!=q: c=c[::-1]
    d=np.hypot(*(c-c[0]).T); k=min(len(c)-1,int(np.searchsorted(d,8))); v=c[k]-c[0]; return v/(np.hypot(*v)+1e-9)
def route(s,t,pen):     # shortest path that never turns sharper than a train can
    D={(s,-1):0};pr={};h=[(0,0,(s,-1))];n=0;goal=None
    while h:
        d,_,S=heapq.heappop(h); q,ei=S
        if q==t: goal=S;break
        if d>D[S]: continue
        for u,i in adj[q]:
            if i==ei or ei>=0 and float(np.dot(-ends(ei,q),ends(i,q)))<.85: continue
            w=d+R[i]["s"].length*(1+40*(i in pen)); U=(u,i)
            if w<D.get(U,1e18): D[U]=w;pr[U]=S;n+=1;heapq.heappush(h,(w,n,U))
    if isinstance(t,tuple) : goal=min(D,key=lambda S:math.dist(xy[S[0]],t)+.0005*D[S])   # as close to a point as the track allows
    if goal is None: raise KeyError("no route")
    o=[];S=goal
    while S in pr: o.append((S[1],pr[S][0]));S=pr[S]
    return o[::-1]
st=[(name(r),geo(r)) for r in infra if r["class"]=="railway_station"]; log("stations",[(n,round(p.x),round(p.y)) for n,p in st if p.geom_type=="Point"])
tr=[];pen=set();RL=[]
def path(s,t,pen):
    ro=route(s,t,pen); L=[]
    for i,p in ro:
        c,y,o=pts3(R[i],True)
        if math.dist(R[i]["s"].coords[0],xy[p])>.5: c,y=c[::-1],y[::-1]
        L+=[[round(a,1),round(b,1),round(float(h),2)] for (a,b),h in zip(c,y)][(1 if L else 0):]
    pen|={i for i,_ in ro}; tr.append([v for q in L for v in q]); RL.append(LineString([q[:2] for q in L])); log("train route",len(L),"pts",round(RL[-1].length),"m")
s,t=near(tgt(72.8535,19.304)),near(tgt(72.8165,19.478)); path(s,t,pen)
used={q for i in pen for q in(R[i]["a"],R[i]["b"])}; best=None        # the neighbouring track, never sharing rails with the first
for q in sorted((q for q in xy if q not in used),key=lambda q:math.dist(xy[q],xy[s]))[:14]:
    ro=route(q,xy[t],set()); 
    if any(i in pen for i,_ in ro) or not ro: continue
    e_=R[ro[-1][0]]; q2=e_["b"] if ro[-1][1]==e_["a"] else e_["a"]; g=math.dist(xy[q2],xy[t])+math.dist(xy[q],xy[s])
    if best is None or g<best[0]: best=(g,q,q2)
log("second track gap",best); path(best[1],xy[best[2]],set())
path(near((7900,4330)),(-60,-215),set())          # Diva branch, ending at Vasai Road
tr[2]=[v for i in range(len(tr[2])-3,-1,-3) for v in tr[2][i:i+3]]; RL[2]=RL[2].reverse(); log("shuttle",RL[2].coords[0],RL[2].coords[-1])
wr("trains",tr)
STN=[(n,p) for n,p in st if p.geom_type=="Point" and world.contains(p) and p.x<7000]
plat=[]
allp=[q for r in infra if r["class"]=="platform" and "olygon" in geo(r).geom_type and world.contains(geo(r)) for q in polys(geo(r).simplify(.6))]
clear=unary_union([l.buffer(1.95) for l in RL]+[x["s"].buffer(1.8) for x in R if not x.get("hs") and "is_bridge" not in x["f"]])
for q in allp:
    if q.distance(RL[0])>400 and q.distance(RL[2])>400: continue
    q=max(polys(q.difference(clear)),key=lambda p:p.area,default=None)
    if q is not None and q.area>300: plat.append(q)
stops=[]
for k,l in enumerate(RL):
    for n,p in STN:
        if l.distance(p)>160: continue
        c=[q for q in plat if q.distance(l)<2.6 and q.centroid.distance(p)<320]
        if not c:      # no mapped platform beside this track: add one
            s0=l.project(p); best=None
            for ds in range(-240,241,40):
              for sd in(-1,1):
                a0=max(0,s0+ds-128); seg_=shapely.ops.substring(l,a0,min(l.length,a0+256)); q=seg_.buffer(sd*8.5,single_sided=True,cap_style="flat").difference(clear); q=max(polys(q),key=lambda p:p.area,default=None)
                if q is None: continue
                q=q.difference(unary_union(plat).buffer(.1)) if plat else q; q=max(polys(q),key=lambda p:p.area,default=None)
                if q is not None and (best is None or q.area-abs(ds)>best[0]): best=(q.area-abs(ds),q)
            q=best[1].simplify(.5); plat.append(q); c=[q]; log("added platform",n,"route",k,round(q.area))
        q=max(c,key=lambda q:q.intersection(l.buffer(3)).area); m=l.project(q.centroid); f=l.interpolate(m); g=l.interpolate(m+1); side=(g.x-f.x)*(q.centroid.y-f.y)-(g.y-f.y)*(q.centroid.x-f.x)
        stops.append([k,n,round(m,1),1 if side>0 else -1]); 
log("stops",stops)
pu=unary_union(plat); n0=len(E)
gone=[x for x in E if not(x["o"]>2) and max(x["oa"],x["ob"])<3 and x["s"].intersection(pu).length>.5]; log("roads through platforms removed",len(gone),{x["n"] for x in gone},{x["c"] for x in gone})
E=[x for x in E if x not in gone]
nid={};names=[""];ni={"":0}
def N(q): return nid.setdefault(q,len(nid))
def NM(s): 
    if s not in ni: ni[s]=len(names);names.append(s)
    return ni[s]
out=[]
for x in E:
    c,y,o=pts3(x); fl=(1 if x["o"] else 0)|(2 if x["dirt"] else 0)|(4 if x["one"] else 0)
    v=[]; p=(0,0,0)
    for (X,Zz),yy in zip(c,y):
        q=(round(X*10),round(Zz*10),round(yy*100)); v+=[q[0]-p[0],q[1]-p[1],q[2]-p[2]]; p=q
    out.append([x["c"],NM(x["n"]),fl,round(x["w"]*10),N(x["a"]),N(x["b"]),*v])
wr("roads",out);wr("roadnames",names)

# ---------- places, signs, tags ----------
pl=rows("place"); live=np.array([i not in drop for i in range(len(B))]); LI=np.flatnonzero(live); bt2=STRtree(B[LI])
tag={}
for k,i in enumerate(idx):
    c=bc[i] or "";s=bs[i] or ""
    if c in("church","chapel","cathedral"): tag[k]=1
    elif c in("temple",): tag[k]=2
    elif c=="mosque": tag[k]=3
    elif s=="industrial" or c in("industrial","warehouse","factory"): tag[k]=4
    elif c in("ruins",) : tag[k]=5
for r in pl:
    c=r["basic_category"] or "";t={"christian_place_of_worship":1,"hindu_place_of_worship":2,"muslim_place_of_worship":3}.get(c)
    if not t or (r["confidence"] or 0)<.7: continue
    p=geo(r); j=bt2.query_nearest(p,max_distance=30,all_matches=False)
    if len(j):
        b=LI[j[0]]; 
        if b not in tag and (60 if t>1 else 150)<B[b].area<(700 if t>1 else 2500): tag[b]=t
log("tags",C.Counter(tag.values()))
BAD=re.compile(r"railway station|residence|pvt|private limited|near |station offsite|^\W*$",re.I)
SKIP={"train_station","historic_site","christian_place_of_worship","hindu_place_of_worship","muslim_place_of_worship","park","real_estate_service","home_service",None,"manufacturer","b2b_service","corporate_or_business_office","media_service","design_service","religious_organization"}
road_big=[x for x in E if x["c"]<=5]; rt2=STRtree([x["s"] for x in road_big]); slots=C.Counter(); sg_=[]
for r in sorted(pl,key=lambda r:-(r["confidence"] or 0)):
    nme=name(r).split("|")[0].split(" - ")[0].strip()
    if (r["confidence"] or 0)<.6 or r["basic_category"] in SKIP or BAD.search(nme) or not 3<=len(nme)<=34: continue
    p=geo(r); j=bt2.query_nearest(p,max_distance=30,all_matches=False)
    if not len(j) or not world.contains(p): continue
    b=LI[j[0]]
    if tag.get(b,0) in(1,2,3): continue
    ex=shapely.geometry.polygon.orient(B[b].simplify(.3),1).exterior.coords; best=None
    for q,(u,v) in enumerate(zip(ex,ex[1:])):
        L=math.dist(u,v)
        if L<3.2: continue
        m=((u[0]+v[0])/2,(u[1]+v[1])/2); nx_,nz_=(v[1]-u[1])/L,-(v[0]-u[0])/L
        mp=Point(m[0]+nx_*.3,m[1]+nz_*.3); k=rt2.query_nearest(mp,all_matches=False)[0]; near_=road_big[k]["s"].interpolate(road_big[k]["s"].project(mp))
        d=math.hypot(near_.x-m[0],near_.y-m[1])
        if ((near_.x-m[0])*nx_+(near_.y-m[1])*nz_)<.35*d: continue
        if best is None or d<best[0]: best=(d,q,u,v,L,nx_,nz_)
    if not best or best[0]>32: continue
    d,q,u,v,L,nx_,nz_=best; cap=int(L/3.3); s_=slots[b,q]
    if s_>=cap*2: continue
    slots[b,q]+=1; w=min(3.1,L/cap-.2) if cap else 3; t=((s_%cap)+.5)/cap; row=s_//cap
    sg_.append([round((u[0]+(v[0]-u[0])*t+nx_*.12)*10),round((u[1]+(v[1]-u[1])*t+nz_*.12)*10),round(math.atan2(nx_,nz_)*1000),round(w*10),row,nme])
log("signs",len(sg_)); wr("signs",sg_)

# ---------- building records ----------
stn=P([[72.8325,19.3825],[72.8189,19.4185],[72.812,19.4548],[72.8463,19.3512],[72.850,19.392],[72.797,19.4585],[72.868,19.425]]); rad=np.array([2100,2000,1900,900,1500,1300,1500])
ind=of(lu,("industrial","works")); it=STRtree(ind) if ind else None
tiles=C.defaultdict(list); kinds=C.Counter(); rng=np.random.default_rng(7)
veg=lambda x,z: built[min(H-1,max(0,int((z-Z0)/PX))),min(W-1,max(0,int((x-X0)/PX)))]
fortP=P([72.8156,19.3306])
for k in LI:
    g=B[k].simplify(.35); g=max(polys(g),key=lambda p:p.area,default=None)
    if g is None or g.area<9: continue
    if len(g.exterior.coords)>34: g=max(polys(g.simplify(1.2)),key=lambda p:p.area,default=g)
    g=shapely.geometry.polygon.orient(g,1); a=g.area; i=idx[k]; c=g.centroid; t=tag.get(k,0)
    urb=float(np.max(np.clip(1.35-np.hypot(stn[:,0]-c.x,stn[:,1]-c.y)/rad,0,1))); r=rng.random(); dn=veg(c.x,c.y)
    comp=a/ (g.minimum_rotated_rectangle.area+1e-6)
    isind=t==4 or (it is not None and len(it.query(c,predicate="within"))>0)
    kh,fl=bh[i],bf[i]
    # kind: 0 house/tiled 1 house/flat 2 apartments 3 shed 4 church 5 temple 6 mosque 7 ruin 8 commercial
    if t in(1,2,3): kind=t+3; n_=2
    elif t==5 or math.hypot(c.x-fortP[0],c.y-fortP[1])<330: kind=7;n_=1
    elif isind and a>140 or a>1500 and urb<.55 and (c.x>400 or dn<.3) and comp>.7: kind=3;n_=2 if a<900 else 3
    elif a<75: kind=0 if r<(.75 if urb<.35 else .35) else 1; n_=1 if r<.75 or urb<.3 else 2
    elif a<150: kind=0 if r<.55-urb*.55 else 1; n_=1+(rng.random()<.35+urb*.5)+(urb>.6 and rng.random()<.4)
    elif urb>.22 or dn>.75 or a>600: kind=2; n_=int(np.clip(round(3.4+urb*1.8+rng.normal(0,1)+(a>380)*.8),2,8))
    else: kind=0 if r<.35 else 1; n_=2+(rng.random()<.25)
    if kind==2 and a>260 and urb>.3 and a<1400:
        gc=math.hypot(c.x-stn[5][0],c.y-stn[5][1])<1300
        if rng.random()<(.4 if gc else .035): n_=int(rng.integers(11,20))
    if fl: n_=int(min(fl,40)); kind=2 if n_>3 and kind in(0,1) else kind
    elif kh and kh>7.5 and kind in(0,1,2): n_=int(np.clip(round(kh/3.05),2,40)); kind=2 if n_>2 else kind
    kinds[kind]+=1
    v=[];p0=(0,0)
    for X,Zz in list(g.exterior.coords)[:-1]: q=(round(X*10),round(Zz*10)); v+=[q[0]-p0[0],q[1]-p0[1]];p0=q
    y=float(np.min(ground(*np.array(g.exterior.coords)[:,:2].T)))
    tiles[int((c.x-X0)//SEC),int((c.y-Z0)//SEC)].append([kind,n_,round(max(y,BASE-.6)*10),*v])
for (i,j),L in tiles.items(): wr(f"b_{i}_{j}",L)
log("kinds",kinds,"files",len(tiles))

# ---------- everything else ----------
FORT=[[[round(v,1) for v in p] for p in np.asarray((g.exterior if g.geom_type=="Polygon" else g).coords)[:,:2]] for g in (geo(r) for r in infra if r["class"]=="city_wall")]
LOC=[]   # neighbourhoods, placed at the middle of the businesses that carry their name in the address
def adr(r): return " ".join([name(r)]+[(a.get("freeform") or "") for a in r["addresses"] or []]).lower()
AD=[(adr(r),geo(r)) for r in pl if (r["confidence"] or 0)>.5]
for nm,pat in {"Papdy":"papdy|papdi","Sandor":"sandor","Manickpur":"manickpur|manikpur","Evershine City":"evershine city|evershine nagar","Gokhivare":"gokhivare|gokhiware","Sativali":"sativali|satiwali","Waliv":"waliv","Achole":"achole","Bhabola":"bhabola|babhola","Ambadi Road":"ambadi road|ambadi rd","100 Feet Road":"100 feet|100 ft","Giriz":"giriz","Gass":"gass |gaas","Nirmal":"nirmal","Sai Nagar":"sai nagar","Sun City":"suncity|sun city","Navghar":"navghar","Chinchoti":"chinchoti","Vasai Gaon":"vasai gaon|parnaka|par naka","Tulinj":"tulinj","Umele":"umela|umele","Kaman":"kaman","Bhuigaon":"bhuigaon","Stella":"stella"}.items():
    v=np.array([[p.x,p.y] for a,p in AD if re.search(pat,a)])
    if len(v)<3: continue
    m=np.median(v,0)
    if np.median(np.hypot(*(v-m).T))>1000 or m[1]>6500: continue
    LOC.append([nm,round(m[0]),round(m[1])]); log("locality",nm,len(v),m.round(),"spread",np.median(np.hypot(*(v-m).T)).round())
Q=lambda p:[round(p.x),round(p.y)]
extra=dict(
 areas=[[name(r),*Q(geo(r)),{"village":2,"town":3,"city":9}.get(r["class"],1)] for r in rows("division") if name(r) and world.contains(geo(r)) and not SOUTH.contains(geo(r))],
 btiles=[f"{i}_{j}" for i,j in tiles],
 towers=[Q(geo(r)) for r in infra if r["class"]=="power_tower" and world.contains(geo(r))],
 tanks=[Q(geo(r).centroid) for r in infra if r["class"]=="water_tower" and world.contains(geo(r)) and not SOUTH.contains(geo(r))],
 signals=[Q(geo(r)) for r in infra if r["class"]=="traffic_signals" and world.contains(geo(r)) and not SOUTH.contains(geo(r))],
 stops=[[*Q(geo(r)),name(r)] for r in infra if r["class"]=="bus_stop" and world.contains(geo(r)) and not SOUTH.contains(geo(r))],
 platforms=[[round(v,1) for p in np.array(q.simplify(.3).exterior.coords)[:-1,:2] for v in p] for q in plat],
 stops_rail=stops,
 localities=LOC,
 fort=FORT,
 stations=[[n,*Q(p)] for n,p in STN],
 walls=[] and [[round(v,1) for p in np.array(geo(r).simplify(.4).coords)[:,:2] for v in p] for r in infra if r["class"]=="wall" and geo(r).geom_type=="LineString" and world.contains(geo(r)) and geo(r).distance(Point(fortP))<900],
)
json.dump(extra,open("data/extra.json","w"),separators=(",",":"),ensure_ascii=False)
log({k:len(v) for k,v in extra.items()}); print(extra["areas"]); print(extra["stations"])
