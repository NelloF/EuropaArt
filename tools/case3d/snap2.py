# secondo aggancio: vertici che il primo non muove (fondo del colmo, angoli alti delle mansarde, camini, isolati). Punteggio = spigoli del disegno + niente volume fuori dal disegno
from snap import *
K5=np.ones((3,3),np.uint8)
def rast(F):
    m=np.zeros((450,256),np.uint8)
    for q in F: cv2.fillPoly(m,[np.round(np.array([[p[0],p[1]] for p in q])*16-8).astype(np.int32)],1,cv2.LINE_8,4)
    return m>0
def cerca(val,v,sg,passi):
    best=val(v)
    for st in passi:
        for _ in range(3):
            ok=False
            for j in range(len(v)):
                for d in(-st,st):
                    w=v[:]; w[j]+=d*sg[j]; x=val(w)
                    if x>best+1e-5: best,v,ok=x,w,True
            if not ok: break
    return v,best
def dietro_B(base,d,o,S0,t):   # posizione (x,y) del vertice B (gronda in fondo) senza spostamenti
    sl,sr=d['s']; fx,fy,xl,xr,ye=[float(x) for x in base[1:6]]; dl,dr,dz=d.get('e',(0,0,0)); ly=(fx-xl)*sl; ry=(xr-fx)*sr; o=0 if len(base)>8 else o
    return (xl-o)+(xr+o)-fx,(ye-ly+dl-o*sl)+(ye-ry+dr-o*sr)-ye
AGG={}
for l_ in open(QUI+'/aggiunte.txt'):
    l_=l_.split('#')[0].split()
    if l_ and l_[0][0]=='@': k_=AGG.setdefault(l_[0][1:],[])
    elif l_: k_.append(l_)
CUP={'Kobenhavn_0':(178.3,170.5,205,184.5,232.5,172.5,138),'Kobenhavn_1':(27,163.5,60,175,81.7,163.5,122),'Stockholm_0':(179.3,179,208.6,195.5,242.8,177.7,147.6),'Torino_0':(184,160.6,205,173,237.7,163.8,138),'Torino_1':(22,172,58.3,178,75.3,165.8,148.4),
 'Wien_0':(183.6,168.7,210,187,247,173,127.5),'Wien_1':(16.7,141.5,53,153.4,80.8,139.3,102.3),'Warszawa_1':(15,127.6,59.4,136,81.8,120.5,83.5),'London_0':(188.8,174,202.3,179.5,224.7,174,157.7),'London_1':(23,138.8,50.3,146.4,67,132.3,118),
 'Amsterdam_1':(25.7,118.3,51,123,64.8,113,91),'Lisboa_0':(189,178,206,187.7,226,177,156),'Lisboa_1':(27.6,138.4,55,145,72.6,134,115.6),'Napoli_0':(195.3,184,208.4,189.3,228,184.5,168.6),'Napoli_1':(29.7,148,53,155.7,67,147,130.7)}
def cupola(n,cmds):   # cupolette a quattro spicchi: il profilo si misura sul contorno del disegno
    k=n.replace('chiesa_piccola_',''); 
    if k not in CUP: return cmds
    lx,ly,fx,fy,rx,ry_,top=CUP[k]; cx=(lx+rx)/2; cy=(ly+ry_)/2; out=copy.deepcopy(cmds); al=alpha(n)>110
    it=max((i for i,c in enumerate(out) if c[0]=='B' and float(c[3])-6<cx<float(c[4])+6 and abs(float(c[5])-fy)<14),key=lambda i:-abs(float(out[i][5])-fy)); c=out[it]
    if len(c)>6 and c[6]=='p': d=c[-1] if isinstance(c[-1],dict) else None; out[it]=c[:6]+['f']+([d] if d else [])
    il=[i for i,c in enumerate(out) if c[0]=='l' and abs(float(c[1])-cx)<12 and float(c[2])<fy+12]
    m=compila(n,[[]]+[out[it]],False); h=m.quota(cx,cy) or max(p[2] for f in m.F for p in f); R0=(rx-lx)/2; a0=math.degrees(math.asin((fx-cx)/R0)); r_=(fy-cy)/math.cos(math.radians(a0))/R0
    P=[]
    for y in range(int(top)+1,int(cy)+1):
        w=al[y]; x=int(cx)
        if not w[x]: continue
        a=b=x
        while a>0 and w[a-1]: a-=1
        while b<255 and w[b+1]: b+=1
        P.append((min((b-a+1)/2,R0),y+.5))
    P=[p for p in P if p[1]<cy-1.5]; P.append((R0,cy)); q=cv2.approxPolyDP(np.float32(P).reshape(-1,1,2),.9,False)[:,0]; q=q[::-1]
    o=['O',cx,cy+h,3,-90.,a0,90.]
    for r,y in q: o+=[float(r),float(r*r_),float(y)]
    if q[-1][0]>.4: o+=[0.,0.,float(top)]
    for i in il: out[i]=None
    out.insert(it+1,o); return [c for c in out if c is not None]
