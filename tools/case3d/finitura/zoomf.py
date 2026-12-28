# facce vicino a un punto: disegna numeri sulle facce a 16 gradi, ritaglio
import sys,math; sys.argv_=sys.argv; n,x0,y0,x1,y1=sys.argv[1],*map(float,sys.argv[2:6]); sys.argv=['x']
from s import *
F=leggi(n.replace('_inverno','').split('_')[-2])[n][1]; e=math.radians(16); a=math.sin(e)/math.sin(math.radians(50)); b=math.cos(e)/math.cos(math.radians(50)); K=6
im=disegna(n,16,K,0,F); Y=[(p[1]+p[2])*a-p[2]*b for _,P in F for p in P]; m=min(Y)-3; w50=disegna(n,50,K,0,F); Y5=min(p[1] for _,P in F for p in P)-3
d=ImageDraw.Draw(im); d5=ImageDraw.Draw(w50)
for i,(dd,P) in enumerate(F):
    c=P.mean(0)
    if not(x0<=c[0]<=x1 and y0<=c[1]<=y1): continue
    q=[((p[0]+3)*K,((p[1]+p[2])*a-p[2]*b-m)*K) for p in P]; d.polygon(q,outline=(255,0,255)); cx=sum(t[0] for t in q)/len(q); cy=sum(t[1] for t in q)/len(q); d.text((cx,cy),str(i),fill=(255,255,0))
    q=[((p[0]+3)*K,(p[1]-Y5)*K) for p in P]; d5.polygon(q,outline=(255,0,255)); d5.text((sum(t[0] for t in q)/len(q),sum(t[1] for t in q)/len(q)),str(i),fill=(255,255,0)); print(i,np.round(P,1).tolist())
bx=(int((x0-8)*K),0,int((x1+12)*K)); A=w50.crop((bx[0],int((y0-Y5-15)*K),bx[2],int((y1-Y5+15)*K))); B2=im.crop((bx[0],0,bx[2],int(120*K))); o=Image.new('RGB',(A.width+B2.width+6,max(A.height,B2.height))); o.paste(A,(0,0)); o.paste(B2,(A.width+6,0)); o.save('z_'+n+'.png'); print(o.size)
