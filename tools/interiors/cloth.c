/* Ткань для постели: метод позиционных связей. Оси: x — поперёк кровати (стена на −x), y — вверх, z — вдоль. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct{float hx,y0,hz,r,wall,foot,footh,outer;float mu,off;}Col;
static void collide(float*p,const float*q,const Col*c){
 float n[3]={0,0,0};int hit=0;
 /* матрас: скруглённый короб, верх y=0 */
 float ex=c->hx-c->r,ez=c->hz-c->r,cy=-c->r,ly=c->y0+c->r;float ax=p[0]<-ex?-ex:p[0]>ex?ex:p[0],az=p[2]<-ez?-ez:p[2]>ez?ez:p[2],ay=p[1]>cy?cy:p[1]<ly?ly:p[1];float dx=p[0]-ax,dy=p[1]-ay,dz=p[2]-az,d=sqrtf(dx*dx+dy*dy+dz*dz),R=c->r+c->off;
 if(d<R){if(d>1e-6f){float k=(R-d)/d;p[0]+=dx*k;p[1]+=dy*k;p[2]+=dz*k;n[0]=dx/d;n[1]=dy/d;n[2]=dz/d;}else{p[1]=c->off;n[1]=1;}hit=1;}
 if(p[0]<c->wall+c->off){p[0]=c->wall+c->off;if(!hit){n[0]=1;n[1]=n[2]=0;hit=1;}}
 if(p[0]>c->outer-c->off){p[0]=c->outer-c->off;if(!hit){n[0]=-1;n[1]=n[2]=0;hit=1;}}
 if(p[1]<c->footh&&p[2]>c->foot-c->off&&p[2]<c->foot+.05f){p[2]=c->foot-c->off;if(!hit){n[2]=-1;n[0]=n[1]=0;hit=1;}}
 if(hit){float vx=p[0]-q[0],vy=p[1]-q[1],vz=p[2]-q[2],vn=vx*n[0]+vy*n[1]+vz*n[2];vx-=vn*n[0];vy-=vn*n[1];vz-=vn*n[2];float v=sqrtf(vx*vx+vy*vy+vz*vz);float k=v<c->mu*.004f?1.f:.35f;p[0]-=vx*k;p[1]-=vy*k;p[2]-=vz*k;}}
void sim(int n,float*P,int ne,const int*E,const float*L,const float*K,int nt,const int*T,float vol,float pk,int steps,int sub,int it,float selfr,const float*C,float damp,int nv){
 Col c;memcpy(&c,C,sizeof(Col));float*Q=malloc(n*12),*V=calloc(n*3,4);float dt=1.f/60/sub;int H=1<<16;int*hd=malloc(H*4),*nx=malloc(n*4);
 float out0=c.outer;for(int s=0;s<steps*sub;s++){{float q=(s/(float)(steps*sub)-.35f)/.4f;q=q<0?0:q>1?1:q;c.outer=out0+(1-q)*.18f;}memcpy(Q,P,n*12);for(int i=0;i<n;i++){V[i*3+1]-=9.81f*dt;for(int a=0;a<3;a++){V[i*3+a]*=damp;P[i*3+a]+=V[i*3+a]*dt;}}
  for(int r=0;r<it;r++){
   if(nt&&(r&3)==0){float v=0;for(int t=0;t<nt;t++){const float*a=P+3*T[t*3],*b=P+3*T[t*3+1],*d=P+3*T[t*3+2];v+=a[0]*(b[1]*d[2]-b[2]*d[1])+a[1]*(b[2]*d[0]-b[0]*d[2])+a[2]*(b[0]*d[1]-b[1]*d[0]);}v/=6;float pr=(vol-v)*pk;if(pr<0)pr=0;for(int t=0;t<nt;t++){float*a=P+3*T[t*3],*b=P+3*T[t*3+1],*d=P+3*T[t*3+2];float u[3],w[3],m[3];for(int k=0;k<3;k++){u[k]=b[k]-a[k];w[k]=d[k]-a[k];}m[0]=u[1]*w[2]-u[2]*w[1];m[1]=u[2]*w[0]-u[0]*w[2];m[2]=u[0]*w[1]-u[1]*w[0];for(int k=0;k<3;k++){float g=m[k]*pr;a[k]+=g;b[k]+=g;d[k]+=g;}}}
   for(int e=0;e<ne;e++){float*a=P+3*E[e*2],*b=P+3*E[e*2+1];float x=b[0]-a[0],y=b[1]-a[1],z=b[2]-a[2],d=sqrtf(x*x+y*y+z*z)+1e-9f,k=K[e];if(k<0){if(d>=L[e])continue;k=-k;}float g=k*.5f*(d-L[e])/d;x*=g;y*=g;z*=g;a[0]+=x;a[1]+=y;a[2]+=z;b[0]-=x;b[1]-=y;b[2]-=z;}
   if(selfr>0&&(r==it/2||r==it-1)){float g=1.f/selfr;memset(hd,255,H*4);
#define HS(a,b,c_) (((a)*73856093^(b)*19349663^(c_)*83492791)&(H-1))
    for(int i=0;i<n;i++){int a=(int)floorf(P[i*3]*g),b=(int)floorf(P[i*3+1]*g),d=(int)floorf(P[i*3+2]*g),h=HS(a,b,d);nx[i]=hd[h];hd[h]=i;}
    for(int i=0;i<n;i++){int a=(int)floorf(P[i*3]*g),b=(int)floorf(P[i*3+1]*g),d=(int)floorf(P[i*3+2]*g);for(int u=-1;u<2;u++)for(int v=-1;v<2;v++)for(int w=-1;w<2;w++)for(int j=hd[HS(a+u,b+v,d+w)];j>=0;j=nx[j]){if(j<=i)continue;if(nv){int da=abs(i/nv-j/nv),db=abs(i%nv-j%nv);if(da<3&&db<3)continue;}float x=P[j*3]-P[i*3],y=P[j*3+1]-P[i*3+1],z=P[j*3+2]-P[i*3+2],q=x*x+y*y+z*z;if(q<selfr*selfr&&q>1e-12f){q=sqrtf(q);float k=.45f*(selfr-q)/q;P[i*3]-=x*k;P[i*3+1]-=y*k;P[i*3+2]-=z*k;P[j*3]+=x*k;P[j*3+1]+=y*k;P[j*3+2]+=z*k;}}}}
   for(int i=0;i<n;i++)collide(P+3*i,Q+3*i,&c);}
  for(int i=0;i<n*3;i++){V[i]=(P[i]-Q[i])/dt;if(V[i]>3)V[i]=3;if(V[i]<-3)V[i]=-3;}}
 free(Q);free(V);free(hd);free(nx);}
