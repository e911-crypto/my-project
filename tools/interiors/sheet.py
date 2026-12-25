import sys; [sys.path.append(p) for p in sys.argv[2].split(':') if p]
import cv2,glob,numpy as np,json,os
D=sys.argv[1]; d=json.load(open(sys.argv[3])); c=[]
for f in sorted(glob.glob(D+'/*.png')):
    n=os.path.basename(f)[:-4]
    if n=='sheet': continue
    a=cv2.imread(f,cv2.IMREAD_UNCHANGED)
    if a is None: print('нет картинки',n); continue
    if a.shape[2]==4: k=a[...,3:]/255.; a=(a[...,:3]*k+200*(1-k)).astype('u1')
    t=np.full((300,300,3),200,'u1'); h,w=a.shape[:2]; h=min(h,300); w=min(w,300); t[:h,:w]=a[:h,:w]; cv2.putText(t,n[:26],(4,290),0,.5,(0,0,160),1,cv2.LINE_AA); dm=d[n].get('dimensions') or []; cv2.putText(t,'x'.join('%.2f'%(x/1000) for x in dm)+' %s'%d[n].get('polycount',''),(4,16),0,.45,(0,0,0),1,cv2.LINE_AA); c.append(t)
while len(c)%6: c.append(np.full((300,300,3),200,'u1'))
cv2.imwrite(D+'/sheet.png',np.vstack([np.hstack(c[i:i+6]) for i in range(0,len(c),6)])); print(len(c))
