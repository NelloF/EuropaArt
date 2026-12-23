# le pareti toccano terra dove finisce il disegno: si misura la striscia trasparente sotto ogni parete e si sposta indietro l'appoggio
# (x, y+h) di tutto cio' che sta sopra quel punto. I pixel (x, y) non cambiano: a 50 gradi l'immagine e' identica, e le pareti restano verticali.
import numpy as np,cv2
def campo(F,al):   # punti di controllo (x, terra, delta, peso)
    al=cv2.resize(al,(512,900),interpolation=cv2.INTER_LINEAR)>127; C={}
    for f in F:
        if len(f)<3: continue
        for P,Q in zip(f,f[1:]+f[:1]):
            if P[2]>1.2 or Q[2]>1.2 or abs(P[0]-Q[0])<5: continue
            T=np.linspace(.03,.97,max(8,int(abs(P[0]-Q[0])))); g=[]; w=[]
            for t in T:
                X=int(np.clip((P[0]+(Q[0]-P[0])*t)*2,0,511)); y=int(np.clip((P[1]+(Q[1]-P[1])*t)*2,0,899)); d=0
                while d<50 and y-d>0 and not al[y-d,X]: d+=1
                g.append(d/2 if d<50 else np.nan); w.append(.25 if d==0 and al[min(899,y+4),X] else 1.)   # sotto c'e' altro disegno: base nascosta, conta poco
            g=np.array(g); w=np.array(w); ok=~np.isnan(g)
            if ok.sum()<5: continue
            A=np.c_[1-T[ok],T[ok]]; b=g[ok]; v=w[ok].copy(); s=np.zeros(2)
            for _ in range(25):   # retta che segue i punti piu' bassi del disegno (archi, contrafforti e gradini in mezzo non contano)
                W=v/np.maximum(.3,abs(A@s-b))*np.where(b>A@s,.3,.7); M=A.T@(A*W[:,None])+1e-3*np.eye(2); s=np.linalg.solve(M,A.T@(b*W))
            s=np.clip(s,0,18); L=abs(P[0]-Q[0])*float(w.mean())
            for p,e in((P,s[0]),(Q,s[1])): C.setdefault((round(p[0]/1.5),round((p[1]+p[2])/1.5)),[]).append((p[0],p[1]+p[2],float(e),L))
    return np.array([[*np.average(np.array(l)[:,:3],axis=0,weights=np.array(l)[:,3]),sum(q[3] for q in l)] for l in C.values()]) if C else None
def delta(C,x,g):
    d=(C[:,0]-x)**2+((C[:,1]-g)*1.3)**2; w=np.minimum(C[:,3],40)/(d+1.)**1.6; return float((w*C[:,2]).sum()/w.sum())
def appoggia_a_terra(F,Q,al):   # F = facce [(x,y,h)], Q = statue [[4 punti],[scarto]]
    F=[[tuple(p) for p in f] for f in F]
    for giro in range(2):
        C=campo(F,al)
        if C is None or C[:,2].max()<.2: break
        def m(p):
            e=delta(C,p[0],p[1]+p[2]); return (p[0],p[1]-e,0.) if p[2]<=1.2 else (p[0],p[1],max(0.,p[2]-e))
        F=[[m(p) for p in f] for f in F]
        for q in Q:
            e=delta(C,(q[0][0]+q[1][0])/2,q[0][1]+q[0][2])
            for p in q[:4]: p[2]=max(0.,p[2]-e)
    return F
