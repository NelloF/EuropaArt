# pezzi del disegno rimasti senza volume (gradini, zoccoli dei contrafforti, neve ai piedi, bordi di tetti e camini): 
#  - ai piedi dell'edificio: gradino basso (alzata verticale + piano) fino alla base del muro
#  - in alto: prolungamento della faccia vicina, sullo stesso piano
import numpy as np,cv2
MIN=26; ALT=4      # pixel di area e spessore minimo: sotto e' un bordino, non si fanno strisce
def _mappa(F):
    ID=np.full((450,256),-1,int); H=np.zeros((450,256)); P=[]
    for k,f in enumerate(F):
        p=np.array(f,float); m=np.zeros((450,256),np.uint8); cv2.fillPoly(m,[np.round(p[:,:2]*16-8).astype(np.int32)],1,cv2.LINE_8,4)
        co,res,rk,_=np.linalg.lstsq(np.c_[p[:,:2],np.ones(len(p))],p[:,2],rcond=None); P.append(co if rk==3 else None)
        if rk<3: continue
        ys,xs=np.nonzero(m); h=np.clip(co[0]*xs+co[1]*ys+co[2],p[:,2].min(),p[:,2].max()); v=(ID[ys,xs]<0)|(h+ys*1. > H[ys,xs]+ys); ID[ys[v],xs[v]]=k; H[ys[v],xs[v]]=h[v]
    return ID,H,P
def rattoppa(F,al):
    ID,H,P=_mappa(F); u=((al>127)&(ID<0)).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(u,connectivity=4); O=[]; mass=np.nonzero(al>127)[0]; 
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<MIN or min(w,h)<3: continue
        c=(l==i); xs=np.nonzero(c.any(0))[0]; yt=np.array([np.nonzero(c[:,q])[0][0] for q in xs]); yb=np.array([np.nonzero(c[:,q])[0][-1]+1 for q in xs])
        giu=np.mean([yb[j]>=450 or not (al[yb[j]:min(450,yb[j]+3),q]>127).any() and not (ID[yb[j]:,q]>=0).any() for j,q in enumerate(xs)])   # sotto non c'e' piu' niente
        bordo=cv2.dilate(c.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)&~c&(ID>=0); hb=H[bordo]
        if giu>.8 and len(hb) and np.percentile(hb,30)<9:
            sp=yb-yt
            if sp.max()<ALT: continue
            ns=2 if w<9 else 3 if w<26 else 4; js=np.unique(np.round(np.linspace(0,len(xs)-1,ns)).astype(int)); fy=lambda v:v
            # catene semplificate: punti piu' lontani dalla corda
            pts=set(js.tolist())
            for ch in(yt,yb):
                e=sorted(pts); d=np.abs(ch-np.interp(xs,xs[e],ch[e])); j=int(d.argmax())
                if d[j]>1.6: pts.add(j)
            js=sorted(pts); js=[j for q,j in enumerate(js) if q==0 or q==len(js)-1 or(xs[j]-xs[js[q-1]]>=3 and xs[js[-1]]-xs[j]>=3)]
            X=[float(xs[j]) for j in js]; X[-1]+=1; T=[float(yt[j])-.6 for j in js]; B=[float(yb[j]) for j in js]; K=[max(.0,min(.5*np.median(sp),.6*(b-t))) for t,b in zip(T,B)]
            for q in range(len(js)-1):
                r=[(X[q],B[q],0.),(X[q+1],B[q+1],0.),(X[q+1],B[q+1]-K[q+1],K[q+1]),(X[q],B[q]-K[q],K[q])]; s=[(X[q],B[q]-K[q],K[q]),(X[q+1],B[q+1]-K[q+1],K[q+1]),(X[q+1],T[q+1],K[q+1]),(X[q],T[q],K[q])]; O+=[r,s]
            continue
        # in alto: piano della faccia col contatto piu' lungo che resta plausibile
        v,k=np.unique(ID[bordo],return_counts=True); best=None
        for j in v[np.argsort(-k)][:3]:
            co=P[j]
            if co is None: continue
            f=np.array(F[j]); ys,xq=np.nonzero(c); z=co[0]*xq+co[1]*ys+co[2]
            if z.min()<-1 or z.min()<f[:,2].min()-22 or z.max()>f[:,2].max()+22 or abs(co[0])>4 or abs(co[1])>4: continue
            best=co; break
        if best is None: continue
        ct,_=cv2.findContours(cv2.resize(c.astype(np.uint8),None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); ct=max(ct,key=cv2.contourArea); hu=cv2.convexHull(ct)
        if cv2.contourArea(ct)<.55*cv2.contourArea(hu): continue   # forma concava: il contorno convesso uscirebbe troppo
        e=2.
        while True:
            q=cv2.approxPolyDP(hu,e,True)
            if len(q)<=6: break
            e+=1
        if len(q)<3: continue
        O.append([(float(p[0][0])/4,float(p[0][1])/4,max(0.,float(best[0]*p[0][0]/4+best[1]*p[0][1]/4+best[2]))) for p in q])
    return O
