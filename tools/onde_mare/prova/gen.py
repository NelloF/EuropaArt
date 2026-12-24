import base64,json,re
R='/home/claude/europaart/terrain/'; b=lambda f:'data:image/png;base64,'+base64.b64encode(open(R+f,'rb').read()).decode()
t=open('/home/claude/europaempire/unity/Assets/Scripts/View/BattleScreen.Waves.Data.cs').read()
S=[list(map(int,x)) for x in re.findall(r'new\[\] \{ (\d+), (\d+) \}',t)]; body=t[t.index('WavePieces'):]; G=re.split(r'new\[\] \{\s*//',body)[1:]
P=[[[float(v) for v in q.replace('f','').split(',')][:8] for q in re.findall(r'new\[\] \{ ([-\d.f, ]+) \}',g)] for g in G]; print(S,[len(p) for p in P])
I={'inverno':0,'estate':2}
h=open('src.html').read().replace('/*IMG*/',json.dumps({s:{k:b(f'{s}_{k}.png') for k in('mare','onde')} for s in I})).replace('/*DAT*/',json.dumps({s:{'s':S[i],'p':P[i]} for s,i in I.items()}))
open('index.html','w').write(h); print(len(h))
