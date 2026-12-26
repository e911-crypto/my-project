import numpy as np, math, sys
from scipy import ndimage as nd
S='/tmp/claude-0/s/718508550657/scratchpad'; n=1001
b=open(S+'/m48/h_now.bin','rb').read(); h=np.frombuffer(b[:n*n*4],'<f4').reshape(n,n).copy(); zone=np.frombuffer(b[n*n*4:],'u1').reshape(n,n)
X0=-1000.0; ax=np.arange(n)*2.0+X0
P=dict(cx=-420.,cz=-180.,rx=420.,rz=230.); SPAN=5.0; R2=0.6; TH0=1.15; FE=.28; D=96.
def pt(e,th): return np.array([P['cx']+e*P['rx']*math.cos(th),P['cz']+e*P['rz']*math.sin(th)])
def ramp(t): return np.r_[pt(1-(1-FE)*t,-t*SPAN),-D*t]
def ramp2(u):
    th=TH0+(2*math.pi-R2*SPAN-TH0)*u; ee=1-(1-FE)*R2; return np.r_[pt(1-(1-ee)*u,th),-D*R2*u]
roads=[]  # (x,z,y,hw)
for t in np.linspace(.0,1,400): roads.append((*ramp(t),12.))
for u in np.linspace(.0,1,300): roads.append((*ramp2(u),10.))
roads=np.array(roads)
def road_mask(L):
    """что нельзя трогать на горизонте L: полотно съезда; если съезд выше подошвы — ещё и призма под ним"""
    m=np.zeros((n,n),bool); 
    d_hi=np.full((n,n),1e9); d_lo=np.full((n,n),1e9)
    for x,z,y,hw in roads:
        i=(x-X0)/2; j=(z-X0)/2; R=22; i0,i1=int(i-R),int(i+R)+1; j0,j1=int(j-R),int(j+R)+1
        i0=max(i0,0); j0=max(j0,0)
        yy,xx=np.mgrid[j0:min(j1,n),i0:min(i1,n)]; d=np.hypot(ax[xx]-x,ax[yy]-z)-hw
        T=d_hi if y>L+1.5 else d_lo; s=T[j0:j1,i0:i1]; np.minimum(s,d,out=s)
    # съезд выше подошвы: новая стенка (откос 65°) должна пройти не ближе 6 м от кромки
    ylift=12/math.tan(math.radians(66))
    return (d_hi<ylift+6)|(d_lo<2.5)
prot0=np.zeros((n,n),bool)
XX,ZZ=np.meshgrid(ax,ax)
prot0|=(XX<-968)|(ZZ<-452)                      # граница мира с запасом, дорога к отвалу
prot0|=(zone==4)
W=1.0
def target(L,w):
    """контур расширения: западный и юго-западный борт отходят на w метров"""
    th=np.arctan2((ZZ-P['cz'])/P['rz'],(XX-P['cx'])/P['rx']); th=np.where(th<0,th+2*np.pi,th)
    e=np.hypot((ZZ-P['cz'])/P['rz'],(XX-P['cx'])/P['rx']); g=nd.gaussian_filter1d
    k=np.clip((th-1.75)/.45,0,1)*np.clip((4.35-th)/.45,0,1); k=k*k*(3-2*k)
    r=np.hypot(P['rx']*np.cos(th),P['rz']*np.sin(th)); return e<=1.0+w*k/r
def phase(H,L,w,B=13.0,first=False):
    up=H>L+14.5                       # борт верхнего уступа и всё, что над ним
    if first: up=np.zeros_like(up)|~target(L,w)
    U=up|prot0|road_mask(L)|(~target(L,w+60))
    d=nd.distance_transform_edt(~U)*2
    fl=(np.abs(H-L)<2.2)
    mass=(H>L+2.2)&(d>=(B if not first else 1.0))&(H<L+16)
    # связность с полом
    lab,c=nd.label(mass|fl); return fl,mass,lab
def cut(H,L,m):
    """вынуть массу m до подошвы L, борт 65°"""
    dd=nd.distance_transform_edt(~m)*2; face=L+np.maximum(0,dd-1)*math.tan(math.radians(66)); lim=np.where(dd<9,face,1e9); H2=np.minimum(H,np.where(m,L,lim)); return H2
if __name__=='__main__':
    H=h.copy(); tot=0
    for w in (0,40,80,120):
        for L in (-12,-24,-36,-48,-60,-72,-84,-96):
            fl,m,lab=phase(H,L,w,first=(L==-12))
            if L==-12 and w==0: continue
            # отбрасываем лоскуты уже 8 м
            m=nd.binary_opening(m,iterations=2); l2,c=nd.label(m); sz=nd.sum(m,l2,range(1,c+1)) if c else []
            keep=np.isin(l2,[i+1 for i,s in enumerate(sz) if s*4>400]); H2=cut(H,L,keep); V=float((H-H2).sum()*4); H=H2; tot+=V
            print('фаза +%3d м гор %4d: площадь %6d м2, объём %7d м3 = %5.0f тыс т, взрывов по 9000 т: %4.0f'%(w,L,keep.sum()*4,V,V*2.6/1e3,V*2.6/9000))
        np.save(S+'/m48/pit/H_%d.npy'%w,H)
    print('всего',tot)
    import cv2
    def hs(a):
        gy,gx=np.gradient(a,2.0); v=(-gx*.5+gy*.5+1)/np.sqrt(gx**2+gy**2+1); return np.clip(v*150,0,255).astype('u1')
    s=slice(265,560); q=slice(10,530)
    im=np.vstack([hs(h)[s,q],hs(np.load(S+'/m48/pit/H_40.npy'))[s,q],hs(H)[s,q]]); cv2.imwrite(S+'/m48/pit/a.png',cv2.resize(im,None,fx=2,fy=2))
