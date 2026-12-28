import s,sys,glob; from s import *
K=[l[1:].split()[0] for q in sorted(glob.glob(B+'*.txt')) for l in open(q) if l[0]=='@']
K=[n for n in K if 'inverno' in n and n.startswith(sys.argv[1])]
for i in range(0,len(K),18): foglio(K[i:i+18],f'inv_{sys.argv[1]}_{i//18}.png',els=(50,16),K=1.05,col=6,sh=0)
