# foglio 3x2 con griglia; con -m disegna anche la mesh
import sys,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from geo import *
mesh='-m' in sys.argv; A=[a for a in sys.argv[1:] if a!='-m']; out=A[0]; names=A[1:]; K=2.6
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',11)
import pickle; R={k:v[1] for k,v in pickle.load(open(QUI+'/snap.pkl','rb')).items()} if mesh else {}
W,H=int(256*K),0; T=[]
for n in names:
    a=Image.open(D+n+'.png').convert('RGBA'); a=a.resize((256*4,450*4),Image.LANCZOS) if a.width==256 else a
    bb=a.getbbox(); k=a.width/256; y0=max(0,int(bb[1]/k)-4)//10*10; y1=min(450,int(bb[3]/k)+4)
    bg=Image.new('RGBA',a.size,(120,140,150,255)); bg.alpha_composite(a); im=bg.crop((0,int(y0*k),a.width,int(y1*k))).resize((W,int((y1-y0)*K)),Image.LANCZOS).convert('RGB'); d=ImageDraw.Draw(im,'RGBA')
    if mesh and n in R:
        for f in compila(n,R[n]).F: d.line([(p[0]*K,(p[1]-y0)*K) for p in f+[f[0]]],fill=(0,255,80,230),width=1)
    else:
        for v in range(0,256,10): d.line([(v*K,0),(v*K,im.height)],fill=(255,255,255,130) if v%50==0 else (0,255,255,55))
        for v in range(y0,y1,10): d.line([(0,(v-y0)*K),(W,(v-y0)*K)],fill=(255,255,255,130) if v%50==0 else (0,255,255,55))
        for v in range(0,256,20): d.text((v*K+1,0),str(v),fill=(255,255,0),font=F)
        for v in range((y0+19)//20*20,y1,20): d.text((1,(v-y0)*K),str(v),fill=(255,255,0),font=F)
    d.rectangle((200,im.height-14,470,im.height),fill=(0,0,0,200)); d.text((204,im.height-14),n,fill=(255,255,255),font=F); im.y0=y0; T.append(im)
c=3; rows=[T[i:i+c] for i in range(0,len(T),c)]; o=Image.new('RGB',(W*c+8,sum(max(t.height for t in r)+4 for r in rows))); y=0; J={}
for r in rows:
    for i,t in enumerate(r): o.paste(t,(i*(W+4),y)); J[names[rows.index(r)*c+i]]=[i*(W+4),y,K,t.y0]
    y+=max(t.height for t in r)+4
o.save(out)
if not mesh: json.dump(J,open(QUI+'/fogli/'+os.path.basename(out)[:-4]+'.json','w'))
o=o; print(o.size)
