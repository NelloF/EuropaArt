# statue e fontana delle piazze: base a scatola + un piano per la figura; vasca ottagonale con acqua e colonnina per la fontana.
# Coordinate = pixel dell'immagine in objects/; g = pixel a terra sotto al punto. Nella tela 256x450: immagine larga 100, centrata su x=128, bordo basso a y=300.
import math,json,os,numpy as np,cv2
from PIL import Image,ImageDraw
from geo import M,area,QUI
A='/home/claude/europaart/'; O=A+'objects/'
# figura: contorno del piedistallo in alto (sopra e' tutta statua) e sagome dei piedi; piano della figura x0 x1 y0 y1 g; scarto in pixel della copia ritagliata
F={'statua_cavallo':dict(box=(47,123,165,16.5,112,94,101.5),bordo=[(0,120),(22,113),(36,104),(51,96),(63,92.5),(87,100.5),(110,112)],piedi=[[(42,84),(40,99),(37.5,106),(34.5,110),(36,113.5),(42,113.5),(44,108),(45.5,100),(50,84)],[(72,86),(72,98),(68.5,104),(68.5,107.5),(74,108),(76.5,100),(80,86)],[(56,84),(56,93),(60,96.5),(66,94),(67,84)]],piano=(12,93,6,114,156),dy=165),
   'statua_piedi':dict(box=(56,128,165,24,113,86,114),bordo=[(0,118),(29,111.5),(42,104.5),(54,99),(68,104),(81,112),(100,120)],piedi=[[(42,92),(44,103),(39.5,110.5),(39.5,114),(45,114.5),(50.5,109),(53,104.5),(56,107),(57.5,112),(58.5,116),(62.5,117),(64.5,114.5),(63,110.5),(67,110.5),(69,108),(69.5,100),(72.5,92)]],piano=(12,90,6,118,155),dy=165)}
def rovine():   # montagnola: bordo a terra sul contorno del disegno, anello a mezza altezza, cima. Unita' = 1/100 della larghezza
    su=[(2,46),(12,31),(26,22),(45,10),(64,14),(80,24),(92,33),(98,45)]; giu=[(97,56),(86,67),(70,74),(50,76.5),(28,72),(12,64),(3,55)]; b=su+giu; C=(49,45); sil=lambda x:float(np.interp(x,[p[0] for p in su],[p[1] for p in su]))
    anello=[]
    for (x,y),h in zip([(25,43),(38,27),(62,28),(75,44),(66,59),(48,62),(30,57)],(11,13,14,12,12,14,11)): h=min(h,y-sil(x)-1.5); anello.append((x,y-h,h))
    cima=(48,46-21,21.); B=[(x,y,0.) for x,y in b]; F=[]; nb,na=len(B),len(anello); g=lambda p:math.atan2(p[1]+p[2]-C[1],p[0]-C[0]); i=j=0
    vic=lambda p:min(range(na),key=lambda k:math.hypot(anello[k][0]-p[0],(anello[k][1]+anello[k][2]-p[1])*1.3)); q=[vic(p) for p in B]
    for k in range(nb):
        k2=(k+1)%nb; a,c=q[k],q[k2]; F.append([B[k],B[k2],anello[a]])
        while a!=c: a2=(a+1)%na; F.append([B[k2],anello[a2],anello[a]]); a=a2
    for k in range(na): F.append([anello[k],anello[(k+1)%na],cima])
    return [[(x*2.56,y*2.56,h*2.56) for x,y,h in (f if area(f)<0 else f[::-1])] for f in F]
def facce(n):
    if n.startswith('rovine'): return rovine()
    m=M(); ad=lambda f:m.add(f)
    if n in F:
        fx,fy,g,lx,ly,rx,ry=F[n]['box']; h=g-fy; f,l,r,b=(fx,fy,h),(lx,ly,h),(rx,ry,h),(lx+rx-fx,ly+ry-fy,h); q=lambda p:(p[0],p[1]+p[2],0.)
        for t in([l,f,q(f),q(l)],[f,r,q(r),q(f)],[l,f,r,b]): m.F.append(t if area(t)<0 else t[::-1])
    else:
        an=[math.radians(a) for a in(-90,-34,5,35,90,121,151,207,239)]
        R=lambda rx,ry,cy,h,cx=55:[(cx+rx*math.sin(a),cy+ry*math.cos(a),h) for a in an]
        def fascia(p,q):
            for i in range(len(p)): j=(i+1)%len(p); ad([p[i],p[j],q[j],q[i]])
        e=R(50,24.8,74,26.5); fascia([(x,y+26.5,0.) for x,y,h in e],e); i=R(40.5,18.5,73,26.5); fascia(e,i); w=R(40.5,18.5,82,17.5)
        for a in range(len(i)): b=(a+1)%len(i); t=[i[a],i[b],w[b],w[a]]; (m.F.append(t if area(t)<0 else t[::-1]) if math.cos(an[a])+math.cos(an[b])<-.1 else None)   # parete interna: solo il lato che guarda verso di noi
        m.F.append(w if area(w)<0 else w[::-1])
        a8=[math.radians(a) for a in(-90,-45,0,45,90)]; C=lambda r,s,cy:[(55.5+r*math.sin(a),cy+s*math.cos(a),90.5-cy) for a in a8]
        for p,q in((C(14,6,73),C(14,6,69)),(C(14,6,69),C(11.7,5.5,67)),(C(11.7,5.5,67),C(11.7,5.5,49.5)),(C(11.7,5.5,49.5),C(15,6.5,46.5)),(C(15,6.5,46.5),C(4,1.8,41))):
            for k in range(4): m.F.append([p[k],p[k+1],q[k+1],q[k]])
        k=C(15,6.5,46.5); d=[(110-0*x-0+0-(x+0)+1,2*46.5-y,h) for x,y,h in k]   # dietro del cappello
        t=C(4,1.8,41); d=[(111-x,93-y,h) for x,y,h in k]; e2=[(111-x,82-y,h) for x,y,h in t]
        for j in range(4): m.F.append([d[j],d[j+1],e2[j+1],e2[j]])
        m.F.append([(49,42,48.5),(62,42,48.5),(62,29,61.5),(49,29,61.5)])
    return m.F
