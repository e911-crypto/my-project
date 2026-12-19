import cv2, numpy as np, sys, json
P='/home/user/my-project/docs/reference/hd785_site/'
out={}
for name in ('2_left_IMG_1621','4_right_IMG_1619'):
    im=cv2.imread(P+name+'.jpg'); h,w=im.shape[:2]
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    m=((hsv[...,0]>15)&(hsv[...,0]<35)&(hsv[...,1]>90)&(hsv[...,2]>90)).astype(np.uint8)*255
    m[:int(h*0.48)]=0
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(m)
    idx=sorted(range(1,n),key=lambda i:-st[i,4])[:6]
    res=[]
    for i in idx:
        x,y,ww,hh,a=st[i]
        if a<8000 or not (0.6<ww/hh<1.4): continue
        cs,_=cv2.findContours((lab==i).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        c=max(cs,key=len); hull=cv2.convexHull(c)
        # плотные точки выпуклой оболочки
        pts=[]
        hp=hull[:,0,:].astype(float)
        for k in range(len(hp)):
            a0,b0=hp[k],hp[(k+1)%len(hp)]
            nn=max(1,int(np.linalg.norm(b0-a0)/3))
            for t in range(nn): pts.append(a0+(b0-a0)*t/nn)
        pts=np.array(pts,np.float32)
        el=cv2.fitEllipse(pts)
        res.append(dict(bbox=[int(x),int(y),int(ww),int(hh)],area=int(a),ellipse=[list(el[0]),list(el[1]),el[2]],npts=len(pts)))
        np.save(f'{name}_rim{len(res)-1}.npy',pts)
    out[name]=dict(size=[w,h],rims=res)
    print(name,w,h)
    for r in res: print('  ',r['bbox'],r['area'],[round(v,1) for v in r['ellipse'][0]],[round(v,1) for v in r['ellipse'][1]],round(r['ellipse'][2],1))
json.dump(out,open('rims.json','w'))
