// Размыв рельефа: русловая эрозия (stream power, неявная схема Брауна — Уиллетта) по сети стока с заливкой впадин,
// склоновый смыв и дождевые капли с переносом и отложением наносов. Собирается bake_land.py.
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float h; int i; } Nd;
static void up(Nd*a,int k){ Nd v=a[k]; while(k>0){int p=(k-1)>>1; if(a[p].h<=v.h)break; a[k]=a[p]; k=p;} a[k]=v; }
static void dn(Nd*a,int n){ Nd v=a[0]; int k=0; for(;;){int c=2*k+1; if(c>=n)break; if(c+1<n&&a[c+1].h<a[c].h)c++; if(a[c].h>=v.h)break; a[k]=a[c]; k=c;} a[k]=v; }
static unsigned long long sd=88172645463325252ULL; static float rnd(void){ sd^=sd<<13; sd^=sd>>7; sd^=sd<<17; return (sd>>40)/16777216.f; }
// h — высоты n×n, шаг dx; U — поднятие за шаг; Kf — размываемость (0 — не трогать); area — площадь водосбора на выходе
void fluvial(float*h,const float*U,const float*Kf,float*area,int n,float dx,int steps,float K,float m,float D){
  int N=n*n; int*ord=malloc(4*N),*rec=malloc(4*N); float*w=malloc(4*N),*t=malloc(4*N); char*seen=malloc(N); Nd*hp=malloc(sizeof(Nd)*N);
  int ox[8]={1,-1,0,0,1,1,-1,-1},oy[8]={0,0,1,-1,1,-1,1,-1};
  for(int s=0;s<steps;s++){
    int nh=0,no=0; memset(seen,0,N); for(int i=0;i<N;i++) h[i]+=U[i];
    for(int j=0;j<n;j++)for(int i=0;i<n;i++) if(i==0||j==0||i==n-1||j==n-1){int k=j*n+i; w[k]=h[k]; rec[k]=k; seen[k]=1; hp[nh].h=h[k]; hp[nh].i=k; up(hp,nh++);}
    while(nh){ Nd c=hp[0]; hp[0]=hp[--nh]; if(nh)dn(hp,nh); int k=c.i,x=k%n,y=k/n; ord[no++]=k;
      for(int q=0;q<8;q++){int a=x+ox[q],b=y+oy[q]; if(a<0||b<0||a>=n||b>=n)continue; int z=b*n+a; if(seen[z])continue; seen[z]=1; w[z]=fmaxf(h[z],c.h+1e-4f); rec[z]=k; hp[nh].h=w[z]; hp[nh].i=z; up(hp,nh++);} }
    for(int k=0;k<N;k++){int x=k%n,y=k/n; if(x==0||y==0||x==n-1||y==n-1)continue; float b=0; int r=rec[k];
      for(int q=0;q<8;q++){int z=(y+oy[q])*n+x+ox[q]; float g=(w[k]-w[z])/(q<4?1.f:1.41421f)*(0.45f+rnd()); if(g>b){b=g;r=z;}} rec[k]=r;}
    // порядок обхода: по залитой высоте (rec всегда ниже)
    for(int i=0;i<N;i++) area[i]=dx*dx;
    for(int q=no-1;q>=0;q--){int k=ord[q]; if(rec[k]!=k) area[rec[k]]+=area[k];}
    for(int q=0;q<no;q++){int k=ord[q],r=rec[k]; if(r==k||Kf[k]<=0)continue; int d=abs(k-r); float L=dx*((d==1||d==n)?1.f:1.41421f);
      if(h[k]>h[r]){ float f=K*Kf[k]*powf(area[k],m)/L; h[k]=(h[k]+f*h[r])/(1.f+f);} else h[k]+=0.25f*Kf[k]*(w[k]-h[k]); }   // впадина заносится наносами
    if(D>0){ memcpy(t,h,4*N); for(int j=1;j<n-1;j++)for(int i=1;i<n-1;i++){int k=j*n+i; if(Kf[k]>0) h[k]+=D*Kf[k]*(t[k-1]+t[k+1]+t[k-n]+t[k+n]-4*t[k]);} }
  }
  free(ord);free(rec);free(w);free(t);free(seen);free(hp);
}
// капли: промоины и конусы выноса; hd — твёрдость (0 — не размывается); dep — толщина отложений
void drops(float*h,const float*Kf,float*dep,int n,float dx,int cnt,int life,float cap,float er,float de){
  for(int c=0;c<cnt;c++){ float x=1+rnd()*(n-3),y=1+rnd()*(n-3),vx=0,vy=0,v=1,w=1,s=0;
    for(int l=0;l<life;l++){ int i=(int)x,j=(int)y; float u=x-i,q=y-j; int k=j*n+i; float a=h[k],b=h[k+1],e=h[k+n],f=h[k+n+1];
      float gx=((b-a)*(1-q)+(f-e)*q)/dx, gy=((e-a)*(1-u)+(f-b)*u)/dx, h0=(a*(1-u)+b*u)*(1-q)+(e*(1-u)+f*u)*q;
      vx=vx*0.35f-gx*0.65f; vy=vy*0.35f-gy*0.65f; float L=sqrtf(vx*vx+vy*vy); if(L<1e-6f)break; vx/=L; vy/=L; x+=vx; y+=vy; if(x<1||y<1||x>=n-2||y>=n-2)break;
      int i1=(int)x,j1=(int)y; float u1=x-i1,q1=y-j1; int k1=j1*n+i1; float h1=(h[k1]*(1-u1)+h[k1+1]*u1)*(1-q1)+(h[k1+n]*(1-u1)+h[k1+n+1]*u1)*q1, dh=h1-h0;
      float C=fminf(fmaxf(-dh/dx,0.004f),0.8f)*v*w*cap; float dm;
      if(s>C||dh>0){ dm=dh>0?fminf(dh,s):(s-C)*de; dm*=Kf[k]; s-=dm; } else { dm=-fminf(fminf((C-s)*er,-dh*0.5f),0.12f)*Kf[k]; s-=dm; }
      if(dm>=0){ h[k]+=dm*(1-u)*(1-q); h[k+1]+=dm*u*(1-q); h[k+n]+=dm*(1-u)*q; h[k+n+1]+=dm*u*q; dep[k]+=dm; }
      else { float W=0; for(int b2=-2;b2<=2;b2++)for(int a2=-2;a2<=2;a2++){ int X=i+a2,Y=j+b2; if(X<0||Y<0||X>=n||Y>=n)continue; float r=2.2f-sqrtf((a2-u)*(a2-u)+(b2-q)*(b2-q)); if(r>0)W+=r; }
        for(int b2=-2;b2<=2;b2++)for(int a2=-2;a2<=2;a2++){ int X=i+a2,Y=j+b2; if(X<0||Y<0||X>=n||Y>=n)continue; float r=2.2f-sqrtf((a2-u)*(a2-u)+(b2-q)*(b2-q)); if(r>0){h[Y*n+X]+=dm*r/W; dep[Y*n+X]+=dm*r/W;} } }
      v=sqrtf(fmaxf(v*v-dh*2.0f,0.05f)); if(v>4)v=4; w*=0.985f; } }
}
// осыпание круче предельного уклона tg
void slump(float*h,const float*Kf,int n,float dx,int it,float tg){ for(int s=0;s<it;s++)for(int j=1;j<n-1;j++)for(int i=1;i<n-1;i++){int k=j*n+i,o[4]={1,-1,n,-n}; if(Kf[k]<=0)continue; for(int q=0;q<4;q++){float d=h[k]-h[k+o[q]]-tg*dx; if(d>0&&Kf[k+o[q]]>0){h[k]-=d*0.25f;h[k+o[q]]+=d*0.25f;}}} }
