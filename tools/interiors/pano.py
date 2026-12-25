import sys; sys.path[:0]=[p for p in sys.argv[1].split(':') if p]
import cv2, numpy as np
# вырезка перспективы из панорамы: файл, вывод, азимут, наклон, угол, ширина, высота
src,out,az,el,fov,w,h=sys.argv[2:9]; az,el,fov=map(float,(az,el,fov)); w,h=int(w),int(h); a=cv2.imread(src); H,W=a.shape[:2]
f=w/2/np.tan(np.radians(fov)/2); x,y=np.meshgrid(np.arange(w)-w/2+.5,np.arange(h)-h/2+.5); d=np.stack([x/f,-y/f,np.ones_like(x)],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True)
e=np.radians(el); c,s=np.cos(e),np.sin(e); Y=d[...,1]*c+d[...,2]*s; Z=-d[...,1]*s+d[...,2]*c; lon=np.arctan2(d[...,0],Z)+np.radians(az); lat=np.arcsin(np.clip(Y,-1,1))
u=((lon/(2*np.pi)+.5)%1)*W-.5; v=(.5-lat/np.pi)*H-.5; b=cv2.remap(a,u.astype('f4'),v.astype('f4'),cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_WRAP); cv2.imwrite(out,b,[1,94])
