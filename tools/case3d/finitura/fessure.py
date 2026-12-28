import sys,glob,math,ctypes,numpy as np
from multiprocessing import Pool
L=ctypes.CDLL('/tmp/h3/lib.so'); S5=math.sin(math.radians(50)); C5=math.cos(math.radians(50)); K=2; ELS=(42,36,30,24,18,12)
fp=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def tri(F): 
    T=[P[[0,i,i+1]] for d,P in F if d==(0,0) for i in range(1,len(P)-1)]; return np.array(T,np.float32).reshape(-1,3,3)
def vuoti(T):
    R=[]
    for e in ELS:
        r=math.radians(e); a,b=math.sin(r)/S5,math.cos(r)/C5; Y=(T[...,1]+T[...,2])*a-T[...,2]*b; y0=float(Y.min()-4); W,H=262*K,int((Y.max()-y0+4)*K); M=np.zeros((H,W),np.uint8)
        c=L.copri(len(T),fp(T),ctypes.c_float(K),ctypes.c_double(e),W,H,ctypes.c_float(y0),fp(M)); R.append((c,M,a,b,y0))
    return R
def cuci(F,passi=3,dmax=34):
    n0=len(F); F=list(F); prima=sum(v[0] for v in vuoti(tri(F)))
    for p in range(passi):
        T=tri(F); V=vuoti(T)
        if sum(v[0] for v in V)==0: break
        KM=4; Z=np.zeros((450*KM,256*KM),np.float32); ID=np.zeros(Z.shape,np.int32); L.mappa(len(T),fp(T),ctypes.c_float(KM),Z.shape[1],Z.shape[0],fp(Z),fp(ID)); N=[]
        for d,P in F[:n0]:
            if d!=(0,0): continue
            c=P[:,:2].mean(0)
            for i in range(len(P)):
                A,B=P[i],P[(i+1)%len(P)]; t=B[:2]-A[:2]; l=np.hypot(*t)
                if l<.3: continue
                nn=np.array([t[1],-t[0]])/l
                if nn@(c-A[:2])>0: nn=-nn
                if nn[1]<.02: continue      # solo i lati in basso della faccia
                m=max(3,int(l*2)); u=(np.arange(m)+.5)/m; Q=A+(B-A)*u[:,None]; pr=[]
                for k in range(m):
                    h2=-1e9
                    for s in(.35,.8,1.4):   # che cosa c'e' subito sotto il lato
                        x,y=int((Q[k,0]+nn[0]*s)*KM),int((Q[k,1]+nn[1]*s)*KM)
                        if 0<=x<Z.shape[1] and 0<=y<Z.shape[0] and Z[y,x]>-1e8: h2=float(Z[y,x]); break
                    pr.append(Q[k,2]-h2 if h2>-1e8 else 0.)
                pr=np.array(pr); g=(pr>.25)&(pr<38)
                if not g.any(): continue
                # il lato proiettato con la sua striscia tocca un vuoto?
                tocca=np.zeros(m,bool)
                for cnt,M,a,b,y0 in V:
                    if not cnt: continue
                    for k in np.nonzero(g)[0]:
                        ya=(Q[k,1]+Q[k,2])*a-Q[k,2]*b; h=Q[k,2]-min(pr[k],dmax); yb=(Q[k,1]+h)*a-h*b; x=int((Q[k,0]+3)*K); r=M[max(0,int((ya-y0)*K)-1):int((yb-y0)*K)+2,min(max(x,0),M.shape[1]-1)]
                        if (r==3).any(): tocca[k]=True
                if not tocca.any(): continue
                a0,b0=np.nonzero(tocca)[0][[0,-1]]; ua,ub=a0/m,(b0+1)/m; ua=0 if ua<.12 else ua; ub=1 if ub>.88 else ub; P0,P1=A+(B-A)*ua,A+(B-A)*ub; q=min(dmax,float(pr[tocca].max())+.6)
                N.append(((0,0),np.array([P0,P1,P1-[0,0,min(q,P1[2])],P0-[0,0,min(q,P0[2])]])))
        if not N: break
        F+=N
    V=vuoti(tri(F)); return F,prima,sum(v[0] for v in V),len(F)-n0
def lavora(a):
    n,F=a; G,p,d,k=cuci(F); return n,G,p,d,k
if __name__=='__main__':
    from s import leggi,B
    J=[]
    for f in sorted(glob.glob(B+'*.txt')):
        st=f.split('/')[-1][:-4]
        if st.startswith(('statua','rovine','fortezza','mercato')): continue
        for n,(im,F) in leggi(st).items():
            if len(sys.argv)<2 or any(k in n for k in sys.argv[1:]): J.append((n,F))
    with Pool() as p: R=p.map(lavora,J,chunksize=4)
    print('vuoti',sum(r[2] for r in R),'->',sum(r[3] for r in R),'strisce',sum(r[4] for r in R),'su facce',sum(len(j[1]) for j in J)); R.sort(key=lambda r:-r[3])
    for r in R[:25]: print(r[0],r[2],'->',r[3],'+',r[4])
    if '--scrivi' in sys.argv or len(sys.argv)<2:
        import os
        if os.environ.get('SCRIVI'):
            new={r[0]:r[1] for r in R}; g=lambda v:'%g'%round(float(v),1)
            for f in sorted(glob.glob(B+'*.txt')):
                out=[];cur=None;L0=open(f).read().split('\n'); 
                old={j[0]:len(j[1]) for j in J}
                def chiudi():
                    if cur in new: out.extend(' '.join(g(v) for p in P for v in p) for d,P in new[cur][old[cur]:])
                for l in L0:
                    if l[:1]=='@': chiudi(); cur=l[1:].split()[0]
                    if l=='' and l is L0[-1]: chiudi(); cur=None
                    out.append(l)
                open(f,'w').write('\n'.join(out))
