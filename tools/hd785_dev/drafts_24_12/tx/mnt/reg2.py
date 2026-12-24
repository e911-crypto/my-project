import os, math, numpy as np, cv2
from PIL import Image
R=os.environ["R"]; A=math.radians(5.07)
def load(q):
    P=np.array(Image.open(R+"/tx/mnt/p328%s.png"%q)); N=np.array(Image.open(R+"/tx/mnt/r328%s.png"%q).convert("RGB")).astype(int)
    E=(np.abs(np.diff(N,axis=0,prepend=N[:1])).max(2)>40)|(np.abs(np.diff(N,axis=1,prepend=N[:,:1])).max(2)>40)
    return cv2.distanceTransform((P>=128).astype(np.uint8),cv2.DIST_L2,5),E
def pts(E,b,sg):
    r,c=np.nonzero(E); h=sg*(c-1200); z=1200-r; m=(h>b[0])&(h<b[1])&(z>b[2])&(z<b[3]); h,z=h[m],z[m]
    if len(h)>8000: s=np.random.default_rng(0).choice(len(h),8000,False); h,z=h[s],z[s]
    return h,z
def fit(D,u,v,rng=70,cap=5.0,c0=(0,0)):
    best=[]
    for st,rad in ((3,rng),(1,4)):
        cen=best[0][1:] if best else c0; best=[]
        for du in range(cen[0]-rad,cen[0]+rad+1,st):
            for dv in range(cen[1]-rad,cen[1]+rad+1,st):
                U=np.clip(np.round(u+du).astype(int),0,D.shape[1]-1); V=np.clip(np.round(v+dv).astype(int),0,D.shape[0]-1); best.append((float(np.minimum(D[V,U],cap).mean()),du,dv))
        best.sort()
    return best[0]
# --- вид слева
D,E=load("L"); k=.91; ca,sa=math.cos(A),math.sin(A)
Z={"весь двигатель":(-700,900,-700,1000),"блок и рейка L.H.":(-450,450,-150,330),"крышки головок":(-560,520,330,700),"стартеры, задний низ":(200,640,-250,250),"поддон":(-760,-100,-740,-400),"демпфер":(830,1120,-180,180),"шкив, крышка спереди":(-900,-640,-100,560),"передняя опора":(-900,-640,-480,-340)}
print("ВИД СЛЕВА (якорь — болты задней опоры x 703,5 z 155)")
for n,b in Z.items():
    x,z=pts(E,b,1); u=1972+k*((x-703.5)*ca+(z-155)*sa); v=1160+k*((x-703.5)*sa-(z-155)*ca); s,du,dv=fit(D,u,v); print("%-24s невязка %.2f  лист − модель: x %+6.1f z %+6.1f"%(n,s,(du*ca+dv*sa)/k,(du*sa-dv*ca)/k))
# масштаб и угол по всему двигателю
x,z=pts(E,(-700,900,-700,1000),1); best=[]
for kk in np.arange(.895,.926,.005):
    for a in (4.5,5.07,5.6):
        c,s_=math.cos(math.radians(a)),math.sin(math.radians(a)); u=1972+kk*((x-703.5)*c+(z-155)*s_); v=1160+kk*((x-703.5)*s_-(z-155)*c); s,du,dv=fit(D,u,v,45); best.append((round(s,3),round(kk,3),a,du,dv))
best.sort(); print("масштаб/угол:",best[:4])
# --- вид сзади: h = y (вправо на листе = R.H.? камера сзади, смотрит вперёд: вправо = +y модуля eng)
D,E=load("B")
for sg in (1,-1):
    y,z=pts(E,(-420,420,-420,420),sg); u=1149+k*y; v=1461-k*z; print("ВИД СЗАДИ sg",sg,"картер/маховик:",[round(q,2) for q in fit(D,u,v,40)])
