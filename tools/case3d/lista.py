import glob,subprocess,sys
from geo import D
N=[f.split('/')[-1][:-4] for f in glob.glob(D+'*.png') if '_inverno' not in f]
o=['casa','case','isolato','palazzo','chiesa_piccola','chiesa_grande']
N.sort(key=lambda n:([n.startswith(k+'_') for k in o].index(True),n))
N.append('mercato')
if __name__=='__main__':
    for i in range(0,len(N),6): subprocess.run(['python3','foglio.py',f'/tmp/f{i//6+1:02d}.png']+N[i:i+6],check=True)
