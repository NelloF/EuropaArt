# "fluidifica" leggero sulle immagini della fortezza: porta le linee dipinte (fascia di pietra, base, spigoli) sugli spigoli della mesh. Coordinate u come in fortezza.py.
import numpy as np,cv2
from scipy.interpolate import RBFInterpolator
from PIL import Image
def coppie(T,B):
    P=[]; L=lambda a,b,y:a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]); base=lambda a,b,x:a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
    ov=lambda x:base(B[13],B[12],x); es=lambda x:base(B[5],B[6],x)
    # distanze dalla base misurate sul colore (mattone / pietra), ogni 0.75: fascia di pietra e fondo del muro
    for x,d in((21.8,-2.15),(22.25,-2.23),(23,-2.45),(23.75,-2.41),(24.5,-2.42),(25.25,-2.42),(26,-2.36),(26.75,-2.29),(27.5,-2.2),(28.25,-2.05),(29,-1.96)): P.append((x,ov(x)+d,x,ov(x)-2.3))
    P.append((29.65,ov(29.65)-1.85,30.2,ov(30.2)-2.3))
    for x,d in((20.8,-.33),(22.25,-.33),(23.75,-.27),(25.25,-.3),(26.4,-.27),(27.5,-.08),(28.6,-.06)): P.append((x,ov(x)+d,x,ov(x)+.02))
    for x,d in((70.6,-2.13),(71.15,-2.28),(71.9,-2.34),(72.65,-2.38),(73.4,-2.38),(74.15,-2.41),(74.9,-2.45),(75.65,-2.45),(76.4,-2.45),(77.15,-2.34),(77.9,-2.08)): P.append((x,es(x)+d,x,es(x)-2.35))
    P.append((69.95,es(69.95)-1.95,69.45,es(69.45)-2.35))
    for x,d in((70.6,-.23),(72.3,-.23),(74.2,-.27),(76,-.28),(77.6,-.18),(79.2,-.2)): P.append((x,es(x)+d,x,es(x)+.02))
    # spigoli davanti: scarto misurato della linea luce/ombra; fondo dei muri davanti
    for i,O in((8,((56.9,-.35),(57.7,-.35),(58.5,-.4),(59.3,-.36),(60.1,-.37),(60.9,-.37),(61.7,-.38),(62.5,-.38),(63.3,-.38),(64.1,-.29),(64.9,-.09))),(10,((56.9,.34),(57.7,.34),(58.5,.35),(59.3,.35),(60.1,.36),(60.9,.33),(61.7,.27),(62.5,.27),(63.3,.26),(64.1,.18)))):
        for y,d in O: P.append((L(T[i],B[i],y)+d,y,L(T[i],B[i],y),y))
    for a,b,O in((9,10,((49.4,-.3),(47.7,-.33),(45.8,-.33),(44,-.29),(42.1,-.26),(40.7,-.18))),(7,8,((68.8,-.14),(66.9,-.27),(65,-.23),(63.2,-.32),(61.3,-.26))),(8,9,((57.8,-.05),(55.5,-.1),(53.2,-.1),(51.2,-.07)))):
        for x,d in O: y=base(B[a],B[b],x); P.append((x,y+d,x,y+.02))
    for x,y in((31.1,45),(30.6,46),(30.1,47.1)): P.append((x,y,L(T[12],B[12],y),y))                 # spigoli tra le pareti laterali e i bastioni davanti
    for x,y in((68.6,45),(69.2,46.1),(69.7,47.2)): P.append((x,y,L(T[6],B[6],y),y))
    return P
def campo(T,B,w=960,h=713):
    P=np.array(coppie(T,B)); F=[]
    for q in T: F.append(q)
    for i in(5,6,7,8,9,10,11,12,13): F.append(B[i])
    F+=[(45.8,55.5),(54.2,55.5),(35.5,55.3),(64.3,55.3),(27.3,42.4),(72.5,42.4),(50,57.1),(36,53.5),(47,53),(53,53),(64,53.5),(26,39.8),(74,39.8)]+[(x,y) for x in(32.4,34,67.1,65.5) for y in(42.5,43.5,44.5,45.5,46.5,47.5,48.5)]   # feritoie e cordone: fermi
    for x in np.arange(0,101,5):
        for y in np.arange(0,75,5):
            if np.min(np.hypot(P[:,2]-x,P[:,3]-y))>3.2: F.append((x,y))
    F=np.array(F,float); src=np.vstack([P[:,:2],F]); dst=np.vstack([P[:,2:],F])
    r=RBFInterpolator(dst,src-dst,kernel='thin_plate_spline',smoothing=.002); yy,xx=np.mgrid[0:h:4,0:w:4]; q=np.stack([xx.ravel()/9.6,yy.ravel()/9.6],1); d=(r(q)*9.6).reshape(*xx.shape,2).astype(np.float32)
    print('spostamento massimo',round(float(np.hypot(P[:,2]-P[:,0],P[:,3]-P[:,1]).max()*9.6),1),'pixel su 960')
    D=cv2.warpAffine(d,np.float32([[4,0,0],[0,4,0]]),(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); Y,X=np.mgrid[0:h,0:w].astype(np.float32); return X+D[...,0],Y+D[...,1],np.hypot(D[...,0],D[...,1])>.03
_C={}
def ritocca(im,T,B):
    if 'c' not in _C: _C['c']=campo(T,B)
    mx,my,m=_C['c']; a=np.array(im).astype(np.float32); al=a[...,3:]/255; p=np.dstack([a[...,:3]*al,a[...,3]]); o=cv2.remap(p,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT); na=np.clip(o[...,3:],0,255)
    rgb=np.where(na>1,o[...,:3]/np.maximum(na/255,1e-3),a[...,:3]); o=np.dstack([np.clip(rgb,0,255),na]).round().astype(np.uint8); s=np.array(im); s[m]=o[m]; return Image.fromarray(s)
