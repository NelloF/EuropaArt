import sys,os,s; from s import *
def L2(b,n): s.B=b; return leggi(n.replace('_inverno','').split('_')[-2])[n][1]
ns=sys.argv[2:]; I=[]
NB=os.environ.get('BM',A+'bmesh/')
for n in ns:
    o_,w=L2('/tmp/h3/old/bmesh/',n),L2(NB,n); r=[]
    for e in(22,12):
        for F in(o_,w): r.append(disegna(n,e,2,0,F))
    a=np.asarray(disegna(n,50,2,0,o_)).astype(int); b=np.asarray(disegna(n,50,2,0,w)).astype(int); print(n,'diversi a 50:',int((abs(a-b).max(2)>12).sum())//4 if a.shape==b.shape else 'misura')
    o=Image.new('RGB',(sum(i.width for i in r),max(i.height for i in r))); x=0
    for i in r: o.paste(i,(x,o.height-i.height)); x+=i.width
    I.append(o)
o=Image.new('RGB',(max(i.width for i in I),sum(i.height+4 for i in I))); y=0
for i in I: o.paste(i,(0,y)); y+=i.height+4
o.save(sys.argv[1])
