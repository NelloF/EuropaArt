# Compila le descrizioni delle case (case.txt) in facce. Coordinate = pixel dell'immagine 256x450; h = altezza in pixel d'immagine.
# Un punto (x,y,h) a 50 gradi cade sul pixel (x,y); a terra sta sotto, nel pixel (x,y+h).
import math,os,sys,numpy as np,cv2
from PIL import Image
D='/home/claude/europaart/bhouses/'
MK=178.5/256; MX=128-178.5/2; MY=300+.445*140-178.5   # mercato: pixel dell'immagine -> tela 256x450
def apri(n):
    if n!='mercato': return Image.open(D+n+'.png').convert('RGBA')
    im=Image.open(D+'../objects/mercato.png').convert('RGBA').resize((357,357),Image.LANCZOS); o=Image.new('RGBA',(512,900)); o.paste(im,(round(MX*2),round(MY*2))); return o
def alpha(n):
    a=None
    for s in('',):
        p=D+n+s+'.png'
        if os.path.exists(p) or n=='mercato':
            im=apri(n+s).getchannel('A')
            if im.size!=(256,450): im=im.resize((256,450),Image.BOX)
            im=np.array(im); a=im if a is None else np.maximum(a,im)
    return a
def area(f): return sum(f[i][0]*f[(i+1)%len(f)][1]-f[(i+1)%len(f)][0]*f[i][1] for i in range(len(f)))/2
class M:
    def __init__(s,sl=.5,sr=.5): s.F=[];s.piedi=False;s.palazzo=False;s.piatto=False;s.T=[];s.fac=None;s.tag=(0,'B');s.sl=sl;s.sr=sr;s.o=2.;s.storto=0.;s.muri=[];s.noretro=False;s.linguaf=False;s.nopali=False;s.assi={};s.noq=[];s.nolar=();s.pia=[]
    def add(s,f,keep=False):
        f=[tuple(float(v) for v in p) for p in f]
        if keep or area(f)<-0.3: s.F.append(f); s.T.append(s.tag)
    def quota(s,x,y):
        best=None
        for f in s.F:
            for i in range(1,len(f)-1):
                A,B,E=f[0],f[i],f[i+1];d=(B[0]-A[0])*(E[1]-A[1])-(E[0]-A[0])*(B[1]-A[1])
                if abs(d)<1e-6: continue
                u=((x-A[0])*(E[1]-A[1])-(E[0]-A[0])*(y-A[1]))/d;v=((B[0]-A[0])*(y-A[1])-(x-A[0])*(B[1]-A[1]))/d
                if u>=-.01 and v>=-.01 and u+v<=1.01:
                    h=A[2]+u*(B[2]-A[2])+v*(E[2]-A[2]); best=h if best is None else max(best,h)
        return best
    def giu(s,x,y):   # scende dal punto fino a toccare la geometria: (pixel da scendere, altezza li')
        for d in range(0,60):
            for dx in(0,-2,2):
                h=s.quota(x+dx,y+d)
                if h is not None: return d,h
        return 0,0.
    def q(s,x,y):
        for d in range(0,60):
            for dx in(0,-2,2):
                h=s.quota(x+dx,y+d)
                if h is not None: return h+d
        return 0.
    def piana(s,a,b,c,p,cap=9.):   # falda piana: quota di p perche' stia nel piano di a,b,c (il colmo puo' pendere al piu' di cap)
        d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(d)<40: return p
        u=((p[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(p[1]-a[1]))/d; v=((b[0]-a[0])*(p[1]-a[1])-(p[0]-a[0])*(b[1]-a[1]))/d; h=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])-p[2]
        s.storto+=max(0.,abs(h)-3.); return (p[0],p[1],p[2]+max(-cap,min(cap,h)))
    def retro(s,L,A,Z,b):   # falda dietro il colmo, piana quanto si puo'; noretro.txt elenca i casi in cui sporgerebbe come un'asse sospesa
        if s.noretro: return None
        t=s.storto; q=s.piana(L,A,Z,b,25.); s.storto=t; return q
    # blocco: spigolo davanti a terra (fx,fy), x dei due spigoli laterali, y della gronda davanti, tetto
    def block(s,fx,fy,xl,xr,ye,roof,h0=0.,e=(0,0,0),z=None):   # z: spostamenti trovati da snap2 (colmo in fondo, vertici alti delle mansarde)
        z=list(z or [])+[0]*8; mv=lambda p,i:(p[0]+z[i],p[1]+z[i+1],p[2])
        sl,sr,o=s.sl,s.sr,s.o; hw=h0+fy-ye; dl,dr,dz=e; hl=hw-dl; hR=hw-dr
        ly=(fx-xl)*sl; ry=(xr-fx)*sr
        g=lambda x,y,h:(x,y,h)
        k=roof[0] if roof else 'f'
        a=[float(v) for v in roof[1:]]
        if k=='f' or (k in('gl','gr') and len(a)>1): o=0
        wl=[(xl,fy-ly,h0),(fx,fy,h0),(fx,ye,hw),(xl,ye-ly+dl,hl)]; wr=[(fx,fy,h0),(xr,fy-ry,h0),(xr,ye-ry+dr,hR),(fx,ye,hw)]
        oy=o*.0
        F=(fx,ye+oy,hw);L=(xl-o,ye-ly+dl-o*sl,hl);R=(xr+o,ye-ry+dr-o*sr,hR);B=(L[0]+R[0]-F[0],L[1]+R[1]-F[1],hl+hR-hw)
        mid=lambda p,q,t=.5:tuple(p[i]+(q[i]-p[i])*t for i in range(3))
        cen=mid(L,R)
        up=lambda p,y:(p[0],y,p[2]+p[1]-y)
        if k in('gl','gr'):      # timpano sul muro sinistro / destro; a=[y del vertice davanti, sporgenza della facciata oltre il tetto]
            pz=a[1] if len(a)>1 else 0
            if k=='gl':
                m=mid((xl,ye-ly+dl,hl),(fx,ye,hw)); A=up((m[0]+z[2],m[1],m[2]),a[0]); v=(B[0]-L[0],B[1]-L[1]); Z=(A[0]+v[0],A[1]+v[1]+dz,A[2]+(hR-hw if k=='gl' else hl-hw)-dz)
                s.muri+=[tuple(wr[2][:2]),tuple(wr[3][:2])]; s.add(wr); s.add(wl); s.facciata((xl,ye-ly+dl,hl),(fx,ye,hw),A,pz,a[2] if len(a)>2 else None)
                Z=s.piana(F,R,A,mv(Z,0)); B=s.retro(L,A,Z,mv(B,3)); s.add([F,R,Z,A]); s.add([L,A,Z,B]) if B else None
            else:
                m=mid((fx,ye,hw),(xr,ye-ry+dr,hR)); A=up((m[0]+z[2],m[1],m[2]),a[0]); v=(B[0]-R[0],B[1]-R[1]); Z=(A[0]+v[0],A[1]+v[1]+dz,A[2]+(hR-hw if k=='gl' else hl-hw)-dz)
                s.muri+=[tuple(wl[2][:2]),tuple(wl[3][:2])]; s.add(wl); s.add(wr); s.facciata((fx,ye,hw),(xr,ye-ry+dr,hR),A,pz,a[2] if len(a)>2 else None)
                Z=s.piana(L,F,A,mv(Z,0)); B=s.retro(R,A,Z,mv(B,3)); s.add([L,F,A,Z]); s.add([R,B,Z,A]) if B else None
            return
        if k!='f' or s.linguaf: s.muri+=[tuple(wl[2][:2]),tuple(wl[3][:2]),tuple(wr[2][:2])]
        s.add(wl); s.add(wr)
        if k=='f': s.add([L,F,R,B])
        elif k=='p':
            A=up((cen[0]+z[0],cen[1],cen[2]),a[0]+z[1])
            for p,q in((L,F),(F,R),(R,B),(B,L)): s.add([p,q,A])
        elif k=='h':             # padiglione: estremi del colmo x1 y1 x2 y2 (pixel)
            x1,y1,x2,y2=a; hr=cen[2]+cen[1]-(y1+y2)/2; P1=(x1,y1,hr);P2=(x2,y2,hr)
            if y1<=y2: # colmo che scende a destra: parallelo al muro sinistro
                P1=s.piana(L,F,P2,P1); B=s.piana(P1,P2,R,B,12.)
                s.add([L,F,P2,P1]);s.add([F,R,P2]);s.add([R,B,P1,P2]);s.add([B,L,P1])
            else:      # colmo che sale a destra: parallelo al muro destro
                P2=s.piana(F,R,P1,P2); B=s.piana(L,P1,P2,B,12.)
                s.add([L,F,P1]);s.add([F,R,P2,P1]);s.add([R,B,P2]);s.add([B,L,P1,P2])
        elif k=='q':             # padiglione tronco: i quattro angoli del piano in cima (sinistra, davanti, destra, dietro)
            hr=cen[2]+cen[1]-(a[1]+a[3]+a[5]+a[7])/4; l,f,r,b=[(a[i],a[i+1],hr) for i in(0,2,4,6)]
            l=s.piana(L,F,f,l); r=s.piana(F,R,f,r); b=s.piana(l,f,r,b)
            for p,q,q2,p2 in((L,F,f,l),(F,R,r,f),(R,B,b,r),(B,L,l,b)): s.add([p,q,q2,p2])
            s.add([l,f,r,b])
        elif k in('m','mp','mf'):     # mansarda: rientro t, y dello spigolo davanti in alto, (vertice)
            t=a[0]; f=mid(F,cen,t); dh=f[1]-a[1]; T=[]
            for p in(L,F,R,B): q=mid(p,cen,t); T.append((q[0],q[1]-dh,q[2]+dh))
            l,f,r,b=[mv(p,2*i) for i,p in enumerate(T)]; l=s.piana(L,F,f,l); r=s.piana(F,R,f,r); b=s.piana(l,f,r,b)
            for p,q,q2,p2 in((L,F,f,l),(F,R,r,f),(R,B,b,r),(B,L,l,b)): s.add([p,q,q2,p2])
            if k=='mp' and len(a)>2:
                c=mid(l,r); A=up(c,a[2])
                for p,q in((l,f),(f,r),(r,b),(b,l)): s.add([p,q,A])
            else: s.add([l,f,r,b])
        elif k=='sl':           # falda unica che sale verso dietro a destra (bassa sul muro sinistro)
            dh=a[0]; R2=(R[0],R[1]-dh,R[2]+dh);B2=(B[0],B[1]-dh,B[2]+dh); s.add([L,F,R2,B2]); s.add([F,(R[0]-o,R[1],R[2]),R2])
        elif k=='sr':
            dh=a[0]; L2=(L[0],L[1]-dh,L[2]+dh);B2=(B[0],B[1]-dh,B[2]+dh); s.add([F,R,B2,L2]); s.add([(L[0]+o,L[1],L[2]),F,L2])
    def camino(s,x,y,w,yt,xl=None,xr=None,sl=None,sr=None,vasi=None):   # ogni spigolo scende finche' tocca la falda: la base segue il tetto. vasi: seconda scatola per i comignoli, appoggiata sulla testa
        xl=x-w/2 if xl is None else xl; xr=x+w/2 if xr is None else xr; sl=s.sl if sl is None else sl; sr=s.sr if sr is None else sr
        d,h=s.giu(x,y); fy=y+d; Q=[]
        for px,py in((xl,fy-(x-xl)*sl),(x,fy),(xr,fy-(xr-x)*sr)):
            t=0
            if px!=x:
                for i in range(41):
                    z=s.quota(px,py+i)
                    if z is not None and z>=h-i-.3: t=i; break
            Q.append((px,py+t,h-t))
        T=[(p[0],py-(fy-yt),h+fy-yt) for p,py in zip(Q,(fy-(x-xl)*sl,fy,fy-(xr-x)*sr))]
        s.add([Q[0],Q[1],T[1],T[0]]); s.add([Q[1],Q[2],T[2],T[1]]); s.add([T[0],T[1],T[2],(T[0][0]+T[2][0]-T[1][0],T[0][1]+T[2][1]-T[1][1],T[0][2])])
        if vasi:
            f,a,b,pb,pt=vasi; g=h+fy-yt; V=[(a,pb-(f-a)*sl),(f,pb),(b,pb-(b-f)*sr)]; k=pb-pt   # solo le due facce davanti: il sopra non si vede
            for p,q in((V[0],V[1]),(V[1],V[2])): s.add([(*p,g),(*q,g),(q[0],q[1]-k,g+k),(p[0],p[1]-k,g+k)])
    def facciata(s,a,b,A,pz,sp=None):
        if s.fac:   # profilo vero (gradoni, volute): strisce verticali sul piano del muro
            H=lambda x,y:(x,y,a[2]+(b[2]-a[2])*(x-a[0])/(b[0]-a[0])+a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])-y); G=lambda x:H(x,a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])+1.2);   # la base entra un filo nel muro: niente fessure
            t_=s.tag; s.tag=(t_[0],'Z'); f_=s.fac
            for (x0,y0),(x1,y1) in zip(f_,f_[1:]):
                if x1-x0>.3: s.add([G(x0),G(x1),H(x1,min(y1,G(x1)[1])),H(x0,min(y0,G(x0)[1]))])
            s.tag=t_; return
        if pz<=0 or pz>=A[1]: s.add([a,b,A]); return
        pz=A[1]-pz; sd=pz*.3 if sp is None else ye_(a,b)-sp   # facciata piu' alta del tetto (gradoni, volute): cima a pz, spalle a sd
        t=.2; w=[(1-t)*A[i]+t*a[i] for i in range(3)]; e=[(1-t)*A[i]+t*b[i] for i in range(3)]
        up=lambda p,d:(p[0],p[1]-d,p[2]+d)
        s.add([a,b,up(b,sd),up(e,pz),up(w,pz),up(a,sd)])
    def lathe(s,cx,cy,h0,pr,n=8):
        R=.5; rings=[]
        for r,y in pr: rings.append((r,y,h0+cy-y))
        for (r0,y0,h0_),(r1,y1,h1_) in zip(rings,rings[1:]):
            for i in range(n):
                a0=math.pi*(-.08+1.16*i/n);a1=math.pi*(-.08+1.16*(i+1)/n)
                P=lambda r,y,h,a:(cx-r*math.cos(a),y+r*R*math.sin(a),h)
                f=[P(r0,y0,h0_,a0),P(r0,y0,h0_,a1),P(r1,y1,h1_,a1),P(r1,y1,h1_,a0)]
                if r1<.3: f=f[:3]
                elif r0<.3: f=[f[0],f[2],f[3]]
                s.add(f)
    def residui(s,al):
        s.pezzi(al,1)      # croci, statue, comignoli: un quad ciascuno
        s.allarga(al)      # muri e falde si allungano fino al bordo del disegno
        s.pezzi(al,2)      # solo cio' che resta di grosso: un poligono ciascuno
    def allarga(s,al):
        Q=[t[1]=='Q' for t in s.T]; ID,PL=s.mappa(al.shape,Q); op=al>127; un=op&(ID<0)
        for f,q in zip(s.F,Q):
            if q: m=np.zeros(al.shape,np.uint8); cv2.fillPoly(m,[np.round(np.array([[p[0],p[1]] for p in f])*16-8).astype(np.int32)],1,cv2.LINE_8,4); un&=m==0
        if not un.any(): return
        dist,lab=cv2.distanceTransformWithLabels((ID<0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        py,px=np.nonzero(ID>=0); chi=np.zeros(lab.max()+1,int); chi[lab[py,px]]=ID[py,px]
        ys,xs=np.nonzero(un&(dist<=9)); own=chi[lab[ys,xs]]; dietro=[]
        for k in np.unique(own):
            if s.T[k][0] in s.nolar: continue   # nolarga.txt: contorno letto sul disegno, non si tocca
            f=s.F[k]; n=len(f); P=np.array([p[:2] for p in f]); a_=area(f); sg=1 if a_>0 else -1
            X=np.stack([xs[own==k]+.5,ys[own==k]+.5],1); E=[]
            for i in range(n):
                A,B=P[i],P[(i+1)%n]; t=B-A; L=np.hypot(*t)
                if L<.4: E.append(None); continue
                t=t/L; nn=np.array([t[1],-t[0]])*sg; E.append((A,t,nn,L))
            D=np.stack([((X-e[0])@e[2]) if e else np.full(len(X),-99.) for e in E],1); j=D.argmax(1); off=np.zeros(n); a,b,c=PL[k]; muro=abs(b+1)<.05
            if abs(a)>1.6 or b>1.2 or b<-1.6: continue   # faccia quasi di taglio: allungarla farebbe una punta
            hmin,hmax=min(p[2] for p in f),max(p[2] for p in f)
            for i in range(n):
                g=j==i
                if not E[i] or not g.any(): continue
                A,t,nn,L=E[i]; d=D[g,i]; u=np.clip((X[g]-A)@t,0,L); cop=len(np.unique((u/2).astype(int)))*2/max(2,L)   # quanta parte del lato sborda
                dd=min(2. if s.T[k][1] in('l','L','c','Z','O','X','J','D') else 8.,np.percentile(d,96)+.8)   # cupole e camini non si prendono il tetto accanto
                if cop<.16 and dd>2.5: dd=0 if cop<.08 else 2.5
                base=muro and nn[1]>.5 and (a*A[0]+b*A[1]+c)<3
                if base: dd=min(dd,4.5)
                if not muro and nn[1]<-.3 and a*nn[0]+b*nn[1]>.12:   # oltre il colmo: una sola falda che scende dietro
                    B=A+t*L; h=lambda p,e:min(hmax,a*p[0]+b*p[1]+c)-e; o=nn*dd; w=.6*dd; A2,B2=A-t*w,B+t*w
                    if dd>.9: dietro.append(([(A[0],A[1],h(A,0)),(B[0],B[1],h(B,0)),(B2[0]+o[0],B2[1]+o[1],h(B,0)-.8*dd),(A2[0]+o[0],A2[1]+o[1],h(A,0)-.8*dd)],s.T[k]))
                    off[i]=min(dd,.8)
                else: off[i]=dd
            if off.max()<=0: continue
            ed=[i for i in range(n) if E[i]]; V=[]
            for q,i in enumerate(ed):
                p=ed[q-1]; A,t,nn,_=E[p]; C_,t2,n2,_=E[i]; A=A+nn*off[p]; C_=C_+n2*off[i]; v0=P[i]; m=max(off[p],off[i]); den=t[0]*t2[1]-t[1]*t2[0]
                if m==0: V.append((v0,i)); continue
                if abs(den)>.05:
                    z=C_-A; r=(z[0]*t2[1]-z[1]*t2[0])/den; v=A+t*r; 
                    if np.hypot(*(v-v0))<=2.6*m+.5: V.append((v,i)); continue
                V.append((v0+nn*off[p],i)); V.append((v0+n2*off[i],i))     # spigolo troppo acuto: smussato
            s.F[k]=[(float(x),float(y),float(min(hmax+6,max(hmin-6,f[i][2]+(a*(x-P[i][0])+b*(y-P[i][1]) if muro else max(-3.,min(3.,a*(x-P[i][0])+b*(y-P[i][1])))))))) for (x,y),i in V]   # ogni vertice parte dalla sua altezza: le falde storte restano attaccate al muro
        for f,t in dietro: s.F.append([tuple(map(float,p)) for p in f]); s.T.append((t[0],'D'))
    def pezzi(s,al,fase,minp=6):
        m=np.zeros(al.shape,np.uint8)
        for f in s.F: cv2.fillPoly(m,[np.round(np.array([[p[0],p[1]] for p in f])*16-8).astype(np.int32)],255,cv2.LINE_8,4)
        s.unc=(al>127)&(m==0); n,lab,st,_=cv2.connectedComponentsWithStats(s.unc.astype(np.uint8),connectivity=8); C=[]; lab,st,PUN=stacca(lab,st,n,al>127,m>0); n=len(st); ID,PL=s.mappa(al.shape,[t[1]=='Q' for t in s.T] if fase==2 else None); op=al>127
        buono=np.array([abs(p[0])<=1.15 and -.9<p[1]<=.75 for p in PL]+[False]); GR=np.array([t[0] for t in s.T]+[-1]); SANO=np.array([(abs(p[0])<=1.15 and -1.08<=p[1]<=.75) or t[1] in('l','L','O') for p,t in zip(PL,s.T)]+[False]); CAM=np.array([t[1] in('c','S') or (s.palazzo and t[1]=='l') for t in s.T]+[False])
        for i in range(1,n):
            x,y,w,h,ar=st[i]
            if ar<minp or w<=2 or (w<=3 and h>6*w): continue   # bordi di muro larghi un pixel: inclinando sembrano aghi
            M_=(lab==i)
            if fase==2 and (ar<45 or cv2.distanceTransform(np.pad(M_[y:y+h,x:x+w].astype(np.uint8),1),cv2.DIST_L2,3).max()<2.6): continue   # briciole: via
            ys,xs=np.nonzero(M_); yb=ys.max(); hb=0
            giu=np.zeros(al.shape,bool); giu[1:]=M_[:-1]; giu&=op&~M_; base=int(giu.sum())   # pixel del disegno subito sotto al pezzo
            an=cv2.dilate(M_.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)&~M_&(ID>=0); v,c=np.unique(ID[an],return_counts=True); gr=-1
            if len(v):   # a quale casa e' attaccato: conta il contatto, di piu' quello sotto; i camini solo se non c'e' altro
                pes={}; vg,cg=np.unique(ID[giu&(ID>=0)],return_counts=True)
                for k,q_ in list(zip(v,c))+[(k,2*q_) for k,q_ in zip(vg,cg)]: pes[GR[k]]=pes.get(GR[k],0)+q_*(.3 if CAM[k] else 1)
                gr=max(pes,key=pes.get); ok=GR[v]==gr
                if ok.any(): v,c=v[ok],c[ok]
            if len(v):
                nm=np.array([abs(PL[k][1]+1)>.03 for k in v])   # se confina con una falda e' un pezzo di tetto, non di muro
                if nm.any() and c[nm].sum()>.2*c.sum(): v,c=v[nm],c[nm]
                ok=np.array([abs(PL[k][0])<=1.15 and -1.08<=PL[k][1]<=.75 for k in v]); sano=ok.any()
                if sano: v,c=v[ok],c[ok]
            else: sano=True
            sago=i in PUN or (len(v)>0 and w<=22 and h>1.1*max(3,min(w,base)) and ar<700 and simm(M_[y:y+h,x:x+w])>.38) or (len(v)>0 and w<=30 and ar<450 and h>.7*w and simm(M_[y:y+h,x:x+w])>.62 and x>12 and x+w<244) or (gr>=0 and all(CAM[k] for k in v) and base>=.4*w)
            if sago and (i not in PUN or h<w) and w>12 and base>=.75*w and not all(CAM[k] for k in v): sago=False   # largo e pieno alla base: tetto
            if any(M_[max(0,q[1]-3):q[1]+4,max(0,q[0]-3):q[0]+4].any() for q in s.noq): sago=False   # noquad.txt: pezzo di tetto, non statua
            if s.piedi and ar>=55: sago=False; pes={}; gr=-1; v=v[:0]   # merci del mercato: in piedi a terra
            if fase==1 and not sago: continue
            if sago:   # croci, statue, comignoli: UN rettangolo verticale sul bounding box, giu' fino alla geometria
                xm=int(round((xs.min()+xs.max())/2)); hit=None
                for q_ in range(yb+1,min(yb+30,450)):
                    for dx in(0,-1,1,-3,3):
                        if 0<=xm+dx<256 and SANO[ID[q_,xm+dx]]: hit=(q_,xm+dx); break
                    if hit: break
                if s.nopali and h>2.5*w: continue   # striscia di tetto fra due case: diventerebbe un palo
                if hit:
                    if hit[0]+2<450 and SANO[ID[hit[0]+2,hit[1]]]: hit=(hit[0]+2,hit[1])
                    ff=s.F[ID[hit]]; g_=hit[0]+.5+min(max(float(PL[ID[hit]]@np.array([hit[1]+.5,hit[0]+.5,1])),min(q[2] for q in ff)),max(q[2] for q in ff)); a,b,y0,y1=xs.min()-1.,xs.max()+2.,y-1.,hit[0]+1.
                    for cx_,cg_,pr_ in s.assi.values():   # statue sul bordo della cupola: stanno sull'asse e in piedi sul cornicione
                        dx=abs(xm-cx_); R_=[q[1] for q in pr_ if q[0]>=dx+.5] or [min(q[1] for q in pr_ if q[0]>=max(w_[0] for w_ in pr_)-.5)]
                        if R_ and dx>.7*pr_[0][0] and dx>7 and dx<max(w_[0] for w_ in pr_)+2 and min(R_)-16<y1<pr_[0][1]: g_=cg_; y1=max(y1,min(R_)+1.)
                    for q in s.pia:
                        if x-1<=q[0]<=x+w+1 and y-1<=q[1]<=y+h+1: g_=q[2]
                    s.tag=(gr,'Q'); s.add([(a,y1,g_-y1),(b,y1,g_-y1),(b,y0,g_-y0),(a,y0,g_-y0)],True); s.tag=(gr,'R'); C.append((x,y,w,h,ar)); continue
            pl=(0,-1,yb+1.) if len(v)==0 else None
            if s.piatto and w>15 and not sago and ar<.45*w*h: continue   # striscia di neve isolata: non si disegna
            if pl is None and not sano:
                k=v[c.argmax()]; yy,xx=np.nonzero(an&(ID==k)); j=yy.argmax(); hk=PL[k]@np.array([xx[j]+.5,yy[j]+.5,1]); pl=(0,0,hk) if nm.any() else (0,-1,yy[j]+hk)
            if pl is None: pl=PL[v[c.argmax()]]                      # bordi di tetti e muri: prolunga il piano della faccia vicina
            if pl[1]>-1:   # mai piu' in alto o in basso del ragionevole rispetto ai vicini
                yy,xx=np.nonzero(an); hv=np.array([PL[ID[q,w_]]@np.array([w_+.5,q+.5,1]) for q,w_ in zip(yy[::3],xx[::3])]); lo,hi=(hv.min()-6,hv.max()+6) if len(hv) else (-2,420)
            else: lo,hi=-2,420
            Z=None
            if pl[1]>-.9:   # pezzi di tetto: restano attaccati alla faccia piu' vicina, non oltre il colmo
                u0,u1,v0,v1=max(0,x-12),min(256,x+w+12),max(0,y-12),min(450,y+h+12); u0,u1,v0,v1=max(0,x-30),min(256,x+w+30),max(0,y-30),min(450,y+h+30); sub=(GR[ID[v0:v1,u0:u1]]==gr)&(ID[v0:v1,u0:u1]>=0)
                if sub.any(): yy,xx=np.nonzero(sub); yy=yy+v0; xx=xx+u0; Z=(yy,xx,np.array([PL[k] for k in ID[yy,xx]]))
            C.append((x,y,w,h,ar)); piano=abs(pl[1]+1)<.03 and pl[0]*xs.mean()+pl[1]*ys.mean()+pl[2]<5   # gradini e zoccoli: stesi a terra

            if piano and s.piedi: pl=(0,-1,yb+1.); lo,hi,piano=-2,420,False   # ceste e barili del mercato: in piedi davanti al banco
            def H(X,Y):
                if piano: return .3
                h_=max(-2.,lo,min(420.,hi,pl[0]*X+pl[1]*Y+pl[2]))
                if Z is not None:
                    d2=(Z[1]+.5-X)**2+(Z[0]+.5-Y)**2; j=d2.argmin(); ff=s.F[ID[Z[0][j],Z[1][j]]]; hn=min(max(float(Z[2][j]@np.array([Z[1][j]+.5,Z[0][j]+.5,1])),min(q[2] for q in ff)),max(q[2] for q in ff)); h_=hn-.8*d2[j]**.5 if Y<Z[0][j]+.5 else min(max(h_,hn-1.2*d2[j]**.5-1),hn+1)   # oltre il colmo si scende sul retro
                return float(h_)
            hu=cv2.convexHull(np.stack([np.concatenate([xs,xs+1]),np.concatenate([ys,ys+1])],1).astype(np.float32).reshape(-1,1,2)); hu=cv2.approxPolyDP(hu,1.2,True)[:,0]
            if len(hu)>=3: s.tag=(gr,'R'); s.add([(float(q[0]),float(q[1]),H(q[0],q[1])) for q in hu],True)
        s.comp=C
    def mappa(s,sh,salta=None):  # per ogni pixel: quale faccia si vede e i coefficienti del suo piano h=ax+by+c
        Hm=np.full(sh,-1e9); ID=np.full(sh,-1,int); PL=[]
        for k,f in enumerate(s.F):
            p=np.array([[q[0],q[1],1] for q in f]); co=np.linalg.lstsq(p,np.array([q[2] for q in f]),rcond=None)[0]; PL.append(co)
            if salta is not None and salta[k]: continue
            m=np.zeros(sh,np.uint8); cv2.fillPoly(m,[np.round(p[:,:2]*16-8).astype(np.int32)],1,cv2.LINE_8,4); ys,xs=np.nonzero(m)
            h=co[0]*(xs+.5)+co[1]*(ys+.5)+co[2]; g=h>Hm[ys,xs]; Hm[ys[g],xs[g]]=h[g]; ID[ys[g],xs[g]]=k
        return ID,PL
def stacca(lab,st,n,op,cop=None):   # stacca croci e pinnacoli dal bordo di tetto a cui sono attaccati
    st=[list(q) for q in st]; P=set()
    for i in range(1,n):
        x,y,w,h,ar=st[i]
        if ar<20 or h<9: continue
        M_=lab==i; y1=y; c0=None; ok=0
        for q in range(y,y+h):
            xs=np.nonzero(op[q,max(0,x-2):x+w+2])[0]; xc=np.nonzero(M_[q])[0]
            if len(xc)==0: break
            # tratto opaco che contiene i pixel del pezzo
            a=b=int(xc[len(xc)//2])
            while a>0 and op[q,a-1]: a-=1
            while b<255 and op[q,b+1]: b+=1
            if xc[-1]-xc[0]>24 or b-a>24: break
            if cop is not None and q-y>=8 and cop[q,a:b+1].mean()>.3: break   # qui comincia la guglia
            c=(a+b)/2
            if c0 is None: c0=c
            if abs(c-c0)>5.5: break
            if q-y<3: c0=(c0+c)/2
            y1=q+1
        KX=np.nonzero(M_[:y1].any(0))[0]
        for lim in(1.05,1.3):   # toglie dal basso il pezzo di tetto
            z=y1; KX=np.nonzero(M_[:z].any(0))[0]
            while z-y>=8 and len(KX) and KX[-1]-KX[0]+1>lim*(z-y): z-=1; KX=np.nonzero(M_[:z].any(0))[0]
            if z-y>=8: break
        y1=z
        if y1-y>=8 and y1<y+h:
            K=M_.copy(); K[y1:]=False; j=len(st); lab[K]=j; ys,xs=np.nonzero(K); st.append([xs.min(),y,xs.max()-xs.min()+1,y1-y,len(xs)]); P.add(j)
            ys,xs=np.nonzero(M_&~K); st[i]=[xs.min(),ys.min(),xs.max()-xs.min()+1,ys.max()-ys.min()+1,len(xs)]
        elif y1-y>=8 and y1==y+h: P.add(i)
    return lab,st,P
def simm(m): f=m[:,::-1]; return (m&f).sum()/max(1,(m|f).sum())
def ye_(a,b): return max(a[1],b[1])  # la spalla e' riferita allo spigolo davanti
import json,glob
QUI=os.path.dirname(os.path.abspath(__file__))
QO=json.load(open(QUI+'/q.json')) if os.path.exists(QUI+'/q.json') else {}
def qcv(c,q0):   # coordinate del foglio ingrandito -> pixel dell'immagine
    ox,y0=q0; k=c[0]; v=[float(x) for x in c[1:]]; X=lambda x:(x-ox)/3.9; Y=lambda y:y/3.9+y0
    if k in 'GH' or k=='K': t='XYY'+'XY'*20
    elif k=='A': t='XYYXYXYXYY'
    elif k=='W': t='XYY'*20
    elif k=='Y': t='XYXY'+'XY'*30
    elif k=='N': t='Y'+'XY'*20
    return [X(a) if z=='X' else Y(a) for a,z in zip(v,t)]
def leggi():
    R={}; O={}
    for f in glob.glob(QUI+'/fogli/*.json'): O.update(json.load(open(f)))
    for fn in sorted(glob.glob(QUI+'/case/*.txt')):
        cur=None
        for ln in open(fn):
            ln=ln.split('#')[0].strip()
            if not ln: continue
            if ln[0]=='@':
                t=ln[1:].split(); pxm='px' in t; vec=R.get(t[0]); q0=QO.get(t[0]); ora=[]; cur=R[t[0]]=[t[1:]]; ox,oy,K,y0=(MX,0,1/MK,MY) if t[0]=='mercato' else (0,0,1,0) if 'px' in t else O[t[0]]; cur[0]=[q for q in t[1:] if q!='px' and not q.startswith('keep=') and q!='prima']; tile=ox
                if vec and (q0 and any(q.startswith('keep=') or q=='prima' for q in t[1:])): cur[0]=vec[0]; cur+=[vec[int(i)] for q in t if q.startswith('keep=') for i in q[5:].split(',')]
                continue
            if ln.startswith('keep='): cur+=[vec[int(i)] for i in ln[5:].split(',')]; continue
            for c in ln.split(';'):
                c=c.split()
                if c and pxm and c[0] in 'GAWYKHNVO': cur.append([c[0]]+[float(x) for x in c[1:]]); continue
                if c and c[0] in 'GAWYKHN': cur.append([c[0]]+qcv(c,q0)); continue
                if c: cur.append(conv(c,lambda v:float(v)*MK+MX if ox==MX else (float(v)-ox)/K,lambda v:(float(v)-oy)/K+y0,lambda v:float(v)/K))
    return R
def conv(c,X,Y,W):
    k=c[0]; sp=None
    if c[-1][0]=='~': q_=[float(v) for v in c[-1][1:].split(',')]; sp={'s':q_[:2]}; c=c[:-1]
    if sp and len(q_)>2: sp['e']=(W(q_[2]),W(q_[3]),0)
    if k in('B','T'):
        o=[k,X(c[1]),Y(c[2]),X(c[3]),X(c[4]),Y(c[5])]
        if len(c)>6:
            q=c[6]; o.append(q); a=c[7:]
            if q in('gl','gr','p'): o+=[Y(v) for v in a]
            elif q=='h': o+=[X(a[0]),Y(a[1]),X(a[2]),Y(a[3])]
            elif q in('m','mp'): o+=[float(a[0])]+[Y(v) for v in a[1:]]
            elif q in('sl','sr'): o+=[W(a[0])]
        return o+[sp] if sp else o
    if k=='c': return [k,X(c[1]),Y(c[2]),W(c[3]),Y(c[4])]
    if k=='S': return [k,X(c[1]),X(c[2]),Y(c[3]),Y(c[4])]
    if k in('l','L'):
        o=[k,X(c[1]),Y(c[2])]; i=3
        while i<len(c):
            if c[i]=='d': o+=['d',W(c[i+1]),Y(c[i+2]),Y(c[i+3])]; i+=4
            else: o+=[W(c[i]),Y(c[i+1])]; i+=2
        return o
    if k=='I': return [k]+[Y(v) for v in c[1:6]]+[float(v) for v in c[6:]]
    if k=='P': return [k]+[(X,Y,Y)[i%3](v) for i,v in enumerate(c[1:])]
    raise ValueError(c)
def tettuccio(m,cmds,v):   # corpo con tettuccio a due falde che si infila nel tetto (tettucci.txt): abbaini e corpi centrali dei palazzi
    tipo,lato,ib=v[0],int(v[1]),int(v[2]); xl,yl,xr,yr,el,er,xa,ya=map(float,v[3:11]); pf=[float(x) for x in v[11:]]
    Fq=[f for f,t in zip(m.F,m.T) if t[1] not in 'clLOSDPX']; Q=type('Q',(),{'F':Fq}); quota=lambda x,y: type(m).quota(Q,x,y)
    sl,sr=m.sl,m.sr; B_=[q for q in cmds[1:] if q[0]=='B']
    if ib: b=B_[ib-1]; sl,sr=b[-1]['s'] if isinstance(b[-1],dict) else (sl,sr)
    if lato==2: d=(0.,-1.)
    elif lato==0: d=(1.,-sr)
    else: d=(-1.,-sl)
    if tipo=='r':
        fx,fy=float(b[1]),float(b[2]); g=(lambda x:fy-sl*(fx-x)) if lato==0 else (lambda x:fy-sr*(x-fx)); p=3.; gl,gr=[g(x+p*d[0]*-1*-1)+p*-d[1] for x in(xl,xr)]; yl,yr=gl,gr
    else:
        ql,qr=quota(xl,yl),quota(xr,yr)
        if ql is None or qr is None: print('  abbaino fuori dal tetto',v); return
        gl,gr=yl+ql,yr+qr
        if abs((gr-gl)-(yr-yl))>4: a=((gl-yl)+(gr-yr))/2; gl,gr=yl+a,yr+a
    G=lambda x:gl+(gr-gl)*(x-xl)/(xr-xl); pt=lambda x,y,t,h:(x+d[0]*t,G(x)+d[1]*t-h,h)
    def dietro(x,y):   # dove il punto, spinto in dentro in orizzontale, incontra il tetto
        h=G(x)-y
        for i in range(1,160):
            t=i*.5; q=pt(x,y,t,h); z=quota(q[0],q[1])
            if z is not None and z>=h-.05: return t
        return None
    ta,tl,tr=dietro(xa,ya),dietro(xl,el),dietro(xr,er)
    if ta is None: ta=14. if tipo=='r' else 6.
    ta=min(ta,70. if tipo=='r' else 1.7*(xr-xl)); tl=ta*.4 if tl is None or tl>ta else tl; tr=ta*.4 if tr is None or tr>ta else tr
    F=lambda f: m.add(f if area(f)<0 else f[::-1])
    P=lambda x,y,t=0.: pt(x,y,t,G(x)-y)
    pol=[(xl,yl),(xr,yr),(xr,er),(xa,ya),(xl,el)] if not pf else None
    if pf:
        q=[(pf[i],pf[i+1]) for i in range(0,len(pf),2)]
        for (x0,y0),(x1,y1) in zip(q,q[1:]): F([P(x0,G(x0)),P(x1,G(x1)),P(x1,y1),P(x0,y0)])
    else: F([P(*q) for q in pol])
    vis=lambda f: m.add(f)   # orientate: quelle voltate di spalle le scarta add
    F([P(xl,el),P(xa,ya),P(xa,ya,ta),P(xl,el,tl)]) if lato==1 or lato==2 else None
    F([P(xr,er),P(xa,ya),P(xa,ya,ta),P(xr,er,tr)]) if lato in(0,2) else None
    s_=max(.5,tr if lato==0 else tl)
    if lato==0: F([P(xr,yr),pt(xr,yr,s_,G(xr)-yr),P(xr,er,s_),P(xr,er)]); F([P(xl,el),P(xa,ya),P(xa,ya,ta),P(xl,el,tl)])
    if lato==1: F([P(xl,yl),pt(xl,yl,s_,G(xl)-yl),P(xl,el,s_),P(xl,el)]); F([P(xr,er),P(xa,ya),P(xa,ya,ta),P(xr,er,tr)])
def ricalco(m,k,v):   # volumi ricalcati punto per punto sul disegno (vedi case/40.txt)
    P=lambda x,y,g:(x,y,g-y)          # g = pixel a terra sotto al punto
    def F_(f):                          # orienta la faccia verso chi guarda
        m.add(f if area(f)<0 else f[::-1])
    pt=[tuple(v[i:i+2]) for i in range(0,len(v)-1,2)]
    if k=='W': F_([P(*v[i:i+3]) for i in range(0,len(v),3)])
    elif k=='Z':                        # torre a base quadrata: quota a terra del centro, poi anelli dal basso (lx ly fx fy rx ry); altezza = quota - y del centro
        cg=v[0]; R_=[v[i:i+6] for i in range(1,len(v)-5,6)]
        def an(q): h=cg-(q[1]+q[5])/2; return [(q[0],q[1],h),(q[2],q[3],h),(q[4],q[5],h),(q[0]+q[4]-q[2],q[1]+q[5]-q[3],h)]
        A_=[an(q) for q in R_]
        for a,b in zip(A_,A_[1:]):
            for i in((0,1,2,3) if b[1][0]-b[0][0]<a[1][0]-a[0][0]-.05 and b[2][0]-b[0][0]<a[2][0]-a[0][0] else (0,1)): j=(i+1)%4; F_([a[i],a[j],b[j],b[i]])
        F_(A_[-1])
    elif k=='V':                        # falda piana: 3 punti x y g che danno il piano, poi il contorno x y
        A_=np.array([[v[i],v[i+1],1.] for i in(0,3,6)]); co=np.linalg.solve(A_,[v[i+2]-v[i+1] for i in(0,3,6)]); F_([(x,y,float(co@[x,y,1.])) for x,y in zip(v[9::2],v[10::2])])
    elif k=='O':                        # torre poligonale: cx g n angoli(n, gradi: -90 sinistra, 0 davanti, 90 destra), poi anelli rx ry y (y = centro dell'anello nel disegno)
        cx,g=v[:2]; n=int(v[2]); an=[math.radians(a) for a in v[3:3+n]]; an+=[a+math.pi for a in an[1:-1]] if an[-1]-an[0]>3 else []; rg=[v[i:i+3] for i in range(3+n,len(v)-2,3)]
        Q=lambda q,a:(cx+q[0]*math.sin(a),q[2]+q[1]*math.cos(a),g-q[2])
        for q,w in zip(rg,rg[1:]):
            for a,b in zip(an,an[1:]+an[:1]):
                f=[Q(q,a),Q(q,b),Q(w,b),Q(w,a)]; m.add(f[:3] if w[0]<.3 else [f[0],f[2],f[3]] if q[0]<.3 else f)
    elif k=='Y':                        # parete verticale sopra la linea di terra (xa,ga)-(xb,gb)
        xa,ga,xb,gb=v[:4]; g=lambda x:ga+(gb-ga)*(x-xa)/(xb-xa); F_([P(x,min(y,g(x)),g(x)) for x,y in zip(v[4::2],v[5::2])])
    elif k=='G':                        # tetto a capanna: F gronda davanti, L altra gronda, A colmo davanti, E e Z in fondo
        fx,fy,g,lx,ly,ax,ay,ex,ey,zx,zy=v; h=g-fy; hr=h+(fy+ly)/2-ay; f=(fx,fy,h);l=(lx,ly,h);a=(ax,ay,hr);e=(ex,ey,h);z=(zx,zy,hr); q=lambda p:(p[0],p[1]+p[2],0.)
        F_([l,a,f,q(f),q(l)]); F_([f,e,q(e),q(f)]); F_([f,a,z,e]); r=[a,l,(lx+zx-ax,ly+zy-ay,h),z]
        if (area(r)<0)==(area([f,a,z,e])<0) and lx<fx or (area(r)>0)==(area([f,a,z,e])>0) and lx>fx: F_(r)
    elif k=='A':                        # falda appoggiata: F,E gronda; V,U attacco al muro
        fx,fy,g,ex,ey,vx,vy,ux,uy,gu=v; h=g-fy; hu=gu-uy; f=(fx,fy,h);e=(ex,ey,h);w=(vx,vy,hu);u=(ux,uy,hu); q=lambda p:(p[0],p[1]+p[2],0.)
        F_([f,e,w,u]); F_([f,e,q(e),q(f)]); F_([u,f,q(f),q(u)])
    elif k in 'KH':
        fx,fy,g,lx,ly,rx,ry=v[:7]; h=g-fy; f=(fx,fy,h);l=(lx,ly,h);r=(rx,ry,h);b=(lx+rx-fx,ly+ry-fy,h); q=lambda p:(p[0],p[1]+p[2],0.)
        F_([l,f,q(f),q(l)]); F_([f,r,q(r),q(f)])
        if k=='H': F_([l,f,r,b]); return
        w=v[7:]; w=w if len(w)>2 else w*2; hr=h+(ly+ry)/2-(w[1]+w[3])/2; p1=(w[0],w[1],hr);p2=(w[2],w[3],hr)
        if p1!=p2:
            if w[1]>w[3]: p2=m.piana(f,r,p1,p2); b=m.piana(l,p1,p2,b,12.)
            else: p1=m.piana(l,f,p2,p1); b=m.piana(p1,p2,r,b,12.)
        L_=[[l,f,p1],[f,r,p2,p1],[r,b,p2],[b,l,p1,p2]] if w[1]>w[3] else [[l,f,p2,p1],[f,r,p2],[r,b,p1,p2],[b,l,p1]]
        for t in L_:
            t=[p for i,p in enumerate(t) if i==0 or p!=t[i-1]]
            if len(t)>2: m.add(t)
    elif k=='N':                        # abside: gronde da sinistra a destra e punta
        g=v[0]; E=[tuple(v[i:i+2]) for i in range(1,len(v)-2,2)]; h=g-max(y for _,y in E); ap=(v[-2],v[-1],h+(E[0][1]+E[-1][1])/2-v[-1])
        for a,b in zip(E,E[1:]):
            F_([(*a,h),(*b,h),(b[0],b[1]+h,0.),(a[0],a[1]+h,0.)]); m.add([(*a,h),(*b,h),ap])
def appoggia(m,v,t,e,z=None):
    d,h=m.giu(v[0],v[1]); m.block(v[0],v[1]+d,*v[2:],t,h,e,z)
NORETRO={(l.split()[0],int(l.split()[1])) for l in open(os.path.dirname(os.path.abspath(__file__))+'/noretro.txt') if l.strip() and l[0]!='#'}
NOL={}
for l_ in open(QUI+'/nolarga.txt'):
    l_=l_.split('#')[0].split()
    if l_: NOL[l_[0]]=[int(x)-1 for x in l_[1:]]
PIA={}
for l_ in open(QUI+'/pianta.txt'):
    l_=l_.split('#')[0].split()
    if l_: PIA.setdefault(l_[0],[]).append((int(l_[1]),int(l_[2]),float(l_[3])))
NOQ={}
for l_ in open(QUI+'/noquad.txt'):
    l_=l_.split('#')[0].split()
    if l_: NOQ.setdefault(l_[0],[]).append((int(l_[1]),int(l_[2])))
def compila(n,cmds,res=True):
    op=dict(v.split('=') for v in cmds[0]); s=float(op.get('s',.5)); m=M(float(op.get('l',s)),float(op.get('r',s))); m.o=float(op.get('o',2))
    if n.startswith('chiesa_grande'):   # l'angolo di una falda che cade sull'angolo di una parete ne prende l'altezza: niente fessure sotto la gronda
        PY=[(c[j],c[j+1],c[2]+(c[4]-c[2])*(c[j]-c[1])/(c[3]-c[1])) for c in cmds[1:] if c[0]=='Y' and abs(c[3]-c[1])>1 for j in range(5,len(c)-1,2)]; Q=[]
        for c in cmds:
            if c and c[0]=='W':
                c=list(c)
                for j in range(1,len(c)-2,3):
                    for x,y,g_ in PY:
                        if abs(x-c[j])<1. and abs(y-c[j+1])<1. and g_-y>25 and abs(g_-c[j+2])<9: c[j+2]=g_; break
            Q.append(c)
        cmds=Q
    for ic,c in enumerate(cmds[1:]):
        k=c[0]; m.tag=(ic,k)
        if k in('B','T'):
            sl,sr=m.sl,m.sr
            e=(0,0,0); z=None
            if isinstance(c[-1],dict): m.sl,m.sr=c[-1]['s']; e=c[-1].get('e',e); z=c[-1].get('z'); c=c[:-1]
            m.fac=d_.get('f') if (d_:=cmds[1+ic][-1]) and isinstance(d_,dict) else None
            m.noretro=(n,ic) in NORETRO
            m.linguaf=n in('palazzo_me_0','chiesa_piccola_El-Djazair_1')
            v=[float(x) for x in c[1:6]]; m.block(*v,c[6:],0.,e,z) if k!='T' else appoggia(m,v,c[6:],e,z); m.fac=None; m.sl,m.sr=sl,sr
        elif k=='C':
            v=[float(q) for q in c[1:]]; m.tag=(ic,'c'); m.camino(v[0],v[4],0,v[3],v[1],v[2],v[5],v[6],v[7:] if len(v)>7 else None)
        elif k=='c':
            x,y,w,yt=map(float,c[1:5]); o=m.o; m.o=0; m.camino(x,y,w,yt); m.o=o
        elif k in('l','L'):
            cx,cy=float(c[1]),float(c[2]); d,h0=m.giu(cx,cy) if k=='l' else (0,0.); pr=[];i=3
            while i<len(c):
                if c[i]=='d':
                    r,yb,ya=map(float,c[i+1:i+4]); pr+=[(r*math.cos(t),yb-(yb-ya)*math.sin(t)) for t in(0,.4,.8,1.2,math.pi/2)]; i+=4
                else: pr.append((float(c[i]),float(c[i+1]))); i+=2
            if d: pr=[(pr[0][0],cy+d)]+pr; cy+=d   # il tamburo scende fino al tetto
            hf=m.quota(cx,pr[0][1]+.5*pr[0][0]) if k=='l' and pr[0][0]>12 else None   # il piede davanti tocca il tetto: il tamburo non resta sospeso
            if hf is not None and 0<h0-hf<25 and not n.startswith('chiesa_grande'): h0=hf
            if n.startswith('chiesa_grande') and k=='l':
                m.assi[ic]=(cx,cy+h0,pr[:])
                if pr[0][0]>20: q_=min(26.,h0); pr=[(pr[0][0],cy+q_)]+pr; m.lathe(cx,cy+q_,h0-q_,pr); continue   # il tamburo prosegue sotto il tetto: niente buchi al piede
            m.lathe(cx,cy,h0,pr)
        elif k in 'GAWYKHNVOZ': ricalco(m,k,[float(x) for x in c[1:]])
        elif k=='J': # scatola sospesa: spigolo davanti x, terra sotto, sinistra, destra, y cima e fondo dello spigolo, pendenze
            fx,g_,xl,xr,yt,yb,sl,sr=[float(x) for x in c[1:9]]; o=(m.sl,m.sr,m.o); m.sl,m.sr,m.o=sl,sr,0; m.block(fx,yb,xl,xr,yt,['f'],max(0.,g_-yb)); m.sl,m.sr,m.o=o
        elif k=='X': # scatola attaccata al muro (balconi.txt): facciata, blocco, spigolo davanti, sinistra, destra, y cima e fondo
            w,ib,fx,xl,xr,yt,yb=[float(x) for x in c[1:8]]; B_=[q for q in cmds[1:] if q[0]=='B'][int(ib)-1]; Fx,Fy=float(B_[1]),float(B_[2]); sl,sr=B_[-1]['s'] if isinstance(B_[-1],dict) else (m.sl,m.sr)
            g=Fy-sl*max(0.,Fx-xr)+sr*(xr-fx) if w<.5 else Fy-sr*(xl-Fx)+sl*(fx-xl); o=(m.sl,m.sr,m.o); m.sl,m.sr,m.o=sl,sr,0; m.block(fx,yb,xl,xr,yt,['f'],max(0.,g-yb)); m.sl,m.sr,m.o=o
        elif k=='I': # isolato esagonale con cortile: base, gronda, colmo davanti, colmo ai lati, colmo dietro
            # z: base ai lati (dy sx, dy dx), gronda ai lati, spigoli davanti (dx), 5 punti del colmo (dx dy)
            z=c[-1]['z'] if isinstance(c[-1],dict) else [0]*18; c=c[:-1] if isinstance(c[-1],dict) else c; yb,ye,yr,yl,yk=map(float,c[1:6]); q=1/2.6; hw=yb-ye; fz=float(c[6]) if len(c)>6 else .5; hr=hw+(ye-yr)*fz
            Lb,Fl,Fr,Rb=(30*q+z[16],yb-93*q+z[0],0),(207*q+z[4],yb,0),(467*q+z[5],yb,0),(634*q+z[17],yb-93*q+z[1],0); up=lambda p,h:(p[0],p[1]-h,h)
            for a,b in((Lb,Fl),(Fl,Fr),(Fr,Rb)): m.add([a,b,up(b,hw),up(a,hw)])
            e=[(6*q+z[16]*.5,ye-107*q+z[2],hw),(200*q+z[4],ye,hw),(477*q+z[5],ye,hw),(657*q+z[17]*.5,ye-107*q+z[3],hw)]; k_=[(x*q+z[6+2*i],y+z[7+2*i],hr) for i,(x,y) in enumerate(((132,yl),(252,yr),(427,yr),(547,yl)))]; Z=(350*q+z[14],yk+z[15],hr)
            if fz<.2: e=[(Lb[0],e[0][1],hw),(Fl[0],ye,hw),(Fr[0],ye,hw),(Rb[0],e[3][1],hw)]   # terrazza: niente gronda sporgente
            for i in range(3): m.add([e[i],e[i+1],k_[i+1],k_[i]])
            C=(350*q,yr-12,hr-70*fz)
            for a,b in((k_[0],k_[1]),(k_[1],k_[2]),(k_[2],k_[3]),(k_[3],Z),(Z,k_[0])): m.add([a,b,C])
        elif k=='D': tettuccio(m,cmds,c[1:])
        elif k=='S': # sagoma in piedi (croci): x0 x1 cima base
            x0,x1,yt,yb=map(float,c[1:5]); g=yb+m.q((x0+x1)/2,yb); m.add([(x0,yb,g-yb),(x1,yb,g-yb),(x1,yt,g-yt),(x0,yt,g-yt)],True)
        elif k=='P': # poligono libero: x y gy  (gy = pixel a terra sotto al punto)
            v=[float(x) for x in c[1:]]; m.add([(v[i],v[i+1],v[i+2]-v[i+1]) for i in range(0,len(v),3)],True)
        else: raise ValueError(c)
    Q_={(round(x,3),round(y,3)) for x,y in m.muri}   # i muri si infilano di un filo sotto la gronda: niente fessure abbassando la vista
    for i,(f,t) in enumerate(zip(m.F,m.T)):
        if t[1] in 'BT' and len(f)==4 and all((round(f[j][0],3),round(f[j][1],3)) in Q_ for j in(2,3)) and f[0][2]<f[3][2]-3 and abs(f[0][0]-f[3][0])<.01: m.F[i]=f[:2]+[(p[0],p[1]-2.5,p[2]+2.5) for p in f[2:]]
        elif t[1] in 'WKGA' and len(f)==4:   # lo stesso per i muri ricalcati
            for j in range(4):
                p=[f[(j+q)%4] for q in range(4)]
                if p[0][2]<1 and p[1][2]<1 and min(p[2][2],p[3][2])>12 and abs(p[0][0]-p[3][0])<.6 and abs(p[1][0]-p[2][0])<.6: m.F[i]=p[:2]+[(q[0],q[1]-2.5,q[2]+2.5) for q in p[2:]]; break
    m.nf=len(m.F)
    m.piedi=n=='mercato'; m.palazzo=n.startswith('palazzo'); m.nopali=n in('case_Firenze_0','case_Wien_1','case_Stockholm_0')
    m.noq=NOQ.get(n,[]); m.nolar=NOL.get(n,()); m.pia=PIA.get(n,[])
    if res: m.residui(alpha(n))
    return m
