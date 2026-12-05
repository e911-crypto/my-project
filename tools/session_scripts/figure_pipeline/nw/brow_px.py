# контур настоящих бровей с фото (в пикселях фото): средняя линия + толщина, от внутреннего конца к внешнему
import cv2, json, numpy as np
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
im=cv2.imread(S+"photo.jpg"); d=json.load(open(S+"lm.json")); P=np.array(d['lm'])[:,:2]*[d['w'],d['h']]
O=(P[468]+P[473])/2; e=P[473]-P[468]; roll=np.degrees(np.arctan2(e[1],e[0])); ipd=np.linalg.norm(e); N=1000.0
M=cv2.getRotationMatrix2D((float(O[0]),float(O[1])),roll,N/ipd); M[0,2]+=1100-O[0]; M[1,2]+=700-O[1]
a=cv2.warpAffine(im,M,(2200,800),flags=cv2.INTER_CUBIC)
Mi=cv2.invertAffineTransform(M)
lab=cv2.cvtColor(a,cv2.COLOR_BGR2LAB).astype(np.float32)
# брови темнее и менее "жёлтые", чем кожа; сравнение с кожей выше/ниже (вертикальное размытие)
Lc=cv2.GaussianBlur(lab[...,0],(0,0),5)
bg=cv2.GaussianBlur(lab[...,0],(0,0),70)
dk=np.clip(bg-Lc-2.0,0,None)
PRI={"imgL":[(760,225),(700,210),(600,188),(500,170),(400,155),(300,140),(230,138)],     # inner -> outer, crop coords (x-150, y-250)
     "imgR":[(235,215),(300,185),(400,152),(500,140),(600,135),(700,135),(785,148)]}
OFF={"imgL":150,"imgR":1150}
out={}; vis=a.copy()
for k,pr in PRI.items():
    pr=np.array(pr,float); pr[:,0]+=OFF[k]; pr[:,1]+=250
    xs=np.linspace(pr[0,0],pr[-1,0],41); o=np.argsort(pr[:,0]); yp=np.interp(xs,pr[o,0],pr[o,1])
    ym=[]; th=[]
    for x,y0 in zip(xs,yp):
        ys=np.arange(int(y0-75),int(y0+75)); w=dk[ys,int(x)]*np.exp(-((ys-y0)/55.0)**2)
        if w.sum()<1e-3: ym.append(y0); th.append(0); continue
        c=(w*ys).sum()/w.sum(); sd=np.sqrt((w*(ys-c)**2).sum()/w.sum()); ym.append(c); th.append(sd)
    ym=np.array(ym); th=np.array(th)
    t=(xs-xs[0])/(xs[-1]-xs[0])                      # 0 inner .. 1 outer
    cf=np.polyfit(t,ym,3,w=np.r_[np.ones(36),0.5*np.ones(5)]); yf=np.polyval(cf,t)
    hw=np.clip(np.polyval(np.polyfit(t,th,2),t)*1.25,14,48)*(1-0.55*np.clip((t-0.7)/0.3,0,1)**1.5)   # полутолщина, хвост сужается
    print(k,"mid h(IPD):",((700-yf[::5])/N).round(3),"half-thick:",(hw[::5]/N).round(3),"raw sd",th[::5].round(0))
    up=np.c_[xs,yf-hw]; lo=np.c_[xs,yf+hw]
    for A_,col in ((up,(0,255,0)),(lo,(0,255,0)),(np.c_[xs,yf],(0,0,255))):
        cv2.polylines(vis,[A_.astype(np.int32)],False,col,1)
    tp=lambda q:(np.c_[q,np.ones(len(q))]@Mi.T).tolist()
    out[k]={"up":tp(up[::5]),"lo":tp(lo[::5])}
json.dump(out,open(S+"brow_px.json","w"))
cv2.imwrite(S+"brow_px_vis.jpg",np.hstack([vis[250:560,150:1050],vis[250:560,1150:2050]]),[cv2.IMWRITE_JPEG_QUALITY,88])
