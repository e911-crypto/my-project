import sys; sys.path.insert(0,'.')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from cam4 import c19,c21,c84
import numpy as np
from PIL import Image,ImageDraw
R=__import__('os').environ['HD785_ROOT']+'/docs/reference/'
F={'21':(c21,'hd785_customer/IMG_1621.jpg'),'84':(c84,'hd785_customer/IMG_1584.jpg'),'19':(c19,'hd785_site/4_right_IMG_1619.jpg')}
def pr(c,X):
    X=np.atleast_2d(np.array(X,float))
    return c.proj(X) if hasattr(c,'proj') else c.pr(X)
def box(c,d,b,col,w=3,cut=None):
    """b=(x0,x1,y0,y1,z0,z1); cut=(dx,dy) скос верхнего наружного ребра"""
    x0,x1,y0,y1,z0,z1=b; P=lambda x,y,z:tuple(pr(c,(x,y,z))[0])
    s=1 if abs(x1)>abs(x0) else -1; prof=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)] if not cut else [(x0,y0),(x1,y0),(x1,y1-cut[1]),(x1-np.sign(x1)*cut[0],y1),(x0,y1)]
    for z in (z0,z1):
        q=[P(x,y,z) for x,y in prof]; d.line(q+[q[0]],fill=col,width=w)
    for x,y in prof: d.line([P(x,y,z0),P(x,y,z1)],fill=col,width=w)
