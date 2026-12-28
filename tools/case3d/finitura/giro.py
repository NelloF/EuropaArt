import s,sys,glob; from s import *
K=[l[1:].split()[0] for q in sorted(glob.glob(B+'*.txt')) for l in open(q) if l[0]=='@']
K=[n for n in K if 'inverno' not in n and n.startswith(sys.argv[1])]
for i in range(0,len(K),12): foglio(K[i:i+12],f'{sys.argv[1]}_{i//12}.png',els=(50,16),K=1.25,col=4)
