# scrive le mesh in EuropaArt/bmesh/<stile>.txt e, per gli edifici con statue staccate, l'immagine ritoccata bmesh/<nome>.png
import json,os,shutil,math,numpy as np,cv2
from multiprocessing import Pool
from geo import D
from PIL import Image
V='/home/claude/case3d/viewer/d/'; A='/home/claude/europaart/bmesh/'
S50=math.sin(math.radians(50))
def viste(F):   # indici delle facce che si vedono da almeno un'inclinazione (10..50 gradi) e spostamento laterale
    ok=set(); P=[np.array(f[:12] if len(f)==14 else f,float).reshape(-1,3) for f in F]
    for el in(50,40,30,20,10):
        e=math.radians(el)
        for pan in(-.32,0,.32):
            Z=np.full((520,420),1e9); ID=np.full((520,420),-1,int); Q=[]
            for p in P:
                zb=-(p[:,1]+p[:,2])/S50; up=p[:,2]+zb*math.sin(e); d=zb*math.cos(e)-p[:,2]/math.cos(e)*math.sin(e); Q.append(np.stack([p[:,0]+82-pan*(d+200),-up,d],1))
            y0=min(q[:,1].min() for q in Q)-4
            for k,q in enumerate(Q):
                q=q.copy(); q[:,1]-=y0; m=np.zeros(Z.shape,np.uint8); cv2.fillPoly(m,[np.round(q[:,:2]*16-8).astype(np.int32)],1,cv2.LINE_8,4); x,y,w,h=cv2.boundingRect(np.round(q[:,:2]).astype(np.int32)); x=max(0,x-1);y=max(0,y-1); ys,xs=np.nonzero(m[y:y+h+2,x:x+w+2]); ys+=y; xs+=x
                if not len(ys): continue
                if len(F[k])==14: ok.add(k); continue      # statue: sempre, e non coprono (sono quasi tutte trasparenti)
                co=np.linalg.lstsq(np.c_[q[:,:2],np.ones(len(q))],q[:,2],rcond=None)[0]; z=np.clip(co[0]*xs+co[1]*ys+co[2],q[:,2].min(),q[:,2].max()); g=z<Z[ys,xs]; Z[ys[g],xs[g]]=z[g]; ID[ys[g],xs[g]]=k
            v,c=np.unique(ID[ID>=0],return_counts=True); ok|={int(a) for a,b in zip(v,c) if b>=3}
    return ok
g=lambda v:('%g'%round(v,1))
def fai(a):
    r,suf=a; F=r['facce']; ok=viste(F); st=any(len(f)==14 for f in F); h='@'+r['nome']+suf
    if st:   # larghezza del disegno ORIGINALE (frazioni della tela): i ritagli delle statue non devono allargarlo
        c=np.nonzero((np.array(Image.open(D+r['nome']+suf+'.png').convert('RGBA'))[::2,:,3]>60).any(0))[0]; w=r['w']; h+=' img %.5f %.5f'%(c[0]/w,(c[-1]+1)/w)
    L=[h]+[('s %.2f %.2f '%(f[12],f[13]) if len(f)==14 else '')+' '.join(map(g,f[:12] if len(f)==14 else f)) for k,f in enumerate(F) if k in ok]
    return L,sum(len(f)//3-2 for f in F),sum(len(f)//3-2 for k,f in enumerate(F) if k in ok),r['nome']+suf if st else None
if __name__=='__main__':
    shutil.rmtree(A,ignore_errors=True); os.makedirs(A); T=[]
    with Pool() as p:
        for s in json.load(open(V+'indice.json')):
            if s['stile'] in('statue','fortezza'): continue
            J=[(r,suf) for sea,suf in(('estate',''),('inverno','_inverno')) for r in json.load(open(V+s['stile']+'_'+sea+'.json'))[1:] if not(r['nome']=='mercato' and suf)]
            R=p.map(fai,J); open(A+s['stile']+'.txt','w').write('\n'.join(l for q in R for l in q[0])+'\n'); T+=R
    for q in T:
        if q[3]: shutil.copy('/tmp/pulite/'+q[3]+'.png',A)
    import piazza,fortezza; piazza.gioco(); fortezza.gioco()
    print(len(T),'triangoli',sum(q[1] for q in T)/len(T),'->',sum(q[2] for q in T)/len(T),max(q[2] for q in T))
