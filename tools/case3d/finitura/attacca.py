# pezzetti che abbassando la visuale si staccano e restano sospesi: si riportano alla quota del pezzo a cui sono attaccati nel disegno
import sys,glob,math,ctypes,cv2,os; from fessure import *; from s import leggi,B
def comp(F,e=18):
    T=tri(F); r=math.radians(e); a,b=math.sin(r)/S5,math.cos(r)/C5; Y=(T[...,1]+T[...,2])*a-T[...,2]*b; y0=float(Y.min()-4); W,H=262*K,int((Y.max()-y0+4)*K); M=np.zeros((H,W),np.uint8); L.copri(len(T),fp(T),ctypes.c_float(K),ctypes.c_double(e),W,H,ctypes.c_float(y0),fp(M)); m=(M==1).astype(np.uint8)
    c,l,st,ce=cv2.connectedComponentsWithStats(m,connectivity=8); main=st[1:,4].argmax()+1 if c>1 else 0; return l,st,main,a,b,y0,m.sum()
def fai(a):
    n,F=a; F=[(d,P.copy()) for d,P in F]; mod=[]
    for giro in range(3):
        l,st,main,a_,b,y0,tot=comp(F); G={}
        for k,(d,P) in enumerate(F):
            if d!=(0,0): continue
            c=P.mean(0); x=int((c[0]+3)*K); y=int(((c[1]+c[2])*a_-c[2]*b-y0)*K); v=l[min(max(y,0),l.shape[0]-1),min(max(x,0),l.shape[1]-1)]
            if v and v!=main and st[v,4]<.02*tot: G.setdefault(v,[]).append(k)
        if not G: break
        ok=False
        for v,ks in G.items():
            Zm=np.zeros((450,256),np.float32); I=np.zeros((450,256),np.int32); Fo=[f for k,f in enumerate(F) if k not in ks]; To=tri(Fo); L.mappa(len(To),fp(To),ctypes.c_float(1),256,450,fp(Zm),fp(I)); Zs=np.zeros((450,256),np.float32); Is=np.zeros((450,256),np.int32); Ts=tri([F[k] for k in ks]); L.mappa(len(Ts),fp(Ts),ctypes.c_float(1),256,450,fp(Zs),fp(Is))
            s=(Is>=0).astype(np.uint8); an=(cv2.dilate(s,np.ones((5,5),np.uint8))>0)&(s==0)&(I>=0)
            if an.sum()<3: continue
            D,lab=cv2.distanceTransformWithLabels(1-s,cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.nonzero(s); hs=np.zeros(lab.max()+1); hs[lab[ys,xs]]=Zs[ys,xs]; yy,xx=np.nonzero(an); dh=Zm[yy,xx]-hs[lab[yy,xx]]; q=dh[np.abs(dh).argsort()][:max(3,len(dh)//3)]; off=float(np.median(q))
            if abs(off)<.3 or abs(off)>60: continue
            old=[F[k] for k in ks]
            for k in ks: F[k]=(F[k][0],np.maximum(F[k][1]+[0,0,off],[-1e9,-1e9,0]))
            l2,s2,m2,*_=comp(F)
            if (s2[1:,4]<.02*tot).sum()>=(st[1:,4]<.02*tot).sum():
                for k,o in zip(ks,old): F[k]=o
            else: ok=True; mod+=ks
        if not ok: break
    l,st,main,*_,tot=comp(F); return n,F,sorted(set(mod)),int(((st[1:,4]<.02*tot)&(st[1:,4]>3)).sum())
if __name__=='__main__':
    fs=[f for f in sorted(glob.glob(B+'*.txt')) if not f.split('/')[-1].startswith(('statua','rovine','fortezza','mercato'))]
    J=[(n,F) for f in fs for n,(im,F) in leggi(f.split('/')[-1][:-4]).items()]
    with Pool() as p: R={r[0]:r for r in p.map(fai,J,chunksize=4)}
    print('sistemati',sum(1 for r in R.values() if r[2]),'edifici,',sum(len(r[2]) for r in R.values()),'facce; restano',[(n,r[3]) for n,r in R.items() if r[3]])
    if os.environ.get('SCRIVI'):
        g=lambda v:'%g'%round(float(v),1)
        for f in fs:
            out=[];k=-1;cur=None
            for l in open(f).read().split('\n'):
                if l[:1]=='@': cur=l[1:].split()[0]; k=-1
                elif l.strip():
                    k+=1
                    if k in R[cur][2]: l=' '.join(g(v) for p in R[cur][1][k][1] for v in p)
                out.append(l)
            open(f,'w').write('\n'.join(out))
