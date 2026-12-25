import sys; sys.path.insert(0,'@S@/cv_site')
import cv2,numpy as np
S='@S@/m48/'; I=[cv2.imread(S+f'pic/t2/{n}.png') for n in ('rook','rook2','eagle','crane','swallow','pigeon','starling')]
c=[x[190:890,410:1510] for x in I]+[I[3][190:890,410:1510]*0]
cv2.imwrite(S+'v/ptitsy.jpg',np.vstack([np.hstack(c[0:2]),np.hstack(c[2:4]),np.hstack(c[4:6]),np.hstack(c[6:8])]),[1,92])
