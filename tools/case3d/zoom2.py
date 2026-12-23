import sys,pickle
from geo import *; from PIL import ImageDraw,ImageFont; from lista import N
def disegna(n,K=3.9,mesh=None):
    a=Image.open(D+n+'.png').convert('RGBA').resize((1024,1800),Image.LANCZOS); bb=a.getbbox(); y0=max(0,bb[1]//4+ (20 if mesh is None else 0))//10*10; y1=min(450,bb[3]//4+4)
    bg=Image.new('RGBA',a.size,(120,140,150,255)); bg.alpha_composite(a); im=bg.crop((0,y0*4,1024,y1*4)).resize((int(256*K),int((y1-y0)*K)),Image.LANCZOS).convert('RGB'); d=ImageDraw.Draw(im,'RGBA'); F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12)
    if mesh:
        S=M(); S.F=[[(p[0]*K,(p[1]-y0)*K,p[2]) for p in f] for f in mesh.F]; S.T=mesh.T; ID,_=S.mappa((im.height,im.width)); t=np.array(im); e=np.zeros(ID.shape,bool); e[1:]|=ID[1:]!=ID[:-1]; e[:,1:]|=ID[:,1:]!=ID[:,:-1]; t[e]=(0,255,80); im=Image.fromarray(t); d=ImageDraw.Draw(im,'RGBA')
    else:
        for v in range(0,256,10): d.line([(v*K,0),(v*K,im.height)],fill=(255,255,255,120) if v%50==0 else (0,255,255,60))
        for v in range(y0,y1,10): d.line([(0,(v-y0)*K),(im.width,(v-y0)*K)],fill=(255,255,255,120) if v%50==0 else (0,255,255,60))
    for v in range(0,256,20): d.text((v*K+1,0),str(v),fill=(255,255,0),font=F)
    for v in range((y0+19)//20*20,y1,20): d.text((1,(v-y0)*K),str(v),fill=(255,255,0),font=F)
    d.text((300,im.height-14),n,fill=(255,255,0),font=F); return im
def org(ns):
    J={}
    for i,n in enumerate(ns): bb=Image.open(D+n+'.png').convert('RGBA').resize((1024,1800),Image.LANCZOS).getbbox(); J[n]=[1001*(i%2),max(0,bb[1]//4+20)//10*10]
    return J
G_=[n for n in N if n.startswith('chiesa_grande')]
def coppie(ns,out,mesh=False):
    R={k:v[1] for k,v in pickle.load(open(QUI+'/snap2.pkl','rb')).items()} if mesh else {}
    for i in range(0,len(ns),2):
        T=[disegna(n,mesh=compila(n,R[n],False) if mesh else None) for n in ns[i:i+2]]; o=Image.new('RGB',(2000,max(t.height for t in T))); [o.paste(t,(j*1001,0)) for j,t in enumerate(T)]; o.save(f'{out}{i//2}.png')
if __name__=='__main__' and sys.argv[1]!='org': coppie(sys.argv[3:] or G_,sys.argv[1],sys.argv[2]=='m'); print(G_)
json.dump(org(G_),open(QUI+'/q.json','w'))
