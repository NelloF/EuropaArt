import pickle,json,cv2
from multiprocessing import Pool
from geo import *; from lista import N
from terra import appoggia_a_terra
from ritaglia import ritaglia
from rattoppi import rattoppa
from salda import salda
def piene(F,ca): F=salda(F); return F+rattoppa(F,ca)
import statue; ST=statue.ST; TMP='/tmp/pulite/'; os.makedirs(TMP,exist_ok=True)
S=pickle.load(open(QUI+'/snap2.pkl','rb')); OUT=QUI+'/../viewer/d/'
def img(n): 
    return apri(n)
def rid(n):
    a=np.array(img(n).resize((256,450),Image.BOX) if img(n).width!=256 else img(n)).astype(np.float32); al=a[...,3:]/255; g=(a[...,:3]*al+128*(1-al)).mean(2); return a[...,3],g
def allinea(n):   # trova scala e spostamento estate -> inverno
    A,ga=rid(n);B,gb=rid(n+'_inverno'); f=lambda A,g:(lambda e:cv2.GaussianBlur(e/ (e.max()+1e-6),(0,0),1.5))(cv2.magnitude(cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)).clip(0,160))
    ea,eb=f(A,ga),f(B,gb); bb=lambda M:(lambda y,x:(x.min(),y.min(),x.max(),y.max()))(*np.nonzero(M>127)); a,b=bb(A),bb(B)
    sx=(b[2]-b[0])/(a[2]-a[0]); sy=(b[3]-b[1])/(a[3]-a[1]); v=[sx,sy,(b[0]+b[2]-sx*(a[0]+a[2]))/2,(b[1]+b[3]-sy*(a[1]+a[3]))/2]
    def val(v): 
        w=cv2.warpAffine(ea,np.float32([[v[0],0,v[2]],[0,v[1],v[3]]]),(256,450)); return float((w*eb).sum()/np.sqrt((w*w).sum()*(eb*eb).sum()+1e-6))
    c=[(a[0]+a[2])/2,(a[1]+a[3])/2]; best=-1; p0=[v[0],v[1],v[2]+v[0]*c[0],v[3]+v[1]*c[1]]   # scala attorno al centro
    P=lambda p:[p[0],p[1],p[2]-p[0]*c[0],p[3]-p[1]*c[1]]
    for ds in(-.06,-.03,0,.03):
        for dy in(-6,0,6):
            p=[p0[0]+ds,p0[1]+ds,p0[2],p0[3]+dy]; z=val(P(p))
            for st in(4,2,1,.5,.25):
                go=True
                while go:
                    go=False
                    for j in range(4):
                        for d in(-st,st):
                            q=p[:]; q[j]+=d*(.008 if j<2 else 1); t=val(P(q))
                            if t>z+1e-6: z,p,go=t,q,True
            if z>best: best,bp=z,p
    return P(bp),best
def con_statue(n,f,m,box,pri=None):   # f = nome file; toglie le statue dal disegno e aggiunge i quad
    if not box:
        ca=rid(f)[0].astype(np.uint8) if f!=n else alpha(n); m.residui(ca); m.F0=[list(f) for f in m.F[:m.nf]]; return pack(m.F if n=='mercato' else piene(ritaglia(appoggia_a_terra(m.F,[],ca)),ca)),None
    o,ca,qu,M_=statue.fai_statue(f,img(f),m,box,pri); o.save(TMP+f+'.png'); m.residui(ca); m.F0=[list(f) for f in m.F[:m.nf]]   # allargate ma non ancora ritagliate
    m.F=piene(ritaglia(appoggia_a_terra(m.F,qu,ca)),ca)
    return pack(m.F)+[[round(float(v),2) for p in q[:4] for v in p]+[round(float(v),2) for v in q[4]] for q in qu],M_
