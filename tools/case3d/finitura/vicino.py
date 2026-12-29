import sys,glob; st=sys.argv[1].split(','); sys.argv=['x']
from s import *
K=[l[1:].split()[0] for q in sorted(glob.glob(B+'*.txt')) for l in open(q) if l[0]=='@']
K=[n for n in K if 'inverno' not in n and n.split('_')[0] in('casa','case','palazzo','isolato') and n.count('_')>=2 and n.split('_')[-2] in st]
print(len(K),K)
def fo(L,out):
    C=[]
    for n in L:
        r=[]
        for e in (50,25):
            i=disegna(n,e,2.6,0); r.append(i.crop((0,0,i.width,int(i.height*.75))))
        o=Image.new('RGB',(sum(i.width for i in r),max(i.height for i in r))); x=0
        for i in r: o.paste(i,(x,0)); x+=i.width
        ImageDraw.Draw(o).text((3,3),n,fill=(255,255,0)); C.append(o)
    W=max(c.width for c in C);H=max(c.height for c in C);o=Image.new('RGB',(W*2+6,(H+4)*-(-len(C)//2)))
    for i,c in enumerate(C): o.paste(c,((i%2)*(W+6),(i//2)*(H+4)))
    o.save(out); print(out,o.size)
for i in range(0,len(K),6): fo(K[i:i+6],f'v{i//6}.png')
