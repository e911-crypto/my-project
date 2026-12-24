import sys; import bpy; import hd785_frame_v3 as F, hd785_mounts as MT, hd785_engine_pose as EP
for S,n in ((MT.FRONT,"перед"),(MT.REAR,"зад")):
    for h in S["h"]: p=EP.matrix()@__import__("mathutils").Vector((h[0],h[1],MT.shelf_top(S))); print(n,"машина z %.4f y %.4f |x| %.4f"%(-p.y,p.z,abs(p.x)))
