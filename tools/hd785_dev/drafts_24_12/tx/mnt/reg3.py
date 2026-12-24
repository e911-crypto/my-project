import os, math, numpy as np, cv2
from PIL import Image
R=os.environ["R"]; Image.MAX_IMAGE_PIXELS=None
def sheet(q): P=np.array(Image.open(R+"/tx/mnt/p328%s.png"%q).convert("L")); return cv2.distanceTransform((P>=128).astype(np.uint8),cv2.DIST_L2,5)
def edges(f):
    N=np.array(Image.open(R+"/tx/mnt/"+f).convert("RGB")).astype(int); return (np.abs(np.diff(N,axis=0,prepend=N[:1])).max(2)>40)|(np.abs(np.diff(N,axis=1,prepend=N[:,:1])).max(2)>40)
def pts(E,h0,sg,b,n=8000):
    r,c=np.nonzero(E); h=h0+sg*(c-2000.); z=2000.-(r-1300.); m=(h>b[0])&(h<b[1])&(z>b[2])&(z<b[3]); h,z=h[m],z[m]
    if len(h)>n: s=np.random.default_rng(0).choice(len(h),n,False); h,z=h[s],z[s]
    return h,z
def fit(D,u,v,c0=(0,0),rng=160,cap=6.0):
    best=[]
    for st,rad in ((5,rng),(1,7)):
        cen=best[0][1:] if best else c0; best=[]
        for du in range(cen[0]-rad,cen[0]+rad+1,st):
            for dv in range(cen[1]-rad,cen[1]+rad+1,st):
                U=np.clip(np.round(u+du).astype(int),0,D.shape[1]-1); V=np.clip(np.round(v+dv).astype(int),0,D.shape[0]-1); best.append((float(np.minimum(D[V,U],cap).mean()),du,dv))
        best.sort()
    return best[0]
if __name__=="__main__":
    k=.91; D=sheet("F"); F=edges("m328L_f.png"); G=edges("m328L_e.png")
    map_=lambda h,z,kk=k:(114+kk*(h+4980),2066-kk*(z-970))       # h = Y Blender (назад +), z
    c0=None
    for kk in (.90,.905,.91,.915,.92):
        h,z=pts(F,-3000,1,(-5100,-1750,900,3200)); print("рама k",kk,[round(q,2) for q in fit(D,*map_(h,z,kk),rng=120)])
    h,z=pts(F,-3000,1,(-5100,-1750,900,3200)); s,du,dv=fit(D,*map_(h,z),rng=120); c0=(du,dv)
    Z={"бампер, лонжерон":(-5100,-3900,900,1700),"стойка":(-4900,-4200,1700,3200),"портал верх":(-3000,-1700,2300,3200),"портал середина":(-3000,-1900,1500,2300),"низ, проушины":(-4300,-2300,700,1300)}
    for n,b in Z.items():
        h,z=pts(F,-3000,1,b); s,du,dv=fit(D,*map_(h,z),c0=c0,rng=60); print("рама  %-20s %5d невязка %.2f назад %+6.1f вверх %+6.1f мм"%(n,len(h),s,du/k,-dv/k))
    Z={"двигатель в проёме":(-3900,-3000,1500,2620),"шкив":(-4120,-3750,1500,2500),"головка/коллектор":(-3650,-3000,1900,2600),"фильтры":(-3750,-3200,1500,1950)}
    for n,b in Z.items():
        h,z=pts(G,-3000,1,b); s,du,dv=fit(D,*map_(h,z),c0=c0,rng=70); print("ДВС   %-20s %5d невязка %.2f назад %+6.1f вверх %+6.1f мм"%(n,len(h),s,du/k,-dv/k))
    # вид сзади
    D=sheet("B"); F=edges("m328B_f.png"); G=edges("m328B_e.png")
    mb=lambda h,z:(1149+k*h,160-k*(z-3135))     # h вправо = −X
    h,z=pts(F,0,1,(-1100,1100,1000,3200)); s,du,dv=fit(D,*mb(h,z),rng=100); c0=(du,dv); print("СЗАДИ рама вся %.2f вправо %+.1f вверх %+.1f"%(s,du/k,-dv/k))
    for n,b in {"верхняя поперечина":(-600,600,2550,3200),"башни":(-1050,1050,2200,3200)}.items():
        h,z=pts(F,0,1,b); s,du,dv=fit(D,*mb(h,z),c0=c0,rng=60); print("  рама %-20s %.2f вправо %+.1f вверх %+.1f"%(n,s,du/k,-dv/k))
    for n,b in {"маховик/фланец":(-360,360,1340,2060),"весь ДВС":(-600,600,1300,2700),"блок верх":(-450,450,2050,2650)}.items():
        h,z=pts(G,0,1,b); s,du,dv=fit(D,*mb(h,z),c0=c0,rng=60); print("  ДВС  %-20s %.2f вправо %+.1f вверх %+.1f"%(n,s,du/k,-dv/k))
