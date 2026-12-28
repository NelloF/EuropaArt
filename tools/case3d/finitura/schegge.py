# pezzi piccoli staccati dal corpo, o facce che sporgono sole oltre la sagoma, a visuale bassa
import sys,glob,math,ctypes,cv2; from fessure import *; from s import leggi,B
def f1(a):
    n,F=a; T=tri(F); R=[]
    for e in(30,18,12):
        r=math.radians(e); a_,b=math.sin(r)/S5,math.cos(r)/C5; Y=(T[...,1]+T[...,2])*a_-T[...,2]*b; y0=float(Y.min()-4); W,H=262*K,int((Y.max()-y0+4)*K); M=np.zeros((H,W),np.uint8); L.copri(len(T),fp(T),ctypes.c_float(K),ctypes.c_double(e),W,H,ctypes.c_float(y0),fp(M))
        m=(M==1).astype(np.uint8); o=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); c,l,st,ce=cv2.connectedComponentsWithStats(m,connectivity=8)
        for i in range(1,c):
            if st[i,4]<.02*m.sum() and st[i,4]>3: R.append((e,'STACCATO',int(st[i,4]/4),round(ce[i][0]/K-3),round(ce[i][1]/K+y0)))
        d=(m&~o); d[(cv2.dilate(o,np.ones((3,3),np.uint8))>0)]=0; c,l,st,ce=cv2.connectedComponentsWithStats(d,connectivity=8)
        for i in range(1,c):
            if st[i,4]>=24 and max(st[i,2],st[i,3])>=10: R.append((e,'punta',int(st[i,4]),round(ce[i][0]/K-3),round(ce[i][1]/K+y0)))
    return n,R
if __name__=='__main__':
    J=[(n,F) for f in sorted(glob.glob(B+'*.txt')) if not f.split('/')[-1].startswith(('statua','rovine','fortezza','mercato')) for n,(im,F) in leggi(f.split('/')[-1][:-4]).items()]
    with Pool() as p: R=[r for r in p.map(f1,J,chunksize=4) if r[1]]
    R.sort(key=lambda r:-sum(q[2] for q in r[1])); print(len(R))
    for r in R[:60]: print(r[0],' '.join('%d:%s%d@%d,%d'%q for q in r[1])[:210])
