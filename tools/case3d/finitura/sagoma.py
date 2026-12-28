# toglie le strisce aggiunte che sporgono dalla sagoma dell'edificio originale quando la visuale si abbassa
import sys,math,os,glob,numpy as np,cv2
OLD,NEW=sys.argv[1],sys.argv[2]; S=2
def leggi(p):
    R={};k=None
    for l in open(p):
        if l[0]=='@': k=l; R[k]=[]
        elif l.strip(): R[k].append(l)
        else: R.setdefault(k,[]).append(l)
    return R
def P(l):
    s=l.split()
    if s[0]=='s': return None
    return np.array(s,float).reshape(-1,3)
def pr(F,e):
    a=math.sin(e)/math.sin(math.radians(50)); b=math.cos(e)/math.cos(math.radians(50))
    return np.stack([F[:,0],(F[:,1]+F[:,2])*a-F[:,2]*b],1)
def stat(l):
    s=l.split(); du,dv=float(s[1]),float(s[2]); return np.array(s[3:],float).reshape(-1,3)
tot=0;rim=0;nome=[]
for f in sorted(glob.glob(NEW+'/*.txt')):
    o=leggi(OLD+'/'+os.path.basename(f)); n=leggi(f); ch=0
    for k in n:
        L=[l for l in n[k] if l.strip()]; O=[l for l in o.get(k,[]) if l.strip()]
        so=set(O); base=[P(l) if l[0]!='s' else stat(l) for l in O]
        add=[i for i,l in enumerate(L) if l not in so and l[0]!='s']
        if not add or not base or k.startswith('@casa_Firenze_1 ') or k.startswith('@casa_Firenze_1\n'): continue
        bad=set()
        for el in (32,22,14,8):
            e=math.radians(el); B=[pr(F,e) for F in base]; A=np.concatenate(B); mn=A.min(0)-60; wh=((A.max(0)-mn+60)*S).astype(int)
            m=np.zeros((wh[1],wh[0]),np.uint8)
            for q in B: cv2.fillPoly(m,[np.round((q-mn)*S).astype(np.int32)],255)
            m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))); out=cv2.dilate(m,np.ones((3,3),np.uint8))==0
            for i in add:
                if i in bad: continue
                q=np.round((pr(P(L[i]),e)-mn)*S).astype(np.int32); x0,y0=np.maximum(q.min(0),0); x1,y1=np.minimum(q.max(0)+1,wh)
                if x1<=x0 or y1<=y0: continue
                t=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillPoly(t,[q-[x0,y0]],1)
                if (t.astype(bool)&out[y0:y1,x0:x1]).sum()>10*S*S/4: bad.add(i)
        if bad: tot+=len(bad); nome.append((len(bad),k[1:].split()[0])); n[k]=[l if i not in bad else O[i] for i,l in enumerate(L) if i not in bad or i<len(O)]; ch=1; rim+=sum(i<len(O) for i in bad)
    if ch and os.environ.get('SCRIVI'): open(f,'w').writelines(x for k in n for x in [k]+n[k])
print('strisce sporgenti tolte',tot,'di cui facce rimesse',rim,'in',len(nome),sorted(nome,reverse=True)[:25])
