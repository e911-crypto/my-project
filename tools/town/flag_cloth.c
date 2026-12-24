// Полотнище флага: сетка NX×NY, связи XPBD, ветер по треугольникам, порывы и вихри бегут вдоль полотна, столкновение со штоком
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define NX 49
#define NY 25
#define N (NX*NY)
typedef float F; static F X[N][3],P[N][3],V[N][3],W[N]; typedef struct{int a,b;F l,c;}Cn; static Cn C[40000]; static int nc;
static F h3(int x,int y,int z){unsigned n=x*374761393u+y*668265263u+z*2147483647u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffffff)/8388607.5f-1.f;}
static F ns(F x,F y,F z){int i=floorf(x),j=floorf(y),k=floorf(z);F u=x-i,v=y-j,w=z-k;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);F r=0;for(int a=0;a<8;a++)r+=h3(i+(a&1),j+((a>>1)&1),k+(a>>2))*((a&1)?u:1-u)*((a&2)?v:1-v)*((a&4)?w:1-w);return r;}
static void con(int a,int b,F c){F d=0;for(int k=0;k<3;k++)d+=(X[a][k]-X[b][k])*(X[a][k]-X[b][k]);C[nc++]=(Cn){a,b,sqrtf(d),c};}
int main(int ac,char**av){F U=atof(av[1]),L=2.4f,H=1.2f;int fr=atoi(av[2]);F warm=atof(av[3]);const F rho=1.2f,mA=0.13f;F dt=1/360.f;srand(3);
 for(int j=0;j<NY;j++)for(int i=0;i<NX;i++){int q=j*NX+i;X[q][0]=L*i/(NX-1);X[q][1]=-H*j/(NY-1);X[q][2]=0.02f*sinf(i*.3f);W[q]=1.f/(mA*L*H/N);if(i==0&&(j%4==0))W[q]=0;}
 #define Q(i,j) ((j)*NX+(i))
 for(int j=0;j<NY;j++)for(int i=0;i<NX;i++){if(i+1<NX)con(Q(i,j),Q(i+1,j),0);if(j+1<NY)con(Q(i,j),Q(i,j+1),0);if(i+1<NX&&j+1<NY){con(Q(i,j),Q(i+1,j+1),2e-5f);con(Q(i+1,j),Q(i,j+1),2e-5f);}if(i+2<NX)con(Q(i,j),Q(i+2,j),2.5e-3f);if(j+2<NY)con(Q(i,j),Q(i,j+2),2.5e-3f);}
 for(int e=nc-1;e>0;e--){int r=rand()%(e+1);Cn t=C[e];C[e]=C[r];C[r]=t;}
 int per=15;/*кадр 1/24 с*/ int warmS=warm*360,tot=warmS+fr*per;
 for(int s=0;s<=tot;s++){F t=s*dt; static F Fo[N][3];memset(Fo,0,sizeof Fo); F gust=U*(1+0.16f*ns(t*.45f,3.1f,7.f)+0.08f*ns(t*1.7f,9.f,2.f));
  for(int j=0;j+1<NY;j++)for(int i=0;i+1<NX;i++)for(int k=0;k<2;k++){int a=Q(i,j),b=k?Q(i+1,j+1):Q(i,j+1),c=k?Q(i+1,j):Q(i+1,j+1);F e1[3],e2[3],n[3],cm[3],vm[3];
   for(int q=0;q<3;q++){e1[q]=X[b][q]-X[a][q];e2[q]=X[c][q]-X[a][q];cm[q]=(X[a][q]+X[b][q]+X[c][q])/3;vm[q]=(V[a][q]+V[b][q]+V[c][q])/3;}
   n[0]=e1[1]*e2[2]-e1[2]*e2[1];n[1]=e1[2]*e2[0]-e1[0]*e2[2];n[2]=e1[0]*e2[1]-e1[1]*e2[0];F A=sqrtf(n[0]*n[0]+n[1]*n[1]+n[2]*n[2])+1e-9f;for(int q=0;q<3;q++)n[q]/=A;A*=.5f;
   F adv=cm[0]-t*U*.62f; F w[3]; /*вихри сходят со штока и бегут по ветру*/ F ed=0.35f+0.65f*fminf(1,cm[0]/0.9f); w[2]=U*ed*(0.34f*ns(adv*1.55f,cm[1]*.8f,t*.6f)+0.20f*ns(adv*3.6f,cm[1]*1.9f+5,t*1.1f)); w[1]=U*(0.05f+0.12f*ns(adv*1.8f,cm[1]*1.5f+11,t*.7f)); w[0]=gust;
   F v[3];for(int q=0;q<3;q++)v[q]=w[q]-vm[q];F vn=v[0]*n[0]+v[1]*n[1]+v[2]*n[2],sp=sqrtf(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);F f=.5f*rho*A*sp*vn*1.35f;F fr2=.5f*rho*A*sp*0.045f;
   for(int q=0;q<3;q++){F g=(f*n[q]+fr2*v[q])/3;Fo[a][q]+=g;Fo[b][q]+=g;Fo[c][q]+=g;}}
  for(int q=0;q<N;q++)if(W[q]>0){Fo[q][1]-=9.81f/W[q];F dm=1-0.35f*dt;for(int k=0;k<3;k++){V[q][k]=V[q][k]*dm+Fo[q][k]*W[q]*dt;F m=40;if(V[q][k]>m)V[q][k]=m;if(V[q][k]<-m)V[q][k]=-m;P[q][k]=X[q][k]+V[q][k]*dt;}}else for(int k=0;k<3;k++)P[q][k]=X[q][k];
  for(int it=0;it<14;it++)for(int e=0;e<nc;e++){int a=C[e].a,b=C[e].b;F wa=W[a],wb=W[b];if(wa+wb==0)continue;F d[3],l=0;for(int k=0;k<3;k++){d[k]=P[a][k]-P[b][k];l+=d[k]*d[k];}l=sqrtf(l)+1e-9f;F al=C[e].c/(dt*dt);F g=(l-C[e].l)/(wa+wb+al)/l*(C[e].c>0?1:1.f);for(int k=0;k<3;k++){P[a][k]-=wa*g*d[k];P[b][k]+=wb*g*d[k];}}
  for(int q=0;q<N;q++)if(W[q]>0){F dx=P[q][0]+0.06f,dz=P[q][2],r=sqrtf(dx*dx+dz*dz);if(r<0.062f&&r>1e-6f){P[q][0]=-0.06f+dx/r*.062f;P[q][2]=dz/r*.062f;}for(int k=0;k<3;k++){V[q][k]=(P[q][k]-X[q][k])/dt;X[q][k]=P[q][k];}}
  if(s>=warmS&&(s-warmS)%per==0)fwrite(X,4,N*3,stdout);
 }}
