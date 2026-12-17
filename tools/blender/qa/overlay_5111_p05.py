"""Наложение модели концевой секции 5111 на фото komatsu.com p05 (наклонный ракурс) (шаг 5 порядка моделирования).
Запуск: PHOTO_DIR=<папка с 6215-11-5111_PB-JPG-*.jpg> OUT_DIR=<папка вывода> PYTHONPATH=<opencv>:<scikit-image> python3 overlay_5111_p05.py
Наклонный ракурс — только перспективная камера: сначала solvePnP по 10 точкам (торцы 6 стоек, 4 цековки),
потом проекция модели этой камерой. Ортогональная проекция здесь даёт ложные отклонения (ошибка из CLAUDE.md)."""
import os
# ---- 1. камера
import cv2, numpy as np, sys, json
img=np.array([(667,1017),(689,1124),(983,1013),(978,1122),(1277,1012),(1260,1124),(771,1125),(902,1125),(1331,1122),(1460,1122)],np.float64)
sys.path.insert(0, "/home/user/my-project/tools/blender")
import hd785_exhaust_cast as C
# точки модели берутся из модуля отливки (не числами): торцы стоек +y, цековки болтов на тыльной плоскости фланца
obj=[]
for uc in C.POST_U:
    obj += [(uc,C.POST_D[1][1]/2,C.POST_D[1][0]),(uc,C.POST_D[0][1]/2,C.POST_D[0][0])]
obj += [(-C.BX,C.BY,C.D_FB),(C.BX,C.BY,C.D_FB),(C.PITCH-C.BX,C.BY,C.D_FB),(C.PITCH+C.BX,C.BY,C.D_FB)]
obj=np.array(obj,np.float64)
best=None
for f in np.arange(600,20001,50):
    K=np.array([[f,0,1000],[0,f,1000],[0,0,1]],np.float64)
    for mir in (1,-1):
        o=obj*np.array([mir,1,1])
        ok,rv,tv=cv2.solvePnP(o,img,K,None,flags=cv2.SOLVEPNP_ITERATIVE)
        pr,_=cv2.projectPoints(o,rv,tv,K,None); e=np.sqrt(((pr[:,0]-img)**2).sum(1))
        rms=np.sqrt((e**2).mean())
        if tv[2]>0 and (best is None or rms<best[0]): best=(rms,f,mir,rv,tv,e)
rms,f,mir,rv,tv,e=best
print("best f %.0f mirror %d rms %.2f px  dist %.0f mm"%(f,mir,rms,np.linalg.norm(tv)))
print("per-point err px", np.round(e,1))
json.dump(dict(f=float(f),mir=mir,rv=rv.ravel().tolist(),tv=tv.ravel().tolist()),open(os.environ.get("OUT_DIR", ".")+"/cam05.json","w"))

# ---- 2. наложение
import sys, json, numpy as np, cv2
sys.path.insert(0, "/home/user/my-project/tools/blender")
import hd785_exhaust_cast as C
PH=os.environ["PHOTO_DIR"]; OUT=os.environ.get("OUT_DIR", ".")
c=json.load(open(OUT+"/cam05.json")); f=c["f"]
K=np.array([[f,0,1000],[0,f,1000],[0,0,1]],np.float64); rv=np.array(c["rv"]); tv=np.array(c["tv"])
im=cv2.imread(PH+"/6215-11-5111_PB-JPG-05.jpg")
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
pm=((g<235)|(hsv[...,1]>30)).astype(np.uint8)
pm=cv2.morphologyEx(pm,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); pm=cv2.morphologyEx(pm,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
n,lab,st,_=cv2.connectedComponentsWithStats(pm); pm=(lab==1+np.argmax(st[1:,4])).astype(np.uint8)
ff=pm.copy(); cv2.floodFill(ff,None,(0,0),2); pm=(ff!=2).astype(np.uint8)
us,ys,ds=C.grid(); V=C.sample()[0]
I=np.argwhere(V<0)
P=np.stack([-us[I[:,0]],ys[I[:,1]],ds[I[:,2]]],1).astype(np.float64)
pr,_=cv2.projectPoints(P,rv,tv,K,None); pr=np.round(pr[:,0]).astype(int)
mm=np.zeros_like(pm); ok=(pr[:,0]>=0)&(pr[:,0]<2000)&(pr[:,1]>=0)&(pr[:,1]<2000); mm[pr[ok,1],pr[ok,0]]=1
mm=cv2.morphologyEx(cv2.dilate(mm,np.ones((3,3),np.uint8)),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
ff=mm.copy(); cv2.floodFill(ff,None,(0,0),2); mm=(ff!=2).astype(np.uint8)
iou=(mm&pm).sum()/(mm|pm).sum(); print("IoU %.3f"%iou)
# локальные отклонения: расстояние от контура модели до контура фото (мм по масштабу в точке)
ce_m=cv2.Canny(mm*255,50,150)>0; ce_p=cv2.Canny(pm*255,50,150)>0
dt_p=cv2.distanceTransform((~ce_p).astype(np.uint8),cv2.DIST_L2,5)
mmpx=float(tv[2])/f   # мм на пиксель на глубине центра детали
dev=dt_p[ce_m]*mmpx
print("контур модели -> контур фото: медиана %.1f мм, 90%% %.1f мм, макс %.1f мм"%(np.median(dev),np.percentile(dev,90),dev.max()))
# зоны с отклонением > 2 мм
bad=(ce_m&(dt_p*mmpx>2.0)).astype(np.uint8)
n,lab,st,cen=cv2.connectedComponentsWithStats(cv2.dilate(bad,np.ones((15,15),np.uint8)))
for k in np.argsort(-st[1:,4])[:8]+1:
    m_=(lab==k)&ce_m; print("  зона x %d..%d y %d..%d: макс %.1f мм"%(st[k,0],st[k,0]+st[k,2],st[k,1],st[k,1]+st[k,3],(dt_p[m_]*mmpx).max()))
ov=im.copy(); ov[cv2.dilate(ce_m.astype(np.uint8),np.ones((3,3),np.uint8))>0]=(0,0,255); ov[ce_p]=(255,140,0)
x0,y0,w,h=cv2.boundingRect(pm); crop=ov[y0-60:y0+h+60,x0-60:x0+w+60].copy()
cv2.putText(crop,"p05 perspective (camera by 10 points, rms %.1f px)"%rms+": blue - photo, red - model, IoU %.3f"%iou,(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,0),2)
cv2.imwrite(OUT+"/ovl_p05_persp.png",crop); print("crop origin",x0-60,y0-60)