def snap2(n,cmds):
    cmds=cupola(n,cmds)
    if n=='mercato': return cmds
    G=grad(n); out=copy.deepcopy(cmds); al=alpha(n)>90; al2=cv2.dilate(al.astype(np.uint8),K5)>0; op=dict(v.split('=') for v in out[0]); s0=float(op.get('s',.5)); S0=[float(op.get('l',s0)),float(op.get('r',s0))]; o=float(op.get('o',2))
    for i,c in enumerate(out):
        if not i: continue
        k=c[0]; t=c[6] if k in 'BT' and len(c)>6 and not isinstance(c[6],dict) else None
        if not(k in 'cI' or t in('gl','gr','m','mp','p')): continue
        altri=[q for j,q in enumerate(out) if j!=i]; m0=compila(n,altri,False); H=hmap(m0.F) if m0.F else np.full((450,256),-1e9,np.float32); cop=rast(m0.F); sotto=compila(n,out[:i],False)
        ha=isinstance(c[-1],dict); d=dict(c[-1]) if ha else {'s':S0}; base=c[:-1] if ha else c
        def facce(v):
            m=M(*S0); m.o=o
            if k=='c':
                x,y,w,yt=v; sotto_d,h=sotto.giu(x,y); m.o=0; m.block(x,y+sotto_d,x-w/2,x+w/2,yt,['f'],h)
            elif k=='I': q=compila(n,[[],base+[{'z':list(v)}]],False); return q.F
            else:
                m.sl,m.sr=d['s']; a=[float(x) for x in base[1:6]]; e=d.get('e',(0,0,0))
                if k=='B': m.block(*a,base[6:],0.,e,v)
                else: dd,h=sotto.giu(a[0],a[1]); m.block(a[0],a[1]+dd,*a[2:],base[6:],h,e,v)
            return m.F
        if k=='c': v0=[float(x) for x in base[1:5]]; sg=[1,1,1,1]; pen=[7,7,5,8]
        elif k=='I': v0=[0.]*18; sg=[1]*4+[.5]*2+[1]*10+[1]*2; pen=[25]*4+[5]*2+[20]*10+[9]*2
        elif t in('gl','gr'): v0=[0.]*5; sg=[2,1.5,.7,2,2]; pen=[90,55,6,150,150]
        elif t=='p': v0=[0.]*2; sg=[1,1]; pen=[12,8]
        else: v0=[0.]*8; sg=[1.5]*8; pen=[30]*8
        def val(v):
            if k=='c' and v[2]<5: return -9
            try: F=facce(v)
            except Exception: return -9
            if not F: return -9
            r=rast(F); a=area0; fuori=(r&~al2).sum(); nuovo=(r&al&~cop).sum()
            return score(F,G,H)*(1. if k!='I' else 1.5)-1.6*fuori/a+1.6*nuovo/a-.05*sum(((x-y)/p)**2 for x,y,p in zip(v,v0,pen))
        area0=max(60,rast(facce(v0)).sum()); v=v0[:]; b0=val(v)
        if t in('gl','gr'):   # prima lungo il colmo: di solito e' piu' corto
            q=facce(v)[-1]; (Z_,A_)=(q[2],q[1]) if t=='gl' else (q[2],q[3]); u=np.array([Z_[0]-A_[0],Z_[1]-A_[1]]); best=(b0,v)
            for q in np.arange(-.5,.3,.04):
                for dy in range(-16,42,3):
                    w=[q*u[0],q*u[1]+dy,0.,0.,0.]; x=val(w)
                    if x>best[0]: best=(x,w)
            v=best[1]
            b1=val(v); q=facce(v); r0=rast(q); Zp=q[-1][2] if t=='gl' else q[-1][2]; B0=np.array([q[-1][2][0]*0+0.,0.])   # falda dietro il colmo: dove finisce la gronda lontana
            d_=1 if t=='gr' else -1
            base_=(b1,v); Bx,By=dietro_B(base,d,o,S0,t)
            for ax in range(4,84,5):
                for ay in range(-14,60,5):
                    w=v[:3]+[Zp[0]+d_*ax-Bx,Zp[1]+ay-By]; x=val(w)
                    if x>base_[0]+.004:
                        F=facce(w); nn=rast(F)&~r0; 
                        if (nn&cop&(hmap(F)>H)).sum()<40: base_=(x,w)   # non deve coprire cupole o torri vicine
            v=base_[1]
        v,b=cerca(val,v,sg,(4,2,1,.5) if k!='I' else (8,4,2,1,.5))
        if b<b0+.004: continue
        if k=='c': out[i]=['c']+[round(x,2) for x in v]
        else: d['z']=[round(x,2) for x in v]; out[i]=base+[d]
    for l in AGG.get(n,[]): out.append([l[0]]+[float(x) for x in l[1:]])
    return out
if __name__=='__main__':
    import sys,pickle; from multiprocessing import Pool; from lista import N
    f=QUI+'/snap.pkl'; S=pickle.load(open(f,'rb')); ns=[n for n in(sys.argv[1:] or N) if n!='mercato']
    with Pool() as p: rs=p.starmap(snap2,[(n,S[n][1]) for n in ns],chunksize=1)
    S2=dict(S)
    for n,x in zip(ns,rs): S2[n]=(S[n][0],x)
    pickle.dump(S2,open(QUI+'/snap2.pkl','wb')); print('fatti',len(ns))
