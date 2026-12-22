"""Перевод точек рисунков каталога (изометрия 30°) в размеры узла. Плоскость задаётся одной известной координатой."""
import math
C=math.cos(math.pi/6)
class Iso:
    def __init__(s,x0,y0,k): s.x0,s.y0,s.k=x0,y0,k
    def wallU(s,p,U=0.0):   # плоскость U=const → W,H
        W=(p[0]-s.x0)/(C*s.k)-U; return round(W,3), round((s.y0-p[1])/s.k+0.5*U-0.5*W,3)
    def wallW(s,p,W):       # плоскость W=const → U,H
        U=(p[0]-s.x0)/(C*s.k)-W; return round(U,3), round((s.y0-p[1])/s.k+0.5*U-0.5*W,3)
    def floor(s,p,H=0.0):   # H=const → U,W
        a=(p[0]-s.x0)/(C*s.k); b=(p[1]-s.y0)/(0.5*s.k)+2*H; return round((a+b)/2,3), round((a-b)/2,3)