def immagine(n):   # base ripulita + figura ritagliata piu' in basso
    a=np.array(Image.open(O+n+'.png').convert('RGBA')); H,W=a.shape[:2]; f=F[n]; S=8
    def ma(P): im=Image.new('L',(W*S,H*S)); d=ImageDraw.Draw(im); [d.polygon([(x*S,y*S) for x,y in p],fill=255) for p in P]; return np.array(im.resize((W,H),Image.BOX))/255.
    fig=ma([[(0,0)]+[(x,y-2.5) for x,y in f['bordo']]+[(W,0)]]+f['piedi']); fx,fy,_,lx,ly,rx,ry=f['box']; cima=ma([[(lx,ly),(fx,fy),(rx,ry),(lx+rx-fx,ly+ry-fy)]])
    dentro=ma([[(0,H)]+f['bordo'][:1]+f['bordo']+[(W,H)]])
    rgb=a[...,:3]; pi=(cv2.dilate((ma(f['piedi'])>.02).astype(np.uint8),np.ones((3,3),np.uint8))>0)|(a[...,3]<200); base=cv2.inpaint(rgb.copy(),(pi|(dentro<.95)).astype(np.uint8),4,cv2.INPAINT_TELEA)
    o=np.zeros((290,W,4),np.uint8); o[:H,:,:3]=np.where((dentro>.0)[...,None],base,base); ab=np.maximum(np.where(ma(f['piedi'])>0,255,a[...,3])*dentro,cima*255); o[:H,:,3]=ab
    x0,x1,y0,y1,_=f['piano']; g=a.copy(); al=a[...,3]*fig; g[...,3]=al; rr=cv2.inpaint(rgb.copy(),(fig<.95).astype(np.uint8),3,cv2.INPAINT_TELEA); g[...,:3]=np.where(fig[...,None]<.95,rr,rgb); o[y0+f['dy']:y1+f['dy']+1]=g[y0:y1+1]
    return Image.fromarray(o)
def tela(n):   # (facce nella tela 256x450, immagine PIL usata, altezza originale)
    im=Image.open(O+n+'.png'); W,H=im.size; k=100/W; X=lambda x:78+x*k; Y=lambda y:300-(H-y)*k
    L=[[round(v,2) for x,y,h in f for v in(X(x),Y(y),max(0,h*k))] for f in facce(n)]
    if n in F:
        x0,x1,y0,y1,g=F[n]['piano']; L.append([round(v,2) for x,y in((x0,y1),(x1,y1),(x1,y0),(x0,y0)) for v in(X(x),Y(y),(g-y)*k)]+[0,round(F[n]['dy']*k,3)]); im=immagine(n)
    return L,im,H*k
NOMI=['statua_cavallo','statua_piedi','statua_fontana','rovine_casa']
def gioco():
    for n in NOMI:
        L,im,_=tela(n); g=lambda v:'%g'%round(v,2)
        open(A+'bmesh/'+n+'.txt','w').write('\n'.join(['@'+n+(' img' if n in F else '')]+[('s %g %g '%tuple(f[-2:])+' '.join(map(g,f[:-2])) if len(f)%3 else ' '.join(map(g,f))) for f in L])+'\n')
        if n in F: im.save(O+n+'_3d.png')
def viewer(OUT):
  for s in('estate','inverno'):
    rec=[]; o=Image.new('RGBA',(516*len(NOMI),904)); idx=[]
    for i,n in enumerate(NOMI):
        L,im,hk=tela(n); im=Image.open(O+n+'_neve.png') if n=='rovine_casa' and s=='inverno' else im; c=Image.new('RGBA',(512,900)); t=im.convert('RGBA').resize((200,round(im.height*200/im.width)),Image.LANCZOS); c.paste(t,(156,round(600-hk*2))); o.paste(c,(i*516,0)); rec.append({'nome':n,'x':i*516,'w':512,'h':900,'facce':L}); idx.append({'nome':n,'tri':sum(len(f)//3-2 for f in L)})
    o.save(OUT+f'statue_{s}.webp',quality=92,exact=True); json.dump([o.width]+rec,open(OUT+f'statue_{s}.json','w'),separators=(',',':'))
  return {'stile':'statue','case':idx}
