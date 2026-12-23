# fortezza a stella (7 esagoni): sei punte (NE E SE SO O NO), ognuna con mesh sana e mesh rotta (breccia vera). Coordinate lette sul disegno:
# u = 1/100 della larghezza di objects/fortezza_fiore.png (960x713), y in giu', h = altezza nelle stesse unita' (a 50 gradi il punto cade sul pixel x,y).
import json,math,os,numpy as np,cv2
from raddrizza import ritocca
OR=os.path.dirname(os.path.abspath(__file__))+'/orig/'   # immagini di partenza, prima del ritocco (.orig = PNG: con .png il gioco le scaricherebbe)
from PIL import Image
O='/home/claude/europaart/objects/'
KX=3.75; KY=KX*.0062/.005587; Y0=300-600/15.36*KY; H=7.4; HF=5.1   # tela 256x450 (il gioco disegna il forte un po' piu' alto che largo); H = cima del muro, HF = pavimento
NOMI=['NE','E','SE','SW','W','NW']
# contorno: 18 vertici in senso orario dalla tacca in alto; T = bordo esterno in cima, I = bordo interno in cima, B = piede a terra
T=[(50,17),(58.4,11.5),(67.2,16.8),(67.2,23.1),(76.3,27.8),(76.3,36.2),(67.3,42.2),(67.3,49),(58.4,54.1),(50,48.9),(41.4,54.1),(32.2,49.2),(32.2,42),(23,36.3),(22.8,27.6),(32.2,23.1),(32.2,16.6),(41.1,11.5)]
I=[(50,19.3),(58.4,14),(64.7,17.5),(64.7,24.3),(73.8,29.3),(73.8,35),(64.7,40.6),(64.7,47.6),(58.5,51.2),(50,46.2),(41.3,51.2),(34.8,47.6),(34.8,40.7),(25.6,35),(25.6,29.9),(34.8,24.4),(34.8,17.6),(41.2,14)]
B=[(50,18.3),(60,12.2),(70.1,18.3),(70.1,27.9),(80.2,34.1),(80.2,43.7),(70.1,49.9),(70.1,59.4),(60,65.8),(50,59.2),(39.8,65.8),(29.6,59.4),(29.6,49.8),(19.6,43.9),(19.6,34.1),(29.9,27.9),(29.9,18.3),(40,12.2)]
VISTI=[2,4,5,6,7,8,9,10,11,12,13,15]        # lati (dal vertice i al successivo) la cui parete esterna si vede; gli altri guardano dall'altra parte
# brecce: per ogni lato punti (t lungo il lato, quanto manca dalla cima)
ROTTO={0:[(0,.4),(.2,.7),(.6,1),(.72,.1),(1,0)],1:[(0,0),(.24,.1),(.36,2),(.5,3.2),(.68,3.2),(.78,1),(.84,0),(1,0)],2:[(0,0),(.75,.2),(1,0)],
 3:[(0,0),(.25,.1),(.32,1.1),(.55,1),(.7,.4),(1,.2)],4:[(0,.2),(.5,.4),(1,0)],5:[(0,0),(.55,.1),(.62,2),(.9,2),(.95,.2),(1,0)],
 6:[(0,0),(.45,.2),(.55,1.8),(1,2)],7:[(0,2),(.38,2.2),(.46,4.8),(.72,5.2),(.8,.6),(1,0)],8:[(0,0),(.55,.2),(.62,1),(.72,.2),(1,0)],
 9:[(0,0),(.6,.1),(.68,3),(.8,4.1),(1,4.2)],10:[(0,4.2),(.28,3.8),(.38,.4),(1,.1)],11:[(0,.1),(.25,.3),(.33,1.7),(.52,1.7),(.6,.1),(1,0)],
 12:[(0,0),(.17,.2),(.24,3.4),(.4,3.4),(.47,.2),(.8,.3),(.87,1.4),(1,2)],13:[(0,2.2),(.42,2),(.5,.2),(1,0)],14:[(0,0),(.28,.2),(.36,2.6),(.62,3),(.74,.4),(1,0)],
 15:[(0,0),(.5,.4),(1,.2)],16:[(0,.3),(.3,1),(.6,1),(.68,0),(1,0)],17:[(0,0),(.5,0),(.6,2.2),(.9,2.4),(1,.6)]}
def sporge(i):   # dietro la cima sporge un filo, per i sassi che superano il bordo (stesso valore per i due lati dell'angolo: niente fessure)
    a=(i-1)%18; v=[0.,0.]
    if a in VISTI or i in VISTI: return v
    for p,q in((a,i),(i,(i+1)%18)):
        n=(T[q][1]-T[p][1],T[p][0]-T[q][0]); l=math.hypot(*n); v=[v[0]+n[0]/l*.55,v[1]+n[1]/l*.55]
    return v
