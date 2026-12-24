# отклонение линий модели (красные) от линий мануала (серые) по областям: dst.py <png> <a0,a1,v0,v1> [знак оси] ; мм
import sys,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
for a in sys.argv[1:]:
    f,box,sx=a.split(":"); a0,a1,v0,v1=map(float,box.split(",")); im=np.asarray(Image.open(f).convert("RGB")).astype(int); H,W=im.shape[:2]; q=W/(a1-a0)
    red=(im[...,0]>150)&(im[...,1]<90)&(im[...,2]<90); gr=(abs(im[...,0]-im[...,1])<20)&(im[...,0]<190)
    d=edt(~(red|gr))/q; dg=edt(~gr)/q; dr=edt(~red)/q
    x=dg[red]; y=dr[gr]
    print(f,"px/мм %.2f"%q,"модель→мануал: медиана %.1f, 75%% %.1f, 90%% %.1f мм; мануал→модель: медиана %.1f, 75%% %.1f, 90%% %.1f"%(*np.percentile(x,[50,75,90]),*np.percentile(y,[50,75,90])))
