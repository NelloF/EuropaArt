import sys,os,math,struct,subprocess,numpy as np
from PIL import Image,ImageDraw
A='/home/claude/europaart/'; B=os.environ.get('BM',A+'bmesh/')
def leggi(st):
    R={};c=None
    for l in open(B+st+'.txt'):
        if l[0]=='@': t=l[1:].split(); c=R[t[0]]=(('img' in t),[])
        elif l.strip() and c:
            s=l.split(); d=(0,0)
            if s[0]=='s': d=(float(s[1]),float(s[2])); s=s[3:]
            c[1].append((d,np.array(s,float).reshape(-1,3)))
    return R
def disegna(n,el,K=1.6,sh=1,F=None):
    st='mercato' if n=='mercato' else n.replace('_inverno','').split('_')[-2]
    im,F_=leggi(st)[n]; F=F or F_; p=(B if im else A+'bhouses/')+n+'.png'
    t=Image.open(p).convert('RGBA'); T=[]
    for d,P in F:
        for i in range(1,len(P)-1): T.append([v for k in(0,i,i+1) for v in(*P[k],P[k][0]+d[0],P[k][1]+d[1])])
    tag=f'/tmp/h3/{os.getpid()}'; open(tag+'.t','wb').write(struct.pack('i',len(T))+np.array(T,np.float32).tobytes()); open(tag+'.x','wb').write(t.tobytes())
    e=math.radians(el); a=math.sin(e)/math.sin(math.radians(50)); b=math.cos(e)/math.cos(math.radians(50)); Y=[(p[1]+p[2])*a-p[2]*b for _,P in F for p in P]; y0=min(Y)-3; H=int(max(Y)-y0+4)
    subprocess.run(['/tmp/h3/r',tag+'.t',tag+'.x',str(t.width),str(t.height),tag+'.ppm',str(el),str(K),str(sh),str(H),str(y0)],check=True); return Image.open(tag+'.ppm').copy()
def foglio(ns,out,els=(50,25,12),K=1.5,col=2,sh=1):
    C=[]
    for n in ns:
        I=[disegna(n,e,K,sh) for e in els]; o=Image.new('RGB',(sum(i.width for i in I),max(i.height for i in I)+12),(30,30,30)); x=0
        for i in I: o.paste(i,(x,o.height-i.height)); x+=i.width
        ImageDraw.Draw(o).text((3,0),n,fill=(255,255,0)); C.append(o)
    rows=[C[i:i+col] for i in range(0,len(C),col)]; W=max(sum(c.width+4 for c in r) for r in rows); o=Image.new('RGB',(W,sum(max(c.height for c in r)+4 for r in rows))); y=0
    for r in rows:
        x=0
        for c in r: o.paste(c,(x,y)); x+=c.width+4
        y+=max(c.height for c in r)+4
    o.save(out); print(out,o.size)
def nomi(k): 
    import glob; return sorted(f.split('/')[-1][:-4] for f in glob.glob(A+f'bhouses/{k}_*.png') if '_inverno' not in f)
if __name__=='__main__':
    k=sys.argv[1]; ns=nomi(k) if len(sys.argv)<4 else sys.argv[3:]; per=6
    for i in range(0,len(ns),per): foglio(ns[i:i+per],f'{sys.argv[2]}{i//per}.png',els=(25,12),K=1.5,col=2)