def punta(k,rotto,parte=None):   # parte: 'muri' o 'pavimento' (per il gioco)
    F=[]; G=[]; ad=lambda *p:F.append([tuple(map(float,q)) for q in p]); L=lambda a,b,t:(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t); C=(50,34.6)
    for i in range(3*k,3*k+3):
        j=(i+1)%18; pr=ROTTO[i] if rotto else [(0,0),(1,0)]; S=[]
        for t,g in pr:
            h=H-g; bo,to,io=L(B[i],B[j],t),L(T[i],T[j],t),L(I[i],I[j],t); q=h/H; gb,gt=bo[1],to[1]+H   # scarpa: tra piede e cima
            n=L(sporge(i),sporge(j),t); o=(bo[0]+(to[0]-bo[0])*q,gb+(gt-gb)*q-h,h); S.append(((bo[0],bo[1],0),(o[0]+n[0],o[1]+n[1],h),(io[0],io[1]+g,h),(io[0],io[1]+H-HF,HF)))
        for a,b in zip(S,S[1:]):
            if i in VISTI: ad(a[0],b[0],b[1],a[1])
            ad(a[1],b[1],b[2],a[2])
            if abs(a[2][2]-HF)>.05 or abs(b[2][2]-HF)>.05: ad(a[2],b[2],b[3],a[3])
        G.append([(float(I[i][0]),I[i][1]+H-HF,HF),(float(I[j][0]),I[j][1]+H-HF,HF),(float(C[0]),C[1],HF)])
        if rotto and i in VISTI and i not in(2,15):   # macerie cadute fuori: stese a terra davanti al muro
            m=(B[j][1]-B[i][1],-(B[j][0]-B[i][0])); l=math.hypot(*m); m=(m[0]/l*3,m[1]/l*3)
            ad((*B[i],0),(*B[j],0),(B[j][0]+m[0],B[j][1]+m[1],0),(B[i][0]+m[0],B[i][1]+m[1],0))
    def giro(cx,g,A,n=6):   # corpi tondi: anelli (raggio, y del centro)
        an=[math.radians(-90+180*q/n) for q in range(n+1)]; Q=lambda q,a:(cx+q[0]*math.sin(a),q[1]+q[0]*.42*math.cos(a),g-q[1])
        for q,w in zip(A,A[1:]):
            for a,b in zip(an,an[1:]): f=[Q(q,a),Q(q,b),Q(w,b),Q(w,a)]; ad(*(f[:3] if w[0]<.1 else f))
    if NOMI[k]=='NW': giro(32.8,25,[(2.5,17.6),(2.2,17),(2.2,14.7),(2.9,13.9),(1.6,12.1),(.45,10.6),(0,9.8)])   # torretta
    if NOMI[k]=='E':
        for x,y0,y1 in((67.5,30.2,27.3),(70.2,31.8,29)) if not rotto else((66.8,30.2,27.2),(69.6,31.9,28.9)): giro(x,y0+HF,[(1.55,y0),(1.6,y1),(0,y1)])   # barili
    F=F if parte=='muri' else G if parte=='pavimento' else F+G
    return [[round(v,2) for x,y,h in f for v in(128+(x-50)*KX,Y0+y*KY,h*KY)] for f in F]
# confini tra le punte nell'immagine: centro, tacca interna, tacca esterna, piede, fuori
RAGGI=[[(50,19.3),(50,17),(50,5)],[(64.7,24.3),(67.2,23.1),(70.6,24.9),(92,15)],[(64.7,40.6),(67.3,42.2),(70.1,49.9),(92,57)],[(50,46.2),(50,59.2),(50,74)],[(34.8,40.7),(32.2,42),(29.6,49.8),(8,57)],[(34.8,24.4),(32.2,23.1),(29.2,24.3),(8,15)]]
FUORI=[[(100,0)],[(100,30)],[(100,74)],[(0,74)],[(0,30)],[(0,0)]]
def zona(k): return [(50,34.6)]+RAGGI[k]+FUORI[k]+RAGGI[(k+1)%6][::-1]
def immagini(s):   # (intera, tutta rotta) RGBA 960x713
    suf='_neve' if s=='inverno' else ''; A=Image.open(OR+'fortezza_fiore'+suf+'.orig').convert('RGBA'); R=np.array(Image.open(OR+'fortezza_fiore_rotto.orig').convert('RGBA'))
    if suf:   # manca la versione tutta rotta con la neve: si rimette insieme dai sei pezzi
        bb={'E':(919,331),'SE':(732,603),'SW':(307,601),'W':(281,333),'NW':(407,144),'NE':(734,174)}; rgb=np.array(A)[...,:3].copy()
        for k,(x,y) in bb.items():
            d=np.array(Image.open(O+f'fortezza_fiore_d_{k}_neve.png').convert('RGBA')); x=round(x*.625); y=round(y*.625); h=min(d.shape[0],713-y); w=min(d.shape[1],960-x); d=d[:h,:w]; a=np.clip(d[...,3:]/200.,0,1); z=rgb[y:y+h,x:x+w]; z[:]=(z*(1-a)+d[...,:3]*a).astype(np.uint8)
        R[...,:3]=rgb
    return ritocca(A,T,B),ritocca(Image.fromarray(R),T,B)
