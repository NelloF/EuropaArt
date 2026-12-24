import base64,json
R='/home/claude/europaart/terrain/'
b=lambda f:'data:image/png;base64,'+base64.b64encode(open(R+f,'rb').read()).decode()
T={m:{s:b(s+k) for s in('estate','primavera','autunno','inverno')} for m,k in(('costa','_mare_battaglia.png'),('aperto','_mare.png'))}
open('index.html','w').write(open('src.html').read().replace('/*TILES*/',json.dumps(T)))
