import numpy as np, sys
from PIL import Image, ImageFilter
from scipy import ndimage
from skimage import measure
T='/home/claude/europaart/terrain/'
out=[]; dbg=[]
for n in ['01','02','03','04','05','06','07','08','09','10','11']:
    im=Image.open(T+'estate_fiume_'+n+'.png').convert('RGBA'); a=np.array(im).astype(float); H,W=a.shape[:2]
    r,g,b,al=a[...,0],a[...,1],a[...,2],a[...,3]
    s=ndimage.gaussian_filter(b-r,1.5)
    inside=al>250
    from skimage.filters import threshold_otsu
    th=threshold_otsu(s[inside]); wm=(s>th)&inside
    wm=ndimage.binary_opening(wm,iterations=2); wm=ndimage.binary_fill_holes(wm)
    lab,nl=ndimage.label(wm)
    if nl>1:
        sz=ndimage.sum(wm,lab,range(1,nl+1)); wm=np.isin(lab,[i+1 for i,z in enumerate(sz) if z>=0.15*sz.max()])
    v=wm.astype(float)*255
    # estende i valori fuori dall'esagono col pixel interno piu' vicino
    idx=ndimage.distance_transform_edt(~inside,return_distances=False,return_indices=True)
    v=v[idx[0],idx[1]]
    v=ndimage.gaussian_filter(v,3)
    cs=measure.find_contours(v,150)
    inner=ndimage.binary_erosion(inside,iterations=2)
    lines=[]
    for c in cs:
        # spezza dove esce dall'esagono
        cur=[]
        for (y,x) in c:
            yi,xi=int(round(y)),int(round(x))
            ok=0<=yi<H and 0<=xi<W and inner[yi,xi]
            if ok: cur.append((x/W,1-y/H))
            else:
                if len(cur)>6: lines.append(cur)
                cur=[]
        if len(cur)>6: lines.append(cur)
    res=[]
    for L in lines:
        P=np.array(L)
        # leviga e ricampiona ogni ~1.5% della larghezza
        k=5
        if len(P)>2*k:
            Q=P.copy()
            for i in range(len(P)):
                lo,hi=max(0,i-k),min(len(P),i+k+1); Q[i]=P[lo:hi].mean(0)
            Q[0]=P[0]; Q[-1]=P[-1]; P=Q
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        if d[-1]<0.05: continue
        m=max(2,int(d[-1]/0.015)); t=np.linspace(0,d[-1],m+1)
        R=np.c_[np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])]
        # acqua a sinistra del verso della linea (per spostare l'ondina verso l'acqua)
        cnt=0
        for i in range(1,len(R)):
            d=R[i]-R[i-1]; nl=np.array([-d[1],d[0]]); nl/=np.hypot(*nl)+1e-9; q=(R[i]+R[i-1])/2+nl*0.03
            xi,yi=int(q[0]*W),int((1-q[1])*H)
            if 0<=xi<W and 0<=yi<H: cnt+=1 if wm[yi,xi] else -1
        if cnt<0: R=R[::-1]
        # prolunga gli estremi fino al bordo dell'esagono (i pezzi vicini si saldano)
        def ext(p,d):
            d=d/(np.hypot(*d)+1e-9); pts=[]
            for k in range(1,12):
                q=p+d*0.006*k; xi,yi=int(q[0]*W),int((1-q[1])*H)
                if not(0<=xi<W and 0<=yi<H) or al[yi,xi]<128: break
                pts.append(q)
            return pts
        a0=ext(R[0],R[0]-R[min(3,len(R)-1)]); a1=ext(R[-1],R[-1]-R[max(-4,-len(R))])
        R=np.vstack([np.array(a0[::-1]).reshape(-1,2),R,np.array(a1).reshape(-1,2)])
        res.append(R)
    out.append((n,res))
    dbg.append((im,res))
with open(sys.argv[1] if len(sys.argv)>1 else 'river_banks.txt','w') as f:
    f.write('# rive dei pezzi di fiume: linee del bordo acqua/terra in coordinate della tessera (x 0..1 da sinistra, y 0..1 dal basso); generato da tools/make_river_banks.py\n')
    for n,res in out:
        for R in res: f.write(n+' '+' '.join('%.3f,%.3f'%(x,y) for x,y in R)+'\n')
c=Image.new('RGB',(198*11*2,228*2),'white')
from PIL import ImageDraw
for i,(im,res) in enumerate(dbg):
    t=im.resize((396,456)); c.paste(t,(i*396,0),t); d=ImageDraw.Draw(c)
    for R in res: d.line([(i*396+x*396,(1-y)*456) for x,y in R],fill=(255,255,255),width=2)
c.save('river_banks_debug.png')