def su_tela(im,w=768):
    k=w/256; c=Image.new('RGBA',(w,round(450*k))); t=im.resize((round(100*KX*k),round(713/9.6*KY*k)),Image.LANCZOS); x=round((128-50*KX)*k); y=round(Y0*k); c.paste(t.crop((-x,0,-x+w,t.height)),(0,y)); return c
def viewer(OUT):
    sett=[{'nome':n,'sano':punta(k,0),'rotto':punta(k,1),'zona':[[round(128+(x-50)*KX,1),round(Y0+y*KY,1)] for x,y in zona(k)]} for k,n in enumerate(NOMI)]
    for s in('estate','inverno'):
        a,r=map(su_tela,immagini(s)); o=Image.new('RGBA',(a.width*2+4,a.height)); o.paste(a,(0,0)); o.paste(r,(a.width+4,0)); o.save(OUT+f'fortezza_{s}.webp',quality=92,exact=True)
        json.dump([o.width,{'nome':'fortezza','x':0,'w':a.width,'h':a.height,'xr':a.width+4,'terra':1,'piano':round(HF*KY,2),'suolo':round(3.75/.0858/140,4),'facce':[f for q in sett for f in q['sano']],'sett':sett}],open(OUT+f'fortezza_{s}.json','w'),separators=(',',':'))
    return {'stile':'fortezza','case':[{'nome':'fortezza','tri':sum(len(f)//3-2 for q in sett for f in q['sano'])}]}
def gioco():   # bmesh/fortezza.txt: @NE muri sani, @NE_r muri rotti, @NE_p pavimento (contorno I0 I1 centro I2 I3); objects/fortezza_fiore_rotto_neve.png
    g=lambda f:' '.join('%g'%v for v in f); L=['# piano %g'%round(HF*KY,3)]
    for k,n in enumerate(NOMI):
        for t,F in(('',punta(k,0,'muri')),('_r',punta(k,1,'muri')),('_p',punta(k,0,'pavimento'))): L+=['@'+n+t]+[g(f) for f in F]
    open('/home/claude/europaart/bmesh/fortezza.txt','w').write('\n'.join(L[1:])+'\n'); e,i=immagini('estate'),immagini('inverno'); [q.save(O+n+'.png') for q,n in((e[0],'fortezza_fiore'),(e[1],'fortezza_fiore_rotto'),(i[0],'fortezza_fiore_neve'),(i[1],'fortezza_fiore_rotto_neve'))]; print(L[0],'Y0',Y0,'KX',KX,'KY',KY)
if __name__=='__main__':
    gioco()
    OUT='/home/claude/case3d/viewer/d/'; i=[q for q in json.load(open(OUT+'indice.json')) if q['stile']!='fortezza']; i.append(viewer(OUT)); json.dump(i,open(OUT+'indice.json','w'),separators=(',',':'))
    n=[sum(len(f)//3-2 for f in punta(k,r)) for r in(0,1) for k in range(6)]; print('triangoli sani',sum(n[:6]),'rotti',sum(n[6:]))
    im=np.array(immagini('estate')[1].convert('RGB').resize((1920,1426))); b=np.array(immagini('estate')[0].convert('RGB').resize((1920,1426)))
    for g,r in((b,0),(im,1)):
        for k in range(6):
            for f in punta(k,r):
                p=np.array(f).reshape(-1,3); q=np.stack([((p[:,0]-128)/KX+50)*19.2,(p[:,1]-Y0)/KY*19.2],1); cv2.polylines(g,[np.round(q).astype(np.int32)],True,(0,255,80),1,cv2.LINE_AA)
    Image.fromarray(np.hstack([b[150:1340,300:1620],im[150:1340,300:1620]])).save('/tmp/fm.png')
