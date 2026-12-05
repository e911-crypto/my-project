# сравнение средней линии бровей: фото (нормализовано по линии глаз) и рендер анфас -> поправка dz(X)
import cv2, json, numpy as np, sys, os
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
rn=sys.argv[1]; acc=len(sys.argv)>2 and sys.argv[2]=="acc"
im=cv2.imread(S+"photo.jpg"); d=json.load(open(S+"lm.json")); P=np.array(d['lm'])[:,:2]*[d['w'],d['h']]
O=(P[468]+P[473])/2; e=P[473]-P[468]; roll=np.degrees(np.arctan2(e[1],e[0])); ipd=np.linalg.norm(e); N=1000.0
M=cv2.getRotationMatrix2D((float(O[0]),float(O[1])),roll,N/ipd); M[0,2]+=1100-O[0]; M[1,2]+=700-O[1]
B=json.load(open(S+"brow_px.json"))
r=cv2.imread(S+rn); g=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY); sub=g[420:510,250:650]; ys,xs=np.where(sub<45); xs=xs+250; ys=ys+420; L=xs<450
pl=np.array([xs[L].mean(),ys[L].mean()]); pr=np.array([xs[~L].mean(),ys[~L].mean()]); Or=(pl+pr)/2; er=pr-pl
Mr=cv2.getRotationMatrix2D((float(Or[0]),float(Or[1])),np.degrees(np.arctan2(er[1],er[0])),N/np.linalg.norm(er)); Mr[0,2]+=1100-Or[0]; Mr[1,2]+=700-Or[1]
b=cv2.warpAffine(r,Mr,(2200,800),flags=cv2.INTER_CUBIC); gb=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY).astype(np.float32)
old=json.load(open(S+"brow_dz.json")) if acc and os.path.exists(S+"brow_dz.json") else {}
out={}
for k in ("imgL","imgR"):
    mid=(np.array(B[k]["up"])+np.array(B[k]["lo"]))/2; mn=np.c_[mid,np.ones(len(mid))]@M.T      # фото, норм. кадр
    X=(mn[:,0]-1100)/N; hp=(700-mn[:,1])/N
    xs_=np.linspace(X.min(),X.max(),60); o=np.argsort(X); hpx=np.interp(xs_,X[o],hp[o]); hr=[]; ok=[]
    for x,h0 in zip(xs_,hpx):
        c=int(1100+x*N); ys_=np.arange(700-int(0.46*N),700-int(0.13*N)); col=gb[ys_,c-3:c+4].mean(1)
        w=np.clip(150-col,0,None)**2
        if w.sum()<400: hr.append(np.nan); ok.append(False); continue
        hr.append((700-(w*ys_).sum()/w.sum())/N); ok.append(True)
    hr=np.array(hr); ok=np.array(ok)
    lim=float(sys.argv[3]) if len(sys.argv)>3 else 9.0; ok&=np.abs(xs_)<=lim; ok&=np.abs(np.nan_to_num(hr,nan=9)-hpx)<0.09
    t=np.abs(xs_); t=(t-t.min())/(t.max()-t.min())                 # 0 внутр. .. 1 внешн.
    cf=np.polyfit(t[ok],(hpx-hr)[ok],1); dz=np.clip(np.polyval(cf,t),-0.06,0.06); print("   resid rms",np.sqrt((((hpx-hr)[ok]-np.polyval(cf,t[ok]))**2).mean()).round(4),"max|d|",np.abs((hpx-hr)[ok]).max().round(3))
    print(k,"n ok",ok.sum(),"photo h",hpx[::10].round(3),"render h",hr[::10].round(3),"dz fit",dz[::10].round(3))
    prev=np.interp(xs_,old[k]["X"],old[k]["dz"]) if k in old else 0
    out[k]={"X":xs_.tolist(),"dz":(dz+prev).tolist(),"h":hpx.tolist()}
json.dump(out,open(S+"brow_dz.json","w"))
