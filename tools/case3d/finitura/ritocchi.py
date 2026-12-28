import sys,os; from s import B
R={}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ritocchi.txt')):
    t=l.split('#')[0].split()
    if t: R.setdefault(t[0],[]).append(((float(t[1]),float(t[2])),t[3:]))
n=0
for st in {k.replace('_inverno','').split('_')[-2] for k in R}:
    out=[];cur=None
    for l in open(B+st+'.txt').read().split('\n'):
        if l[:1]=='@': cur=l[1:].split()[0]
        elif l and l[0]!='s' and cur in R:
            t=l.split()
            for (x,y),h in R[cur]:
                if abs(float(t[0])-x)<.6 and abs(float(t[1])-y)<.6 and h==['via'] and len(t)>=9: l=None; n+=1; break
                elif abs(float(t[0])-x)<.6 and abs(float(t[1])-y)<.6 and len(t)==3*len(h): t[2::3]=h; l=' '.join(t); n+=1
        if l is not None: out.append(l)
    open(B+st+'.txt','w').write('\n'.join(out))
print('ritocchi',n)
