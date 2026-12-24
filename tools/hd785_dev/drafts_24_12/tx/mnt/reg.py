import os, math, numpy as np, cv2
from PIL import Image
R=os.environ["R"]; P=np.array(Image.open(R+"/tx/mnt/p328w.png")); N=np.array(Image.open(R+"/tx/mnt/r328.png").convert("RGB")).astype(int)
E=(np.abs(np.diff(N,axis=0,prepend=N[:1])).max(2)>40)|(np.abs(np.diff(N,axis=1,prepend=N[:,:1])).max(2)>40)
D=cv2.distanceTransform((P>=128).astype(np.uint8),cv2.DIST_L2,5)
X0,Y0=int(540*7.443)-int(530*7.443),int(790*7.443)-int(670*7.443)
def reg(b,k=0.91,ox=316.5,oy=350.,a=5.07,rng=70,cap=5.0):
    r,c=np.nonzero(E); x=1200-c; z=1200-r; m=(x>b[0])&(x<b[1])&(z>b[2])&(z<b[3]); x,z=x[m],z[m]
    if len(x)>6000: s=np.random.default_rng(0).choice(len(x),6000,False); x,z=x[s],z[s]
    a=math.radians(a); u=X0+ox+k*(-(x-703.5)*math.cos(a)-(z-79)*math.sin(a)); v=Y0+oy+k*((x-703.5)*math.sin(a)-(z-79)*math.cos(a))
    best=[]
    for st,cen,rad in ((3,(0,0),rng),(1,None,4)):
        if cen is None: cen=best[0][1:]
        best=[]
        for du in range(cen[0]-rad,cen[0]+rad+1,st):
            for dv in range(cen[1]-rad,cen[1]+rad+1,st):
                U=np.clip(np.round(u+du).astype(int),0,P.shape[1]-1); V=np.clip(np.round(v+dv).astype(int),0,P.shape[0]-1); best.append((np.minimum(D[V,U],cap).mean(),du,dv))
        best.sort()
    s,du,dv=best[0]; dx=(-du*math.cos(a)+dv*math.sin(a))/k; dz=(-du*math.sin(a)-dv*math.cos(a))/k
    return len(x),round(s,2),round(dx,1),round(dz,1)
if __name__=="__main__":
    Z={"патроны фильтра масла":(-480,140,330,690),"топливный насос/рейка R.H.":(-100,330,40,330),"термостаты, верх сзади":(500,900,250,620),"картер маховика низ":(600,880,-420,-60),"демпфер сзади":(780,1120,-180,180),
       "опора 61121":(612,810,-30,190),"крышка/шкив спереди":(-900,-640,-100,560),"вентилятор":(-1250,-900,0,1200),"поддон":(-760,-100,-740,-400),"нагреватели":(-700,-560,-700,-560),"труба 18, 5":(30,640,-262,290),"стенка блока":(-600,600,-190,0),"верх, глушитель":(-520,300,700,1000)}
    for n,b in Z.items(): print("%-28s точек %5d  невязка %.2f  лист − модель: x %+6.1f  z %+6.1f мм"%((n,)+reg(b)))
