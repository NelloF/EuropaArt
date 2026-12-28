# alette: muri di camini, tamburi e campanili un po' piu' larghi del disegno: il bordo esterno prende il colore del tetto dietro e, abbassando la visuale, sembra una lastra. Si accorcia la faccia fino al bordo disegnato, solo dove dietro c'e' il tetto che copre gli stessi pixel
import sys,glob,os,ctypes,numpy as np,cv2
from PIL import Image
from multiprocessing import Pool
from fessure import tri,L,fp
import s
from s import leggi,A
B=s.B; K=2
def vert(P):
    if np.ptp(P[:,0])<.3: return False
    m=np.c_[P[:,0],np.ones(len(P))]; q,*_=np.linalg.lstsq(m,P[:,1]+P[:,2],rcond=None); return np.abs(m@q-(P[:,1]+P[:,2])).max()<1.5 and np.ptp(P[:,2])>5
def mappa(F,no=()):
    T=[];o=[]
    for i,(d,P) in enumerate(F):
        if d!=(0,0) or i in no: continue
        for k in range(1,len(P)-1): T.append(P[[0,k,k+1]]); o.append(i)
    T=np.array(T,np.float32); Z=np.zeros((450*K,256*K),np.float32); I=np.zeros(Z.shape,np.int32); L.mappa(len(T),fp(T),ctypes.c_float(K),256*K,450*K,fp(Z),fp(I)); o=np.array(o+[-1]); return np.where(I>=0,o[I],-1)
def fai(n):
    im,F=leggi(n.replace('_inverno','').split('_')[-2])[n]; F=[(d,P.copy()) for d,P in F]; t=np.asarray(Image.open((B if im else A+'bhouses/')+n+'.png').convert('RGBA')).astype(np.float32)
    if t.shape[:2]!=(450,256) or ('inverno' in n and not n.startswith('chiesa_piccola')): return n,{}
    t=cv2.resize(t,(256*K,450*K),interpolation=cv2.INTER_NEAREST); V=np.array([d==(0,0) and vert(P) for d,P in F]+[False]); I0=mappa(F); R={}
    for i,(d,P) in enumerate(F):
        if not V[i] or len(P)!=4 or np.ptp(P[:,0])>45 or np.ptp(P[:,2])<15 or P[:,2].min()<25: continue
        x0,x1=P[:,0].min(),P[:,0].max(); sx=np.abs(P[:,0]-x0)<.4; dx=np.abs(P[:,0]-x1)<.4
        if sx.sum()!=2 or dx.sum()!=2: continue
        for lato in (0,1):
            E=P[sx if lato==0 else dx]; xe=x0 if lato==0 else x1; dr=1 if lato==0 else -1
            if any(j!=i and V[j] and sum(np.abs(Q-e).max(1).min()<.8 for e in E)>=1 for j,(_,Q) in enumerate(F)): continue   # spigolo condiviso con un altro muro
            m=I0==i; ys,xs=np.nonzero(m)
            if len(xs)<30: break
            ya,yb=int(E[:,1].min()*K),int(E[:,1].max()*K); xo=int(xe*K); f=slice(max(0,xo-10),xo-1) if lato==0 else slice(xo+2,xo+11); reg=I0[ya+2:yb,f]; ok=(reg>=0)&~V[reg]
            if ok.sum()<20: continue
            tetto=np.median(t[ya+2:yb,f][ok][:,:3],0); w=int((x1-x0)*K); cols=[]
            for k in range(w):
                x=int(round(xe*K+dr*(k+.5)-.5)); q=t[:,x][m[:,x]] if 0<=x<256*K else []
                cols.append(np.median(q[:,:3],0) if len(q)>=4 else None)
            inn=[c for c in cols[w//2:] if c is not None]
            if len(inn)<2: continue
            muro=np.median(inn,0)
            if np.abs(muro-tetto).mean()<38: continue
            like=[c is None or np.abs(c-tetto).mean()<.75*np.abs(c-muro).mean() for c in cols]; n_=0
            for k in range(2,int(w*.45)+1):
                if like[k-1] and np.mean(like[:k])>=.9: n_=k
            if n_<2: continue
            idt=np.bincount(reg[ok]).argmax(); Q=F[idt][1]; g=np.c_[Q[:,:2],np.ones(len(Q))]
            if np.linalg.matrix_rank(g)<3: continue
            q,*_=np.linalg.lstsq(g,Q[:,2],rcond=None)
            if np.abs(g@q-Q[:,2]).max()>3: continue
            u=n_/K/(x1-x0); O=P.copy(); ext=np.nonzero(sx if lato==0 else dx)[0]; new=[]
            for j in ext:
                o=[r for r in ((j-1)%4,(j+1)%4) if (dx if lato==0 else sx)[r]]
                if not o: break
                new.append((j,O[j]+(O[o[0]]-O[j])*u))
            if len(new)<2: continue
            # la strisciolina tolta resta identica dall'alto, ma sdraiata sul tetto
            sl=np.array([O[new[0][0]],O[new[1][0]],new[1][1],new[0][1]]); h=np.c_[sl[:,:2],np.ones(4)]@q
            if (h>sl[:,2]+2).any() or h.min()<0: h=np.minimum(h,sl[:,2]); 
            if h.min()<0: continue
            sl[:,2]=h
            for j,v in new: P[j]=v
            R[i]=[P]+R.get(i,[None])[1:]+[sl]
    return n,R
if __name__=='__main__':
    H={os.path.basename(f):[l[1:].split()[0] for l in open(f) if l[0]=='@'] for f in glob.glob(B+'*.txt') if not os.path.basename(f).startswith(('statua','fortezza','mercato','rovine'))}
    with Pool() as p: R=dict(p.map(fai,[n for v in H.values() for n in v],chunksize=2))
    print('muri accorciati',sum(map(len,R.values())),'in',sum(1 for v in R.values() if v),sorted(((len(v),k) for k,v in R.items() if v),reverse=True)[:30])
    if os.environ.get('SCRIVI'):
        for f in H:
            out=[];k=None;c=-1
            for l in open(B+f):
                if l[0]=='@': k=l[1:].split()[0]; c=-1
                elif l.strip():
                    c+=1
                    if c in R.get(k,{}): l=''.join(' '.join('%g'%round(v,1) for v in Q.ravel())+'\n' for Q in R[k][c])
                out.append(l)
            open(B+f,'w').writelines(out)
