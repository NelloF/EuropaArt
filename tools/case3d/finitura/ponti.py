# fessure gia' presenti a 50 gradi: pixel opachi del disegno che nessuna faccia copre, stretti fra due facce. Una striscia unisce i due bordi (quota di qua e quota di la').
import sys,glob,math,ctypes,os; from fessure import *; from s import leggi,B,A as ART; from PIL import Image
def fai(a):
    n,F,im=a; al=Image.open((B if im else ART+'bhouses/')+n+'.png').convert('RGBA').getchannel('A').resize((1024,1800),Image.BILINEAR); al=np.array(al); n0=len(F); F=list(F)
    KM=4; f=lambda F:(lambda T:(lambda Z,ID:(L.mappa(len(T),fp(T),ctypes.c_float(KM),1024,1800,fp(Z),fp(ID)),Z,ID)[1:])(np.zeros((1800,1024),np.float32),np.zeros((1800,1024),np.int32)))(tri(F))
    Z,ID=f(F); prima=int(((ID<0)&(al>127)).sum()); N=[]
    for d,P in F[:n0]:
        if d!=(0,0): continue
        c=P[:,:2].mean(0)
        for i in range(len(P)):
            A,Q=P[i],P[(i+1)%len(P)]; t=Q[:2]-A[:2]; l=np.hypot(*t)
            if l<1.5: continue
            nn=np.array([t[1],-t[0]])/l
            if nn@(c-A[:2])>0: nn=-nn
            m=max(3,int(l*1.5)); W=[]
            for k in range(m):
                u=(k+.5)/m; p=A+(Q-A)*u; r=None; vuoto=0
                for s in np.arange(.15,3.2,.15):
                    x,y=int((p[0]+nn[0]*s)*KM),int((p[1]+nn[1]*s)*KM)
                    if not(0<=x<1024 and 0<=y<1800): break
                    if ID[y,x]>=0:
                        if vuoto: r=(s,float(Z[y,x]))
                        elif s<.4: continue
                        break
                    if al[y,x]<100: break
                    vuoto+=1
                W.append(r)
            g=np.array([w is not None for w in W])
            if g.mean()<.3 or g.sum()<3: continue
            a0,b0=np.nonzero(g)[0][[0,-1]]; ua,ub=a0/m,(b0+1)/m; ua=0 if ua<.15 else ua; ub=1 if ub>.85 else ub; s=max(w[0] for w in W if w)+.25; P0,P1=A+(Q-A)*ua,A+(Q-A)*ub; hv=[w[1] for w in W if w]; q=len(hv)//4 or 1; h0,h1=np.median(hv[:q]),np.median(hv[-q:])
            if abs(h0-P0[2])>45 or abs(h1-P1[2])>45: continue
            o=np.array([nn[0]*s,nn[1]*s,0]); N.append(((0,0),np.array([P0,P1,[P1[0]+o[0],P1[1]+o[1],h1],[P0[0]+o[0],P0[1]+o[1],h0]])))
            # segna come coperto: niente doppioni dall'altro bordo
            import cv2; tm=np.zeros((1800,1024),np.uint8); cv2.fillPoly(tm,[np.round(N[-1][1][:,:2]*KM).astype(np.int32)],1); j=(tm>0)&(ID<0); ID[j]=999999; Z[j]=P0[2]
    F+=N; Z,ID=f(F); return n,F[n0:],prima,int(((ID<0)&(al>127)).sum())
if __name__=='__main__':
    fs=[f for f in sorted(glob.glob(B+'*.txt')) if not f.split('/')[-1].startswith(('statua','rovine','fortezza','mercato'))]
    J=[(n,F,im) for f in fs for n,(im,F) in leggi(f.split('/')[-1][:-4]).items() if len(sys.argv)<2 or any(k in n for k in sys.argv[1:])]
    with Pool() as p: R={r[0]:r for r in p.map(fai,J,chunksize=4)}
    print('pixel scoperti (x16)',sum(r[2] for r in R.values()),'->',sum(r[3] for r in R.values()),'strisce',sum(len(r[1]) for r in R.values())); print(sorted(((r[3]//16,r[2]//16,n) for n,r in R.items()),reverse=True)[:25])
    if os.environ.get('SCRIVI'):
        g=lambda v:'%g'%round(float(v),1)
        for f in fs:
            out=[];cur=None; T=open(f).read().split('\n')
            def ch():
                if cur in R: out.extend(' '.join(g(max(v,0) if j==2 else v) for p in P for j,v in enumerate(p)) for d,P in R[cur][1])
            for i,l in enumerate(T):
                if l[:1]=='@': ch(); cur=l[1:].split()[0]
                if l=='' and i==len(T)-1: ch(); cur=None
                out.append(l)
            open(f,'w').write('\n'.join(out))
