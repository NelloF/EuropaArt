# facce piccole che nel disegno toccano le vicine ma nel modello non ne toccano nessuna (tutte ad altra quota): si portano alla quota della vicina piu' prossima
import sys,glob,math,ctypes,cv2,os; from fessure import *; from s import leggi,B
def ar(P): return abs(sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P))))/2
def fai(a):
    n,F=a; F=[(d,P.copy()) for d,P in F]; mod={}
    for giro in range(2):
        T=[];ow=[]
        for k,(d,P) in enumerate(F):
            if d!=(0,0): continue
            for i in range(1,len(P)-1): T.append(P[[0,i,i+1]]); ow.append(k)
        T=np.array(T,np.float32); ow=np.array(ow+[-1]); Z=np.zeros((900,512),np.float32); I=np.zeros((900,512),np.int32); L.mappa(len(T),fp(T),ctypes.c_float(2),512,900,fp(Z),fp(I)); ID=ow[I]; ch=False
        for k,(d,P) in enumerate(F):
            if d!=(0,0) or k in mod or ar(P)>260: continue
            s=(ID==k).astype(np.uint8)
            if s.sum()<16: continue
            y0,y1=max(0,np.nonzero(s.any(1))[0][0]-6),np.nonzero(s.any(1))[0][-1]+7; x0,x1=max(0,np.nonzero(s.any(0))[0][0]-6),np.nonzero(s.any(0))[0][-1]+7; sl=np.s_[y0:y1,x0:x1]; c=s[sl]; an=(cv2.dilate(c,np.ones((5,5),np.uint8))>0)&(c==0)&(ID[sl]>=0)
            if an.sum()<4: continue
            D,lab=cv2.distanceTransformWithLabels(1-c,cv2.DIST_L2,3,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.nonzero(c); hs=np.zeros(lab.max()+1); hs[lab[ys,xs]]=Z[sl][ys,xs]; yy,xx=np.nonzero(an); dh=Z[sl][yy,xx]-hs[lab[yy,xx]]; q=dh[np.abs(dh).argsort()]; m=q[:max(3,len(q)//5)]; off=float(np.median(m))
            if abs(np.percentile(np.abs(dh),15))<6 or abs(off)>90: continue
            if P[:,2].min()+off<-1: off=-P[:,2].min()
            F[k]=(d,P+[0,0,off]); mod[k]=round(off,1); ch=True
        if not ch: break
    return n,F,mod
if __name__=='__main__':
    fs=[f for f in sorted(glob.glob(B+'*.txt')) if not f.split('/')[-1].startswith(('statua','rovine','fortezza','mercato'))]
    J=[(n,F) for f in fs for n,(im,F) in leggi(f.split('/')[-1][:-4]).items()]
    with Pool() as p: R={r[0]:r for r in p.map(fai,J,chunksize=4)}
    print('livellate',sum(len(r[2]) for r in R.values()),'facce in',sum(1 for r in R.values() if r[2])); print(sorted(((abs(v),n,k) for n,r in R.items() for k,v in r[2].items()),reverse=True)[:30])
    if os.environ.get('SCRIVI'):
        g=lambda v:'%g'%round(float(v),1)
        for f in fs:
            out=[];k=-1;cur=None
            for l in open(f).read().split('\n'):
                if l[:1]=='@': cur=l[1:].split()[0]; k=-1
                elif l.strip():
                    k+=1
                    if k in R[cur][2]: l=' '.join(g(max(0,v) if j==2 else v) for p in R[cur][1][k][1] for j,v in enumerate(p))
                out.append(l)
            open(f,'w').write('\n'.join(out))
