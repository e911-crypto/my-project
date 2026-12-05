import cv2, json, numpy as np, sys
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
im=cv2.imread(S+"photo.jpg"); d=json.load(open(S+"lm.json")); P=np.array(d['lm'])[:,:2]*[d['w'],d['h']]
O=(P[468]+P[473])/2; e=P[473]-P[468]; roll=np.degrees(np.arctan2(e[1],e[0])); ipd=np.linalg.norm(e)
r=cv2.imread(S+(sys.argv[1] if len(sys.argv)>1 else "r_fh_front.png"))
g=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY); sub=g[420:510,250:650]; ys,xs=np.where(sub<45); xs=xs+250; ys=ys+420; L=xs<450
pl=np.array([xs[L].mean(),ys[L].mean()]); pr=np.array([xs[~L].mean(),ys[~L].mean()])
N=1000.0
def norm(img,O,roll,ipd):
    M=cv2.getRotationMatrix2D((float(O[0]),float(O[1])),roll,N/ipd); M[0,2]+=1100-O[0]; M[1,2]+=700-O[1]
    return cv2.warpAffine(img,M,(2200,800),flags=cv2.INTER_CUBIC)
a=norm(im,O,roll,ipd); Or=(pl+pr)/2; er=pr-pl
b=norm(r,Or,np.degrees(np.arctan2(er[1],er[0])),np.linalg.norm(er))
rows=[]
for img in (a,b):
    v=img.copy()
    for i in range(-22,23):               # vertical lines every 0.05 IPD
        x=1100+i*50; cv2.line(v,(x,0),(x,800),(255,255,0) if i%2 else (0,0,255),1)
        if i%2==0: cv2.putText(v,"%.1f"%(i*0.05),(x+2,792),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,0,255),1)
    for j in range(0,14):                 # horizontal lines every 0.05 IPD above eye line
        y=700-j*50; cv2.line(v,(0,y),(2200,y),(255,255,0) if j%2 else (0,0,255),1)
        if j%2==0:
            for x in (120,1100,2080): cv2.putText(v,"%.1f"%(j*0.05),(x,y-3),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,0,255),1)
    rows.append(v[250:560])
cv2.imwrite(S+"brow_grid_L.jpg",np.vstack([rows[0][:,150:1050],rows[1][:,150:1050]]),[cv2.IMWRITE_JPEG_QUALITY,88])
cv2.imwrite(S+"brow_grid_R.jpg",np.vstack([rows[0][:,1150:2050],rows[1][:,1150:2050]]),[cv2.IMWRITE_JPEG_QUALITY,88])
