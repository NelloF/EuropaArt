# ritaglia le statue segnate in statue.txt, ridipinge cio' che hanno dietro e le mette su un quad in piedi
from geo import *
G=4  # tutto a 1024x1800
def leggi_statue():
    O={}; R={}
    for f in glob.glob(QUI+'/fogli/*.json'): O.update(json.load(open(f)))
    for ln in open(QUI+'/statue.txt'):
        if ln[0]!='@': continue
        n,r=ln[1:].strip().split(' ',1); ox,oy,K,y0=O[n]
        R[n]=[((float(a)-ox)/K,(float(b)-ox)/K,(float(c)-oy)/K+y0,(float(d)-oy)/K+y0) for a,b,c,d in(q.split() for q in r.split(';'))]
    return R
ST=leggi_statue()
def ritaglia(A,box,prior=None):   # A: RGBA uint8 a G volte; ritorna maschera piena (bool) della figura
    x0,x1,y0,y1=[v*G for v in box]; m=int(3.5*G); X0,X1,Y0,Y1=[int(round(v)) for v in(max(0,x0-m),min(A.shape[1],x1+m),max(0,y0-m),min(A.shape[0],y1+2*G))]
    C=A[Y0:Y1,X0:X1]; al=C[...,3:]/255.; rgb=(C[...,:3]*al+np.array([255,0,255])*(1-al)).astype(np.uint8)
    H,W=C.shape[:2]; yy,xx=np.mgrid[0:H,0:W]; u=(xx+X0-(x0+x1)/2)/((x1-x0)/2); v=(yy+Y0-y0)/(y1-y0)
    g=np.full((H,W),cv2.GC_BGD,np.uint8); dentro=(np.abs(u)<1.08)&(v>-.05)&(v<=1.); g[dentro]=cv2.GC_PR_BGD
    if prior is not None:
        p=prior[Y0:Y1,X0:X1]; k=np.ones((3,3),np.uint8); g[p&dentro]=cv2.GC_PR_FGD; e=cv2.erode(p.astype(np.uint8),k,iterations=5)>0; g[e&dentro]=cv2.GC_FGD; d=cv2.dilate(p.astype(np.uint8),k,iterations=6)>0; g[~d]=cv2.GC_BGD
    else:
        g[(np.abs(u)<.6)&(v>.08)&(v<=1)]=cv2.GC_PR_FGD; g[(np.abs(u)<.16)&(v>.22)&(v<=1)]=cv2.GC_FGD
    g[C[...,3]<100]=cv2.GC_BGD
    try: cv2.grabCut(rgb,g,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK); f=((g==1)|(g==3))
    except cv2.error: f=(g==3)|(g==1)
    f=f.astype(np.uint8)
    if prior is not None: f|=cv2.erode(p.astype(np.uint8),k,iterations=2)
    # generoso: meglio un filo di tetto in piu' che una testa in meno
    P=np.pad(f,24); P=cv2.morphologyEx(P,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17))); f=P[24:-24,24:-24].copy(); f[C[...,3]<100]=0; n,l,st,_=cv2.connectedComponentsWithStats(f)
    c=l[:, W//2-int((x1-x0)*.2):W//2+int((x1-x0)*.2)+1]; ids=[i for i in np.unique(c) if i and st[i][4]>20]
    gr=max(ids,key=lambda i:st[i][4]) if ids else 0
    if gr:   # tiene anche i pezzi staccati in colonna sopra la figura (teste, croci)
        g0,g1=st[gr][0]-4,st[gr][0]+st[gr][2]+4; f=np.isin(l,[gr]+[i for i in range(1,n) if st[i][4]>60 and st[i][0]>=g0 and st[i][0]+st[i][2]<=g1])
        f=cv2.dilate(f.astype(np.uint8),np.ones((3,3),np.uint8),iterations=2)>0; f&=(C[...,3]>=100)&(v<=1.02)
    else: f=f>0
    o=np.zeros(A.shape[:2],bool); o[Y0:Y1,X0:X1]=f; return o
def fai_statue(n,img,m,box,priors=None):
    """img PIL RGBA originale; m = M con le facce di base; ritorna (img nuova, alpha 256x450, [quad], maschere)"""
    w0=img.width; k=w0//256; A=np.array(img.resize((256*G,450*G),Image.LANCZOS)); base=A.copy()
    ID,PL=m.mappa((450,256)); cop=cv2.resize((ID>=0).astype(np.uint8),(256*G,450*G),interpolation=cv2.INTER_NEAREST)>0
    nb=[]
    for b in box:   # se sotto la base non c'e' subito la casa, prende anche il piedistallo
        xm=int(min(255,max(0,(b[0]+b[1])/2))); y=int(b[3]); d=0
        while d<12 and y+d<449 and not (ID[y+d,max(0,xm-1):xm+2]>=0).any(): d+=1
        nb.append((b[0],b[1],b[2],b[3]+(d+.5 if 0<d<12 else 0)))
    box=nb
    M_=[ritaglia(A,b,None if priors is None else priors[i]) for i,b in enumerate(box)]
    tut=np.any(M_,0); buco=cv2.dilate(tut.astype(np.uint8),np.ones((3,3),np.uint8),iterations=5)>0
    # non ridipingere sotto la base: li' c'e' il piedistallo
    giu=np.zeros_like(buco)
    for b in box: X0,X1=int((b[0]-4)*G),int((b[1]+4)*G); giu[int(b[3]*G)+1:int((b[3]+6)*G),max(0,X0):X1]=True
    buco&=~giu; buco&=A[...,3]>8
    pien=A[...,3]>200; rgb=A[...,:3].copy()
    buco2=np.zeros_like(buco); dentro=np.zeros_like(buco); vuoto=buco|~pien; fonte=rgb.copy()      # riga per riga: si specchiano le tegole a sinistra e a destra della figura
    for y in np.nonzero(buco.any(1))[0]:
        r=np.nonzero(buco[y])[0]
        for t in np.split(r,np.nonzero(np.diff(r)>1)[0]+1):
            a_,b_=t[0]-1,t[-1]+1; L=np.clip(2*a_-t,0,256*G-1); D_=np.clip(2*b_-t,0,256*G-1); wl=(b_-t)/(b_-a_)*(~vuoto[y,L]); wr=(t-a_)/(b_-a_)*(~vuoto[y,D_])
            dentro[y,t]=(~vuoto[y,L])&(~vuoto[y,D_])   # casa da tutti e due i lati: si richiude
            wl=np.where(wl>0,np.clip((wl-.5)*4+.5,.02,1),0); wr=np.where(wr>0,np.clip((wr-.5)*4+.5,.02,1),0); w=wl+wr; ok=w>0
            rgb[y,t[ok]]=((fonte[y,L]*wl[:,None]+fonte[y,D_]*wr[:,None])[ok]/w[ok,None]).astype(np.uint8); buco2[y,t[~ok]]=True
    ys,xs=np.nonzero(buco2)
    if len(ys):
        a,b_,c,d=max(0,ys.min()-40),ys.max()+40,max(0,xs.min()-40),xs.max()+40; rgb[a:b_,c:d]=cv2.inpaint(rgb[a:b_,c:d].copy(),((buco2|(~pien&~buco))[a:b_,c:d]).astype(np.uint8),5,cv2.INPAINT_TELEA)
    base[...,:3]=np.where(buco[...,None],rgb,base[...,:3])
    base[...,3]=np.where(buco,np.where(cop|dentro,255,0),A[...,3])
    nc,lc,sc,_=cv2.connectedComponentsWithStats((base[...,3]>60).astype(np.uint8))   # briciole rimaste in aria
    for i in range(1,nc):
        if sc[i][4]<260*G and cv2.dilate((lc==i).astype(np.uint8),np.ones((9,9),np.uint8))[tut].any(): base[...,3][cv2.dilate((lc==i).astype(np.uint8),np.ones((5,5),np.uint8))>0]=0
    # le figure ritagliate vanno nella fascia vuota sotto la casa (o sopra)
    occ=(base[...,3]>0)|(A[...,3]>0); quad=[]; cx=2*G; cy=None; righe=np.nonzero(~occ.any(1))[0]; sotto=righe[righe>300*G]; sopra=righe[righe<200*G]
    fas=[[int(s.min())+2*G,int(s.max())] for s in(sotto,sopra) if len(s)]; hr=0
    for b,f in zip(box,M_):
        ys,xs=np.nonzero(f)
        if len(ys)<60: continue
        x0,x1,y0,y1=[int(v) for v in(xs.min()//G*G-G,(xs.max()//G+2)*G,ys.min()//G*G-G,(ys.max()//G+1)*G)]; w,h=x1-x0,y1-y0
        if cx+w+G>256*G: cx=2*G; fas[0][0]+=hr+2*G; hr=0
        while fas and fas[0][0]+h>fas[0][1]: fas.pop(0); cx=2*G; hr=0
        if not fas: raise Exception(n+': atlante pieno')
        u,v=cx,fas[0][0]//G*G; C=A[y0:y1,x0:x1].copy(); fa=cv2.GaussianBlur(f[y0:y1,x0:x1].astype(np.float32),(0,0),1.6); C[...,3]=np.minimum(C[...,3],np.clip(fa*1.0,0,1)*255)
        # colore pieno anche fuori dal bordo, cosi' non resta l'alone del tetto
        d=cv2.erode(f[y0:y1,x0:x1].astype(np.uint8),np.ones((3,3),np.uint8),iterations=1); 
        if d.any(): C[...,:3]=cv2.inpaint(C[...,:3].copy(),(1-d).astype(np.uint8),3,cv2.INPAINT_TELEA) if d.mean()<.98 else C[...,:3]
        ori=A[y0:y1,x0:x1,:3]; C[...,:3]=np.where(d[...,None]>0,ori,C[...,:3])
        base[v:v+h,u:u+w]=C; cx+=w+2*G; hr=max(hr,h)
        # appoggio: la faccia della casa subito sotto la base
        xm=min(255,max(0,int((x0+x1)/2/G))); yb=y1/G; hh=None
        for q in range(int(yb),min(449,int(yb)+30)):
            for dx in(0,-1,1,-3,3):
                if 0<=xm+dx<256 and ID[q,xm+dx]>=0: hh=q+.5+float(PL[ID[q,xm+dx]]@np.array([xm+dx+.5,q+.5,1])); break
            if hh is not None: break
        if hh is None: hh=yb
        for q in getattr(m,'pia',[]):   # pianta.txt: altezza a terra imposta
            if b[0]-1<=q[0]<=b[1]+1 and b[2]-1<=q[1]<=b[3]+1: hh=q[2]-1.2
        hh+=1.2; X0,X1,Y0,Y1=x0/G,x1/G,y0/G,y1/G   # un soffio davanti, per non sfarfallare col tetto
        quad.append([[X0,Y1,hh-Y1],[X1,Y1,hh-Y1],[X1,Y0,hh-Y0],[X0,Y0,hh-Y0],[u/G-X0,v/G-Y0]])
    o=Image.fromarray(base).resize(img.size,Image.LANCZOS) if w0!=256*G else Image.fromarray(base)
    # fuori dai punti toccati resta l'originale, pixel per pixel
    toc=cv2.dilate((np.abs(base.astype(int)-A).max(2)>0).astype(np.uint8),np.ones((2*G+1,)*2,np.uint8)); toc=np.array(Image.fromarray(toc*255).resize(img.size,Image.BOX))>0
    N_=np.array(img); N_[toc]=np.array(o)[toc]; o=Image.fromarray(N_)
    ca=np.array(o.getchannel('A').resize((256,450),Image.BOX) if w0!=256 else o.getchannel('A')).copy()
    for q in quad: u,v=q[4]; ca[int(q[3][1]+v)-1:int(q[0][1]+v)+2,int(q[0][0]+u)-1:int(q[1][0]+u)+2]=0
    return o,ca,quad,M_
def prova(n):
    from pickle import load
    S=load(open(QUI+'/snap2.pkl','rb')); m=compila(n,S[n][1],False); return fai_statue(n,apri(n),m,ST[n])
if __name__=='__main__':
    import sys
    from multiprocessing import Pool
    ns=sys.argv[2:] or list(ST); 
    with Pool(2) as p: R=p.map(prova,ns)
    T=[]
    for n,(o,ca,qu,M_) in zip(ns,R):
        a=apri(n).resize((512,900)); b=np.array(a); 
        for f in M_: e=cv2.morphologyEx(cv2.resize(f.astype(np.uint8),(512,900)),cv2.MORPH_GRADIENT,np.ones((2,2),np.uint8))>0; b[e]=(0,255,60,255)
        t=Image.new('RGBA',(1024,760),(120,140,150,255)); t.alpha_composite(Image.fromarray(b).crop((0,90,512,850))); t.alpha_composite(o.resize((512,900)).crop((0,90,512,850)),(512,0)); T.append(t.convert('RGB'))
    for i in range(0,len(T),4):
        O=Image.new('RGB',(2048,1520)); [O.paste(t,(j%2*1024,j//2*760)) for j,t in enumerate(T[i:i+4])]; O.save(f'{sys.argv[1]}{i//4}.png')
    print(len(T))
