# Toglie le superfici quasi complanari che si coprono a vicenda (muro dietro a un corpo che sporge di 2-3 pixel, falde doppie...): con la prospettiva si scambierebbero di posto.
# Resta la faccia davanti; da quella dietro si ritaglia la parte coperta, tenendo un bordino sotto al contorno (piu' largo se lo stacco e' maggiore) per non aprire fessure abbassando la vista.
import numpy as np, shapely
from shapely.geometry import Polygon
from shapely.strtree import STRtree
def _parti(g): return [q for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>.4]
def _piano(P): return np.linalg.lstsq(np.c_[P[:,:2],np.ones(len(P))],P[:,2],rcond=None)[0]
def _quota(P,x,y):   # altezza sulla faccia come la disegna il gioco (ventaglio di triangoli dal primo vertice)
    best=(1e9,0.)
    for i in range(1,len(P)-1):
        A,B,C=P[0],P[i],P[i+1]; d=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1])
        if abs(d)<1e-6: continue
        u=((x-A[0])*(C[1]-A[1])-(C[0]-A[0])*(y-A[1]))/d; v=((B[0]-A[0])*(y-A[1])-(x-A[0])*(B[1]-A[1]))/d; f=max(0,-u,-v,u+v-1)
        if f<best[0]: best=(f,A[2]+u*(B[2]-A[2])+v*(C[2]-A[2]))
    return best[1]
def _banda(q,c,d):   # parte di q dove |c.(x,y,1)|<d
    if np.hypot(c[0],c[1])<1e-6: return q if abs(c[2])<d else Polygon()
    n=np.array(c[:2]); L=np.hypot(*n); u=n/L; t=np.array([-u[1],u[0]]); a=(-d-c[2])/L; b=(d-c[2])/L; p=lambda s,r:tuple(u*s+t*r); return q.intersection(Polygon([p(a,-2e3),p(b,-2e3),p(b,2e3),p(a,2e3)]))
def ritaglia(F,D=3.4,amin=30.,conta=None):
    P=[np.array(f,float).reshape(-1,3) for f in F]; G=[Polygon(p[:,:2]).buffer(0) for p in P]; C=[_piano(p) for p in P]; via=[[] for _ in P]; T=STRtree(G); dav={}
    storta=[abs(np.c_[p[:,:2],np.ones(len(p))]@c-p[:,2]).max()>4. for p,c in zip(P,C)]
    for i,g in enumerate(G):
        for j in T.query(g):
            j=int(j)
            if j<=i or storta[i] or storta[j]: continue
            q=g.intersection(G[j])
            if q.area<amin: continue
            c=C[i]-C[j]; q=_banda(q,c,D)
            for z in _parti(q):
                if z.area<amin: continue
                m=z.centroid; e=float(c@[m.x,m.y,1.]); fr,di=(i,j) if e>.05 or (abs(e)<=.05 and P[i][:,2].max()>=P[j][:,2].max()) else (j,i)
                r=z.buffer(-max(1.6,min(6.,1.+1.6*abs(e))),join_style=2)
                if r.area>amin*.6: via[di].append((fr,r))
    out=[]; n=0
    for k,f in enumerate(F):
        if not via[k]: out.append(list(map(tuple,P[k]))); continue
        n+=1; g=G[k].difference(shapely.unary_union([r for _,r in via[k]])).simplify(.35)
        for q in _parti(g):
            if not q.is_valid: q=q.buffer(0)
            for q in _parti(q):
                w=[tuple(p) for p in q.exterior.coords[:-1]]; conv=not q.interiors and q.convex_hull.area-q.area<.3
                pz=[w] if conv else [[tuple(p) for p in t.exterior.coords[:-1]] for t in shapely.constrained_delaunay_triangles(q).geoms]
                for w in pz:
                    a=sum(w[i][0]*w[(i+1)%len(w)][1]-w[(i+1)%len(w)][0]*w[i][1] for i in range(len(w)))
                    if abs(a)<.2: continue
                    s=P[k]; a0=sum(s[i][0]*s[(i+1)%len(s)][1]-s[(i+1)%len(s)][0]*s[i][1] for i in range(len(s)))
                    if (a>0)!=(a0>0): w=w[::-1]
                    out.append([(x,y,_quota(P[k],x,y)) for x,y in w])
    if conta is not None: conta.append(n)
    return out
