# наложение одной детали на её рисунок каталога: контур модели в изометрии, сдвиг «разнесения» ищется корреляцией краёв; вывод — доля линий модели, у которых есть линия рисунка
import os,sys,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
sys.path.insert(0,os.environ['R']+'/tx/hp'); from ovl import sample,edges
S=os.environ['S']
def clean(E,n=7):
    from scipy.ndimage import label
    L,k=label(E,np.ones((3,3))); c=np.bincount(L.ravel()); c[0]=0; return (c>=n)[L]
K={369:None,370:(392.6,1071.3,.3142),371:(273.1,1124.9,.3808)}
def go(V,F,fig,box,name,k=None,c0=None,rng=60,sc=4,mir=False):
    P,N=sample(V,F,float(os.environ.get("ST",".30"))); x,y,z=P.T; X0,Y0,kk=K[fig] or (0,0,k); k=k or kk
    u=1.177*(X0+.866*k*(x-z)); v=60+1.177*(Y0+.5*k*(x+z)-k*y); f=Image.open(S+'/cat/fig_%d.png'%fig).convert('L').crop(box); g=np.asarray(f)<128; h,w=g.shape; D=edt(~g); dep=-(x+y+z)/3**.5
    if c0 is None: c0=((box[0]+box[2])/2-(u.min()+u.max())/2,(box[1]+box[3])/2-(v.min()+v.max())/2)
    pad=80; E=edges(u+c0[0]-box[0]+pad,v+c0[1]-box[1]+pad,dep,N,w+2*pad,h+2*pad); E=clean(E); yy,xx=np.nonzero(E); yy-=pad; xx-=pad; best=(9e9,)
    Dp=np.pad(D,rng+pad,constant_values=12.0); Dp=np.minimum(Dp,6.0)
    for st,r in ((3,rng),(1,4)):
        b0=(0,0) if st==3 else best[1:]
        for dy in range(b0[1]-r,b0[1]+r+1,st):
            for dx in range(b0[0]-r,b0[0]+r+1,st):
                e=Dp[yy+dy+rng+pad,xx+dx+rng+pad].mean() if abs(dx)<=rng+pad and abs(dy)<=rng+pad else 9
                if e<best[0]: best=(e,dx,dy)
    e,dx,dy=best; d=Dp[yy+dy+rng+pad,xx+dx+rng+pad]; tot=(c0[0]+dx,c0[1]+dy)
    # наложение в увеличении
    E2=edges((u+tot[0]-box[0])*sc,(v+tot[1]-box[1])*sc,dep,N,w*sc,h*sc); E2=clean(E2,20); im=np.stack([np.asarray(f.resize((w*sc,h*sc),3))]*3,-1).copy(); im[E2]=(230,0,0); Image.fromarray(im).save(S+'/man/%s.png'%name)
    print(name,"рис.",fig,"сдвиг разнесения пкс (%.0f; %.0f)"%tot,"среднее %.2f пкс = %.1f мм"%(e,e/1.177/k),"линий модели ≤ 2 пкс от линии рисунка: %.0f %%"%(100*(d<=2).mean()),(w*sc,h*sc)); return tot
