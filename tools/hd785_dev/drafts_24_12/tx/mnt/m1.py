import bpy, math, numpy as np
import hd785_frame_dims as D, hd785_frame_v3 as F, hd785_tx_pose as P
k=0.2645; ex=np.array([.866,.5])*k; eu=np.array([.866,-.5])*k; ev=np.array([0,-1.])*k
xi=D.RAIL_R_XI; xw=xi-F.PAD_T-.0003-.020; print("RAIL_R_XI",xi,"PAD_T",F.PAD_T,"задняя плита внутр. грань",round(xw,4),"отв. полки |x|",round(xw-.082,4),round(xw-.122,4),"центр",round(xw-.102,4))
print("TXF_T",D.TXF_T,"передняя плита внутр. грань",round(xi-.0003-D.TXF_T[0],4))
def inv(p,p0,l):   # точка p, вынос l мм от плиты; p0 — опора на плите; → du (назад), dv
    d=np.array(p,float)-ex*l-np.array(p0,float); du=d[0]/eu[0]; return du,(-(d[1]-du*eu[1]))/k
# передний кронштейн R.H. (P4): гайки верхние
xf=xi-.0003-D.TXF_T[0]; l=(xf-D.TX_FRONT_X)*1000; b0=np.array([705,472.])-ex*16; 
for l_ in (l,60,80,100,120):
    r=[inv(p,b0,l_) for p in ((720,533),(696,547))]; print("перед: вынос %.0f"%l_,[(round(1.456-a/1000,3),round(1.735+b/1000,3)) for a,b in r],"|x| оси",round(xf-l_/1000,3))
for nm,Z,Y in (("NEW",*P.NEW),):
    c,s=math.cos(P.TILT),math.sin(P.TILT); f=lambda u,v:(round(Z-u*c-v*s,4),round(Y+v*c-u*s,4))
    print("палец задний",f(.897,.014),"втулка траверсы",f(-.4713,0),"головки (v −60)",f(-.4713,-.060),"D",f(1.153+.05,0),"B")
