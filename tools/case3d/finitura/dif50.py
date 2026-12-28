import s,glob; from s import *; from multiprocessing import Pool
def f(n):
    st=n.replace('_inverno','').split('_')[-2]; s.B='/tmp/h3/old/bmesh/'; o=leggi(st)[n][1]; a=np.asarray(disegna(n,50,1.5,0,o)).astype(int); s.B='/tmp/h3/nuo/bmesh/'; b=np.asarray(disegna(n,50,1.5,0)).astype(int); return (int((abs(a-b).max(2)>12).sum()) if a.shape==b.shape else 10**6,n)
N=[l[1:].split()[0] for q in glob.glob('/tmp/h3/nuo/bmesh/*.txt') if not q.split('/')[-1].startswith(('statua','rovine','fortezza','mercato')) for l in open(q) if l[0]=='@']
with Pool() as p: R=sorted(p.map(f,N),reverse=True)
print('edifici',len(R),'pixel diversi a 50 gradi in media',sum(r[0] for r in R)/len(R),R[:12])
