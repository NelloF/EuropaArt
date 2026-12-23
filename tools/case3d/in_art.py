# scrive le mesh in EuropaArt/bmesh/<stile>.txt e, per gli edifici con statue staccate, l'immagine ritoccata bmesh/<nome>.png
import json,glob,os,shutil
V='/home/claude/case3d/viewer/d/'; A='/home/claude/europaart/bmesh/'; shutil.rmtree(A) if os.path.isdir(A) else None; os.makedirs(A); n=0
g=lambda v:('%g'%round(v,1))
for s in json.load(open(V+'indice.json')):
    L=[]
    for sea,suf in(('estate',''),('inverno','_inverno')):
        for r in json.load(open(V+s['stile']+'_'+sea+'.json'))[1:]:
            if r['nome']=='mercato' and suf: continue
            st=any(len(f)==14 for f in r['facce']); L.append('@'+r['nome']+suf+(' img' if st else '')); n+=1
            for f in r['facce']: L.append(('s %.2f %.2f '%(f[12],f[13]) if len(f)==14 else '')+' '.join(map(g,f[:12] if len(f)==14 else f)))
            if st: shutil.copy('/tmp/pulite/'+r['nome']+suf+'.png',A)
    open(A+s['stile']+'.txt','w').write('\n'.join(L)+'\n')
print(n)