def fai(n):
    box=ST.get(n); m=compila(n,S[n][1],False); out={'nome':n}; T0=list(m.T[:m.nf])   # l'inverno riparte dalle facce estive non ancora ritagliate (m.F0)
    out['estate'],M_=con_statue(n,n,m,box)
    if os.path.exists(D+n+'_inverno.png'):
        v,z=allinea(n); w=M(); w.F=[[(p[0]*v[0]+v[2],p[1]*v[1]+v[3],p[2]*v[1]) for p in f] for f in m.F0]; w.T=T0; w.palazzo=m.palazzo; w.nopali=m.nopali; w.assi={k:(a*v[0]+v[2],b*v[1]+v[3],[(q[0]*v[0],q[1]*v[1]+v[3]) for q in pp]) for k,(a,b,pp) in m.assi.items()}; w.nolar=m.nolar; w.pia=[(a*v[0]+v[2],b*v[1]+v[3],g*v[1]+v[3]) for a,b,g in m.pia]; w.noq=[(int(a*v[0]+v[2]),int(b*v[1]+v[3])) for a,b in m.noq]; w.piatto=n in('casa_Napoli_0','chiesa_piccola_Roma_1','chiesa_grande_me_0'); w.nf=len(w.F)
        bi=pr=None
        if box:
            G=statue.G; bi=[(a*v[0]+v[2]-1,b*v[0]+v[2]+1,c*v[1]+v[3]-2,d*v[1]+v[3]) for a,b,c,d in box]; A=np.float32([[v[0],0,v[2]*G],[0,v[1],v[3]*G]]); pr=[cv2.warpAffine(q.astype(np.uint8),A,(256*G,450*G))>0 for q in M_]
        out['inverno'],_=con_statue(n,n+'_inverno',w,bi,pr); out['z']=round(z,3); out['res']=float(w.unc.sum())/float((rid(n+'_inverno')[0]>127).sum())
    out['tri']=sum(len(f)//3-2 for f in out['estate']); return out
def pack(F): return [[round(float(v),1) for p in f for v in (p[0],p[1],max(0.,p[2]))] for f in F]   # niente sotto terra: la base poggia sempre
K=['casa','case','isolato','palazzo','chiesa_piccola','chiesa_grande']
def main():
    with Pool() as p: R={r['nome']:r for r in p.map(fai,N,chunksize=4)}
    w=sorted((r.get('z',9),round(r.get('res',0),3),n) for n,r in R.items()); print('allineamento inverno peggiore',w[:14]); print('residui inverno',sorted((-r.get('res',0),n) for n,r in R.items())[:10])
    st={}
    for n in N: st.setdefault('mercato' if n=='mercato' else n.split('_')[-2],[]).append(n)
    idx=[]
    for s,ns in st.items():
        for sea in('estate','inverno'):
            rec=[]; x=0; o=Image.new('RGBA',(sum(img(n).width+4 for n in ns),904))
            for n in ns:
                f=n+('_inverno' if sea=='inverno' else '')
                if n=='mercato': f=n; R[n]['inverno']=R[n]['estate']   # nel gioco d'inverno usa la stessa immagine
                elif not os.path.exists(D+f+'.png'): x+=img(n).width+4; continue
                a=Image.open(TMP+f+'.png') if n in ST else img(f); o.paste(a,(x,0)); rec.append({'nome':n,'x':x,'w':a.width,'h':a.height,'facce':R[n][sea]}); x+=a.width+4
            o.save(OUT+f'{s}_{sea}.webp',quality=92,method=4,exact=True); json.dump([o.width]+rec,open(OUT+f'{s}_{sea}.json','w'),separators=(',',':'))
        idx.append({'stile':s,'case':[{'nome':n,'tri':R[n]['tri']} for n in ns]})
    import piazza,fortezza; idx+=[piazza.viewer(OUT),fortezza.viewer(OUT)]
    json.dump(idx,open(OUT+'indice.json','w'),separators=(',',':'))
if __name__=='__main__': main()
