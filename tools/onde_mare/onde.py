# Onde del mare in rilievo: dai tagli disegnati a mano (tagli.json, fatti col tool "Taglio del mare") ricava un quad per pezzo.
# pezzi_<stagione>.npy = quale pezzo c'e' in ogni punto del mare ripetuto (due esagoni, 388x672, 2 punti per pixel).
# Scrive terrain/<stagione>_onde.png (tutti i pezzi ritagliati, uno accanto all'altro) e la tabella C# in BattleScreen.Waves.Data.cs
import numpy as np,os,sys
from PIL import Image
from collections import deque
R=os.path.dirname(os.path.abspath(__file__))+'/../../'; PX,PY=194,168; TW,TH=388,672; NOMI=['inverno','primavera','estate','autunno']; CS=sys.argv[1] if len(sys.argv)>1 else None
MARI=[('mare','pezzi_','onde'),('mare_battaglia','pezzi_costa_','onde_costa')]   # mare aperto (battaglie navali) e mare di costa (citta', sbarchi): tagli.json e tagli_costa.json
def composito(s,mare,x0,y0,w,h):   # il mare ripetuto, in pixel
    t=Image.open(R+f'terrain/{s}_{mare}.png').convert('RGBA'); o=Image.new('RGBA',(w,h),(0,0,0,0))
    pad=260; big=Image.new('RGBA',(w+2*pad,h+2*pad))
    for j in range(int((y0-pad)//PY)-2,int((y0+h+pad)//PY)+2):
        for i in range(-6,7):
            X=PX*i+PX//2*j-x0+pad; Y=PY*j-y0+pad
            if -200<X<w+2*pad and -230<Y<h+2*pad:
                q=Image.new('RGBA',big.size); q.paste(t,(X,Y)); big=Image.alpha_composite(big,q)
    return np.array(big.crop((pad,pad,pad+w,pad+h)))
def canon(x,y):   # riduce al singolo esagono
    j=y//(PY*2); return (x-j*PX)%TW,y-j*PY*2
def pezzi(L):
    visto=np.zeros((PY*2,TW),bool); out=[]
    for sy in range(PY*2):
        for sx in range(TW):
            if visto[sy,sx]: continue
            k=L[sy,sx]; q=deque([(sx,sy)]); visto[sy,sx]=True; P=[]
            while q:
                x,y=q.popleft(); P.append((x,y))
                for a,b in((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if L[b%TH,a%TW]!=k: continue
                    u,v=canon(a,b)
                    if not visto[v,u]: visto[v,u]=True; q.append((a,b))
            if len(P)>200: out.append(np.array(P))
    return out
C=['// Generato da EuropaArt/tools/onde_mare/onde.py: non modificare a mano.','namespace Europa.View {','  public partial class BattleScreen {','    // per stagione (0 inverno, 1 primavera, 2 estate, 3 autunno; +4 = mare di costa): misure del foglio, poi per ogni pezzo: x y nel foglio, larghezza altezza, x y nella tessera (pixel), linea d\'appoggio (y a sinistra e a destra), esagoni vicini toccati (coppie i j)','    static readonly int[][] WaveSheet = { SHEET };','    static readonly float[][][] WavePieces = {']; SH=[]
for s,(mare,pz,nome) in [(s,m) for m in MARI for s in NOMI]:
    L=np.load(os.path.dirname(os.path.abspath(__file__))+f'/{pz}{s}.npy'); B=pezzi(L); G=[]
    for P in B:
        m=P.mean(0)/2; # riporta il pezzo vicino all'esagono centrale
        best=min(((PX*i+PX//2*j,PY*j) for j in range(-3,4) for i in range(-4,5)),key=lambda o:(m[0]+o[0]-99)**2+(m[1]+o[1]-114)**2); P=P+np.array(best)*2
        x0,y0=P.min(0)//2-2; x1,y1=(P.max(0)+1)//2+3; w,h=int(x1-x0),int(y1-y0); M=np.zeros((h*2,w*2),np.float32); M[P[:,1]-y0*2,P[:,0]-x0*2]=1; a=M.reshape(h,2,w,2).mean((1,3))
        # il bordo cresce di mezzo pixel, cosi' a visuale alta i pezzi si toccano senza fessure
        g=np.pad(a,1); a=np.maximum(a,.5*np.max([g[1:-1,:-2],g[1:-1,2:],g[:-2,1:-1],g[2:,1:-1]],0)*(a<1))
        im=composito(s,mare,int(x0),int(y0),w,h); im[...,3]=(a*255).round().astype(np.uint8)
        # linea d'appoggio: retta lungo il bordo basso
        xs=[];ys=[]
        for c in range(w):
            r=np.nonzero(a[:,c]>.5)[0]
            if len(r): xs.append(c+.5); ys.append(r[-1]+1.)
        xs,ys=np.array(xs),np.array(ys); mm,q=np.polyfit(xs,ys,1); mm=0. if w>190 else float(np.clip(mm,-.3,.3)); q=float(np.percentile(ys-mm*xs,80))
        # quali esagoni tocca
        cc=P/2.; ce=[(i,j) for j in range(-2,3) for i in range(-3,4)]; d=np.stack([(cc[:,0]-99-PX*i-PX/2*j)**2+(cc[:,1]-114-PY*j)**2 for i,j in ce],1).argmin(1); n=np.bincount(d,minlength=len(ce)); H=[ce[k] for k in np.nonzero(n>len(P)*.015)[0]]
        G.append(dict(im=im,x=int(x0),y=int(y0),w=w,h=h,a=q,b=q+mm*w,H=H,n=len(P)))
    # foglio: righe
    G.sort(key=lambda g:-g['h']); W=512; X=Y=RH=0
    for g in G:
        if X+g['w']+2>W: X=0; Y+=RH+2; RH=0
        g['sx'],g['sy']=X,Y; X+=g['w']+2; RH=max(RH,g['h'])
    Hh=Y+RH; F=np.zeros((Hh,W,4),np.uint8)
    for g in G: F[g['sy']:g['sy']+g['h'],g['sx']:g['sx']+g['w']]=g['im']
    Image.fromarray(F).save(R+f'terrain/{s}_{nome}.png'); SH.append(f'new[] {{ {W}, {Hh} }}'); G.sort(key=lambda g:g['y']+(g['a']+g['b'])/2)
    print(s,nome,len(G),'foglio',W,Hh,[(g['w'],g['h'],len(g['H']),g['n']//4) for g in G])
    f=lambda v:('%g'%round(v,1))+'f'
    C.append('      new[] {   // '+s+('' if nome=='onde' else ' costa')); C+=['        new[] { '+', '.join(map(f,[g['sx'],g['sy'],g['w'],g['h'],g['x'],g['y'],g['y']+g['a'],g['y']+g['b']]+[v for e in g['H'] for v in e]))+' },' for g in G]; C.append('      },')
C+=['    };','  }','}']; t='\n'.join(C).replace('SHEET',', '.join(SH))+'\n'
if CS: open(CS,'w').write(t)
