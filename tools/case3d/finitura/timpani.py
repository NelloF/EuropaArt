# falde dietro un timpano: gli spigoli che nel disegno corrono lungo la pendenza del timpano devono starle alla stessa quota (se no abbassando la visuale la gronda si alza come una scheggia)
import sys,glob,os,numpy as np
from s import leggi,B
MAX=float(os.environ.get('MAXD','4.5')); OUT=2.0; rep=[]
def vert(P):
    if len(P)<3: return None
    A=np.c_[P[:,0],P[:,1],np.ones(len(P))]; 
    q,*_=np.linalg.lstsq(np.c_[P[:,0],np.ones(len(P))],P[:,1]+P[:,2],rcond=None); r=np.abs(np.c_[P[:,0],np.ones(len(P))]@q-(P[:,1]+P[:,2])).max(); return q if r<2.4 and np.ptp(P[:,0])>12 else None
for f in sorted(glob.glob(B+'*.txt')):
    st=os.path.basename(f)[:-4]
    if st.startswith(('statua','fortezza','mercato','rovine')): continue
    ls=open(f).read().split('\n'); heads=[i for i,l in enumerate(ls) if l[:1]=='@']+[len(ls)]
    for a,b in zip(heads,heads[1:]):
        nome=ls[a][1:].split()[0]
        if not nome.startswith(('casa','case')) or st in ('Tbilisi','bal','Konstantiniyye'): continue
        F=[(i,np.array(ls[i].split(),float).reshape(-1,3)) for i in range(a+1,b) if ls[i].strip() and ls[i][0]!='s']; G=[]
        for i,P in F:
            q=vert(P)
            if q is None: continue
            t=P[:,2].argmax(); 
            for j in ((t-1)%len(P),(t+1)%len(P)):
                E=P[j]; T=P[t]
                if abs(E[0]-T[0])>9 and 3<T[2]-E[2]<60: G.append((i,q,T,E))
        for i,P in F:
            if vert(P) is not None: continue
            ch=False; pic=max(np.ptp(P[:,0]),np.ptp(P[:,1]))<15   # testata della gronda
            for k in range(len(P)):
                x,y,h=P[k]
                for gi,q,T,E in G:
                    s=(x-T[0])/(E[0]-T[0])
                    if not -.02<=s<=(1.35 if pic else 1.6): continue
                    yr=T[1]+s*(E[1]-T[1]); 
                    if not -1.5<=y-yr<=(13 if pic else 10): continue
                    hp=q[0]*x+q[1]-y; d=h-hp
                    if MAX<d<22 and (P[:,2].max()-h)<40:
                        # la falda deve proseguire dietro (non e' un balcone o una tettoia davanti)
                        if pic and st in ('Roma','Firenze','Venezia') or (P[:,1]+P[:,2]).min()<hp+y-12: rep.append((round(d,1),nome,i-a-1,k)); P[k,2]=hp+OUT; ch=True; break
            if ch: ls[i]=' '.join('%g'%round(v,1) for v in P.ravel())
    if os.environ.get('SCRIVI'): open(f,'w').write('\n'.join(ls))
print('falde dietro i timpani: vertici',len(rep),'in',len({r[1] for r in rep}),sorted({r[1] for r in rep})); print(sorted(rep,reverse=True)[:40])
