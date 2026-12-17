"""Наложение модели концевой секции 5111 на фото komatsu.com p10 (вид вдоль d на фланцы) (шаг 5 порядка моделирования).
Запуск: PHOTO_DIR=<папка с 6215-11-5111_PB-JPG-*.jpg> OUT_DIR=<папка вывода> PYTHONPATH=<opencv>:<scikit-image> python3 overlay_5111_p10.py
Ортогональная проекция допустима: вид строго вдоль оси d. Масштаб по шагу окон 190 мм."""
import os
import sys, numpy as np, cv2
sys.path.insert(0, "/home/user/my-project/tools/blender")
import hd785_exhaust_cast as C
PH=os.environ["PHOTO_DIR"]; OUT=os.environ.get("OUT_DIR", ".")
MMPX=0.3371; TILT=1.74
im=cv2.imread(PH+"/6215-11-5111_PB-JPG-10.jpg")
R=cv2.getRotationMatrix2D((1000,1000),TILT,1.0)   # проверим знак наклона по IoU
best=None
us,ys,ds=C.grid()
V=C.sample()[0]; sil=(V<0).any(axis=2)          # проекция вдоль d: (u, y)
# модель в пиксели фото: шаг 0.5 мм -> MMPX
scale=C.H/MMPX
mh=cv2.resize(sil.T.astype(np.uint8)[::-1], None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)  # строки = -y, столбцы = u
for tilt in (TILT,-TILT,0.0):
    R=cv2.getRotationMatrix2D((1000,1000),tilt,1.0)
    imr=cv2.warpAffine(im,R,(2000,2000),borderValue=(255,255,255))
    g=cv2.cvtColor(imr,cv2.COLOR_BGR2GRAY); hsv=cv2.cvtColor(imr,cv2.COLOR_BGR2HSV)
    pm=((g<235)|(hsv[...,1]>30)).astype(np.uint8)
    pm=cv2.morphologyEx(pm,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); pm=cv2.morphologyEx(pm,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(pm); k=1+np.argmax(st[1:,4]); pm=(lab==k).astype(np.uint8)
    pm=cv2.morphologyEx(pm,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
    # заполнить внутренние «дыры» (окна тёмные, не фон)
    ff=pm.copy(); cv2.floodFill(ff,None,(0,0),2); pm=(ff!=2).astype(np.uint8)
    res=cv2.matchTemplate(pm.astype(np.float32), mh.astype(np.float32)*2-1, cv2.TM_CCORR)
    _,mx,_,loc=cv2.minMaxLoc(res)
    full=np.zeros_like(pm); full[loc[1]:loc[1]+mh.shape[0], loc[0]:loc[0]+mh.shape[1]]=mh
    iou=(full&pm).sum()/(full|pm).sum()
    print("tilt",tilt,"IoU %.3f"%iou)
    if best is None or iou>best[0]: best=(iou,tilt,pm,full,loc,imr)
iou,tilt,pm,full,loc,imr=best
print("best tilt",tilt,"IoU %.3f"%iou)
# пиксель -> (u,y): столбец c -> u = us[0] + (c-loc0)*MMPX ; строка r -> y = ys[-1] - (r-loc1)*MMPX
def colext(mask,u):
    c=int(round(loc[0]+(u-us[0])/MMPX)); r=np.where(mask[:,c])[0]
    return (r.max()-r.min()+1)*MMPX if len(r) else 0
def rowext(mask,y,u0,u1):
    r=int(round(loc[1]+(ys[-1]-y)/MMPX)); c0=int(round(loc[0]+(u0-us[0])/MMPX)); c1=int(round(loc[0]+(u1-us[0])/MMPX))
    seg=mask[r,c0:c1]; w=np.where(seg)[0]
    return (w.max()-w.min()+1)*MMPX if len(w) else 0
rows=[("ниппель Ø (u=-95)",lambda m:colext(m,-95)),("бурт Ø (u=-71)",lambda m:colext(m,-71)),
      ("стойки qa−47,75, длина",lambda m:colext(m,-48)),("фланец qa по y (u=-20)",lambda m:colext(m,-20)),
      ("стойки qa+47,75, длина",lambda m:colext(m,48)),("труба между фланцами (u=95)",lambda m:colext(m,95)),
      ("стойки qb−54, длина",lambda m:colext(m,136)),("фланец qb по y (u=210)",lambda m:colext(m,210)),
      ("общая длина (y=0)",lambda m:rowext(m,0,-130,250))]
print("| элемент | фото, мм | модель, мм | откл., мм |")
for name,f in rows:
    a,b=f(pm),f(full); print("| %s | %.1f | %.1f | %+.1f |"%(name,a,b,b-a))
# наложение
ov=imr.copy(); e=cv2.Canny(full*255,50,150); ov[e>0]=(0,0,255)
d=cv2.dilate(e,np.ones((3,3),np.uint8)); ov[d>0]=(0,0,255)
pe=cv2.Canny(pm*255,50,150); ov[pe>0]=(255,140,0)
y0,x0=max(0,loc[1]-80),max(0,loc[0]-80)
crop=ov[y0:loc[1]+mh.shape[0]+80, x0:loc[0]+mh.shape[1]+80]
cv2.putText(crop,"p10: blue - photo outline, red - model; IoU %.3f"%iou,(20,40),cv2.FONT_HERSHEY_SIMPLEX,1.0,(0,0,0),2)
cv2.imwrite(OUT+"/ovl_p10.png",crop)
