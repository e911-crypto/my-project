import sys; sys.path[:0]=['/tmp/claude-0/s/980377828174/scratchpad/bpy_site','/tmp/claude-0/s/980377828174/scratchpad/mp_site']
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
R='/tmp/claude-0/s/980377828174/scratchpad/w520/tx/case/'
def tree(f):
    z=np.load(R+f+'.npz'); return BVHTree.FromPolygons((z['X']*1e3).tolist(), z['F'].tolist())
c,r=tree('case'),tree('rear')
def ray(t,o,d):
    h=t.ray_cast(Vector(o),Vector(d)); return None if h[0] is None else [round(q,1) for q in h[0]]
print('LH');
for u,v in [(93,11.5),(93,-133),(519,120),(290,187),(579,287),(273,-27),(370,-27),(316,-219),(205,12.6),(392,12.6),(179,-279),(374,-279),(119,12),(119,-60),(540,120),(290,208),(579,262)]: print((u,v),'w',(ray(c,(u,v,600),(0,0,-1)) or [0,0,None])[2])
print('RH')
for u,v in [(120,287),(313,287),(579,287),(401,176),(146.5,176),(185,-28),(345,-32),(155,100),(400,32),(73.9,78.7),(354,0),(154,0),(62,-16)]: print((u,v),'w',(ray(c,(u,v,-600),(0,0,1)) or [0,0,None])[2])
print('TOP rear flange, v at u,w')
for u,w in [(812,-125),(836,-125),(812,130),(836,130),(850,0),(870,0),(905,0),(905,-125),(905,125),(960,0),(985,0)]: print((u,w),'case',ray(c,(u,600,w),(0,-1,0)),'rear',ray(r,(u,600,w),(0,-1,0)))
print('rear faces from back (u) at (v,w)')
for v,w in [(271,110),(271.5,118),(246,57),(246,-55),(247,-76),(300,120)]: print((v,w),ray(r,(1200,v,w),(-1,0,0)))
