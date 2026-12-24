import sys, math; sys.argv=["x"]
import bpy, bmesh, hd785_hyd_accum as A, hd785_frame_dims as FD
from mathutils import Vector as V
# оси болтов лап в машине против бобышек рамы; опора: точка грани лапы у бобышки
for sx in (1,-1):
    for kind,x,z,ys in A.feet(sx):
        u,w=A.loc(sx,x,z); ex,ez=A.ORG[sx]; X=ex+A.SY*u+A.CY*w; Z=ez+A.CY*u-A.SY*w
        print(sx,kind,"торец |x| %.4f z %.4f"%(X,Z),"local u %.4f w %.4f"%(u,w))
