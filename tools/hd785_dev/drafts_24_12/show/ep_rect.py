import cv2,numpy as np,json
from ep_fit import *
Q=json.load(open(O+'ep_quads.json'))
# 1779: начальные углы таблицы из прежнего выпрямления
s=1.008; q=np.float32([(508,520),(1595,547),(1611,1127),(447,1053)])*s
M=cv2.getPerspectiveTransform(np.float32([(60,60),(1440,60),(1440,730),(60,730)]),q)
p=cv2.perspectiveTransform(np.float32([[(317,157),(1358,160),(1353,668),(317,660)]]),M)[0]
g=load('1779'); print('1779',p.round(0).tolist()); r=quad(g,p,['line']*4,16); print(r.round(1).tolist(),[('%.3f'%asp(r,f)[0]) for f in (1430,1500,1550)]); Q['1779t']=r.tolist()
json.dump(Q,open(O+'ep_quads.json','w'))
def rect(k,TW,TH,mx,my0,my1,ppm=10):
    im=cv2.imread(glob.glob(D+'IMG_%s_*'%k)[0]); W=int((TW+2*mx)*ppm); Hh=int((TH+my0+my1)*ppm)
    d=np.float32([(mx,my0),(mx+TW,my0),(mx+TW,my0+TH),(mx,my0+TH)])*ppm
    r=cv2.warpPerspective(im,cv2.getPerspectiveTransform(np.float32(Q[k+'t']),d),(W,Hh),flags=cv2.INTER_CUBIC); return r
for k,a,TW,TH,mx,m0,m1 in (('1781',1.4,120.,59.1,35,16,16),('1779',1.4,120.,59.1,35,16,16),('1778',1.7,93.,42.5,12,8,14),('1780',1.5,93.,42.5,12,8,14)):
    r=rect(k,TW,TH,mx,m0,m1); cv2.imwrite(O+'rt_%s.png'%k,cv2.convertScaleAbs(r,alpha=a,beta=20)); print(k,r.shape)
