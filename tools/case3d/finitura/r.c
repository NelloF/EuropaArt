// r tris.bin tex.rgba W H out.ppm elev scala shade
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
int main(int a,char**A){FILE*f=fopen(A[1],"rb");int n;fread(&n,4,1,f);float*T=malloc(n*60);fread(T,60,n,f);fclose(f);int tw=atoi(A[3]),th=atoi(A[4]);unsigned char*X=malloc(tw*th*4);f=fopen(A[2],"rb");fread(X,1,tw*th*4,f);fclose(f);
 double e=atof(A[6])*M_PI/180,S5=sin(50*M_PI/180),C5=cos(50*M_PI/180),a1=sin(e)/S5,b1=cos(e)/C5;float K=atof(A[7]);int sh=atoi(A[8]);int W=256*K,H=atoi(A[9])*K;float y0=atof(A[10]);
 float*Z=malloc(W*H*4),*I=malloc(W*H*12);for(int i=0;i<W*H;i++){Z[i]=-1e9;I[i*3]=112;I[i*3+1]=128;I[i*3+2]=86;}
 for(int ps=0;ps<2;ps++)for(int t=0;t<n;t++){float*q=T+t*15;float p[3][5];for(int i=0;i<3;i++){float x=q[i*5],y=q[i*5+1],h=q[i*5+2];p[i][0]=x*K;p[i][1]=((y+h)*a1-h*b1-y0)*K;p[i][2]=(y+h)*cos(e)/S5+h*sin(e)/C5;p[i][3]=q[i*5+3];p[i][4]=q[i*5+4];}
  float D=(p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[2][0]-p[0][0])*(p[1][1]-p[0][1]);if(fabsf(D)<1e-4)continue;
  float ux=q[5]-q[0],uy=(q[6]+q[7]-q[1]-q[2])/S5,uz=(q[7]-q[2])/C5,vx=q[10]-q[0],vy=(q[11]+q[12]-q[1]-q[2])/S5,vz=(q[12]-q[2])/C5;float nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx,l=sqrtf(nx*nx+ny*ny+nz*nz)+1e-9;if(ny*cos(e)+nz*sin(e)<0){nx=-nx;ny=-ny;nz=-nz;}float li=.35f+.65f*fmaxf(0,(-.55f*nx+.35f*ny+.76f*nz)/l);
  int x0=fmaxf(0,floorf(fminf(p[0][0],fminf(p[1][0],p[2][0])))),x1=fminf(W-1,ceilf(fmaxf(p[0][0],fmaxf(p[1][0],p[2][0])))),Y0=fmaxf(0,floorf(fminf(p[0][1],fminf(p[1][1],p[2][1])))),Y1=fminf(H-1,ceilf(fmaxf(p[0][1],fmaxf(p[1][1],p[2][1]))));
  for(int y=Y0;y<=Y1;y++)for(int x=x0;x<=x1;x++){float xx=x+.5f,yy=y+.5f,w1=((xx-p[0][0])*(p[2][1]-p[0][1])-(p[2][0]-p[0][0])*(yy-p[0][1]))/D,w2=((p[1][0]-p[0][0])*(yy-p[0][1])-(xx-p[0][0])*(p[1][1]-p[0][1]))/D,w0=1-w1-w2;if(w0<-1e-4||w1<-1e-4||w2<-1e-4)continue;
   float z=w0*p[0][2]+w1*p[1][2]+w2*p[2][2];int k=y*W+x;if(z<Z[k]-(ps?1e-3:0))continue;float u=(w0*p[0][3]+w1*p[1][3]+w2*p[2][3])*tw/256-.5f,v=(w0*p[0][4]+w1*p[1][4]+w2*p[2][4])*th/450-.5f;int iu=floorf(u),iv=floorf(v);float fu=u-iu,fv=v-iv,c[4]={0};for(int j=0;j<4;j++){int xu=iu+(j&1),yv=iv+(j>>1);xu=xu<0?0:xu>=tw?tw-1:xu;yv=yv<0?0:yv>=th?th-1:yv;float w=((j&1)?fu:1-fu)*((j>>1)?fv:1-fv);unsigned char*s=X+(yv*tw+xu)*4;for(int m=0;m<3;m++)c[m]+=s[m]*w*s[3]/255.f;c[3]+=s[3]*w;}
   float al=c[3]/255;if(ps==0){if(al<.5)continue;Z[k]=z;}else if(al>=.5||al<.01)continue;for(int m=0;m<3;m++){float col=al>0?c[m]/al:0;if(sh)col=sh==2?210*li:col*(.5f+.6f*li);I[k*3+m]=I[k*3+m]*(1-(ps?al:1))+col*(ps?al:1);}}}
 f=fopen(A[5],"wb");fprintf(f,"P6 %d %d 255\n",W,H);unsigned char*B=malloc(W*H*3);for(int i=0;i<W*H*3;i++)B[i]=fminf(255,fmaxf(0,I[i]));fwrite(B,3,W*H,f);fclose(f);}
