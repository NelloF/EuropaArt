# salda i bordi: due facce che nel disegno si toccano ma hanno altezze un po' diverse (muro e frontone, falda e falda) lasciano una fessura quando la vista si abbassa.
# I vertici vicini prendono la stessa altezza; quelli a meta' di un bordo piu' lungo prendono l'altezza di quel bordo. x e y non cambiano: a 50 gradi il disegno resta identico.
import numpy as np
DV=.9; DH=4.6; DT=3.
def salda(F):
    F=[[list(map(float,p)) for p in f] for f in F]; V=[p for f in F for p in f]; own=[i for i,f in enumerate(F) for _ in f]
    if not V: return F
    def gruppi():
        A=np.array(V); par=list(range(len(V))); o=np.argsort(A[:,2])
        def r(i):
            while par[i]!=i: i=par[i]
            return i
        C={}
        for i in o:   # dal basso in alto: un gruppo non supera mai DH in tutto
            if A[i,2]<1: continue
            kx,ky=int(A[i,0]//1),int(A[i,1]//1); b=None
            for dx in(-1,0,1):
                for dy in(-1,0,1):
                    for g in C.get((kx+dx,ky+dy),[]):
                        if np.hypot(g['x']-A[i,0],g['y']-A[i,1])<=DV and A[i,2]-g['lo']<=DH and (b is None or A[i,2]-g['lo']<A[i,2]-b['lo']): b=g
            if b is None: b={'x':A[i,0],'y':A[i,1],'lo':A[i,2],'m':[]}; C.setdefault((kx,ky),[]).append(b)
            b['m'].append(i)
        for L in C.values():
            for g in L:
                if len(g['m'])>1:
                    h=float(A[g['m'],2].mean())
                    for i in g['m']: V[i][2]=h
    gruppi()
    for giro in range(2):
        E=[(p,q,i) for i,f in enumerate(F) for p,q in zip(f,f[1:]+f[:1]) if np.hypot(q[0]-p[0],q[1]-p[1])>6]
        P0=np.array([e[0] for e in E]); D=np.array([e[1] for e in E])-P0; own_e=np.array([e[2] for e in E]); LL=(D[:,:2]**2).sum(1); L=np.sqrt(LL); new=[]
        for k,p in enumerate(V):
            if p[2]<1: continue
            w=np.array(p)-P0; t=(w[:,:2]*D[:,:2]).sum(1)/LL; off=np.abs(w[:,0]*D[:,1]-w[:,1]*D[:,0])/L; h=P0[:,2]+t*D[:,2]; dh=np.abs(h-p[2])
            ok=(own_e!=own[k])&(t*L>DV)&((1-t)*L>DV)&(off<1.3)&(dh<DT)&(dh>.05)
            if ok.any(): j=np.nonzero(ok)[0]; j=j[np.argmax(L[j])]; new.append((k,float(h[j])))
        for k,h in new:   # si spostano anche i vertici gia' saldati a questo
            p=V[k]; 
            for q in V:
                if q is not p and abs(q[0]-p[0])<=DV and abs(q[1]-p[1])<=DV and abs(q[2]-p[2])<.02: q[2]=h
            p[2]=h
    return [[tuple(p) for p in f] for f in F]
