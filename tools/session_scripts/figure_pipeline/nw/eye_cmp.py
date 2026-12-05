import cv2, json, numpy as np, sys
S="/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/nw/"
im=cv2.imread(S+"photo.jpg"); d=json.load(open(S+"lm.json")); P=np.array(d['lm'])[:,:2]*[d['w'],d['h']]
O=(P[468]+P[473])/2; e=P[473]-P[468]; roll=np.degrees(np.arctan2(e[1],e[0])); ipd=np.linalg.norm(e); N=1400.0
def norm(img,O,roll,ipd):
    M=cv2.getRotationMatrix2D((float(O[0]),float(O[1])),roll,N/ipd); M[0,2]+=1400-O[0]; M[1,2]+=300-O[1]
    return cv2.warpAffine(img,M,(2800,600),flags=cv2.INTER_CUBIC)
a=norm(im,O,roll,ipd); rows=[a]
for rn in sys.argv[2:]:
    r=cv2.imread(S+rn); ep=json.load(open(S+rn.rsplit('_',1)[0]+'_eyes.json')); pl=np.array(ep['eye_R']); pr=np.array(ep['eye_L']); Or=(pl+pr)/2; er=pr-pl
    rows.append(norm(r,Or,np.degrees(np.arctan2(er[1],er[0])),np.linalg.norm(er)))
W=int(0.42*N); H=int(0.2*N)
for nm,cx in (("L",1400-N/2),("R",1400+N/2)):
    cx=int(cx); out=np.vstack([x[300-H:300+int(0.14*N), cx-W:cx+W] for x in rows])
    cv2.imwrite(S+sys.argv[1]+"_"+nm+".jpg",out,[cv2.IMWRITE_JPEG_QUALITY,90])
