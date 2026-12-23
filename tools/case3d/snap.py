# aggancia gli spigoli dei blocchi ai bordi del disegno (ricerca locale di pochi pixel)
import numpy as np,cv2,copy
from PIL import Image
from geo import *
def grad(n):
    a=apri(n); a=a if a.width==512 else a.resize((512,900),Image.BICUBIC)
    A=np.array(a).astype(np.float32); al=A[...,3:]/255; rgb=A[...,:3]*al+np.array([120,140,150],np.float32)*(1-al)
    lab=cv2.cvtColor((rgb/255).astype(np.float32),cv2.COLOR_RGB2LAB); lab=np.dstack([lab,al[...,0]*40]); g=cv2.GaussianBlur(lab,(0,0),1.6)
    return cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)
def hmap(F):
    H=np.full((450,256),-1e9,np.float32)
    for f in F:
        p=np.array([[q[0],q[1],1] for q in f]); h=np.array([q[2] for q in f]); co=np.linalg.lstsq(p,h,rcond=None)[0]
        m=np.zeros(H.shape,np.uint8); cv2.fillPoly(m,[np.round(p[:,:2]*16-8).astype(np.int32)],1,cv2.LINE_8,4)
        ys,xs=np.nonzero(m); H[ys,xs]=np.maximum(H[ys,xs],co[0]*(xs+.5)+co[1]*(ys+.5)+co[2])
    return H
def score(F,G,H):
    gx,gy=G; P=[];N=[];Q=[];W=[]; seen=set()
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]):
            k=tuple(sorted(((round(a[0],1),round(a[1],1)),(round(b[0],1),round(b[1],1)))))
            if k in seen: continue
            seen.add(k); dx,dy=b[0]-a[0],b[1]-a[1]; L=(dx*dx+dy*dy)**.5
            if L<4: continue
            c=max(3,int(L/3)); t=(np.arange(c)+.5)/c
            P.append(np.stack([a[i]+(b[i]-a[i])*t for i in range(3)],1)); N.append(np.tile([-dy/L,dx/L],(c,1))); W.append(np.full(c,L/c))
    if not P: return 0
    P=np.concatenate(P);N=np.concatenate(N);W=np.concatenate(W)
    x=np.clip((P[:,0]*2).astype(int),0,511);y=np.clip((P[:,1]*2).astype(int),0,899)
    vis=H[np.clip(P[:,1].astype(int),0,449),np.clip(P[:,0].astype(int),0,255)]<P[:,2]+3
    g=np.abs(gx[y,x]*N[:,:1]+gy[y,x]*N[:,1:]).sum(1); g=np.minimum(g,60)/60
    return float((g*W*vis).sum()/max(20,(W*vis).sum()))
def faccia(c,s,m,h0,e):
    q=M(*s); q.o=m; q.block(*c[1:6],c[6:],h0,e); return q.F
def snap(n,cmds):
    if n=='mercato': return copy.deepcopy(cmds)
    op=dict(v.split('=') for v in cmds[0]); s0=float(op.get('s',.5)); s=[float(op.get('l',s0)),float(op.get('r',s0))]; o=float(op.get('o',2))
    G=grad(n); out=copy.deepcopy(cmds); idx=[i for i,c in enumerate(out) if i and c[0]=='B']
    for i in idx:
        if not isinstance(out[i][-1],dict): out[i].append({'s':list(s)})
    S0={i:list(out[i][-1]['s']) for i in idx}
    for giro in range(2):
        for i in idx:
            H=hmap(compila(n,[c for j,c in enumerate(out) if j!=i],False).F) if len(out)>2 else np.full((450,256),-1e9)
            c=out[i][:-1]; sl=out[i][-1]['s']; base=[float(v) for v in cmds[i][1:6]]+S0[i]
            nr=[j for j in range(7,len(c)) if not(c[6] in('m','mp') and j==7)]; ref=[float(cmds[i][j]) for j in nr]
            v=[float(x) for x in c[1:6]]+list(sl)+[float(c[j]) for j in nr]+list(out[i][-1].get('e',(0,0,0))); r0=base+ref+[0,0,0]; sg=[1]*5+[.05,.05]+[1]*len(nr)+[1.6,1.6,2.5]
            def val(v):
                cc=c[:]; cc[1:6]=v[:5]
                for j,x in zip(nr,v[7:]): cc[j]=x
                try: return score(faccia(cc,v[5:7],o,0.,v[-3:]),G,H)-.0035*sum(((a-b)/q)**2 for a,b,q in zip(v,r0,sg))
                except Exception: return -9
            best=val(v)
            for st in(2,1,.5,1,.5):
                for j in range(len(v)):
                    for d in(-st,st):
                        w=v[:]; w[j]+=d*sg[j]*(1 if j not in(5,6) else .8); z=val(w)
                        if z>best+1e-5: best,v=z,w
            c[1:6]=v[:5]
            for j,x in zip(nr,v[7:]): c[j]=x
            out[i]=c+[{'s':v[5:7],'e':v[-3:]}]
    return out
if __name__=='__main__':
    import sys,pickle
    from multiprocessing import Pool
    R=leggi(); f=QUI+'/snap.pkl'; S=pickle.load(open(f,'rb')) if os.path.exists(f) else {}
    todo=[n for n in R if S.get(n,(None,))[0]!=R[n]]
    with Pool() as p: rs=p.starmap(snap,[(n,R[n]) for n in todo])
    for n,r in zip(todo,rs): S[n]=(R[n],r)
    pickle.dump(S,open(f,'wb'))
    for n in todo:
        m=compila(n,S[n][1]); print(n,len(m.F),'scoperti',[c for c in m.comp if c[4]>25])
